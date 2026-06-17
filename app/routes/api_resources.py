"""资源监控 API — 当前快照 + 历史趋势"""

from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify
from app.extensions import db
from app.models import SystemResource

resources_bp = Blueprint('resources', __name__)


@resources_bp.route('/resources/current', methods=['GET'])
def current_resources():
    """获取最新资源快照"""
    from app.monitor.system_resources import ResourceCollector
    collector = ResourceCollector()
    data = collector.collect_all()
    return jsonify(data)


@resources_bp.route('/resources/history', methods=['GET'])
def resource_history():
    """资源历史数据（分页）"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 60, type=int)
    hours = request.args.get('hours', 24, type=int)

    cutoff = datetime.utcnow() - timedelta(hours=hours)
    pagination = SystemResource.query.filter(
        SystemResource.recorded_at >= cutoff
    ).order_by(SystemResource.recorded_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify({
        'data': [r.to_dict() for r in pagination.items],
        'pagination': {
            'page': pagination.page,
            'per_page': pagination.per_page,
            'total': pagination.total,
            'pages': pagination.pages,
        },
    })


@resources_bp.route('/resources/stats/trend', methods=['GET'])
def resource_trend():
    """资源趋势数据（供图表使用）"""
    hours_map = {'1h': 1, '6h': 6, '24h': 24, '7d': 168}
    hours = request.args.get('range', '1h')
    hours = hours_map.get(hours, 1)

    cutoff = datetime.utcnow() - timedelta(hours=hours)

    # 获取指定时间范围内的资源数据，按时间升序排列
    records = SystemResource.query.filter(
        SystemResource.recorded_at >= cutoff
    ).order_by(SystemResource.recorded_at.asc()).all()

    return jsonify({
        'labels': [r.recorded_at.strftime('%H:%M') if r.recorded_at else '' for r in records],
        'cpu': [r.cpu_percent for r in records],
        'memory': [r.memory_percent for r in records],
        'disk': [r.disk_percent for r in records],
    })
