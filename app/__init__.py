"""Flask应用工厂函数"""

import os
from flask import Flask
from app.config import Config
from app.extensions import db, socketio, scheduler


def create_app(config_class=Config):
    """创建并配置Flask应用实例"""
    app = Flask(__name__)
    app.config.from_object(config_class)

    # 确保instance目录存在
    instance_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'instance')
    os.makedirs(instance_dir, exist_ok=True)

    # 初始化扩展
    db.init_app(app)
    socketio.init_app(app)

    # 导入所有模型（确保在create_all之前注册到metadata）
    from app import models  # noqa: F401

    # 启用SQLite WAL模式以支持并发读写
    with app.app_context():
        from sqlalchemy import text
        db.create_all()
        db.session.execute(text('PRAGMA journal_mode=WAL'))
        db.session.commit()

    # 注册Blueprint
    from app.routes.views import pages_bp
    from app.routes.api_devices import devices_bp
    from app.routes.api_services import services_bp
    from app.routes.api_resources import resources_bp
    from app.routes.api_alerts import alerts_bp
    from app.routes.api_logs import logs_bp
    from app.routes.api_settings import settings_bp
    from app.routes.api_stats import stats_bp

    app.register_blueprint(pages_bp)
    app.register_blueprint(devices_bp, url_prefix='/api')
    app.register_blueprint(services_bp, url_prefix='/api')
    app.register_blueprint(resources_bp, url_prefix='/api')
    app.register_blueprint(alerts_bp, url_prefix='/api')
    app.register_blueprint(logs_bp, url_prefix='/api')
    app.register_blueprint(settings_bp, url_prefix='/api')
    app.register_blueprint(stats_bp, url_prefix='/api')

    # 注册WebSocket事件
    from app.routes.socket_events import register_socket_events
    register_socket_events(socketio)

    # 初始化默认配置
    with app.app_context():
        _init_default_settings()

    # 启动定时任务调度器（需要在应用上下文中读取数据库配置）
    with app.app_context():
        if not scheduler.running:
            from app.tasks.scheduler import init_scheduler
            init_scheduler(scheduler, app)
            scheduler.start()

    return app


def _init_default_settings():
    """初始化默认系统设置（如果不存在）"""
    from app.models import Setting

    defaults = [
        ('scan_ip_range', '192.168.1.0/24', '设备扫描IP范围'),
        ('scan_interval_minutes', '5', '扫描间隔（分钟）'),
        ('ping_timeout_seconds', '1.0', 'Ping超时（秒）'),
        ('scan_concurrent_workers', '20', '并发扫描线程数'),
        ('service_check_interval', '300', '服务检查间隔（秒）'),
        ('service_timeout_ms', '3000', '服务检查超时（毫秒）'),
        ('resource_collect_interval', '30', '资源采集间隔（秒）'),
        ('alert_cooldown_minutes', '15', '告警冷却时间（分钟）'),
        ('data_retention_days', '30', '数据保留天数'),
        ('smtp_server', '', 'SMTP服务器地址'),
        ('smtp_port', '587', 'SMTP端口'),
        ('smtp_username', '', 'SMTP用户名'),
        ('smtp_password', '', 'SMTP密码'),
        ('smtp_from_addr', '', '发件人地址'),
        ('webhook_url', '', 'Webhook通知URL'),
    ]

    for key, value, desc in defaults:
        if not Setting.query.get(key):
            db.session.add(Setting(key=key, value=value, description=desc))
    db.session.commit()
