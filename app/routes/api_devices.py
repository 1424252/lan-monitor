"""设备管理 API — 完整CRUD + 扫描触发 + 历史查询"""

from datetime import datetime
from flask import Blueprint, request, jsonify
from app.extensions import db, socketio
from app.models import Device, DeviceStatusHistory

devices_bp = Blueprint('devices', __name__)


@devices_bp.route('/devices', methods=['GET'])
def list_devices():
    """获取设备列表（支持筛选和分页）"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    status_filter = request.args.get('status', '')
    search = request.args.get('search', '')

    query = Device.query
    if status_filter:
        query = query.filter_by(status=status_filter)
    if search:
        query = query.filter(
            db.or_(
                Device.ip_address.like(f'%{search}%'),
                Device.hostname.like(f'%{search}%'),
                Device.mac_address.like(f'%{search}%'),
            )
        )

    pagination = query.order_by(
        db.case((Device.status == 'online', 1), (Device.status == 'offline', 2), else_=3),
        Device.ip_address
    ).paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        'data': [d.to_dict() for d in pagination.items],
        'pagination': {
            'page': pagination.page,
            'per_page': pagination.per_page,
            'total': pagination.total,
            'pages': pagination.pages,
        },
    })


@devices_bp.route('/devices/<int:device_id>', methods=['GET'])
def get_device(device_id):
    """获取单个设备详情"""
    device = Device.query.get_or_404(device_id)
    return jsonify(device.to_dict())


@devices_bp.route('/devices', methods=['POST'])
def create_device():
    """手动添加设备"""
    data = request.get_json() or {}
    ip = data.get('ip_address', '').strip()
    if not ip:
        return jsonify({'error': 'IP地址不能为空'}), 400

    existing = Device.query.filter_by(ip_address=ip).first()
    if existing:
        return jsonify({'error': f'设备 {ip} 已存在'}), 409

    device = Device(
        ip_address=ip,
        mac_address=data.get('mac_address', ''),
        hostname=data.get('hostname', ''),
        vendor=data.get('vendor', ''),
        device_type=data.get('device_type', 'unknown'),
        notes=data.get('notes', ''),
        status='unknown',
        first_seen=datetime.utcnow(),
    )
    db.session.add(device)
    db.session.commit()

    from app.alert.engine import AlertEngine
    engine = AlertEngine(db.session)
    engine.log_operation('INFO', 'user', f'手动添加设备: {ip}')

    return jsonify(device.to_dict()), 201


@devices_bp.route('/devices/<int:device_id>', methods=['PUT'])
def update_device(device_id):
    """更新设备信息"""
    device = Device.query.get_or_404(device_id)
    data = request.get_json() or {}

    if 'ip_address' in data:
        device.ip_address = data['ip_address']
    if 'mac_address' in data:
        device.mac_address = data['mac_address']
    if 'hostname' in data:
        device.hostname = data['hostname']
    if 'vendor' in data:
        device.vendor = data['vendor']
    if 'device_type' in data:
        device.device_type = data['device_type']
    if 'notes' in data:
        device.notes = data['notes']
    device.updated_at = datetime.utcnow()

    db.session.commit()
    return jsonify(device.to_dict())


@devices_bp.route('/devices/<int:device_id>', methods=['DELETE'])
def delete_device(device_id):
    """删除设备及其历史记录"""
    device = Device.query.get_or_404(device_id)
    ip = device.ip_address
    db.session.delete(device)
    db.session.commit()

    from app.alert.engine import AlertEngine
    engine = AlertEngine(db.session)
    engine.log_operation('INFO', 'user', f'删除设备: {ip}')

    return jsonify({'message': f'设备 {ip} 已删除'})


@devices_bp.route('/devices/scan', methods=['POST'])
def trigger_scan():
    """手动触发IP扫描"""
    from app.scanner.device_discovery import DeviceScanner
    from app.alert.engine import AlertEngine

    ip_range = request.get_json().get('ip_range', '192.168.1.0/24') if request.get_json() else '192.168.1.0/24'
    timeout = float(request.args.get('timeout', 1.0))

    engine = AlertEngine(db.session)
    engine.log_operation('INFO', 'user', f'手动触发设备扫描: {ip_range}')

    # 记录旧状态
    devices_before = {d.ip_address: d.status for d in Device.query.all()}

    scanner = DeviceScanner(timeout=timeout, db_session=db.session)

    # 通过Socket.IO推送扫描进度
    def progress_callback(current, total):
        socketio.emit('scan_progress', {
            'current': current,
            'total': total,
            'percent': round(current / total * 100, 1),
        })

    results = scanner.sweep_network(ip_range, progress_callback=progress_callback)
    stats = scanner.save_scan_results(results)

    # 评估告警
    if stats:
        devices_after = {d.ip_address: d for d in Device.query.all()}
        notifier = None
        for ip, device in devices_after.items():
            old_status = devices_before.get(ip, 'unknown')
            if old_status != device.status:
                alerts = engine.evaluate_device_status(device, old_status, device.status)
                socketio.emit('device_status_change', {
                    'device_id': device.id,
                    'ip': device.ip_address,
                    'hostname': device.hostname,
                    'old_status': old_status,
                    'new_status': device.status,
                    'timestamp': datetime.utcnow().isoformat(),
                })
                from app.alert.notifier import Notifier
                if notifier is None:
                    notifier = Notifier(db.session)
                for alert in alerts:
                    socketio.emit('new_alert', alert.to_dict())
                    notifier.notify_alert(alert)

    return jsonify({
        'message': '扫描完成',
        'stats': stats,
        'scan_results': results[:10],  # 返回前10个结果
    })


@devices_bp.route('/devices/<int:device_id>/history', methods=['GET'])
def device_history(device_id):
    """设备状态历史"""
    device = Device.query.get_or_404(device_id)
    hours = request.args.get('hours', 24, type=int)
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 100, type=int)

    from datetime import timedelta
    cutoff = datetime.utcnow() - timedelta(hours=hours)

    pagination = DeviceStatusHistory.query.filter(
        DeviceStatusHistory.device_id == device_id,
        DeviceStatusHistory.checked_at >= cutoff,
    ).order_by(DeviceStatusHistory.checked_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify({
        'device': device.to_dict(),
        'data': [h.to_dict() for h in pagination.items],
        'pagination': {
            'page': pagination.page,
            'per_page': pagination.per_page,
            'total': pagination.total,
            'pages': pagination.pages,
        },
    })


@devices_bp.route('/devices/stats/summary', methods=['GET'])
def device_summary():
    """设备状态统计"""
    total = Device.query.count()
    online = Device.query.filter_by(status='online').count()
    offline = Device.query.filter_by(status='offline').count()
    unknown = Device.query.filter_by(status='unknown').count()

    return jsonify({
        'total': total,
        'online': online,
        'offline': offline,
        'unknown': unknown,
    })
