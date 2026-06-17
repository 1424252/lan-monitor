/* 服务监控页面 */
document.addEventListener('DOMContentLoaded', () => {
    loadServices();
    document.getElementById('btn-add-service').addEventListener('click', showAddServiceModal);
    document.getElementById('btn-check-all').addEventListener('click', checkAllServices);
    document.getElementById('filter-svc-status').addEventListener('change', loadServices);
    socket.on('service_status_change', () => loadServices());
});

async function loadServices() {
    try {
        const status = document.getElementById('filter-svc-status').value;
        const data = await apiGet(`/api/services?status=${status}`);
        renderServiceTable(data.data);
    } catch (e) {
        console.error('加载服务列表失败:', e);
    }
}

function renderServiceTable(services) {
    const tbody = document.querySelector('#services-table tbody');
    if (services.length === 0) {
        tbody.innerHTML = '<tr><td colspan="9" class="text-center text-muted">暂无监控服务</td></tr>';
        return;
    }
    tbody.innerHTML = services.map(s => `
        <tr>
            <td><strong>${escHtml(s.name)}</strong></td>
            <td><code>${escHtml(s.target_host)}</code></td>
            <td>${s.target_port}</td>
            <td><span class="badge bg-${s.check_type === 'https' ? 'info' : s.check_type === 'http' ? 'primary' : 'secondary'}">${s.check_type.toUpperCase()}</span></td>
            <td><span class="status-dot ${s.status}"></span>${s.status === 'up' ? '正常' : s.status === 'down' ? '异常' : '未知'}</td>
            <td>${s.last_checked ? '<small class="text-muted">上次检查</small>' : '-'}</td>
            <td>${formatDateTime(s.last_checked)}</td>
            <td>${s.check_interval}s</td>
            <td>
                <button class="btn btn-sm btn-outline-success" onclick="checkService(${s.id})"><i class="bi bi-play-fill"></i></button>
                <button class="btn btn-sm btn-outline-warning" onclick="editService(${s.id})"><i class="bi bi-pencil"></i></button>
                <button class="btn btn-sm btn-outline-danger" onclick="deleteService(${s.id}, '${escHtml(s.name)}')"><i class="bi bi-trash"></i></button>
            </td>
        </tr>
    `).join('');
}

function showAddServiceModal() {
    const form = `
        <div class="modal fade" id="serviceModal" tabindex="-1"><div class="modal-dialog"><div class="modal-content">
            <div class="modal-header"><h5 class="modal-title">添加监控服务</h5><button type="button" class="btn-close" data-bs-dismiss="modal"></button></div>
            <div class="modal-body">
                <div class="mb-2"><label class="form-label">名称 *</label><input class="form-control" id="svc-name" placeholder="如：公司官网"></div>
                <div class="mb-2"><label class="form-label">目标主机 *</label><input class="form-control" id="svc-host" placeholder="如：192.168.1.100"></div>
                <div class="mb-2"><label class="form-label">端口 *</label><input type="number" class="form-control" id="svc-port" value="80"></div>
                <div class="mb-2"><label class="form-label">检查类型</label><select class="form-select" id="svc-type" onchange="toggleHttpFields()"><option value="tcp">TCP</option><option value="http">HTTP</option><option value="https">HTTPS</option></select></div>
                <div id="http-fields" style="display:none">
                    <div class="mb-2"><label class="form-label">请求路径</label><input class="form-control" id="svc-path" value="/"></div>
                    <div class="mb-2"><label class="form-label">期望状态码</label><input type="number" class="form-control" id="svc-expected-status" value="200"></div>
                </div>
                <div class="mb-2"><label class="form-label">检查间隔(秒)</label><input type="number" class="form-control" id="svc-interval" value="300"></div>
                <div class="mb-2"><label class="form-label">超时(毫秒)</label><input type="number" class="form-control" id="svc-timeout" value="3000"></div>
            </div>
            <div class="modal-footer"><button class="btn btn-secondary" data-bs-dismiss="modal">取消</button><button class="btn btn-primary" onclick="addService()">添加</button></div>
        </div></div></div>`;
    const existing = document.getElementById('serviceModal');
    if (existing) existing.remove();
    document.body.insertAdjacentHTML('beforeend', form);
    new bootstrap.Modal(document.getElementById('serviceModal')).show();
}

function toggleHttpFields() {
    const type = document.getElementById('svc-type').value;
    document.getElementById('http-fields').style.display = (type === 'http' || type === 'https') ? 'block' : 'none';
}

async function addService() {
    try {
        const data = {
            name: document.getElementById('svc-name').value,
            target_host: document.getElementById('svc-host').value,
            target_port: parseInt(document.getElementById('svc-port').value),
            check_type: document.getElementById('svc-type').value,
            check_interval: parseInt(document.getElementById('svc-interval').value),
            timeout_ms: parseInt(document.getElementById('svc-timeout').value),
        };
        if (data.check_type === 'http' || data.check_type === 'https') {
            data.http_path = document.getElementById('svc-path').value;
            data.http_expected_status = parseInt(document.getElementById('svc-expected-status').value);
        }
        await apiPost('/api/services', data);
        bootstrap.Modal.getInstance(document.getElementById('serviceModal')).hide();
        loadServices();
    } catch (e) {
        alert('添加失败: ' + e.message);
    }
}

async function checkService(id) {
    try {
        const result = await apiPost(`/api/services/${id}/check`, {});
        const statusText = result.check_result.status === 'up' ? '正常 ✓' : '异常 ✗';
        alert(`检查完成: ${statusText}\n响应时间: ${result.check_result.response_time_ms || '-'}ms`);
        loadServices();
    } catch (e) {
        alert('检查失败: ' + e.message);
    }
}

async function checkAllServices() {
    const btn = document.getElementById('btn-check-all');
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner-border spinner-border-sm"></span>';
    try {
        const data = await apiGet('/api/services');
        for (const svc of data.data) {
            await apiPost(`/api/services/${svc.id}/check`, {});
        }
        loadServices();
    } catch (e) {
        alert('检查失败');
    } finally {
        btn.disabled = false;
        btn.innerHTML = '<i class="bi bi-arrow-repeat"></i> 检查全部';
    }
}

async function editService(id) {
    try {
        const s = await apiGet(`/api/services/${id}`);
        const form = `
            <div class="modal fade" id="editServiceModal" tabindex="-1"><div class="modal-dialog"><div class="modal-content">
                <div class="modal-header"><h5 class="modal-title">编辑服务</h5><button type="button" class="btn-close" data-bs-dismiss="modal"></button></div>
                <div class="modal-body">
                    <div class="mb-2"><label class="form-label">名称</label><input class="form-control" id="esvc-name" value="${escHtml(s.name)}"></div>
                    <div class="mb-2"><label class="form-label">目标主机</label><input class="form-control" id="esvc-host" value="${escHtml(s.target_host)}"></div>
                    <div class="mb-2"><label class="form-label">端口</label><input type="number" class="form-control" id="esvc-port" value="${s.target_port}"></div>
                    <div class="mb-2"><label class="form-label">检查间隔(秒)</label><input type="number" class="form-control" id="esvc-interval" value="${s.check_interval}"></div>
                    <div class="mb-2"><label class="form-label">超时(毫秒)</label><input type="number" class="form-control" id="esvc-timeout" value="${s.timeout_ms}"></div>
                    <div class="form-check"><input class="form-check-input" type="checkbox" id="esvc-enabled" ${s.is_enabled ? 'checked' : ''}><label class="form-check-label">启用监控</label></div>
                </div>
                <div class="modal-footer"><button class="btn btn-secondary" data-bs-dismiss="modal">取消</button><button class="btn btn-primary" onclick="updateService(${id})">保存</button></div>
            </div></div></div>`;
        const existing = document.getElementById('editServiceModal');
        if (existing) existing.remove();
        document.body.insertAdjacentHTML('beforeend', form);
        new bootstrap.Modal(document.getElementById('editServiceModal')).show();
    } catch (e) { alert('获取服务信息失败'); }
}

async function updateService(id) {
    try {
        await apiPut(`/api/services/${id}`, {
            name: document.getElementById('esvc-name').value,
            target_host: document.getElementById('esvc-host').value,
            target_port: parseInt(document.getElementById('esvc-port').value),
            check_interval: parseInt(document.getElementById('esvc-interval').value),
            timeout_ms: parseInt(document.getElementById('esvc-timeout').value),
            is_enabled: document.getElementById('esvc-enabled').checked,
        });
        bootstrap.Modal.getInstance(document.getElementById('editServiceModal')).hide();
        loadServices();
    } catch (e) { alert('更新失败: ' + e.message); }
}

async function deleteService(id, name) {
    if (!confirm(`确定要删除服务 "${name}" 吗？`)) return;
    try { await apiDelete(`/api/services/${id}`); loadServices(); } catch (e) { alert('删除失败: ' + e.message); }
}

function formatDateTime(iso) { if (!iso) return '-'; return new Date(iso).toLocaleString('zh-CN'); }
function escHtml(s) { if (!s) return ''; const d = document.createElement('div'); d.textContent = s; return d.innerHTML; }
