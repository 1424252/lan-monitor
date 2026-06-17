"""通知模块 — 邮件通知与Webhook通知"""

import smtplib
import json
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

import requests

logger = logging.getLogger(__name__)


class Notifier:
    """告警通知发送器"""

    def __init__(self, db_session):
        """
        初始化通知器
        :param db_session: SQLAlchemy数据库会话
        """
        self.db_session = db_session

    def _get_setting(self, key, default=''):
        """从数据库获取配置值"""
        from app.models import Setting
        setting = self.db_session.query(Setting).get(key)
        return setting.value if setting else default

    def send_email(self, to_addr, subject, body):
        """
        发送邮件通知
        :param to_addr: 收件人地址
        :param subject: 邮件主题
        :param body: 邮件正文（HTML）
        :return: bool 是否发送成功
        """
        smtp_server = self._get_setting('smtp_server')
        smtp_port = int(self._get_setting('smtp_port', '587'))
        smtp_username = self._get_setting('smtp_username')
        smtp_password = self._get_setting('smtp_password')
        from_addr = self._get_setting('smtp_from_addr')

        if not smtp_server or not from_addr:
            logger.warning("SMTP未配置，跳过邮件发送")
            return False

        try:
            msg = MIMEMultipart('alternative')
            msg['Subject'] = f'[LAN-Monitor] {subject}'
            msg['From'] = from_addr
            msg['To'] = to_addr
            msg.attach(MIMEText(body, 'html', 'utf-8'))

            with smtplib.SMTP(smtp_server, smtp_port, timeout=10) as server:
                server.starttls()
                if smtp_username and smtp_password:
                    server.login(smtp_username, smtp_password)
                server.sendmail(from_addr, [to_addr], msg.as_string())

            logger.info(f"邮件已发送至 {to_addr}: {subject}")
            return True
        except Exception as e:
            logger.error(f"邮件发送失败: {e}")
            return False

    def send_webhook(self, message_data):
        """
        发送Webhook通知
        :param message_data: 消息数据dict
        :return: bool 是否发送成功
        """
        webhook_url = self._get_setting('webhook_url')

        if not webhook_url:
            logger.warning("Webhook URL未配置，跳过Webhook发送")
            return False

        try:
            payload = {
                'timestamp': datetime.utcnow().isoformat(),
                'source': 'LAN-Monitor',
                **message_data,
            }
            resp = requests.post(
                webhook_url,
                json=payload,
                timeout=10,
                headers={'Content-Type': 'application/json'},
            )
            if resp.status_code < 400:
                logger.info(f"Webhook发送成功: {webhook_url}")
                return True
            else:
                logger.warning(f"Webhook返回异常状态码: {resp.status_code}")
                return False
        except Exception as e:
            logger.error(f"Webhook发送失败: {e}")
            return False

    def notify_alert(self, alert):
        """
        根据告警关联的规则配置发送通知
        :param alert: Alert对象
        """
        from app.models import AlertRule

        rule = None
        if alert.rule_id:
            rule = self.db_session.query(AlertRule).get(alert.rule_id)

        # 格式化告警消息
        severity_colors = {
            'info': '#0dcaf0',
            'warning': '#ffc107',
            'critical': '#dc3545',
        }
        color = severity_colors.get(alert.severity, '#6c757d')

        html_body = f"""
        <div style="font-family: sans-serif; max-width: 600px; margin: 0 auto;">
            <h2 style="color: {color};">LAN-Monitor 告警通知</h2>
            <table style="width: 100%; border-collapse: collapse;">
                <tr><td style="padding: 8px; border: 1px solid #ddd;"><strong>级别</strong></td>
                    <td style="padding: 8px; border: 1px solid #ddd; color: {color};">{alert.severity.upper()}</td></tr>
                <tr><td style="padding: 8px; border: 1px solid #ddd;"><strong>类型</strong></td>
                    <td style="padding: 8px; border: 1px solid #ddd;">{alert.alert_type}</td></tr>
                <tr><td style="padding: 8px; border: 1px solid #ddd;"><strong>目标</strong></td>
                    <td style="padding: 8px; border: 1px solid #ddd;">{alert.target_name}</td></tr>
                <tr><td style="padding: 8px; border: 1px solid #ddd;"><strong>消息</strong></td>
                    <td style="padding: 8px; border: 1px solid #ddd;">{alert.message}</td></tr>
                <tr><td style="padding: 8px; border: 1px solid #ddd;"><strong>时间</strong></td>
                    <td style="padding: 8px; border: 1px solid #ddd;">{alert.fired_at}</td></tr>
            </table>
            <p style="color: #6c757d; margin-top: 16px;">此邮件由 LAN-Monitor 自动发送，请勿回复。</p>
        </div>
        """

        subject = f"[{alert.severity.upper()}] {alert.alert_type} - {alert.target_name}"

        # 根据规则配置决定通知渠道
        send_email = rule.notify_email if rule else False
        send_webhook = rule.notify_webhook if rule else False

        if send_email:
            to_addr = self._get_setting('smtp_from_addr')
            if to_addr:
                self.send_email(to_addr, subject, html_body)

        if send_webhook:
            self.send_webhook({
                'alert_type': alert.alert_type,
                'severity': alert.severity,
                'target_name': alert.target_name,
                'message': alert.message,
            })
