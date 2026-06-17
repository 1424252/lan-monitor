"""告警管理 API — 告警查询/确认 + 规则CRUD"""

from datetime import datetime
from flask import Blueprint, request, jsonify
from app.extensions import db
from app.models import Alert, AlertRule

alerts_bp = Blueprint('alerts', __name__)


@alerts_bp.route('/alerts', methods=['GET'])
def list_alerts():
    """获取告警列表"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    acknowledged = request.args.get('acknowledged', '')
    severity = request.args.get('severity', '')
    hours = request.args.get('hours', 24, type=int)

    from datetime import timedelta
    cutoff = datetime.utcnow() - timedelta(hours=hours)

    query = Alert.query.filter(Alert.fired_at >= cutoff)
    if acknowledged != '':
        query = query.filter_by(acknowledged=acknowledged.lower() == 'true')
    if severity:
        query = query.filter_by(severity=severity)

    pagination = query.order_by(Alert.fired_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify({
        'data': [a.to_dict() for a in pagination.items],
        'pagination': {
            'page': pagination.page,
            'per_page': pagination.per_page,
            'total': pagination.total,
            'pages': pagination.pages,
        },
    })


@alerts_bp.route('/alerts/<int:alert_id>/acknowledge', methods=['PUT'])
def acknowledge_alert(alert_id):
    """确认告警"""
    alert = Alert.query.get_or_404(alert_id)
    alert.acknowledged = True
    alert.acknowledged_at = datetime.utcnow()
    db.session.commit()
    return jsonify(alert.to_dict())


@alerts_bp.route('/alerts/rules', methods=['GET'])
def list_rules():
    """获取告警规则列表"""
    rules = AlertRule.query.all()
    return jsonify({'data': [r.to_dict() for r in rules]})


@alerts_bp.route('/alerts/rules', methods=['POST'])
def create_rule():
    """创建告警规则"""
    data = request.get_json() or {}
    required = ['name', 'rule_type']
    for field in required:
        if not data.get(field):
            return jsonify({'error': f'{field} 不能为空'}), 400

    rule = AlertRule(
        name=data['name'].strip(),
        rule_type=data['rule_type'],
        target_id=data.get('target_id'),
        threshold_value=data.get('threshold_value'),
        cooldown_minutes=int(data.get('cooldown_minutes', 15)),
        notify_email=bool(data.get('notify_email', False)),
        notify_webhook=bool(data.get('notify_webhook', False)),
        is_enabled=bool(data.get('is_enabled', True)),
    )
    db.session.add(rule)
    db.session.commit()
    return jsonify(rule.to_dict()), 201


@alerts_bp.route('/alerts/rules/<int:rule_id>', methods=['PUT'])
def update_rule(rule_id):
    """更新告警规则"""
    rule = AlertRule.query.get_or_404(rule_id)
    data = request.get_json() or {}

    updatable = ['name', 'rule_type', 'target_id', 'threshold_value',
                 'cooldown_minutes', 'notify_email', 'notify_webhook', 'is_enabled']
    for field in updatable:
        if field in data:
            value = data[field]
            if field == 'cooldown_minutes':
                value = int(value)
            elif field in ('notify_email', 'notify_webhook', 'is_enabled'):
                value = bool(value)
            elif field == 'threshold_value' and value is not None:
                value = float(value)
            setattr(rule, field, value)

    rule.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify(rule.to_dict())


@alerts_bp.route('/alerts/rules/<int:rule_id>', methods=['DELETE'])
def delete_rule(rule_id):
    """删除告警规则"""
    rule = AlertRule.query.get_or_404(rule_id)
    db.session.delete(rule)
    db.session.commit()
    return jsonify({'message': f'规则 {rule.name} 已删除'})


@alerts_bp.route('/alerts/stats/recent', methods=['GET'])
def recent_alerts():
    """最近未确认告警数量"""
    unacked = Alert.query.filter_by(acknowledged=False).count()
    return jsonify({'unacknowledged_count': unacked})
