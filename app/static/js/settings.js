/* 系统设置页面 */
document.addEventListener('DOMContentLoaded', () => {
    loadSettings();
    document.getElementById('scan-settings-form').addEventListener('submit', async (e) => { e.preventDefault(); await saveScanSettings(); });
    document.getElementById('email-settings-form').addEventListener('submit', async (e) => { e.preventDefault(); await saveEmailSettings(); });
    document.getElementById('btn-test-email').addEventListener('click', testEmail);
    document.getElementById('btn-test-webhook').addEventListener('click', testWebhook);
    document.getElementById('btn-save-webhook').addEventListener('click', saveWebhook);
    document.getElementById('btn-purge-data').addEventListener('click', purgeData);
});

async function loadSettings() {
    try {
        const settings = await apiGet('/api/settings');
        // 扫描设置
        document.querySelector('[name="scan_ip_range"]').value = settings.scan_ip_range || '192.168.1.0/24';
        document.querySelector('[name="scan_interval_minutes"]').value = settings.scan_interval_minutes || '5';
        document.querySelector('[name="ping_timeout_seconds"]').value = settings.ping_timeout_seconds || '1.0';
        document.querySelector('[name="scan_concurrent_workers"]').value = settings.scan_concurrent_workers || '20';
        // 邮件设置
        document.querySelector('[name="smtp_server"]').value = settings.smtp_server || '';
        document.querySelector('[name="smtp_port"]').value = settings.smtp_port || '587';
        document.querySelector('[name="smtp_username"]').value = settings.smtp_username || '';
        document.querySelector('[name="smtp_password"]').value = settings.smtp_password || '';
        document.querySelector('[name="smtp_from_addr"]').value = settings.smtp_from_addr || '';
        // Webhook
        document.getElementById('webhook-url').value = settings.webhook_url || '';
        // 数据保留
        document.getElementById('retention-days').value = settings.data_retention_days || '30';
    } catch (e) { console.error('加载设置失败:', e); }
}

async function saveScanSettings() {
    try {
        await apiPut('/api/settings', {
            scan_ip_range: document.querySelector('[name="scan_ip_range"]').value,
            scan_interval_minutes: document.querySelector('[name="scan_interval_minutes"]').value,
            ping_timeout_seconds: document.querySelector('[name="ping_timeout_seconds"]').value,
            scan_concurrent_workers: document.querySelector('[name="scan_concurrent_workers"]').value,
        });
        alert('扫描设置已保存！');
    } catch (e) { alert('保存失败: ' + e.message); }
}

async function saveEmailSettings() {
    try {
        await apiPut('/api/settings', {
            smtp_server: document.querySelector('[name="smtp_server"]').value,
            smtp_port: document.querySelector('[name="smtp_port"]').value,
            smtp_username: document.querySelector('[name="smtp_username"]').value,
            smtp_password: document.querySelector('[name="smtp_password"]').value,
            smtp_from_addr: document.querySelector('[name="smtp_from_addr"]').value,
        });
        alert('邮件设置已保存！');
    } catch (e) { alert('保存失败: ' + e.message); }
}

async function saveWebhook() {
    try {
        await apiPut('/api/settings', { webhook_url: document.getElementById('webhook-url').value });
        alert('Webhook URL已保存！');
    } catch (e) { alert('保存失败: ' + e.message); }
}

async function testEmail() {
    try {
        const result = await apiPost('/api/settings/test-email', {});
        alert(result.message || result.error);
    } catch (e) { alert('测试失败: ' + e.message); }
}

async function testWebhook() {
    try {
        const result = await apiPost('/api/settings/test-webhook', {});
        alert(result.message || result.error);
    } catch (e) { alert('测试失败: ' + e.message); }
}

async function purgeData() {
    const days = document.getElementById('retention-days').value;
    if (!confirm(`确定要删除 ${days} 天之前的历史数据吗？此操作不可撤销。`)) return;
    try {
        await apiPut('/api/settings', { data_retention_days: days });
        alert('数据保留天数已更新，系统将在下次定时清理时执行。');
    } catch (e) { alert('操作失败: ' + e.message); }
}
