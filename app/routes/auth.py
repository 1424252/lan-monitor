"""用户认证路由 — 注册、登录、登出、用户管理"""

from functools import wraps
from flask import Blueprint, request, jsonify, session, redirect, url_for, render_template
from app.extensions import db
from app.models import User, OperationLog
from datetime import datetime

auth_bp = Blueprint('auth', __name__)


# ==================== 认证装饰器 ====================

def login_required(f):
    """登录验证装饰器 — API版本，返回JSON"""
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': '请先登录', 'redirect': '/login'}), 401
        return f(*args, **kwargs)
    return decorated


def page_login_required(f):
    """登录验证装饰器 — 页面版本，重定向到登录页"""
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('auth.login_page'))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    """管理员权限验证装饰器"""
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': '请先登录'}), 401
        if session.get('role') != 'admin':
            return jsonify({'error': '需要管理员权限'}), 403
        return f(*args, **kwargs)
    return decorated


def get_current_user():
    """获取当前登录用户"""
    if 'user_id' in session:
        return User.query.get(session['user_id'])
    return None


# ==================== 页面路由 ====================

@auth_bp.route('/login')
def login_page():
    """登录页面"""
    if 'user_id' in session:
        return redirect(url_for('pages.index'))
    return render_template('login.html')


@auth_bp.route('/register')
def register_page():
    """注册页面"""
    if 'user_id' in session:
        return redirect(url_for('pages.index'))
    return render_template('register.html')


# ==================== API路由 ====================

@auth_bp.route('/auth/login', methods=['POST'])
def login():
    """用户登录"""
    data = request.get_json() or {}
    username = data.get('username', '').strip()
    password = data.get('password', '')

    if not username or not password:
        return jsonify({'error': '请输入用户名和密码'}), 400

    user = User.query.filter_by(username=username).first()
    if user is None or not user.check_password(password):
        return jsonify({'error': '用户名或密码错误'}), 401

    if not user.is_active:
        return jsonify({'error': '账号已被禁用'}), 403

    # 设置会话
    session.permanent = True
    session['user_id'] = user.id
    session['username'] = user.username
    session['role'] = user.role

    # 更新最后登录时间
    user.last_login = datetime.utcnow()
    db.session.commit()

    # 记录操作日志
    _add_log('INFO', 'user', f'用户 {user.username} 登录系统')

    return jsonify({
        'message': '登录成功',
        'user': user.to_dict(),
    })


@auth_bp.route('/auth/register', methods=['POST'])
def register():
    """用户注册"""
    data = request.get_json() or {}
    username = data.get('username', '').strip()
    email = data.get('email', '').strip()
    password = data.get('password', '')
    password2 = data.get('password2', '')

    # 输入验证
    if not username or not email or not password:
        return jsonify({'error': '请填写所有必填字段'}), 400
    if len(username) < 2 or len(username) > 64:
        return jsonify({'error': '用户名长度应为2-64个字符'}), 400
    if len(password) < 6:
        return jsonify({'error': '密码长度至少6位'}), 400
    if password != password2:
        return jsonify({'error': '两次密码输入不一致'}), 400
    if '@' not in email:
        return jsonify({'error': '请输入有效的邮箱地址'}), 400

    # 检查唯一性
    if User.query.filter_by(username=username).first():
        return jsonify({'error': '用户名已存在'}), 409
    if User.query.filter_by(email=email).first():
        return jsonify({'error': '邮箱已被注册'}), 409

    # 创建用户（首个注册用户默认为管理员）
    is_first = User.query.count() == 0
    user = User(
        username=username,
        email=email,
        role='admin' if is_first else 'viewer',
    )
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    # 自动登录
    session.permanent = True
    session['user_id'] = user.id
    session['username'] = user.username
    session['role'] = user.role

    _add_log('INFO', 'user', f'新用户注册: {user.username} (角色: {user.role})')

    return jsonify({
        'message': '注册成功',
        'user': user.to_dict(),
    }), 201


@auth_bp.route('/auth/logout', methods=['POST'])
def logout():
    """用户登出"""
    username = session.get('username', 'unknown')
    session.clear()
    return jsonify({'message': f'用户 {username} 已登出'})


@auth_bp.route('/auth/me', methods=['GET'])
@login_required
def current_user_info():
    """获取当前登录用户信息"""
    user = get_current_user()
    if user is None:
        session.clear()
        return jsonify({'error': '用户不存在'}), 404
    return jsonify({'user': user.to_dict()})


# ==================== 用户管理API（管理员） ====================

@auth_bp.route('/auth/users', methods=['GET'])
@admin_required
def list_users():
    """获取用户列表（管理员）"""
    users = User.query.order_by(User.created_at.desc()).all()
    return jsonify({'users': [u.to_dict() for u in users]})


@auth_bp.route('/auth/users/<int:user_id>', methods=['PUT'])
@admin_required
def update_user(user_id):
    """更新用户信息（管理员）"""
    user = User.query.get_or_404(user_id)
    data = request.get_json() or {}

    if 'role' in data:
        if data['role'] not in ('admin', 'operator', 'viewer'):
            return jsonify({'error': '无效的角色'}), 400
        user.role = data['role']
    if 'is_active' in data:
        user.is_active = bool(data['is_active'])
    if 'password' in data and data['password']:
        if len(data['password']) < 6:
            return jsonify({'error': '密码长度至少6位'}), 400
        user.set_password(data['password'])

    db.session.commit()
    _add_log('INFO', 'user', f'管理员更新用户 {user.username}')
    return jsonify({'user': user.to_dict()})


@auth_bp.route('/auth/users/<int:user_id>', methods=['DELETE'])
@admin_required
def delete_user(user_id):
    """删除用户（管理员）"""
    if user_id == session['user_id']:
        return jsonify({'error': '不能删除自己'}), 400

    user = User.query.get_or_404(user_id)
    username = user.username
    db.session.delete(user)
    db.session.commit()
    _add_log('INFO', 'user', f'管理员删除用户 {username}')
    return jsonify({'message': f'用户 {username} 已删除'})


# ==================== 工具函数 ====================

def _add_log(level, category, message):
    """添加操作日志"""
    log = OperationLog(
        log_level=level,
        category=category,
        message=message,
    )
    db.session.add(log)
    db.session.commit()
