"""页面视图路由"""

from flask import Blueprint, render_template, session
from app.routes.auth import page_login_required, get_current_user

pages_bp = Blueprint('pages', __name__)


@pages_bp.route('/')
@page_login_required
def index():
    """仪表盘页面"""
    return render_template('index.html', user=get_current_user())


@pages_bp.route('/devices')
@page_login_required
def devices_page():
    """设备管理页面"""
    return render_template('devices.html', user=get_current_user())


@pages_bp.route('/services')
@page_login_required
def services_page():
    """服务监控页面"""
    return render_template('services.html', user=get_current_user())


@pages_bp.route('/resources')
@page_login_required
def resources_page():
    """资源监控页面"""
    return render_template('resources.html', user=get_current_user())


@pages_bp.route('/alerts')
@page_login_required
def alerts_page():
    """告警管理页面"""
    return render_template('alerts.html', user=get_current_user())


@pages_bp.route('/logs')
@page_login_required
def logs_page():
    """操作日志页面"""
    return render_template('logs.html', user=get_current_user())


@pages_bp.route('/settings')
@page_login_required
def settings_page():
    """设置页面 — 仅管理员可访问用户管理"""
    return render_template('settings.html', user=get_current_user())
