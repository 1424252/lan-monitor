"""答辩演示数据预填充脚本 — 在答辩前运行以生成示例数据"""
import sys
import io
sys.path.insert(0, '.')

# 修复Windows GBK编码问题
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from app import create_app
from app.extensions import db
from app.models import Device, Service, AlertRule, Alert, OperationLog, Setting
from datetime import datetime, timedelta
import random

app = create_app()

with app.app_context():
    print("正在生成答辩演示数据...")

    # 1. 预置示例设备
    devices_data = [
        ('192.168.1.1', '00:11:22:aa:bb:01', 'gateway', 'TP-Link', 'router', 'online'),
        ('192.168.1.100', '00:11:22:aa:bb:02', 'web-server', 'Dell', 'server', 'online'),
        ('192.168.1.101', '00:11:22:aa:bb:03', 'db-server', 'HP', 'server', 'online'),
        ('192.168.1.150', '00:11:22:aa:bb:04', 'office-pc', 'Lenovo', 'workstation', 'online'),
        ('192.168.1.200', '00:11:22:aa:bb:05', '', 'Unknown', 'unknown', 'offline'),
        ('192.168.1.50', '00:11:22:aa:bb:06', 'printer-hall', 'HP', 'printer', 'online'),
        ('192.168.1.10', '00:11:22:aa:bb:07', 'dns-server', 'Dell', 'server', 'online'),
        ('192.168.1.20', '00:11:22:aa:bb:08', '', 'Cisco', 'switch', 'online'),
    ]
    for ip, mac, host, vendor, dtype, status in devices_data:
        if not Device.query.filter_by(ip_address=ip).first():
            db.session.add(Device(
                ip_address=ip, mac_address=mac, hostname=host,
                vendor=vendor, device_type=dtype, status=status,
                first_seen=datetime.utcnow() - timedelta(days=7),
                last_seen=datetime.utcnow() if status == 'online' else None,
            ))
    print(f"  ✓ 设备: {len(devices_data)} 个")

    # 2. 预置监控服务
    services_data = [
        ('公司官网', 'www.baidu.com', 80, 'http', '/', 200),
        ('内部OA系统', '192.168.1.100', 8080, 'http', '/login', 200),
        ('数据库服务', '192.168.1.101', 3306, 'tcp', '', None),
        ('DNS服务', '192.168.1.10', 53, 'tcp', '', None),
        ('HTTPS站点', 'www.bilibili.com', 443, 'https', '/', 200),
    ]
    for name, host, port, ctype, path, exp_status in services_data:
        if not Service.query.filter_by(name=name).first():
            db.session.add(Service(
                name=name, target_host=host, target_port=port,
                check_type=ctype, http_path=path or '/',
                http_expected_status=exp_status or 200,
                status=random.choice(['up', 'up', 'up', 'down']),
                last_checked=datetime.utcnow(),
            ))
    print(f"  ✓ 服务: {len(services_data)} 个")

    # 3. 预置告警规则
    rules_data = [
        ('设备离线告警', 'device_offline', None, None),
        ('CPU使用率过高', 'cpu_high', None, 80),
        ('内存使用率过高', 'memory_high', None, 85),
        ('磁盘使用率过高', 'disk_high', None, 90),
        ('服务异常告警', 'service_down', None, None),
    ]
    for name, rtype, tid, threshold in rules_data:
        if not AlertRule.query.filter_by(name=name).first():
            db.session.add(AlertRule(
                name=name, rule_type=rtype, target_id=tid,
                threshold_value=threshold, cooldown_minutes=15,
                notify_webhook=True,
            ))
    print(f"  ✓ 告警规则: {len(rules_data)} 个")

    # 4. 预置历史告警
    alert_msgs = [
        ('service_down', 'critical', '服务 公司官网 异常: www.baidu.com:80 无法访问'),
        ('device_offline', 'warning', '设备 192.168.1.200 已离线'),
        ('cpu_high', 'warning', 'CPU使用率超过阈值: 85.2% (阈值: 80%)'),
        ('device_online', 'info', '设备 192.168.1.200 已恢复在线'),
        ('memory_high', 'critical', '内存使用率超过阈值: 92.1% (阈值: 85%)'),
    ]
    for atype, sev, msg in alert_msgs:
        db.session.add(Alert(
            alert_type=atype, severity=sev, message=msg,
            target_name='auto-generated',
            fired_at=datetime.utcnow() - timedelta(minutes=random.randint(5, 120)),
        ))
    print(f"  ✓ 历史告警: {len(alert_msgs)} 条")

    # 5. 预置操作日志
    log_entries = [
        ('INFO', 'system', '系统启动完成，定时任务已加载'),
        ('INFO', 'scan', '开始扫描 IP范围: 192.168.1.0/24'),
        ('INFO', 'scan', '扫描完成: 254个IP, 在线: 8, 离线: 246'),
        ('WARNING', 'alert', '告警触发: 设备 192.168.1.200 已离线'),
        ('INFO', 'alert', '告警恢复: 设备 192.168.1.200 已恢复在线'),
        ('INFO', 'user', '用户添加监控服务: 公司官网 (www.baidu.com:80)'),
        ('ERROR', 'scan', 'Ping 192.168.1.255 超时'),
    ]
    for level, cat, msg in log_entries:
        db.session.add(OperationLog(
            log_level=level, category=cat, message=msg,
            created_at=datetime.utcnow() - timedelta(minutes=random.randint(1, 60)),
        ))
    print(f"  ✓ 操作日志: {len(log_entries)} 条")

    # 6. 预置系统设置
    default_settings = {
        'scan_ip_range': '192.168.1.0/24',
        'scan_interval_minutes': '5',
        'ping_timeout_seconds': '1.0',
        'scan_concurrent_workers': '20',
        'data_retention_days': '30',
    }
    for key, val in default_settings.items():
        if not Setting.query.filter_by(key=key).first():
            db.session.add(Setting(key=key, value=val))
    print(f"  ✓ 系统设置: {len(default_settings)} 项")

    db.session.commit()
    print("\n✅ 答辩演示数据已生成！运行 python run.py 启动系统即可演示。")
