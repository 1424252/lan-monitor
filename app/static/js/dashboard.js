/* 仪表盘页面 — 实时概览 */
let deviceChart, serviceChart, resourceChart;

document.addEventListener('DOMContentLoaded', async () => {
    await loadOverview();
    initCharts();
    // 每30秒刷新一次概览数据
    setInterval(loadOverview, 30000);
});

async function loadOverview() {
    try {
        const data = await apiGet('/api/stats/overview');
        document.getElementById('online-count').textContent = data.online_count;
        document.getElementById('service-up-count').textContent = data.service_up_count;
        document.getElementById('unacked-alert-count').textContent = data.unacked_alert_count;
        document.getElementById('cpu-percent').textContent = data.cpu_percent.toFixed(1) + '%';

        // 更新卡片颜色
        updateCardColor('online-count', data.online_count > 0);
        updateCardColor('service-up-count', data.service_up_count > 0);
        const alertEl = document.getElementById('unacked-alert-count').parentElement.parentElement;
        alertEl.className = data.unacked_alert_count > 0 ? 'card text-bg-danger alert-pulse' : 'card text-bg-warning';

        // 更新最近告警
        const alertsDiv = document.getElementById('recent-alerts');
        if (data.recent_alerts && data.recent_alerts.length > 0) {
            alertsDiv.innerHTML = data.recent_alerts.slice(0, 10).map(a => `
                <div class="list-group-item d-flex justify-content-between align-items-center">
                    <div>
                        <span class="badge bg-${severityColor(a.severity)} me-2">${a.severity}</span>
                        <small>${a.message}</small>
                    </div>
                    <small class="text-muted">${formatTime(a.fired_at)}</small>
                </div>
            `).join('');
        } else {
            alertsDiv.innerHTML = '<div class="text-muted text-center py-3">暂无告警</div>';
        }

        // 更新图表数据
        if (deviceChart) {
            deviceChart.data.datasets[0].data = [data.online_count, data.offline_count, data.device_count - data.online_count - data.offline_count];
            deviceChart.update();
        }
        if (serviceChart) {
            serviceChart.data.datasets[0].data = [data.service_up_count, data.service_down_count];
            serviceChart.update();
        }
    } catch (e) {
        console.error('加载概览失败:', e);
    }
}

function initCharts() {
    // 设备状态饼图
    const devCtx = document.getElementById('deviceChart').getContext('2d');
    deviceChart = new Chart(devCtx, {
        type: 'doughnut',
        data: {
            labels: ['在线', '离线', '未知'],
            datasets: [{ data: [0, 0, 0], backgroundColor: ['#198754', '#dc3545', '#6c757d'] }]
        },
        options: { responsive: true, plugins: { legend: { position: 'bottom' } } }
    });

    // 服务状态柱状图
    const svcCtx = document.getElementById('serviceChart').getContext('2d');
    serviceChart = new Chart(svcCtx, {
        type: 'bar',
        data: {
            labels: ['正常', '异常'],
            datasets: [{ data: [0, 0], backgroundColor: ['#198754', '#dc3545'] }]
        },
        options: { responsive: true, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true } } }
    });

    // 资源趋势折线图
    const resCtx = document.getElementById('resourceChart').getContext('2d');
    resourceChart = new Chart(resCtx, {
        type: 'line',
        data: {
            labels: [],
            datasets: [
                { label: 'CPU %', data: [], borderColor: '#0d6efd', tension: 0.3, pointRadius: 0 },
                { label: '内存 %', data: [], borderColor: '#198754', tension: 0.3, pointRadius: 0 },
                { label: '磁盘 %', data: [], borderColor: '#ffc107', tension: 0.3, pointRadius: 0 },
            ]
        },
        options: {
            responsive: true,
            plugins: { legend: { position: 'bottom' } },
            scales: { y: { min: 0, max: 100 } },
        }
    });

    // 加载趋势数据
    loadResourceTrend();
}

async function loadResourceTrend() {
    try {
        const data = await apiGet('/api/resources/stats/trend?range=1h');
        if (resourceChart) {
            resourceChart.data.labels = data.labels;
            resourceChart.data.datasets[0].data = data.cpu;
            resourceChart.data.datasets[1].data = data.memory;
            resourceChart.data.datasets[2].data = data.disk;
            resourceChart.update();
        }
    } catch (e) {
        console.error('加载资源趋势失败:', e);
    }
}

// Socket.IO 实时更新
socket.on('resource_update', (data) => {
    const cpuEl = document.getElementById('cpu-percent');
    if (cpuEl && data.cpu !== undefined) {
        cpuEl.textContent = data.cpu.toFixed(1) + '%';
    }
    // 动态追加到趋势图
    if (resourceChart && data.timestamp) {
        const time = new Date(data.timestamp).toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' });
        resourceChart.data.labels.push(time);
        resourceChart.data.datasets[0].data.push(data.cpu);
        resourceChart.data.datasets[1].data.push(data.memory);
        resourceChart.data.datasets[2].data.push(data.disk);
        // 保留最近60个数据点
        if (resourceChart.data.labels.length > 60) {
            resourceChart.data.labels.shift();
            resourceChart.data.datasets.forEach(ds => ds.data.shift());
        }
        resourceChart.update('none');
    }
});

socket.on('new_alert', (data) => {
    unackedAlertCount++;
    updateAlertBadge();
    showToast('新告警', data.message, data.severity);
});

function updateCardColor(id, isGood) {
    const card = document.getElementById(id).parentElement.parentElement;
    if (id === 'online-count') card.className = isGood ? 'card text-bg-primary' : 'card text-bg-secondary';
    if (id === 'service-up-count') card.className = isGood ? 'card text-bg-success' : 'card text-bg-danger';
}

function severityColor(severity) {
    return { info: 'info', warning: 'warning', critical: 'danger' }[severity] || 'secondary';
}

function formatTime(isoStr) {
    if (!isoStr) return '-';
    return new Date(isoStr).toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
}

function showToast(title, message, severity) {
    // 动态创建Toast提示
    const container = document.createElement('div');
    container.className = 'toast-container';
    container.innerHTML = `
        <div class="toast show" role="alert">
            <div class="toast-header bg-${severityColor(severity)} text-white">
                <strong class="me-auto">${title}</strong>
                <small>${new Date().toLocaleTimeString()}</small>
                <button type="button" class="btn-close btn-close-white" data-bs-dismiss="toast"></button>
            </div>
            <div class="toast-body">${message}</div>
        </div>
    `;
    document.body.appendChild(container);
    setTimeout(() => container.remove(), 5000);
}
