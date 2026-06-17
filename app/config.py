"""应用配置模块"""

import os

BASE_DIR = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))


class Config:
    """应用配置类"""
    # Flask
    SECRET_KEY = os.environ.get('SECRET_KEY', 'lan-monitor-secret-key-change-in-production')

    # 数据库
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL',
        f'sqlite:///{os.path.join(BASE_DIR, "instance", "monitor.db")}'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'connect_args': {'check_same_thread': False},  # SQLite多线程支持
    }

    # 设备扫描默认配置
    DEFAULT_SCAN_IP_RANGE = '192.168.1.0/24'
    DEFAULT_SCAN_INTERVAL_MINUTES = 5
    DEFAULT_PING_TIMEOUT_SECONDS = 1.0
    DEFAULT_SCAN_CONCURRENT_WORKERS = 20

    # 服务检查默认配置
    DEFAULT_SERVICE_CHECK_INTERVAL_SECONDS = 300
    DEFAULT_SERVICE_TIMEOUT_MS = 3000

    # 资源采集默认配置
    DEFAULT_RESOURCE_COLLECT_INTERVAL_SECONDS = 30

    # 告警默认配置
    DEFAULT_ALERT_COOLDOWN_MINUTES = 15
    DEFAULT_DATA_RETENTION_DAYS = 30

    # 邮件通知配置
    SMTP_SERVER = os.environ.get('SMTP_SERVER', '')
    SMTP_PORT = int(os.environ.get('SMTP_PORT', '587'))
    SMTP_USERNAME = os.environ.get('SMTP_USERNAME', '')
    SMTP_PASSWORD = os.environ.get('SMTP_PASSWORD', '')
    SMTP_FROM_ADDR = os.environ.get('SMTP_FROM_ADDR', '')

    # Webhook通知配置
    WEBHOOK_URL = os.environ.get('WEBHOOK_URL', '')
