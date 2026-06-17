"""页面视图路由"""

from flask import Blueprint, render_template

pages_bp = Blueprint('pages', __name__)


@pages_bp.route('/')
def index():
    """仪表盘页面"""
    return render_template('index.html')


@pages_bp.route('/devices')
def devices_page():
    """设备管理页面"""
    return render_template('devices.html')


@pages_bp.route('/services')
def services_page():
    """服务监控页面"""
    return render_template('services.html')


@pages_bp.route('/resources')
def resources_page():
    """资源监控页面"""
    return render_template('resources.html')


@pages_bp.route('/alerts')
def alerts_page():
    """告警管理页面"""
    return render_template('alerts.html')


@pages_bp.route('/logs')
def logs_page():
    """操作日志页面"""
    return render_template('logs.html')


@pages_bp.route('/settings')
def settings_page():
    """设置页面"""
    return render_template('settings.html')
