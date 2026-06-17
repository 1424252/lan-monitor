"""设备发现模块 — IP范围解析、ICMP Ping扫描、并发设备发现"""

import ipaddress
import socket
import logging
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

from ping3 import ping

logger = logging.getLogger(__name__)


class DeviceScanner:
    """局域网设备扫描器"""

    def __init__(self, timeout=1.0, concurrent_workers=20, db_session=None):
        """
        初始化扫描器
        :param timeout: Ping超时（秒）
        :param concurrent_workers: 并发工作线程数
        :param db_session: SQLAlchemy数据库会话
        """
        self.timeout = timeout
        self.concurrent_workers = concurrent_workers
        self.db_session = db_session

    def parse_ip_range(self, ip_range_str):
        """
        解析IP范围字符串
        支持格式：
          - CIDR: 192.168.1.0/24
          - 单IP: 192.168.1.100
          - 范围: 192.168.1.1-192.168.1.254
        :return: IP地址列表
        """
        ip_range_str = ip_range_str.strip()
        try:
            # 尝试CIDR格式
            if '/' in ip_range_str:
                network = ipaddress.ip_network(ip_range_str, strict=False)
                return [str(ip) for ip in network.hosts()]
            # 尝试范围格式
            elif '-' in ip_range_str:
                parts = ip_range_str.split('-')
                start_ip = ipaddress.IPv4Address(parts[0].strip())
                end_ip = ipaddress.IPv4Address(parts[1].strip())
                return [str(ipaddress.IPv4Address(ip)) for ip in range(int(start_ip), int(end_ip) + 1)]
            # 单IP
            else:
                ip = ipaddress.ip_address(ip_range_str)
                return [str(ip)]
        except ValueError as e:
            logger.error(f"无效的IP范围: {ip_range_str}, 错误: {e}")
            return []

    def ping_host(self, ip_address):
        """
        对单个主机执行Ping探测
        :param ip_address: 目标IP地址
        :return: dict {ip, status, response_time_ms, error}
        """
        result = {
            'ip': ip_address,
            'status': 'offline',
            'response_time_ms': None,
            'error': None,
        }
        try:
            # ping3返回延迟（秒），None表示超时，False表示错误
            response = ping(ip_address, timeout=self.timeout)
            if response is not None and response is not False:
                result['status'] = 'online'
                result['response_time_ms'] = round(response * 1000, 2)
            else:
                result['status'] = 'offline'
                result['response_time_ms'] = None
        except Exception as e:
            result['status'] = 'offline'
            result['error'] = str(e)
            logger.debug(f"Ping {ip_address} 失败: {e}")

        return result

    def resolve_hostname(self, ip_address):
        """反向DNS解析主机名"""
        try:
            hostname = socket.gethostbyaddr(ip_address)[0]
            return hostname
        except (socket.herror, socket.gaierror, socket.timeout):
            return ''

    def sweep_network(self, ip_range_str, progress_callback=None):
        """
        扫描整个IP范围
        :param ip_range_str: IP范围字符串
        :param progress_callback: 进度回调函数 callback(current, total)
        :return: list of scan results
        """
        ip_list = self.parse_ip_range(ip_range_str)
        if not ip_list:
            logger.warning(f"无法解析IP范围: {ip_range_str}")
            return []

        total = len(ip_list)
        logger.info(f"开始扫描 {total} 个IP地址 (范围: {ip_range_str}, 并发: {self.concurrent_workers})")
        results = []
        completed = 0

        with ThreadPoolExecutor(max_workers=self.concurrent_workers) as executor:
            # 提交所有扫描任务
            future_to_ip = {
                executor.submit(self.ping_host, ip): ip
                for ip in ip_list
            }

            for future in as_completed(future_to_ip):
                result = future.result()
                ip = result['ip']
                completed += 1

                # 在线设备尝试解析主机名
                if result['status'] == 'online':
                    result['hostname'] = self.resolve_hostname(ip)
                else:
                    result['hostname'] = ''

                results.append(result)

                # 进度回调
                if progress_callback:
                    progress_callback(completed, total)

        logger.info(f"扫描完成: {total}个IP, 在线: {sum(1 for r in results if r['status'] == 'online')}")
        return results

    def save_scan_results(self, scan_results):
        """
        将扫描结果保存到数据库
        :param scan_results: sweep_network返回的结果列表
        :return: 设备状态统计 {total, online, offline, newly_online, newly_offline}
        """
        if not self.db_session:
            logger.error("数据库会话未设置，无法保存扫描结果")
            return None

        from app.models import Device, DeviceStatusHistory
        from datetime import datetime

        now = datetime.utcnow()
        stats = {
            'total': len(scan_results),
            'online': 0,
            'offline': 0,
            'newly_online': 0,
            'newly_offline': 0,
        }

        for result in scan_results:
            ip = result['ip']
            status = result['status']
            response_time = result.get('response_time_ms')
            hostname = result.get('hostname', '')

            # 查找或创建设备记录
            device = self.db_session.query(Device).filter_by(ip_address=ip).first()
            old_status = device.status if device else 'unknown'

            if device is None:
                # 新设备
                device = Device(
                    ip_address=ip,
                    hostname=hostname,
                    status=status,
                    first_seen=now,
                    last_seen=now if status == 'online' else None,
                )
                self.db_session.add(device)
            else:
                # 更新现有设备
                device.status = status
                device.updated_at = now
                if hostname:
                    device.hostname = hostname
                if status == 'online':
                    device.last_seen = now

            # 记录状态变更统计
            if status == 'online':
                stats['online'] += 1
                if old_status != 'online':
                    stats['newly_online'] += 1
            else:
                stats['offline'] += 1
                if old_status == 'online':
                    stats['newly_offline'] += 1

            # 写入状态历史记录
            history = DeviceStatusHistory(
                device_id=device.id if device.id else None,
                status=status,
                response_time_ms=response_time,
                checked_at=now,
            )
            self.db_session.add(history)

        self.db_session.commit()
        logger.info(f"扫描结果已保存: {stats}")
        return stats
