/* 资源监控页面 */
let trendChart, cpuGauge, memGauge, diskGauge;

document.addEventListener('DOMContentLoaded', () => {
    loadCurrentResources();
    initGauges();
    loadTrend('1h');

    document.getElementById('trend-range').addEventListener('change', function () {
        loadTrend(this.value);
    });

    // 实时更新
    socket.on('resource_update', (data) => {
        updateGauges(data);
        updateTrendChart(data);
    });

    // 每10秒刷新当前值
    setInterval(loadCurrentResources, 10000);
});

async function loadCurrentResources() {
    try {
        const data = await apiGet('/api/resources/current');
        document.getElementById('cpu-val').textContent = data.cpu_percent.toFixed(1) + '%';
        document.getElementById('mem-val').textContent = data.memory_percent.toFixed(1) + '%';
        document.getElementById('disk-val').textContent = data.disk_percent.toFixed(1) + '%';
        updateGauges(data);
    } catch (e) { console.error('加载资源数据失败:', e); }
}

function initGauges() {
    const gaugeOptions = {
        type: 'doughnut',
        data: { datasets: [{ data: [0, 100], backgroundColor: ['#198754', '#e9ecef'], borderWidth: 0, circumference: 180, rotation: 270 }] },
        options: { responsive: true, cutout: '75%', plugins: { tooltip: { enabled: false }, legend: { display: false } } }
    };

    cpuGauge = new Chart(document.getElementById('cpuGauge'), gaugeOptions);
    memGauge = new Chart(document.getElementById('memGauge'), gaugeOptions);
    diskGauge = new Chart(document.getElementById('diskGauge'), gaugeOptions);
}

function updateGauges(data) {
    [cpuGauge, memGauge, diskGauge].forEach((gauge, i) => {
        if (!gauge) return;
        const val = [data.cpu_percent || data.cpu, data.memory_percent || data.memory, data.disk_percent || data.disk][i] || 0;
        const color = val > 85 ? '#dc3545' : val > 60 ? '#ffc107' : '#198754';
        gauge.data.datasets[0].data = [val, 100 - val];
        gauge.data.datasets[0].backgroundColor = [color, '#e9ecef'];
        gauge.update('none');
    });
}

async function loadTrend(range) {
    try {
        const data = await apiGet(`/api/resources/stats/trend?range=${range}`);
        const ctx = document.getElementById('trendChart').getContext('2d');
        if (trendChart) trendChart.destroy();
        trendChart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: data.labels,
                datasets: [
                    { label: 'CPU %', data: data.cpu, borderColor: '#0d6efd', tension: 0.3, pointRadius: 0 },
                    { label: '内存 %', data: data.memory, borderColor: '#198754', tension: 0.3, pointRadius: 0 },
                    { label: '磁盘 %', data: data.disk, borderColor: '#ffc107', tension: 0.3, pointRadius: 0 },
                ]
            },
            options: {
                responsive: true,
                plugins: { legend: { position: 'bottom' } },
                scales: { y: { min: 0, max: 100, title: { display: true, text: '%' } } },
            }
        });
    } catch (e) { console.error('加载趋势数据失败:', e); }
}

function updateTrendChart(data) {
    if (!trendChart) return;
    const time = new Date(data.timestamp || Date.now()).toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' });
    trendChart.data.labels.push(time);
    trendChart.data.datasets[0].data.push(data.cpu);
    trendChart.data.datasets[1].data.push(data.memory);
    trendChart.data.datasets[2].data.push(data.disk);
    if (trendChart.data.labels.length > 120) {
        trendChart.data.labels.shift();
        trendChart.data.datasets.forEach(ds => ds.data.shift());
    }
    trendChart.update('none');
}
