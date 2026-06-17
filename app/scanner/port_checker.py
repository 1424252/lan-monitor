"""端口检查模块 — TCP端口连通性检测"""

import socket
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed

logger = logging.getLogger(__name__)


class PortChecker:
    """TCP端口检查器"""

    def __init__(self, timeout_ms=3000):
        """
        初始化端口检查器
        :param timeout_ms: 连接超时（毫秒）
        """
        self.timeout_ms = timeout_ms

    def check_tcp_port(self, host, port):
        """
        检查单个TCP端口是否可达
        :param host: 目标主机IP或域名
        :param port: 目标端口号
        :return: dict {host, port, status, response_time_ms, error}
        """
        import time
        result = {
            'host': host,
            'port': port,
            'status': 'down',
            'response_time_ms': None,
            'error': None,
        }
        timeout_sec = self.timeout_ms / 1000.0

        try:
            start = time.time()
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout_sec)
            ret = sock.connect_ex((host, port))
            elapsed = (time.time() - start) * 1000
            sock.close()

            if ret == 0:
                result['status'] = 'up'
                result['response_time_ms'] = round(elapsed, 2)
            else:
                result['status'] = 'down'
                result['error'] = f"连接失败 (错误码: {ret})"
        except socket.timeout:
            result['status'] = 'timeout'
            result['error'] = f"连接超时 ({self.timeout_ms}ms)"
        except socket.gaierror as e:
            result['status'] = 'down'
            result['error'] = f"域名解析失败: {e}"
        except Exception as e:
            result['status'] = 'down'
            result['error'] = str(e)

        return result

    def parse_port_range(self, port_spec):
        """
        解析端口范围
        支持: '80', '80,443,8080', '8000-8100'
        :return: 端口号列表
        """
        ports = []
        for part in str(port_spec).split(','):
            part = part.strip()
            if '-' in part:
                start, end = part.split('-')
                ports.extend(range(int(start), int(end) + 1))
            else:
                ports.append(int(part))
        return ports

    def check_multiple_ports(self, host, ports, concurrent=10):
        """
        并发检查多个端口
        :param host: 目标主机
        :param ports: 端口号列表
        :param concurrent: 并发数
        :return: 检查结果列表
        """
        results = []
        with ThreadPoolExecutor(max_workers=concurrent) as executor:
            futures = {
                executor.submit(self.check_tcp_port, host, port): port
                for port in ports
            }
            for future in as_completed(futures):
                results.append(future.result())
        return results
