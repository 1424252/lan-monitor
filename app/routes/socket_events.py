"""Socket.IO 事件处理"""

from flask import request
from flask_socketio import emit


def register_socket_events(socketio):
    """注册所有Socket.IO事件处理器"""

    @socketio.on('connect')
    def handle_connect():
        """客户端连接"""
        emit('connected', {'message': '已连接到监控系统'})

    @socketio.on('disconnect')
    def handle_disconnect():
        """客户端断开连接"""
        pass

    @socketio.on('subscribe')
    def handle_subscribe(data):
        """客户端订阅事件类型"""
        room = data.get('room', 'all')
        from flask import request as req
        # 加入指定房间以接收过滤后的事件
        from flask_socketio import join_room
        join_room(room)
        emit('subscribed', {'room': room})
