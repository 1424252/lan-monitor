"""数据库模型定义 — 10张表"""

from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db


class User(db.Model):
    """用户表 — 系统登录认证与权限管理"""
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(64), unique=True, nullable=False, index=True)
    email = db.Column(db.String(128), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(16), default='viewer')  # admin, operator, viewer
    is_active = db.Column(db.Boolean, default=True)
    last_login = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def set_password(self, password):
        """设置密码哈希"""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """验证密码"""
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'role': self.role,
            'is_active': self.is_active,
            'last_login': self.last_login.isoformat() if self.last_login else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class Device(db.Model):
    """设备清单表"""
    __tablename__ = 'devices'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    ip_address = db.Column(db.String(45), unique=True, nullable=False, index=True)
    mac_address = db.Column(db.String(17), default='')
    hostname = db.Column(db.String(255), default='')
    vendor = db.Column(db.String(128), default='')
    device_type = db.Column(db.String(64), default='unknown')
    status = db.Column(db.String(16), default='unknown', index=True)  # online, offline, unknown
    last_seen = db.Column(db.DateTime)
    first_seen = db.Column(db.DateTime, default=datetime.utcnow)
    notes = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 关联历史记录
    status_history = db.relationship('DeviceStatusHistory', backref='device',
                                     lazy='dynamic', cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'ip_address': self.ip_address,
            'mac_address': self.mac_address,
            'hostname': self.hostname,
            'vendor': self.vendor,
            'device_type': self.device_type,
            'status': self.status,
            'last_seen': self.last_seen.isoformat() if self.last_seen else None,
            'first_seen': self.first_seen.isoformat() if self.first_seen else None,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class DeviceStatusHistory(db.Model):
    """设备状态历史时间序列表"""
    __tablename__ = 'device_status_history'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    device_id = db.Column(db.Integer, db.ForeignKey('devices.id', ondelete='CASCADE'), nullable=False, index=True)
    status = db.Column(db.String(16), nullable=False)  # online, offline
    response_time_ms = db.Column(db.Float)
    checked_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    def to_dict(self):
        return {
            'id': self.id,
            'device_id': self.device_id,
            'status': self.status,
            'response_time_ms': self.response_time_ms,
            'checked_at': self.checked_at.isoformat() if self.checked_at else None,
        }


class Service(db.Model):
    """监控服务配置表"""
    __tablename__ = 'services'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(128), nullable=False)
    target_host = db.Column(db.String(255), nullable=False)
    target_port = db.Column(db.Integer, nullable=False)
    check_type = db.Column(db.String(16), default='tcp')  # tcp, http, https
    http_path = db.Column(db.String(255), default='/')
    http_expected_status = db.Column(db.Integer, default=200)
    check_interval = db.Column(db.Integer, default=300)  # 秒
    timeout_ms = db.Column(db.Integer, default=3000)
    status = db.Column(db.String(16), default='unknown')  # up, down, unknown
    last_checked = db.Column(db.DateTime)
    is_enabled = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    check_history = db.relationship('ServiceCheckHistory', backref='service',
                                    lazy='dynamic', cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'target_host': self.target_host,
            'target_port': self.target_port,
            'check_type': self.check_type,
            'http_path': self.http_path,
            'http_expected_status': self.http_expected_status,
            'check_interval': self.check_interval,
            'timeout_ms': self.timeout_ms,
            'status': self.status,
            'last_checked': self.last_checked.isoformat() if self.last_checked else None,
            'is_enabled': self.is_enabled,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class ServiceCheckHistory(db.Model):
    """服务检查历史时间序列表"""
    __tablename__ = 'service_check_history'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    service_id = db.Column(db.Integer, db.ForeignKey('services.id', ondelete='CASCADE'), nullable=False, index=True)
    status = db.Column(db.String(16), nullable=False)  # up, down, timeout
    response_time_ms = db.Column(db.Float)
    http_status_code = db.Column(db.Integer)
    error_message = db.Column(db.Text)
    checked_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    def to_dict(self):
        return {
            'id': self.id,
            'service_id': self.service_id,
            'status': self.status,
            'response_time_ms': self.response_time_ms,
            'http_status_code': self.http_status_code,
            'error_message': self.error_message,
            'checked_at': self.checked_at.isoformat() if self.checked_at else None,
        }


class SystemResource(db.Model):
    """系统资源快照表（监控主机自身资源）"""
    __tablename__ = 'system_resources'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    cpu_percent = db.Column(db.Float)
    memory_percent = db.Column(db.Float)
    memory_used_gb = db.Column(db.Float)
    memory_total_gb = db.Column(db.Float)
    disk_percent = db.Column(db.Float)
    disk_used_gb = db.Column(db.Float)
    disk_total_gb = db.Column(db.Float)
    network_sent_bytes = db.Column(db.BigInteger)
    network_recv_bytes = db.Column(db.BigInteger)
    recorded_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    def to_dict(self):
        return {
            'id': self.id,
            'cpu_percent': self.cpu_percent,
            'memory_percent': self.memory_percent,
            'memory_used_gb': self.memory_used_gb,
            'memory_total_gb': self.memory_total_gb,
            'disk_percent': self.disk_percent,
            'disk_used_gb': self.disk_used_gb,
            'disk_total_gb': self.disk_total_gb,
            'network_sent_bytes': self.network_sent_bytes,
            'network_recv_bytes': self.network_recv_bytes,
            'recorded_at': self.recorded_at.isoformat() if self.recorded_at else None,
        }


class AlertRule(db.Model):
    """告警规则配置表"""
    __tablename__ = 'alert_rules'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(128), nullable=False)
    rule_type = db.Column(db.String(32), nullable=False)  # device_offline, service_down, cpu_high, memory_high, disk_high
    target_id = db.Column(db.Integer)  # device_id 或 service_id（主机指标类告警可为空）
    threshold_value = db.Column(db.Float)  # 阈值
    cooldown_minutes = db.Column(db.Integer, default=15)
    notify_email = db.Column(db.Boolean, default=False)
    notify_webhook = db.Column(db.Boolean, default=False)
    is_enabled = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'rule_type': self.rule_type,
            'target_id': self.target_id,
            'threshold_value': self.threshold_value,
            'cooldown_minutes': self.cooldown_minutes,
            'notify_email': self.notify_email,
            'notify_webhook': self.notify_webhook,
            'is_enabled': self.is_enabled,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class Alert(db.Model):
    """告警记录表"""
    __tablename__ = 'alerts'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    rule_id = db.Column(db.Integer, db.ForeignKey('alert_rules.id', ondelete='SET NULL'))
    rule_name = db.Column(db.String(128))
    alert_type = db.Column(db.String(32), nullable=False)
    target_name = db.Column(db.String(255))
    message = db.Column(db.Text, nullable=False)
    severity = db.Column(db.String(16), default='warning')  # info, warning, critical
    acknowledged = db.Column(db.Boolean, default=False)
    fired_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    acknowledged_at = db.Column(db.DateTime)

    def to_dict(self):
        return {
            'id': self.id,
            'rule_id': self.rule_id,
            'rule_name': self.rule_name,
            'alert_type': self.alert_type,
            'target_name': self.target_name,
            'message': self.message,
            'severity': self.severity,
            'acknowledged': self.acknowledged,
            'fired_at': self.fired_at.isoformat() if self.fired_at else None,
            'acknowledged_at': self.acknowledged_at.isoformat() if self.acknowledged_at else None,
        }


class OperationLog(db.Model):
    """操作日志表"""
    __tablename__ = 'operation_logs'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    log_level = db.Column(db.String(16), default='INFO')  # DEBUG, INFO, WARNING, ERROR
    category = db.Column(db.String(32), default='system', index=True)  # system, user, scan, alert
    message = db.Column(db.Text, nullable=False)
    details = db.Column(db.Text)  # JSON结构附加数据
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    def to_dict(self):
        return {
            'id': self.id,
            'log_level': self.log_level,
            'category': self.category,
            'message': self.message,
            'details': self.details,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class Setting(db.Model):
    """全局配置键值存储表"""
    __tablename__ = 'settings'

    key = db.Column(db.String(64), primary_key=True)
    value = db.Column(db.Text, nullable=False)
    description = db.Column(db.String(255))
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'key': self.key,
            'value': self.value,
            'description': self.description,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }
