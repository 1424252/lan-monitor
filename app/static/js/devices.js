/* 设备管理页面 */
let currentPage = 1;

document.addEventListener('DOMContentLoaded', () => {
    loadDevices();

    document.getElementById('btn-scan').addEventListener('click', triggerScan);
    document.getElementById('btn-add-device').addEventListener('click', showAddModal);
    document.getElementById('filter-status').addEventListener('change', () => { currentPage = 1; loadDevices(); });

    // 扫描进度监听
    socket.on('scan_progress', (data) => {
        const bar = document.getElementById('scan-progress');
        bar.style.width = data.percent + '%';
        bar.textContent = data.percent + '%';
    });

    socket.on('device_status_change', () => loadDevices());
});

async function loadDevices() {
    try {
        const status = document.getElementById('filter-status').value;
        const data = await apiGet(`/api/devices?page=${currentPage}&status=${status}`);
        renderTable(data.data);
        renderPagination(data.pagination);
    } catch (e) {
        console.error('加载设备列表失败:', e);
    }
}

function renderTable(devices) {
    const tbody = document.querySelector('#devices-table tbody');
    if (devices.length === 0) {
        tbody.innerHTML = '<tr><td colspan="9" class="text-center text-muted">暂无设备</td></tr>';
        return;
    }
    tbody.innerHTML = devices.map(d => `
        <tr>
            <td><code>${escHtml(d.ip_address)}</code></td>
            <td>${d.mac_address || '-'}</td>
            <td>${d.hostname || '-'}</td>
            <td>${d.vendor || '-'}</td>
            <td><span class="badge bg-secondary">${d.device_type || 'unknown'}</span></td>
            <td><span class="status-dot ${d.status}"></span>${statusLabel(d.status)}</td>
            <td>${d.status === 'online' && d.last_seen ? '<span class="text-success">在线</span>' : '-'}</td>
            <td>${formatDateTime(d.last_seen)}</td>
            <td>
                <button class="btn btn-sm btn-outline-info" onclick="viewHistory(${d.id}, '${escHtml(d.ip_address)}')"><i class="bi bi-clock-history"></i></button>
                <button class="btn btn-sm btn-outline-warning" onclick="editDevice(${d.id})"><i class="bi bi-pencil"></i></button>
                <button class="btn btn-sm btn-outline-danger" onclick="deleteDevice(${d.id}, '${escHtml(d.ip_address)}')"><i class="bi bi-trash"></i></button>
            </td>
        </tr>
    `).join('');
}

function renderPagination(pg) {
    const nav = document.getElementById('devices-pagination');
    if (pg.pages <= 1) { nav.innerHTML = ''; return; }
    let html = '';
    for (let i = 1; i <= pg.pages; i++) {
        html += `<li class="page-item ${i === pg.page ? 'active' : ''}"><a class="page-link" href="#" onclick="goPage(${i})">${i}</a></li>`;
    }
    nav.innerHTML = html;
}

function goPage(page) { currentPage = page; loadDevices(); }

async function triggerScan() {
    const btn = document.getElementById('btn-scan');
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner-border spinner-border-sm"></span> 扫描中...';
    document.getElementById('scan-progress').style.width = '0%';

    try {
        const ipRange = document.getElementById('ip-range').value;
        const result = await apiPost('/api/devices/scan', { ip_range: ipRange });
        alert(`扫描完成! 共${result.stats.total}个IP, 在线${result.stats.online}, 离线${result.stats.offline}`);
        loadDevices();
    } catch (e) {
        alert('扫描失败: ' + e.message);
    } finally {
        btn.disabled = false;
        btn.innerHTML = '<i class="bi bi-search"></i> 扫描网络';
    }
}

function showAddModal() {
    const form = `
        <div class="modal fade" id="deviceModal" tabindex="-1">
            <div class="modal-dialog"><div class="modal-content">
                <div class="modal-header"><h5 class="modal-title">添加设备</h5><button type="button" class="btn-close" data-bs-dismiss="modal"></button></div>
                <div class="modal-body">
                    <div class="mb-2"><label class="form-label">IP地址 *</label><input class="form-control" id="dev-ip"></div>
                    <div class="mb-2"><label class="form-label">MAC地址</label><input class="form-control" id="dev-mac"></div>
                    <div class="mb-2"><label class="form-label">主机名</label><input class="form-control" id="dev-hostname"></div>
                    <div class="mb-2"><label class="form-label">设备类型</label><select class="form-select" id="dev-type"><option value="unknown">未知</option><option value="router">路由器</option><option value="switch">交换机</option><option value="server">服务器</option><option value="workstation">工作站</option><option value="printer">打印机</option></select></div>
                    <div class="mb-2"><label class="form-label">备注</label><textarea class="form-control" id="dev-notes" rows="2"></textarea></div>
                </div>
                <div class="modal-footer"><button class="btn btn-secondary" data-bs-dismiss="modal">取消</button><button class="btn btn-primary" onclick="addDevice()">添加</button></div>
            </div></div>
        </div>`;
    const existing = document.getElementById('deviceModal');
    if (existing) existing.remove();
    document.body.insertAdjacentHTML('beforeend', form);
    new bootstrap.Modal(document.getElementById('deviceModal')).show();
}

async function addDevice() {
    try {
        await apiPost('/api/devices', {
            ip_address: document.getElementById('dev-ip').value,
            mac_address: document.getElementById('dev-mac').value,
            hostname: document.getElementById('dev-hostname').value,
            device_type: document.getElementById('dev-type').value,
            notes: document.getElementById('dev-notes').value,
        });
        bootstrap.Modal.getInstance(document.getElementById('deviceModal')).hide();
        loadDevices();
    } catch (e) {
        alert('添加失败: ' + e.message);
    }
}

async function editDevice(id) {
    try {
        const device = await apiGet(`/api/devices/${id}`);
        const form = `
            <div class="modal fade" id="editDeviceModal" tabindex="-1">
                <div class="modal-dialog"><div class="modal-content">
                    <div class="modal-header"><h5 class="modal-title">编辑设备</h5><button type="button" class="btn-close" data-bs-dismiss="modal"></button></div>
                    <div class="modal-body">
                        <div class="mb-2"><label class="form-label">IP地址</label><input class="form-control" id="edit-ip" value="${escHtml(device.ip_address)}"></div>
                        <div class="mb-2"><label class="form-label">主机名</label><input class="form-control" id="edit-hostname" value="${escHtml(device.hostname || '')}"></div>
                        <div class="mb-2"><label class="form-label">设备类型</label><select class="form-select" id="edit-type"><option value="unknown">未知</option><option value="router">路由器</option><option value="switch">交换机</option><option value="server">服务器</option><option value="workstation">工作站</option></select></div>
                        <div class="mb-2"><label class="form-label">备注</label><textarea class="form-control" id="edit-notes" rows="2">${escHtml(device.notes || '')}</textarea></div>
                    </div>
                    <div class="modal-footer"><button class="btn btn-secondary" data-bs-dismiss="modal">取消</button><button class="btn btn-primary" onclick="updateDevice(${id})">保存</button></div>
                </div></div>
            </div>`;
        const existing = document.getElementById('editDeviceModal');
        if (existing) existing.remove();
        document.body.insertAdjacentHTML('beforeend', form);
        document.getElementById('edit-type').value = device.device_type || 'unknown';
        new bootstrap.Modal(document.getElementById('editDeviceModal')).show();
    } catch (e) {
        alert('获取设备信息失败');
    }
}

async function updateDevice(id) {
    try {
        await apiPut(`/api/devices/${id}`, {
            ip_address: document.getElementById('edit-ip').value,
            hostname: document.getElementById('edit-hostname').value,
            device_type: document.getElementById('edit-type').value,
            notes: document.getElementById('edit-notes').value,
        });
        bootstrap.Modal.getInstance(document.getElementById('editDeviceModal')).hide();
        loadDevices();
    } catch (e) {
        alert('更新失败: ' + e.message);
    }
}

async function deleteDevice(id, ip) {
    if (!confirm(`确定要删除设备 ${ip} 吗？将同时删除其所有历史记录。`)) return;
    try {
        await apiDelete(`/api/devices/${id}`);
        loadDevices();
    } catch (e) {
        alert('删除失败: ' + e.message);
    }
}

async function viewHistory(id, ip) {
    try {
        const data = await apiGet(`/api/devices/${id}/history?hours=24&per_page=200`);
        const history = data.data.reverse();
        let chartHtml = `<div class="modal fade" id="historyModal" tabindex="-1"><div class="modal-dialog modal-lg"><div class="modal-content">
            <div class="modal-header"><h5 class="modal-title">${ip} - 24小时状态历史</h5><button type="button" class="btn-close" data-bs-dismiss="modal"></button></div>
            <div class="modal-body"><canvas id="historyChart" height="250"></canvas></div></div></div></div>`;
        const existing = document.getElementById('historyModal');
        if (existing) existing.remove();
        document.body.insertAdjacentHTML('beforeend', chartHtml);
        new bootstrap.Modal(document.getElementById('historyModal')).show();

        const ctx = document.getElementById('historyChart').getContext('2d');
        new Chart(ctx, {
            type: 'line',
            data: {
                labels: history.map(h => new Date(h.checked_at).toLocaleTimeString('zh-CN')),
                datasets: [{
                    label: '响应时间 (ms)',
                    data: history.map(h => h.response_time_ms),
                    borderColor: '#0d6efd',
                    backgroundColor: history.map(h => h.status === 'online' ? 'rgba(25,135,84,0.3)' : 'rgba(220,53,69,0.3)'),
                    tension: 0.3,
                    pointRadius: 0,
                }]
            },
            options: { responsive: true, scales: { y: { beginAtZero: true, title: { display: true, text: 'ms' } } } }
        });
    } catch (e) {
        console.error('加载历史失败:', e);
    }
}

function statusLabel(s) { return { online: '在线', offline: '离线', unknown: '未知' }[s] || s; }
function formatDateTime(iso) { if (!iso) return '-'; return new Date(iso).toLocaleString('zh-CN'); }
function escHtml(s) { if (!s) return ''; const d = document.createElement('div'); d.textContent = s; return d.innerHTML; }
