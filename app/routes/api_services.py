"""服务监控 API — 完整CRUD + 检查触发 + 历史查询"""

from datetime import datetime
from flask import Blueprint, request, jsonify
from app.extensions import db, socketio
from app.models import Service, ServiceCheckHistory

services_bp = Blueprint('services', __name__)


@services_bp.route('/services', methods=['GET'])
def list_services():
    """获取服务列表"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    status_filter = request.args.get('status', '')

    query = Service.query
    if status_filter:
        query = query.filter_by(status=status_filter)

    pagination = query.order_by(
        db.case((Service.status == 'down', 1), (Service.status == 'unknown', 2), else_=3),
        Service.name
    ).paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        'data': [s.to_dict() for s in pagination.items],
        'pagination': {
            'page': pagination.page,
            'per_page': pagination.per_page,
            'total': pagination.total,
            'pages': pagination.pages,
        },
    })


@services_bp.route('/services/<int:service_id>', methods=['GET'])
def get_service(service_id):
    """获取单个服务详情"""
    service = Service.query.get_or_404(service_id)
    return jsonify(service.to_dict())


@services_bp.route('/services', methods=['POST'])
def create_service():
    """添加监控服务"""
    data = request.get_json() or {}
    required = ['name', 'target_host', 'target_port']
    for field in required:
        if not data.get(field):
            return jsonify({'error': f'{field} 不能为空'}), 400

    service = Service(
        name=data['name'].strip(),
        target_host=data['target_host'].strip(),
        target_port=int(data['target_port']),
        check_type=data.get('check_type', 'tcp'),
        http_path=data.get('http_path', '/'),
        http_expected_status=int(data.get('http_expected_status', 200)),
        check_interval=int(data.get('check_interval', 300)),
        timeout_ms=int(data.get('timeout_ms', 3000)),
        status='unknown',
    )
    db.session.add(service)
    db.session.commit()

    from app.alert.engine import AlertEngine
    engine = AlertEngine(db.session)
    engine.log_operation('INFO', 'user', f'添加监控服务: {service.name} ({service.target_host}:{service.target_port})')

    return jsonify(service.to_dict()), 201


@services_bp.route('/services/<int:service_id>', methods=['PUT'])
def update_service(service_id):
    """更新服务配置"""
    service = Service.query.get_or_404(service_id)
    data = request.get_json() or {}

    updatable = ['name', 'target_host', 'target_port', 'check_type',
                 'http_path', 'http_expected_status', 'check_interval',
                 'timeout_ms', 'is_enabled']
    for field in updatable:
        if field in data:
            value = data[field]
            if field in ('target_port', 'http_expected_status', 'check_interval', 'timeout_ms'):
                value = int(value)
            elif field == 'is_enabled':
                value = bool(value)
            setattr(service, field, value)

    service.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify(service.to_dict())


@services_bp.route('/services/<int:service_id>', methods=['DELETE'])
def delete_service(service_id):
    """删除服务"""
    service = Service.query.get_or_404(service_id)
    name = service.name
    db.session.delete(service)
    db.session.commit()

    from app.alert.engine import AlertEngine
    engine = AlertEngine(db.session)
    engine.log_operation('INFO', 'user', f'删除监控服务: {name}')

    return jsonify({'message': f'服务 {name} 已删除'})


@services_bp.route('/services/<int:service_id>/check', methods=['POST'])
def trigger_check(service_id):
    """手动触发单个服务检查"""
    from app.scanner.service_health import ServiceHealthChecker
    from app.alert.engine import AlertEngine

    service = Service.query.get_or_404(service_id)
    old_status = service.status

    checker = ServiceHealthChecker(timeout_ms=service.timeout_ms)
    result = checker.check_service(service)

    # 保存检查历史
    history = ServiceCheckHistory(
        service_id=service.id,
        status=result['status'],
        response_time_ms=result.get('response_time_ms'),
        http_status_code=result.get('http_status_code'),
        error_message=result.get('error'),
        checked_at=datetime.utcnow(),
    )
    db.session.add(history)

    # 更新状态
    service.status = result['status']
    service.last_checked = datetime.utcnow()
    db.session.commit()

    # 评估告警
    if old_status != result['status']:
        engine = AlertEngine(db.session)
        alerts = engine.evaluate_service_status(service, old_status, result['status'])
        socketio.emit('service_status_change', {
            'service_id': service.id,
            'name': service.name,
            'host': service.target_host,
            'port': service.target_port,
            'old_status': old_status,
            'new_status': result['status'],
            'timestamp': datetime.utcnow().isoformat(),
        })
        from app.alert.notifier import Notifier
        notifier = Notifier(db.session)
        for alert in alerts:
            socketio.emit('new_alert', alert.to_dict())
            notifier.notify_alert(alert)

    return jsonify({
        'service': service.to_dict(),
        'check_result': result,
    })


@services_bp.route('/services/<int:service_id>/history', methods=['GET'])
def service_history(service_id):
    """服务检查历史"""
    service = Service.query.get_or_404(service_id)
    hours = request.args.get('hours', 24, type=int)
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 100, type=int)

    from datetime import timedelta
    cutoff = datetime.utcnow() - timedelta(hours=hours)

    pagination = ServiceCheckHistory.query.filter(
        ServiceCheckHistory.service_id == service_id,
        ServiceCheckHistory.checked_at >= cutoff,
    ).order_by(ServiceCheckHistory.checked_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify({
        'service': service.to_dict(),
        'data': [h.to_dict() for h in pagination.items],
        'pagination': {
            'page': pagination.page,
            'per_page': pagination.per_page,
            'total': pagination.total,
            'pages': pagination.pages,
        },
    })


@services_bp.route('/services/stats/summary', methods=['GET'])
def service_summary():
    """服务状态统计"""
    total = Service.query.count()
    up = Service.query.filter_by(status='up').count()
    down = Service.query.filter_by(status='down').count()
    unknown = Service.query.filter_by(status='unknown').count()

    return jsonify({
        'total': total,
        'up': up,
        'down': down,
        'unknown': unknown,
    })
