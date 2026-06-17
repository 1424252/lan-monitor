"""服务健康检测模块 — HTTP/HTTPS健康检查"""

import time
import logging
import ssl

import requests
from urllib3.exceptions import InsecureRequestWarning

logger = logging.getLogger(__name__)

# 禁用HTTPS自签名证书警告
requests.packages.urllib3.disable_warnings(InsecureRequestWarning)


class ServiceHealthChecker:
    """HTTP/HTTPS服务健康检查器"""

    def __init__(self, timeout_ms=3000):
        """
        初始化健康检查器
        :param timeout_ms: 请求超时（毫秒）
        """
        self.timeout_ms = timeout_ms
        self.default_headers = {
            'User-Agent': 'LAN-Monitor/1.0 (Health Checker)',
        }

    def check_http(self, host, port, path='/', expected_status=200, use_ssl=False):
        """
        执行HTTP/HTTPS健康检查
        :param host: 目标主机
        :param port: 目标端口
        :param path: 请求路径
        :param expected_status: 期望HTTP状态码
        :param use_ssl: 是否使用HTTPS
        :return: dict {}
        """
        scheme = 'https' if use_ssl else 'http'
        url = f"{scheme}://{host}:{port}{path}"
        timeout_sec = self.timeout_ms / 1000.0

        result = {
            'host': host,
            'port': port,
            'path': path,
            'status': 'down',
            'response_time_ms': None,
            'http_status_code': None,
            'error': None,
        }

        try:
            start = time.time()
            resp = requests.get(
                url,
                timeout=timeout_sec,
                headers=self.default_headers,
                verify=False,  # 允许自签名证书
                allow_redirects=True,
            )
            elapsed = (time.time() - start) * 1000
            result['response_time_ms'] = round(elapsed, 2)
            result['http_status_code'] = resp.status_code

            if resp.status_code == expected_status:
                result['status'] = 'up'
            else:
                result['status'] = 'down'
                result['error'] = f"HTTP状态码异常: 期望{expected_status}, 实际{resp.status_code}"

        except requests.exceptions.Timeout:
            result['status'] = 'timeout'
            result['error'] = f"请求超时 ({self.timeout_ms}ms)"
        except requests.exceptions.ConnectionError as e:
            result['status'] = 'down'
            result['error'] = f"连接失败: {e}"
        except requests.exceptions.SSLError as e:
            result['status'] = 'down'
            result['error'] = f"SSL错误: {e}"
        except Exception as e:
            result['status'] = 'down'
            result['error'] = str(e)

        return result

    def check_https(self, host, port, path='/', expected_status=200):
        """检查HTTPS服务"""
        return self.check_http(host, port, path, expected_status, use_ssl=True)

    def check_service(self, service):
        """
        根据service对象执行对应的健康检查
        :param service: Service ORM模型对象
        :return: check result dict
        """
        check_type = service.check_type
        host = service.target_host
        port = service.target_port
        path = service.http_path or '/'
        expected_status = service.http_expected_status or 200
        timeout = service.timeout_ms or self.timeout_ms

        # 临时更新超时设置
        old_timeout = self.timeout_ms
        self.timeout_ms = timeout

        if check_type == 'http':
            result = self.check_http(host, port, path, expected_status, use_ssl=False)
        elif check_type == 'https':
            result = self.check_http(host, port, path, expected_status, use_ssl=True)
        elif check_type == 'tcp':
            from app.scanner.port_checker import PortChecker
            checker = PortChecker(timeout_ms=timeout)
            tcp_result = checker.check_tcp_port(host, port)
            result = {
                'host': host,
                'port': port,
                'status': tcp_result['status'],
                'response_time_ms': tcp_result['response_time_ms'],
                'http_status_code': None,
                'error': tcp_result.get('error'),
            }
        else:
            result = {
                'host': host,
                'port': port,
                'status': 'down',
                'response_time_ms': None,
                'http_status_code': None,
                'error': f'不支持的检查类型: {check_type}',
            }

        self.timeout_ms = old_timeout
        return result
