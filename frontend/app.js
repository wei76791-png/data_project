'use strict';

// ===== CONFIG =====
const API_BASE = 'http://127.0.0.1:8000';

const DOMAINS = [
    { name: '医疗',  code: '01' },
    { name: '制造业', code: '02' },
    { name: '能源',  code: '03' },
    { name: '法律',  code: '04' },
    { name: '国际',  code: '05' },
    { name: '教育',  code: '06' },
    { name: '金融',  code: '07' },
    { name: '科技',  code: '08' },
    { name: '汽车',  code: '09' },
    { name: '体育',  code: '10' },
    { name: '游戏',  code: '11' },
];

// ===== APP STATE =====
const state = {
    currentDomain: null,   // domain_code string or null (all domains)
    keyword: '',
    dateFrom: '',
    dateTo: '',
    page: 1,
    limit: 50,
    total: 0,
    pages: 0,
    editingId: null,       // null = create mode, number = edit mode
    deleteTargetId: null,
    recordsCache: {},      // id → record object, for edit modal
};

// ===== API HELPERS =====
async function apiFetch(path, options = {}) {
    const url = API_BASE + path;
    const res = await fetch(url, {
        headers: { 'Content-Type': 'application/json' },
        ...options,
    });
    if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: res.statusText }));
        throw new Error(err.detail || `HTTP ${res.status}`);
    }
    if (res.status === 204) return null;
    return res.json();
}

// ===== TOAST =====
let toastTimer = null;
function showToast(msg, type = '') {
    const el = document.getElementById('toast');
    el.textContent = msg;
    el.className = 'toast show' + (type ? ' ' + type : '');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
        el.className = 'toast';
    }, 3000);
}

// ===== SIDEBAR =====
function renderSidebar(counts) {
    let total = 0;
    const countMap = {};
    counts.forEach(c => {
        countMap[c.domain_code] = c.count;
        total += c.count;
    });

    document.getElementById('totalCount').textContent = `共 ${total.toLocaleString()} 条`;

    const list = document.getElementById('domainList');
    list.innerHTML = '';

    // "All" entry
    const allLi = createDomainItem('全部', '', total, state.currentDomain === null);
    allLi.addEventListener('click', () => selectDomain(null));
    list.appendChild(allLi);

    DOMAINS.forEach(d => {
        const count = countMap[d.code] || 0;
        const li = createDomainItem(d.name, d.code, count, state.currentDomain === d.code);
        li.addEventListener('click', () => selectDomain(d.code));
        list.appendChild(li);
    });
}

function createDomainItem(name, code, count, active) {
    const li = document.createElement('li');
    li.className = 'domain-item' + (active ? ' active' : '');
    li.dataset.code = code;
    li.innerHTML = `
        <span class="domain-name">${escHtml(name)}</span>
        <span class="domain-count">${count.toLocaleString()}</span>
    `;
    return li;
}

async function refreshSidebar() {
    try {
        const data = await apiFetch('/domains/counts');
        renderSidebar(data.counts);
    } catch (e) {
        console.warn('Sidebar refresh failed:', e.message);
    }
}

function selectDomain(code) {
    state.currentDomain = code || null;
    state.page = 1;
    updateFilterBar();
    loadRecords();
    refreshSidebar();
}

// ===== FILTER BAR =====
function updateFilterBar() {
    const bar = document.getElementById('filterBar');
    const parts = [];

    if (state.currentDomain) {
        const d = DOMAINS.find(x => x.code === state.currentDomain);
        const name = d ? d.name : state.currentDomain;
        parts.push(`<span class="filter-tag">当前域: ${escHtml(name)}<button onclick="selectDomain(null)" title="清除">×</button></span>`);
    }
    if (state.keyword) {
        parts.push(`<span class="filter-tag">关键词: ${escHtml(state.keyword)}<button onclick="clearKeyword()" title="清除">×</button></span>`);
    }
    if (state.dateFrom || state.dateTo) {
        parts.push(`<span class="filter-tag">日期: ${state.dateFrom || '?'} ~ ${state.dateTo || '?'}<button onclick="clearDates()" title="清除">×</button></span>`);
    }
    bar.innerHTML = parts.join('');
}

function clearKeyword() {
    state.keyword = '';
    document.getElementById('searchKeyword').value = '';
    state.page = 1;
    updateFilterBar();
    loadRecords();
}

function clearDates() {
    state.dateFrom = '';
    state.dateTo = '';
    document.getElementById('dateFrom').value = '';
    document.getElementById('dateTo').value = '';
    state.page = 1;
    updateFilterBar();
    loadRecords();
}

// ===== TABLE =====
async function loadRecords() {
    const params = new URLSearchParams();
    if (state.currentDomain) params.set('domain', state.currentDomain);
    if (state.keyword)       params.set('keyword', state.keyword);
    if (state.dateFrom)      params.set('date_from', state.dateFrom);
    if (state.dateTo)        params.set('date_to', state.dateTo);
    params.set('page', state.page);
    params.set('limit', state.limit);

    const tbody = document.getElementById('tableBody');
    const emptyEl = document.getElementById('emptyState');
    const loadingEl = document.getElementById('loadingState');

    tbody.style.display = 'none';
    emptyEl.style.display = 'none';
    loadingEl.style.display = 'block';

    try {
        const data = await apiFetch('/records?' + params.toString());
        state.total = data.total;
        state.pages = data.pages;

        // Build cache
        state.recordsCache = {};
        data.data.forEach(r => { state.recordsCache[r.id] = r; });

        renderTable(data.data);
        renderPagination();
    } catch (e) {
        showToast('加载数据失败: ' + e.message, 'error');
    } finally {
        loadingEl.style.display = 'none';
    }
}

function renderTable(records) {
    const tbody = document.getElementById('tableBody');
    const emptyEl = document.getElementById('emptyState');

    if (records.length === 0) {
        tbody.innerHTML = '';
        tbody.style.display = '';
        emptyEl.style.display = 'block';
        return;
    }

    emptyEl.style.display = 'none';
    tbody.style.display = '';
    tbody.innerHTML = records.map(r => `
        <tr>
            <td class="id-cell" title="${r.id}">${r.id}</td>
            <td><span class="domain-badge">${escHtml(r.domain || '')}</span></td>
            <td title="${escHtml(r.en || '')}">${escHtml(r.en || '')}</td>
            <td class="ar-cell" title="${escHtml(r.ar || '')}">${escHtml(r.ar || '')}</td>
            <td title="${escHtml(r.es || '')}">${escHtml(r.es || '')}</td>
            <td title="${escHtml(r.ja || '')}">${escHtml(r.ja || '')}</td>
            <td title="${escHtml(r.zh || '')}">${escHtml(r.zh || '')}</td>
            <td>${r.date || ''}</td>
            <td>
                <button class="btn-icon" onclick="openEditModal(${r.id})" title="编辑">✏️</button>
                <button class="btn-icon" onclick="openDeleteConfirm(${r.id})" title="删除">🗑️</button>
            </td>
        </tr>
    `).join('');
}

function renderPagination() {
    document.getElementById('btnPrev').disabled = state.page <= 1;
    document.getElementById('btnNext').disabled = state.page >= state.pages;
    document.getElementById('pageInfo').textContent =
        `第 ${state.page} 页 / 共 ${Math.max(state.pages, 1)} 页`;
    document.getElementById('totalInfo').textContent =
        `共 ${state.total.toLocaleString()} 条记录`;
}

// ===== MODAL: ADD =====
function openAddModal() {
    state.editingId = null;
    document.getElementById('modalTitle').textContent = '新增记录';
    document.getElementById('formRecordId').value = '';
    document.getElementById('formDomain').value = '';
    document.getElementById('formDomain').disabled = false;
    document.getElementById('domainNote').style.display = 'none';
    document.getElementById('formEn').value = '';
    document.getElementById('formAr').value = '';
    document.getElementById('formEs').value = '';
    document.getElementById('formJa').value = '';
    document.getElementById('formZh').value = '';
    document.getElementById('formDate').value = todayStr();
    document.getElementById('modalError').style.display = 'none';
    document.getElementById('modalOverlay').classList.add('open');
    document.getElementById('formDomain').focus();
}

// ===== MODAL: EDIT =====
function openEditModal(recordId) {
    const record = state.recordsCache[recordId];
    if (!record) { showToast('找不到该记录', 'error'); return; }

    state.editingId = recordId;
    document.getElementById('modalTitle').textContent = '编辑记录';
    document.getElementById('formRecordId').value = recordId;
    document.getElementById('formDomain').value = record.domain || '';
    document.getElementById('formDomain').disabled = true;
    document.getElementById('domainNote').style.display = 'block';
    document.getElementById('formEn').value = record.en || '';
    document.getElementById('formAr').value = record.ar || '';
    document.getElementById('formEs').value = record.es || '';
    document.getElementById('formJa').value = record.ja || '';
    document.getElementById('formZh').value = record.zh || '';
    document.getElementById('formDate').value = record.date || '';
    document.getElementById('modalError').style.display = 'none';
    document.getElementById('modalOverlay').classList.add('open');
    document.getElementById('formEn').focus();
}

// ===== SAVE =====
async function saveRecord() {
    const isEdit = state.editingId !== null;
    const domain = document.getElementById('formDomain').value;

    if (!isEdit && !domain) {
        showModalError('请选择领域');
        return;
    }

    const payload = {
        en:   document.getElementById('formEn').value.trim() || null,
        ar:   document.getElementById('formAr').value.trim() || null,
        es:   document.getElementById('formEs').value.trim() || null,
        ja:   document.getElementById('formJa').value.trim() || null,
        zh:   document.getElementById('formZh').value.trim() || null,
        date: document.getElementById('formDate').value || null,
    };

    if (!isEdit) payload.domain = domain;

    const saveBtn = document.getElementById('btnSave');
    saveBtn.disabled = true;

    try {
        if (isEdit) {
            await apiFetch(`/records/${state.editingId}`, {
                method: 'PUT',
                body: JSON.stringify(payload),
            });
            showToast('记录已更新', 'success');
        } else {
            await apiFetch('/records', {
                method: 'POST',
                body: JSON.stringify(payload),
            });
            showToast('记录已新增', 'success');
        }
        closeModal();
        await Promise.all([loadRecords(), refreshSidebar()]);
    } catch (e) {
        showModalError('保存失败: ' + e.message);
    } finally {
        saveBtn.disabled = false;
    }
}

// ===== DELETE =====
function openDeleteConfirm(recordId) {
    state.deleteTargetId = recordId;
    document.getElementById('confirmMessage').textContent =
        `确定要删除记录 ID ${recordId} 吗？此操作不可撤销。`;
    document.getElementById('confirmOverlay').classList.add('open');
}

async function confirmDelete() {
    const id = state.deleteTargetId;
    document.getElementById('btnConfirmDelete').disabled = true;
    try {
        await apiFetch(`/records/${id}`, { method: 'DELETE' });
        document.getElementById('confirmOverlay').classList.remove('open');
        state.deleteTargetId = null;
        showToast('记录已删除', 'success');

        // If we deleted the last item on the current page, go back one page
        if (state.page > 1 && state.total - 1 <= (state.page - 1) * state.limit) {
            state.page--;
        }
        await Promise.all([loadRecords(), refreshSidebar()]);
    } catch (e) {
        showToast('删除失败: ' + e.message, 'error');
    } finally {
        document.getElementById('btnConfirmDelete').disabled = false;
    }
}

// ===== MODAL HELPERS =====
function closeModal() {
    document.getElementById('modalOverlay').classList.remove('open');
    document.getElementById('formDomain').disabled = false;
}

function showModalError(msg) {
    const el = document.getElementById('modalError');
    el.textContent = msg;
    el.style.display = 'block';
}

// ===== UTILITIES =====
function escHtml(str) {
    return String(str)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

function todayStr() {
    return new Date().toISOString().split('T')[0];
}

// ===== EVENT WIRING =====
document.addEventListener('DOMContentLoaded', () => {

    // Search
    document.getElementById('btnSearch').addEventListener('click', () => {
        state.keyword  = document.getElementById('searchKeyword').value.trim();
        state.dateFrom = document.getElementById('dateFrom').value;
        state.dateTo   = document.getElementById('dateTo').value;
        state.page = 1;
        updateFilterBar();
        loadRecords();
        refreshSidebar();
    });

    document.getElementById('searchKeyword').addEventListener('keydown', e => {
        if (e.key === 'Enter') document.getElementById('btnSearch').click();
    });

    // Reset
    document.getElementById('btnReset').addEventListener('click', () => {
        state.keyword = '';
        state.dateFrom = '';
        state.dateTo = '';
        state.currentDomain = null;
        state.page = 1;
        document.getElementById('searchKeyword').value = '';
        document.getElementById('dateFrom').value = '';
        document.getElementById('dateTo').value = '';
        updateFilterBar();
        loadRecords();
        refreshSidebar();
    });

    // Pagination
    document.getElementById('btnPrev').addEventListener('click', () => {
        if (state.page > 1) { state.page--; loadRecords(); }
    });
    document.getElementById('btnNext').addEventListener('click', () => {
        if (state.page < state.pages) { state.page++; loadRecords(); }
    });

    // Add / modal
    document.getElementById('btnAdd').addEventListener('click', openAddModal);
    document.getElementById('btnSave').addEventListener('click', saveRecord);
    document.getElementById('btnCancel').addEventListener('click', closeModal);
    document.getElementById('btnModalClose').addEventListener('click', closeModal);
    document.getElementById('modalOverlay').addEventListener('click', e => {
        if (e.target === document.getElementById('modalOverlay')) closeModal();
    });

    // Delete confirm
    document.getElementById('btnConfirmDelete').addEventListener('click', confirmDelete);
    document.getElementById('btnConfirmCancel').addEventListener('click', () => {
        document.getElementById('confirmOverlay').classList.remove('open');
        state.deleteTargetId = null;
    });

    // Initial data load
    refreshSidebar();
    loadRecords();
});
