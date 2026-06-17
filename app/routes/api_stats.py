"""仪表盘概览 API"""

from flask import Blueprint, jsonify
from app.extensions import db
from app.models import Device, Service, Alert
from app.monitor.system_resources import ResourceCollector

stats_bp = Blueprint('stats', __name__)


@stats_bp.route('/stats/overview', methods=['GET'])
def overview():
    """仪表盘概览数据"""
    device_count = Device.query.count()
    online_count = Device.query.filter_by(status='online').count()
    service_count = Service.query.filter_by(is_enabled=True).count()
    service_up_count = Service.query.filter_by(status='up', is_enabled=True).count()
    unacked_alert_count = Alert.query.filter_by(acknowledged=False).count()

    # 获取最新资源数据
    collector = ResourceCollector()
    resources = collector.collect_all()

    # 最近10条告警
    recent_alerts = Alert.query.order_by(Alert.fired_at.desc()).limit(10).all()

    return jsonify({
        'device_count': device_count,
        'online_count': online_count,
        'offline_count': device_count - online_count,
        'service_count': service_count,
        'service_up_count': service_up_count,
        'service_down_count': service_count - service_up_count,
        'unacked_alert_count': unacked_alert_count,
        'cpu_percent': resources['cpu_percent'],
        'memory_percent': resources['memory_percent'],
        'disk_percent': resources['disk_percent'],
        'recent_alerts': [a.to_dict() for a in recent_alerts],
    })
