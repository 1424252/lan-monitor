"""定时任务调度器 — 设备扫描、服务检查、资源采集、数据清理"""

import logging
from datetime import datetime

from app.extensions import db, socketio
from app.models import Device, Service, Setting

logger = logging.getLogger(__name__)


def _get_setting(key, default=''):
    """从数据库获取配置值"""
    setting = Setting.query.get(key)
    return setting.value if setting else default


def job_scan_devices(app):
    """定时任务：扫描局域网设备"""
    with app.app_context():
        from app.scanner.device_discovery import DeviceScanner
        from app.alert.engine import AlertEngine

        logger.info("开始定时设备扫描...")
        ip_range = _get_setting('scan_ip_range', '192.168.1.0/24')
        timeout = float(_get_setting('ping_timeout_seconds', '1.0'))
        workers = int(_get_setting('scan_concurrent_workers', '20'))

        scanner = DeviceScanner(
            timeout=timeout,
            concurrent_workers=workers,
            db_session=db.session,
        )

        # 记录旧状态用于告警评估
        devices_before = {d.ip_address: d.status for d in Device.query.all()}

        # 执行扫描
        results = scanner.sweep_network(ip_range)

        # 保存结果到数据库
        stats = scanner.save_scan_results(results)

        if stats:
            # 评估设备状态变更告警
            engine = AlertEngine(db.session)
            devices_after = {d.ip_address: d for d in Device.query.all()}

            for ip, device in devices_after.items():
                old_status = devices_before.get(ip, 'unknown')
                new_status = device.status
                if old_status != new_status:
                    alerts = engine.evaluate_device_status(device, old_status, new_status)
                    # 通过WebSocket推送状态变更
                    socketio.emit('device_status_change', {
                        'device_id': device.id,
                        'ip': device.ip_address,
                        'hostname': device.hostname,
                        'old_status': old_status,
                        'new_status': new_status,
                        'timestamp': datetime.utcnow().isoformat(),
                    })
                    # 推送告警
                    from app.alert.notifier import Notifier
                    notifier = Notifier(db.session)
                    for alert in alerts:
                        socketio.emit('new_alert', alert.to_dict())
                        notifier.notify_alert(alert)

            # 记录操作日志
            engine.log_operation(
                'INFO', 'scan',
                f'设备扫描完成: {stats["total"]}个IP, 在线{stats["online"]}, 离线{stats["offline"]}',
            )


def job_check_services(app):
    """定时任务：检查所有启用的服务"""
    with app.app_context():
        from app.scanner.service_health import ServiceHealthChecker
        from app.alert.engine import AlertEngine

        services = Service.query.filter_by(is_enabled=True).all()
        if not services:
            return

        logger.info(f"开始检查 {len(services)} 个服务...")
        checker = ServiceHealthChecker()
        engine = AlertEngine(db.session)

        for service in services:
            old_status = service.status
            result = checker.check_service(service)
            new_status = result['status']

            # 保存检查历史
            from app.models import ServiceCheckHistory
            history = ServiceCheckHistory(
                service_id=service.id,
                status=new_status,
                response_time_ms=result.get('response_time_ms'),
                http_status_code=result.get('http_status_code'),
                error_message=result.get('error'),
                checked_at=datetime.utcnow(),
            )
            db.session.add(history)

            # 更新服务状态
            service.status = new_status
            service.last_checked = datetime.utcnow()

            # 评估状态变更
            if old_status != new_status:
                alerts = engine.evaluate_service_status(service, old_status, new_status)
                socketio.emit('service_status_change', {
                    'service_id': service.id,
                    'name': service.name,
                    'host': service.target_host,
                    'port': service.target_port,
                    'old_status': old_status,
                    'new_status': new_status,
                    'timestamp': datetime.utcnow().isoformat(),
                })
                from app.alert.notifier import Notifier
                notifier = Notifier(db.session)
                for alert in alerts:
                    socketio.emit('new_alert', alert.to_dict())
                    notifier.notify_alert(alert)

        db.session.commit()
        logger.info(f"服务检查完成: {len(services)}个服务")


def job_collect_resources(app):
    """定时任务：采集系统资源"""
    with app.app_context():
        from app.monitor.system_resources import ResourceCollector
        from app.alert.engine import AlertEngine

        collector = ResourceCollector()
        snapshot = collector.save_snapshot(db.session)

        # 通过WebSocket推送资源更新
        socketio.emit('resource_update', {
            'cpu': snapshot.cpu_percent,
            'memory': snapshot.memory_percent,
            'disk': snapshot.disk_percent,
            'timestamp': snapshot.recorded_at.isoformat() if snapshot.recorded_at else None,
        })

        # 评估资源阈值告警
        engine = AlertEngine(db.session)
        alerts = engine.evaluate_resource_threshold({
            'cpu_percent': snapshot.cpu_percent,
            'memory_percent': snapshot.memory_percent,
            'disk_percent': snapshot.disk_percent,
        })

        from app.alert.notifier import Notifier
        notifier = Notifier(db.session)
        for alert in alerts:
            socketio.emit('new_alert', alert.to_dict())
            notifier.notify_alert(alert)


def job_cleanup_old_data(app):
    """定时任务：清理过期数据"""
    with app.app_context():
        from app.models import DeviceStatusHistory, ServiceCheckHistory, SystemResource, OperationLog
        from datetime import timedelta

        retention_days = int(_get_setting('data_retention_days', '30'))
        cutoff = datetime.utcnow() - timedelta(days=retention_days)

        # 清理各历史表
        count = 0
        count += DeviceStatusHistory.query.filter(DeviceStatusHistory.checked_at < cutoff).delete()
        count += ServiceCheckHistory.query.filter(ServiceCheckHistory.checked_at < cutoff).delete()
        count += SystemResource.query.filter(SystemResource.recorded_at < cutoff).delete()
        count += OperationLog.query.filter(OperationLog.created_at < cutoff).delete()

        db.session.commit()
        logger.info(f"数据清理完成: 删除 {count} 条过期记录 (保留 {retention_days} 天)")
        if count > 0:
            from app.alert.engine import AlertEngine
            engine = AlertEngine(db.session)
            engine.log_operation('INFO', 'system', f'自动清理过期数据: {count}条记录')


def init_scheduler(scheduler, app):
    """初始化并注册所有定时任务"""
    # 设备扫描任务
    scan_interval = int(_get_setting('scan_interval_minutes', '5'))
    scheduler.add_job(
        func=lambda: job_scan_devices(app),
        trigger='interval',
        minutes=scan_interval,
        id='scan_devices',
        name='设备扫描',
        replace_existing=True,
    )
    logger.info(f"已注册设备扫描任务: 每 {scan_interval} 分钟")

    # 服务检查任务
    svc_interval = int(_get_setting('service_check_interval', '300'))
    scheduler.add_job(
        func=lambda: job_check_services(app),
        trigger='interval',
        seconds=svc_interval,
        id='check_services',
        name='服务检查',
        replace_existing=True,
    )
    logger.info(f"已注册服务检查任务: 每 {svc_interval} 秒")

    # 资源采集任务
    resource_interval = int(_get_setting('resource_collect_interval', '30'))
    scheduler.add_job(
        func=lambda: job_collect_resources(app),
        trigger='interval',
        seconds=resource_interval,
        id='collect_resources',
        name='资源采集',
        replace_existing=True,
    )
    logger.info(f"已注册资源采集任务: 每 {resource_interval} 秒")

    # 数据清理任务（每天凌晨2点）
    scheduler.add_job(
        func=lambda: job_cleanup_old_data(app),
        trigger='cron',
        hour=2,
        minute=0,
        id='cleanup_data',
        name='数据清理',
        replace_existing=True,
    )
    logger.info("已注册数据清理任务: 每天 02:00")

    logger.info("所有定时任务注册完成")
