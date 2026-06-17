"""Flask扩展初始化模块"""

from flask_sqlalchemy import SQLAlchemy
from flask_socketio import SocketIO
from apscheduler.schedulers.background import BackgroundScheduler

db = SQLAlchemy()
socketio = SocketIO(cors_allowed_origins="*", async_mode='threading')
scheduler = BackgroundScheduler()
