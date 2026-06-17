"""告警引擎模块 — 规则评估、冷却检查、告警生成"""

import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class AlertEngine:
    """告警规则引擎"""

    def __init__(self, db_session):
        """
        初始化告警引擎
        :param db_session: SQLAlchemy数据库会话
        """
        self.db_session = db_session

    def evaluate_device_status(self, device, old_status, new_status):
        """
        评估设备状态变更
        :param device: Device对象
        :param old_status: 变更前的状态
        :param new_status: 变更后的状态
        :return: 生成的告警列表
        """
        from app.models import AlertRule

        alerts = []

        # 仅在设备从在线变为离线时触发告警
        if old_status == 'online' and new_status == 'offline':
            # 查找匹配的告警规则
            rules = self.db_session.query(AlertRule).filter(
                AlertRule.rule_type == 'device_offline',
                AlertRule.is_enabled == True,
            ).filter(
                (AlertRule.target_id == device.id) | (AlertRule.target_id.is_(None))
            ).all()

            for rule in rules:
                if self._is_in_cooldown(rule, device.ip_address):
                    continue
                alert = self._create_alert(
                    rule=rule,
                    alert_type='device_offline',
                    target_name=device.ip_address,
                    severity='warning',
                    message=f'设备 {device.ip_address}'
                            f'{f" ({device.hostname})" if device.hostname else ""} 已离线',
                )
                alerts.append(alert)

        # 设备从离线恢复在线
        if old_status == 'offline' and new_status == 'online':
            # 可选的恢复通知
            rules = self.db_session.query(AlertRule).filter(
                AlertRule.rule_type == 'device_offline',
                AlertRule.is_enabled == True,
            ).filter(
                (AlertRule.target_id == device.id) | (AlertRule.target_id.is_(None))
            ).all()

            for rule in rules:
                if self._is_in_cooldown(rule, device.ip_address):
                    continue
                alert = self._create_alert(
                    rule=rule,
                    alert_type='device_online',
                    target_name=device.ip_address,
                    severity='info',
                    message=f'设备 {device.ip_address}'
                            f'{f" ({device.hostname})" if device.hostname else ""} 已恢复在线',
                )
                alerts.append(alert)

        return alerts

    def evaluate_service_status(self, service, old_status, new_status):
        """
        评估服务状态变更
        :param service: Service对象
        :param old_status: 变更前的状态
        :param new_status: 变更后的状态
        :return: 生成的告警列表
        """
        from app.models import AlertRule

        alerts = []

        if old_status in ('up', 'unknown') and new_status == 'down':
            rules = self.db_session.query(AlertRule).filter(
                AlertRule.rule_type == 'service_down',
                AlertRule.is_enabled == True,
            ).filter(
                (AlertRule.target_id == service.id) | (AlertRule.target_id.is_(None))
            ).all()

            for rule in rules:
                if self._is_in_cooldown(rule, f"{service.target_host}:{service.target_port}"):
                    continue
                alert = self._create_alert(
                    rule=rule,
                    alert_type='service_down',
                    target_name=f'{service.name} ({service.target_host}:{service.target_port})',
                    severity='critical',
                    message=f'服务 {service.name} 异常: {service.target_host}:{service.target_port}'
                            f' ({service.check_type}) 无法访问',
                )
                alerts.append(alert)

        if old_status == 'down' and new_status == 'up':
            rules = self.db_session.query(AlertRule).filter(
                AlertRule.rule_type == 'service_down',
                AlertRule.is_enabled == True,
            ).filter(
                (AlertRule.target_id == service.id) | (AlertRule.target_id.is_(None))
            ).all()

            for rule in rules:
                if self._is_in_cooldown(rule, f"{service.target_host}:{service.target_port}"):
                    continue
                alert = self._create_alert(
                    rule=rule,
                    alert_type='service_up',
                    target_name=f'{service.name} ({service.target_host}:{service.target_port})',
                    severity='info',
                    message=f'服务 {service.name} 已恢复正常: {service.target_host}:{service.target_port}',
                )
                alerts.append(alert)

        return alerts

    def evaluate_resource_threshold(self, resource_data):
        """
        评估系统资源阈值
        :param resource_data: 资源采集数据dict (来自ResourceCollector.collect_all())
        :return: 生成的告警列表
        """
        from app.models import AlertRule

        alerts = []
        metrics = [
            ('cpu_high', 'cpu_percent', resource_data.get('cpu_percent', 0)),
            ('memory_high', 'memory_percent', resource_data.get('memory_percent', 0)),
            ('disk_high', 'disk_percent', resource_data.get('disk_percent', 0)),
        ]

        for rule_type, metric_key, current_value in metrics:
            rules = self.db_session.query(AlertRule).filter(
                AlertRule.rule_type == rule_type,
                AlertRule.is_enabled == True,
                AlertRule.threshold_value.isnot(None),
            ).all()

            for rule in rules:
                threshold = rule.threshold_value
                if current_value >= threshold:
                    if self._is_in_cooldown(rule, rule_type):
                        continue
                    severity = 'critical' if current_value >= threshold * 1.1 else 'warning'
                    metric_labels = {
                        'cpu_high': 'CPU使用率',
                        'memory_high': '内存使用率',
                        'disk_high': '磁盘使用率',
                    }
                    label = metric_labels.get(rule_type, rule_type)
                    alert = self._create_alert(
                        rule=rule,
                        alert_type=rule_type,
                        target_name=f'监控主机 ({label})',
                        severity=severity,
                        message=f'{label}超过阈值: {current_value}% (阈值: {threshold}%)',
                    )
                    alerts.append(alert)

        return alerts

    def _is_in_cooldown(self, rule, target_key):
        """
        检查是否在冷却期内
        :param rule: AlertRule对象
        :param target_key: 目标标识（用于区分同规则不同目标的冷却）
        :return: bool True=在冷却期内
        """
        from app.models import Alert

        cooldown = rule.cooldown_minutes or 15
        cutoff = datetime.utcnow() - timedelta(minutes=cooldown)

        recent_alert = self.db_session.query(Alert).filter(
            Alert.rule_id == rule.id,
            Alert.target_name == target_key,
            Alert.fired_at >= cutoff,
        ).order_by(Alert.fired_at.desc()).first()

        return recent_alert is not None

    def _create_alert(self, rule, alert_type, target_name, severity, message):
        """
        创建告警记录
        """
        from app.models import Alert

        alert = Alert(
            rule_id=rule.id,
            rule_name=rule.name,
            alert_type=alert_type,
            target_name=target_name,
            message=message,
            severity=severity,
            fired_at=datetime.utcnow(),
        )
        self.db_session.add(alert)
        self.db_session.commit()
        logger.info(f"告警已生成: [{severity}] {message}")
        return alert

    def log_operation(self, log_level, category, message, details=None):
        """写入操作日志"""
        from app.models import OperationLog

        log = OperationLog(
            log_level=log_level,
            category=category,
            message=message,
            details=details,
        )
        self.db_session.add(log)
        self.db_session.commit()
