"""系统设置 API"""

from datetime import datetime
from flask import Blueprint, request, jsonify
from app.extensions import db
from app.models import Setting

settings_bp = Blueprint('settings', __name__)


@settings_bp.route('/settings', methods=['GET'])
def get_settings():
    """获取所有设置"""
    settings = Setting.query.all()
    return jsonify({s.key: s.value for s in settings})


@settings_bp.route('/settings', methods=['PUT'])
def update_settings():
    """批量更新设置"""
    data = request.get_json() or {}
    if not data:
        return jsonify({'error': '没有提供要更新的设置'}), 400

    updated = []
    for key, value in data.items():
        setting = Setting.query.get(key)
        if setting:
            setting.value = str(value)
            setting.updated_at = datetime.utcnow()
            updated.append(key)
        else:
            # 创建新设置项
            setting = Setting(key=key, value=str(value))
            db.session.add(setting)
            updated.append(key)

    db.session.commit()

    from app.alert.engine import AlertEngine
    engine = AlertEngine(db.session)
    engine.log_operation('INFO', 'user', f'更新系统设置: {", ".join(updated)}')

    return jsonify({'message': f'已更新 {len(updated)} 项设置', 'updated': updated})


@settings_bp.route('/settings/test-email', methods=['POST'])
def test_email():
    """发送测试邮件"""
    from app.alert.notifier import Notifier

    notifier = Notifier(db.session)
    to_addr = request.get_json().get('to_addr', '') if request.get_json() else ''

    if not to_addr:
        to_addr = notifier._get_setting('smtp_from_addr')

    if not to_addr:
        return jsonify({'error': '未指定收件人地址，且SMTP发件人地址未配置'}), 400

    success = notifier.send_email(
        to_addr,
        'LAN-Monitor 测试邮件',
        '<h2>测试邮件</h2><p>LAN-Monitor 邮件通知配置成功！</p>',
    )

    if success:
        return jsonify({'message': f'测试邮件已发送至 {to_addr}'})
    else:
        return jsonify({'error': '邮件发送失败，请检查SMTP配置'}), 500


@settings_bp.route('/settings/test-webhook', methods=['POST'])
def test_webhook():
    """发送测试Webhook"""
    from app.alert.notifier import Notifier

    notifier = Notifier(db.session)
    success = notifier.send_webhook({
        'event': 'test',
        'message': 'LAN-Monitor Webhook 配置测试成功！',
    })

    if success:
        return jsonify({'message': '测试Webhook已发送'})
    else:
        return jsonify({'error': 'Webhook发送失败，请检查URL配置'}), 500
