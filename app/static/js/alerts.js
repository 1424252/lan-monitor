/* 告警管理页面 */
let alertPage = 1;

document.addEventListener('DOMContentLoaded', () => {
    loadAlerts();
    loadRules();
    document.getElementById('btn-add-rule').addEventListener('click', showAddRuleModal);
    document.getElementById('alert-severity-filter').addEventListener('change', () => { alertPage = 1; loadAlerts(); });
    socket.on('new_alert', () => loadAlerts());
});

async function loadAlerts() {
    try {
        const severity = document.getElementById('alert-severity-filter').value;
        const data = await apiGet(`/api/alerts?page=${alertPage}&severity=${severity}&acknowledged=`);
        renderAlertTable(data.data);
        renderAlertPagination(data.pagination);
    } catch (e) { console.error('加载告警失败:', e); }
}

function renderAlertTable(alerts) {
    const tbody = document.querySelector('#alerts-table tbody');
    if (alerts.length === 0) {
        tbody.innerHTML = '<tr><td colspan="7" class="text-center text-muted">暂无告警</td></tr>';
        return;
    }
    tbody.innerHTML = alerts.map(a => `
        <tr class="${a.acknowledged ? '' : 'table-warning'}">
            <td><small>${formatDateTime(a.fired_at)}</small></td>
            <td><span class="badge bg-secondary">${a.alert_type}</span></td>
            <td>${escHtml(a.target_name || '-')}</td>
            <td>${escHtml(a.message)}</td>
            <td><span class="badge bg-${severityColor(a.severity)}">${severityLabel(a.severity)}</span></td>
            <td>${a.acknowledged ? '<span class="badge bg-success">已确认</span>' : '<span class="badge bg-warning">未确认</span>'}</td>
            <td>${a.acknowledged ? '-' : `<button class="btn btn-sm btn-outline-success" onclick="ackAlert(${a.id})">确认</button>`}</td>
        </tr>
    `).join('');
}

function renderAlertPagination(pg) {
    // Simple pagination for alerts
    const nav = document.querySelector('#alert-history-tab nav');
    if (!nav) return;
    if (pg.pages <= 1) return;
}

async function ackAlert(id) {
    try {
        await apiPut(`/api/alerts/${id}/acknowledge`, {});
        loadAlerts();
    } catch (e) { alert('确认失败: ' + e.message); }
}

async function loadRules() {
    try {
        const data = await apiGet('/api/alerts/rules');
        const container = document.getElementById('rules-container');
        if (data.data.length === 0) {
            container.innerHTML = '<div class="col-12 text-muted text-center py-3">暂无告警规则，点击上方按钮添加</div>';
            return;
        }
        container.innerHTML = data.data.map(r => `
            <div class="col-md-6 mb-3">
                <div class="card ${r.is_enabled ? '' : 'border-secondary opacity-75'}">
                    <div class="card-body">
                        <div class="d-flex justify-content-between align-items-center">
                            <h6 class="card-title mb-0">${escHtml(r.name)}</h6>
                            <span class="badge bg-${r.is_enabled ? 'success' : 'secondary'}">${r.is_enabled ? '启用' : '禁用'}</span>
                        </div>
                        <p class="card-text mt-2 mb-1">
                            <span class="badge bg-info me-1">${ruleTypeLabel(r.rule_type)}</span>
                            ${r.threshold_value ? `<span class="me-1">阈值: ${r.threshold_value}%</span>` : ''}
                            ${r.target_id ? `<span>目标ID: ${r.target_id}</span>` : '<span>全局</span>'}
                        </p>
                        <small class="text-muted">冷却: ${r.cooldown_minutes}分钟 | 通知: ${r.notify_email ? '邮件 ' : ''}${r.notify_webhook ? 'Webhook' : '无'}</small>
                        <div class="mt-2">
                            <button class="btn btn-sm btn-outline-warning" onclick="editRule(${r.id})"><i class="bi bi-pencil"></i></button>
                            <button class="btn btn-sm btn-outline-danger" onclick="deleteRule(${r.id}, '${escHtml(r.name)}')"><i class="bi bi-trash"></i></button>
                        </div>
                    </div>
                </div>
            </div>
        `).join('');
    } catch (e) { console.error('加载规则失败:', e); }
}

function showAddRuleModal() {
    const form = `
        <div class="modal fade" id="ruleModal" tabindex="-1"><div class="modal-dialog"><div class="modal-content">
            <div class="modal-header"><h5 class="modal-title">添加告警规则</h5><button type="button" class="btn-close" data-bs-dismiss="modal"></button></div>
            <div class="modal-body">
                <div class="mb-2"><label class="form-label">规则名称 *</label><input class="form-control" id="rule-name"></div>
                <div class="mb-2"><label class="form-label">规则类型 *</label><select class="form-select" id="rule-type"><option value="device_offline">设备离线</option><option value="service_down">服务异常</option><option value="cpu_high">CPU过高</option><option value="memory_high">内存过高</option><option value="disk_high">磁盘过高</option></select></div>
                <div class="mb-2"><label class="form-label">阈值</label><input type="number" class="form-control" id="rule-threshold" step="0.1" placeholder="如：90（% 或 数值）"></div>
                <div class="mb-2"><label class="form-label">目标ID（留空=全局）</label><input type="number" class="form-control" id="rule-target" placeholder="设备或服务ID"></div>
                <div class="mb-2"><label class="form-label">冷却时间(分钟)</label><input type="number" class="form-control" id="rule-cooldown" value="15"></div>
                <div class="form-check"><input class="form-check-input" type="checkbox" id="rule-email"><label class="form-check-label">邮件通知</label></div>
                <div class="form-check"><input class="form-check-input" type="checkbox" id="rule-webhook"><label class="form-check-label">Webhook通知</label></div>
            </div>
            <div class="modal-footer"><button class="btn btn-secondary" data-bs-dismiss="modal">取消</button><button class="btn btn-primary" onclick="addRule()">添加</button></div>
        </div></div></div>`;
    const existing = document.getElementById('ruleModal');
    if (existing) existing.remove();
    document.body.insertAdjacentHTML('beforeend', form);
    new bootstrap.Modal(document.getElementById('ruleModal')).show();
}

async function addRule() {
    try {
        const targetId = document.getElementById('rule-target').value;
        const threshold = document.getElementById('rule-threshold').value;
        await apiPost('/api/alerts/rules', {
            name: document.getElementById('rule-name').value,
            rule_type: document.getElementById('rule-type').value,
            target_id: targetId ? parseInt(targetId) : null,
            threshold_value: threshold ? parseFloat(threshold) : null,
            cooldown_minutes: parseInt(document.getElementById('rule-cooldown').value),
            notify_email: document.getElementById('rule-email').checked,
            notify_webhook: document.getElementById('rule-webhook').checked,
        });
        bootstrap.Modal.getInstance(document.getElementById('ruleModal')).hide();
        loadRules();
    } catch (e) { alert('添加失败: ' + e.message); }
}

async function editRule(id) {
    try {
        const r = await apiGet(`/api/alerts/rules`);
        const rule = r.data.find(x => x.id === id);
        if (!rule) return;
        const form = `
            <div class="modal fade" id="editRuleModal" tabindex="-1"><div class="modal-dialog"><div class="modal-content">
                <div class="modal-header"><h5 class="modal-title">编辑规则</h5><button type="button" class="btn-close" data-bs-dismiss="modal"></button></div>
                <div class="modal-body">
                    <div class="mb-2"><label class="form-label">名称</label><input class="form-control" id="erule-name" value="${escHtml(rule.name)}"></div>
                    <div class="mb-2"><label class="form-label">类型</label><select class="form-select" id="erule-type"><option value="device_offline" ${rule.rule_type==='device_offline'?'selected':''}>设备离线</option><option value="service_down" ${rule.rule_type==='service_down'?'selected':''}>服务异常</option><option value="cpu_high" ${rule.rule_type==='cpu_high'?'selected':''}>CPU过高</option><option value="memory_high" ${rule.rule_type==='memory_high'?'selected':''}>内存过高</option><option value="disk_high" ${rule.rule_type==='disk_high'?'selected':''}>磁盘过高</option></select></div>
                    <div class="mb-2"><label class="form-label">阈值</label><input type="number" class="form-control" id="erule-threshold" step="0.1" value="${rule.threshold_value||''}"></div>
                    <div class="mb-2"><label class="form-label">冷却(分钟)</label><input type="number" class="form-control" id="erule-cooldown" value="${rule.cooldown_minutes}"></div>
                    <div class="form-check"><input class="form-check-input" type="checkbox" id="erule-email" ${rule.notify_email?'checked':''}><label class="form-check-label">邮件通知</label></div>
                    <div class="form-check"><input class="form-check-input" type="checkbox" id="erule-webhook" ${rule.notify_webhook?'checked':''}><label class="form-check-label">Webhook通知</label></div>
                    <div class="form-check"><input class="form-check-input" type="checkbox" id="erule-enabled" ${rule.is_enabled?'checked':''}><label class="form-check-label">启用</label></div>
                </div>
                <div class="modal-footer"><button class="btn btn-secondary" data-bs-dismiss="modal">取消</button><button class="btn btn-primary" onclick="updateRule(${id})">保存</button></div>
            </div></div></div>`;
        const existing = document.getElementById('editRuleModal');
        if (existing) existing.remove();
        document.body.insertAdjacentHTML('beforeend', form);
        new bootstrap.Modal(document.getElementById('editRuleModal')).show();
    } catch (e) { alert('获取规则失败'); }
}

async function updateRule(id) {
    try {
        await apiPut(`/api/alerts/rules/${id}`, {
            name: document.getElementById('erule-name').value,
            rule_type: document.getElementById('erule-type').value,
            threshold_value: parseFloat(document.getElementById('erule-threshold').value) || null,
            cooldown_minutes: parseInt(document.getElementById('erule-cooldown').value),
            notify_email: document.getElementById('erule-email').checked,
            notify_webhook: document.getElementById('erule-webhook').checked,
            is_enabled: document.getElementById('erule-enabled').checked,
        });
        bootstrap.Modal.getInstance(document.getElementById('editRuleModal')).hide();
        loadRules();
    } catch (e) { alert('更新失败: ' + e.message); }
}

async function deleteRule(id, name) {
    if (!confirm(`确定要删除规则 "${name}" 吗？`)) return;
    try { await apiDelete(`/api/alerts/rules/${id}`); loadRules(); } catch (e) { alert('删除失败: ' + e.message); }
}

function severityColor(s) { return { info: 'info', warning: 'warning', critical: 'danger' }[s] || 'secondary'; }
function severityLabel(s) { return { info: '信息', warning: '警告', critical: '严重' }[s] || s; }
function ruleTypeLabel(t) { return { device_offline: '设备离线', service_down: '服务异常', cpu_high: 'CPU过高', memory_high: '内存过高', disk_high: '磁盘过高' }[t] || t; }
function formatDateTime(iso) { if (!iso) return '-'; return new Date(iso).toLocaleString('zh-CN'); }
function escHtml(s) { if (!s) return ''; const d = document.createElement('div'); d.textContent = s; return d.innerHTML; }
