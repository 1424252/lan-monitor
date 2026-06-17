"""系统资源采集模块 — 基于psutil采集CPU/内存/磁盘/网络指标"""

import logging
import psutil

logger = logging.getLogger(__name__)


class ResourceCollector:
    """主机系统资源采集器"""

    def __init__(self):
        """初始化采集器（预热CPU统计）"""
        # psutil.cpu_percent()第一次调用返回0，需要预热
        psutil.cpu_percent(interval=None)

    def get_cpu(self):
        """获取CPU使用率"""
        try:
            cpu = psutil.cpu_percent(interval=0.5)
            return round(cpu, 2)
        except Exception as e:
            logger.error(f"获取CPU使用率失败: {e}")
            return 0.0

    def get_memory(self):
        """获取内存使用情况"""
        try:
            mem = psutil.virtual_memory()
            return {
                'percent': round(mem.percent, 2),
                'used_gb': round(mem.used / (1024 ** 3), 2),
                'total_gb': round(mem.total / (1024 ** 3), 2),
            }
        except Exception as e:
            logger.error(f"获取内存信息失败: {e}")
            return {'percent': 0.0, 'used_gb': 0.0, 'total_gb': 0.0}

    def get_disk(self):
        """获取磁盘使用情况（根分区）"""
        try:
            disk = psutil.disk_usage('/')
            return {
                'percent': round(disk.percent, 2),
                'used_gb': round(disk.used / (1024 ** 3), 2),
                'total_gb': round(disk.total / (1024 ** 3), 2),
            }
        except Exception as e:
            logger.error(f"获取磁盘信息失败: {e}")
            return {'percent': 0.0, 'used_gb': 0.0, 'total_gb': 0.0}

    def get_network_io(self):
        """获取网络IO统计（累计值）"""
        try:
            net = psutil.net_io_counters()
            return {
                'sent_bytes': net.bytes_sent,
                'recv_bytes': net.bytes_recv,
            }
        except Exception as e:
            logger.error(f"获取网络IO失败: {e}")
            return {'sent_bytes': 0, 'recv_bytes': 0}

    def collect_all(self):
        """
        采集所有系统资源指标
        :return: dict 包含所有指标
        """
        cpu = self.get_cpu()
        memory = self.get_memory()
        disk = self.get_disk()
        network = self.get_network_io()

        result = {
            'cpu_percent': cpu,
            'memory_percent': memory['percent'],
            'memory_used_gb': memory['used_gb'],
            'memory_total_gb': memory['total_gb'],
            'disk_percent': disk['percent'],
            'disk_used_gb': disk['used_gb'],
            'disk_total_gb': disk['total_gb'],
            'network_sent_bytes': network['sent_bytes'],
            'network_recv_bytes': network['recv_bytes'],
        }
        logger.debug(f"资源采集完成: CPU={cpu}%, MEM={memory['percent']}%, DISK={disk['percent']}%")
        return result

    def save_snapshot(self, db_session):
        """
        采集并保存资源快照到数据库
        :param db_session: SQLAlchemy数据库会话
        :return: SystemResource对象
        """
        from app.models import SystemResource
        from datetime import datetime

        data = self.collect_all()
        snapshot = SystemResource(
            cpu_percent=data['cpu_percent'],
            memory_percent=data['memory_percent'],
            memory_used_gb=data['memory_used_gb'],
            memory_total_gb=data['memory_total_gb'],
            disk_percent=data['disk_percent'],
            disk_used_gb=data['disk_used_gb'],
            disk_total_gb=data['disk_total_gb'],
            network_sent_bytes=data['network_sent_bytes'],
            network_recv_bytes=data['network_recv_bytes'],
            recorded_at=datetime.utcnow(),
        )
        db_session.add(snapshot)
        db_session.commit()
        return snapshot
