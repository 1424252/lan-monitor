/* 操作日志页面 */
let logPage = 1;

document.addEventListener('DOMContentLoaded', () => {
    loadLogs();
    document.getElementById('log-level-filter').addEventListener('change', () => { logPage = 1; loadLogs(); });
    document.getElementById('log-category-filter').addEventListener('change', () => { logPage = 1; loadLogs(); });
    document.getElementById('btn-export-csv').addEventListener('click', exportCSV);
});

async function loadLogs() {
    try {
        const level = document.getElementById('log-level-filter').value;
        const category = document.getElementById('log-category-filter').value;
        let url = `/api/logs?page=${logPage}`;
        if (level) url += `&level=${level}`;
        if (category) url += `&category=${category}`;

        const data = await apiGet(url);
        renderLogTable(data.data);
        renderPagination(data.pagination);
    } catch (e) { console.error('加载日志失败:', e); }
}

function renderLogTable(logs) {
    const tbody = document.querySelector('#logs-table tbody');
    if (logs.length === 0) {
        tbody.innerHTML = '<tr><td colspan="4" class="text-center text-muted">暂无日志</td></tr>';
        return;
    }
    tbody.innerHTML = logs.map(l => `
        <tr>
            <td><small>${formatDateTime(l.created_at)}</small></td>
            <td><span class="badge bg-${levelColor(l.log_level)}">${l.log_level}</span></td>
            <td><span class="badge bg-secondary">${l.category}</span></td>
            <td>${escHtml(l.message)}</td>
        </tr>
    `).join('');
}

function renderPagination(pg) {
    const nav = document.getElementById('logs-pagination');
    if (pg.pages <= 1) { nav.innerHTML = ''; return; }
    let html = '';
    for (let i = 1; i <= Math.min(pg.pages, 20); i++) {
        html += `<li class="page-item ${i === pg.page ? 'active' : ''}"><a class="page-link" href="#" onclick="goLogPage(${i})">${i}</a></li>`;
    }
    nav.innerHTML = html;
}

function goLogPage(page) { logPage = page; loadLogs(); }

function exportCSV() {
    const level = document.getElementById('log-level-filter').value;
    const category = document.getElementById('log-category-filter').value;
    let url = `/api/logs?export=csv`;
    if (level) url += `&level=${level}`;
    if (category) url += `&category=${category}`;
    window.open(url, '_blank');
}

function levelColor(l) { return { INFO: 'info', WARNING: 'warning', ERROR: 'danger', DEBUG: 'secondary' }[l] || 'secondary'; }
function formatDateTime(iso) { if (!iso) return '-'; return new Date(iso).toLocaleString('zh-CN'); }
function escHtml(s) { if (!s) return ''; const d = document.createElement('div'); d.textContent = s; return d.innerHTML; }
