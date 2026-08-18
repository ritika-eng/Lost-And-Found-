/* ═══════════════════════════════════════
   CampusFind - Frontend App Logic
   Connects to Flask REST API
═══════════════════════════════════════ */

const API = '';  // same origin
let TOKEN = localStorage.getItem('cf_token');
let CURRENT_USER = JSON.parse(localStorage.getItem('cf_user') || 'null');
let dashFilterStatus = 'all';

// ─── API HELPER ───
async function api(method, path, body = null) {
  const opts = {
    method,
    headers: { 'Content-Type': 'application/json' }
  };
  if (TOKEN) opts.headers['Authorization'] = 'Bearer ' + TOKEN;
  if (body) opts.body = JSON.stringify(body);
  const res = await fetch(API + path, opts);
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || 'Request failed');
  return data;
}

// ─── AUTH ───
async function login() {
  const email = document.getElementById('login-email').value.trim();
  const password = document.getElementById('login-password').value;
  const errEl = document.getElementById('login-error');
  errEl.style.display = 'none';
  if (!email || !password) { showErr(errEl, 'Please enter email and password'); return; }
  try {
    const data = await api('POST', '/api/login', { email, password });
    TOKEN = data.token;
    CURRENT_USER = data.user;
    localStorage.setItem('cf_token', TOKEN);
    localStorage.setItem('cf_user', JSON.stringify(CURRENT_USER));
    initApp();
  } catch (e) { showErr(errEl, e.message); }
}

async function register() {
  const name = document.getElementById('reg-name').value.trim();
  const email = document.getElementById('reg-email').value.trim();
  const department = document.getElementById('reg-dept').value.trim();
  const password = document.getElementById('reg-password').value;
  const errEl = document.getElementById('reg-error');
  errEl.style.display = 'none';
  if (!name || !email || !password) { showErr(errEl, 'Please fill all required fields'); return; }
  if (password.length < 6) { showErr(errEl, 'Password must be at least 6 characters'); return; }
  try {
    await api('POST', '/api/register', { name, email, password, department });
    document.getElementById('login-email').value = email;
    showLogin();
    alert('✅ Account created! Please sign in.');
  } catch (e) { showErr(errEl, e.message); }
}

function logout() {
  TOKEN = null; CURRENT_USER = null;
  localStorage.removeItem('cf_token');
  localStorage.removeItem('cf_user');
  document.getElementById('app-screen').style.display = 'none';
  document.getElementById('auth-screen').style.display = 'flex';
}

function showLogin() {
  document.getElementById('login-form').style.display = 'block';
  document.getElementById('register-form').style.display = 'none';
}
function showRegister() {
  document.getElementById('login-form').style.display = 'none';
  document.getElementById('register-form').style.display = 'block';
}
function showErr(el, msg) { el.textContent = msg; el.style.display = 'block'; }

// ─── INIT APP ───
function initApp() {
  document.getElementById('auth-screen').style.display = 'none';
  document.getElementById('app-screen').style.display = 'flex';

  // Set user info in sidebar
  const initials = CURRENT_USER.name.split(' ').map(w => w[0]).join('').toUpperCase().slice(0,2);
  document.getElementById('user-avatar').textContent = initials;
  document.getElementById('user-name').textContent = CURRENT_USER.name;
  document.getElementById('user-role').textContent = (CURRENT_USER.role === 'admin' ? '👑 Admin' : '🎓 Student') + ' · ' + (CURRENT_USER.department || '');

  // Show admin nav items
  if (CURRENT_USER.role === 'admin') {
    document.querySelectorAll('.admin-only').forEach(el => el.style.display = '');
  }

  loadStats();
  loadDashboard();
  loadAlertCount();
}

// ─── PAGE NAVIGATION ───
const pageTitles = {
  dashboard: 'Dashboard', browse: 'Browse Items', report: 'Report Item',
  'my-items': 'My Items', alerts: 'Notifications', admin: 'Storage Desk — Admin', users: 'Manage Users'
};

function showPage(id) {
  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
  const page = document.getElementById('page-' + id);
  if (page) page.classList.add('active');
  const navItems = document.querySelectorAll('.nav-item');
  const navOrder = ['dashboard','browse','report','my-items','alerts','admin','users'];
  const idx = navOrder.indexOf(id);
  if (idx >= 0 && navItems[idx]) navItems[idx].classList.add('active');
  document.getElementById('page-title').textContent = pageTitles[id] || '';

  if (id === 'browse') loadBrowse();
  if (id === 'my-items') loadMyItems();
  if (id === 'alerts') loadAlerts();
  if (id === 'admin') loadAdminItems();
  if (id === 'users') loadUsers();
}

// ─── STATS ───
async function loadStats() {
  try {
    const s = await api('GET', '/api/stats');
    document.getElementById('stat-total').textContent = s.total;
    document.getElementById('stat-lost').textContent = s.lost;
    document.getElementById('stat-found').textContent = s.found;
    document.getElementById('stat-claimed').textContent = s.claimed;
  } catch(e) {}
}

// ─── DASHBOARD ───
async function loadDashboard(status = dashFilterStatus) {
  dashFilterStatus = status;
  const grid = document.getElementById('dash-grid');
  grid.innerHTML = '<div class="loading">Loading items…</div>';
  try {
    const q = document.getElementById('search-input').value.trim();
    let url = '/api/items?';
    if (status !== 'all') url += `status=${status}&`;
    if (q) url += `q=${encodeURIComponent(q)}&`;
    const items = await api('GET', url);
    renderGrid('dash-grid', items);
  } catch(e) { grid.innerHTML = '<div class="loading">Failed to load items.</div>'; }
}

function dashFilter(status, el) {
  document.querySelectorAll('.pill').forEach(p => p.classList.remove('active'));
  el.classList.add('active');
  loadDashboard(status);
}

function handleSearch() {
  const activePage = document.querySelector('.page.active');
  if (!activePage) return;
  if (activePage.id === 'page-dashboard') loadDashboard(dashFilterStatus);
  if (activePage.id === 'page-browse') loadBrowse();
}

// ─── BROWSE ───
async function loadBrowse() {
  const grid = document.getElementById('browse-grid');
  grid.innerHTML = '<div class="loading">Loading…</div>';
  try {
    const cat = document.getElementById('cat-filter').value;
    const q = document.getElementById('search-input').value.trim();
    let url = '/api/items?';
    if (cat !== 'all') url += `category=${cat}&`;
    if (q) url += `q=${encodeURIComponent(q)}&`;
    const items = await api('GET', url);
    renderGrid('browse-grid', items);
  } catch(e) { grid.innerHTML = '<div class="loading">Failed to load.</div>'; }
}

// ─── RENDER ITEMS GRID ───
const bgColors = { Electronics:'#E6F1FB', Accessories:'#FAEEDA', Bag:'#E1F5EE', ID:'#FBEAF0', Other:'#EEEDFE' };

function renderGrid(containerId, items) {
  const grid = document.getElementById(containerId);
  if (!items.length) {
    grid.innerHTML = '<div class="no-items">No items found.</div>'; return;
  }
  grid.innerHTML = items.map(item => {
    const bg = bgColors[item.category] || '#f5f4f0';
    const date = item.created_at ? new Date(item.created_at).toLocaleDateString() : '';
    return `
      <div class="item-card" onclick="openModal(${item.id})">
        <div class="item-emoji" style="background:${bg}">${item.emoji || '📦'}</div>
        <div class="item-body">
          <div class="item-name">${esc(item.name)}</div>
          <div class="item-loc">📍 ${esc(item.location)}</div>
          <div class="item-time">🕐 ${date}</div>
          <div class="status-tag tag-${item.status}">${item.status.toUpperCase()}</div>
        </div>
      </div>`;
  }).join('');
}

// ─── REPORT FORM ───
function setType(type) {
  document.getElementById('item-type').value = type;
  document.getElementById('btn-lost').classList.toggle('active', type === 'lost');
  document.getElementById('btn-found').classList.toggle('active', type === 'found');
}

async function submitReport() {
  const name = document.getElementById('item-name').value.trim();
  const location = document.getElementById('item-location').value.trim();
  const errEl = document.getElementById('report-error');
  errEl.style.display = 'none';
  if (!name || !location) { showErr(errEl, 'Item name and location are required'); return; }
  const body = {
    name, location,
    category: document.getElementById('item-category').value,
    description: document.getElementById('item-desc').value.trim(),
    contact: document.getElementById('item-contact').value.trim(),
    status: document.getElementById('item-type').value
  };
  try {
    await api('POST', '/api/items', body);
    ['item-name','item-location','item-desc','item-contact'].forEach(id => document.getElementById(id).value = '');
    const ok = document.getElementById('report-success');
    ok.style.display = 'block';
    setTimeout(() => ok.style.display = 'none', 5000);
    loadStats();
    loadDashboard();
  } catch(e) { showErr(errEl, e.message); }
}

// ─── MY ITEMS ───
async function loadMyItems() {
  const grid = document.getElementById('my-items-grid');
  grid.innerHTML = '<div class="loading">Loading…</div>';
  try {
    const items = await api('GET', '/api/my-items');
    renderGrid('my-items-grid', items);
  } catch(e) { grid.innerHTML = '<div class="loading">Please log in to see your items.</div>'; }
}

// ─── ALERTS ───
async function loadAlerts() {
  const list = document.getElementById('alerts-list');
  list.innerHTML = '<div class="loading">Loading…</div>';
  try {
    const alerts = await api('GET', '/api/alerts');
    if (!alerts.length) { list.innerHTML = '<div class="loading">No notifications yet.</div>'; return; }
    list.innerHTML = alerts.map(a => `
      <div class="alert-card ${a.type} ${a.read ? 'read-item' : 'unread'}" onclick="markAlertRead(${a.id}, this)">
        <div class="alert-title">${esc(a.title)}</div>
        <div class="alert-body">${esc(a.body)}</div>
        <div class="alert-time">${new Date(a.created_at).toLocaleString()}</div>
      </div>`).join('');
    updateAlertCount(alerts.filter(a => !a.read).length);
  } catch(e) { list.innerHTML = '<div class="loading">Failed to load alerts.</div>'; }
}

async function loadAlertCount() {
  try {
    const alerts = await api('GET', '/api/alerts');
    updateAlertCount(alerts.filter(a => !a.read).length);
  } catch(e) {}
}

function updateAlertCount(n) {
  const el = document.getElementById('alert-count');
  el.textContent = n > 0 ? n : '';
}

async function markAlertRead(id, el) {
  try {
    await api('PUT', `/api/alerts/${id}/read`);
    el.classList.remove('unread'); el.classList.add('read-item');
    loadAlertCount();
  } catch(e) {}
}

async function markAllRead() {
  try {
    await api('PUT', '/api/alerts/read-all');
    loadAlerts();
  } catch(e) {}
}

// ─── ITEM MODAL ───
async function openModal(id) {
  document.getElementById('modal-overlay').style.display = 'flex';
  document.getElementById('modal-content').innerHTML = '<div style="text-align:center;padding:20px;color:#aaa;">Loading…</div>';
  try {
    const item = await api('GET', `/api/items/${id}`);
    const bg = bgColors[item.category] || '#f5f4f0';
    const isOwner = CURRENT_USER && item.reported_by === CURRENT_USER.id;
    document.getElementById('modal-content').innerHTML = `
      <div class="modal-emoji-box" style="background:${bg}">${item.emoji || '📦'}</div>
      <div class="modal-name">${esc(item.name)}</div>
      <span class="status-tag tag-${item.status}" style="margin-bottom:14px;display:inline-flex;">${item.status.toUpperCase()}</span>
      <div class="modal-row"><span class="modal-label">📍 Location</span>${esc(item.location)}</div>
      <div class="modal-row"><span class="modal-label">🗂️ Category</span>${esc(item.category)}</div>
      <div class="modal-row"><span class="modal-label">📝 Description</span>${esc(item.description || 'No description.')}</div>
      <div class="modal-row"><span class="modal-label">👤 Reported by</span>${esc(item.reporter_name || 'Unknown')}</div>
      <div class="modal-row"><span class="modal-label">📧 Contact</span>${esc(item.contact || 'N/A')}</div>
      <div class="modal-row"><span class="modal-label">🕐 Date</span>${new Date(item.created_at).toLocaleString()}</div>
      ${item.status !== 'claimed' && !isOwner
        ? `<button class="modal-claim-btn" onclick="claimItem(${item.id})">🙋 Claim This Item</button>`
        : item.status === 'claimed'
        ? '<div class="modal-claimed-msg">✅ This item has been claimed</div>'
        : '<div class="modal-claimed-msg" style="color:#888;">This is your reported item</div>'
      }`;
  } catch(e) {
    document.getElementById('modal-content').innerHTML = '<div style="color:#A32D2D;padding:20px;">Failed to load item details.</div>';
  }
}

async function claimItem(id) {
  try {
    await api('POST', '/api/claims', { item_id: id, message: 'I believe this is mine.' });
    alert('✅ Claim submitted! The reporter will be notified.');
    closeModal();
    loadAlertCount();
  } catch(e) { alert('Error: ' + e.message); }
}

function closeModal() {
  document.getElementById('modal-overlay').style.display = 'none';
}

// ─── ADMIN ───
async function loadAdminItems() {
  const tbody = document.getElementById('admin-tbody');
  try {
    const items = await api('GET', '/api/admin/items');
    if (!items.length) { tbody.innerHTML = '<tr><td colspan="7" style="text-align:center;color:#aaa;padding:24px;">No items yet.</td></tr>'; return; }
    tbody.innerHTML = items.map(item => `
      <tr>
        <td>${item.emoji} ${esc(item.name)}</td>
        <td>${esc(item.category)}</td>
        <td>${esc(item.location)}</td>
        <td>${esc(item.reporter_name || 'N/A')}</td>
        <td>${new Date(item.created_at).toLocaleDateString()}</td>
        <td><span class="status-tag tag-${item.status}">${item.status.toUpperCase()}</span></td>
        <td>
          ${item.status === 'lost' ? `<button class="admin-action-btn btn-verify" onclick="adminStatus(${item.id},'found')">Mark Found</button>` : ''}
          ${item.status === 'found' ? `<button class="admin-action-btn btn-claim" onclick="adminStatus(${item.id},'claimed')">Mark Claimed</button>` : ''}
          ${item.status === 'claimed' ? `<button class="admin-action-btn btn-done" disabled>Done ✓</button>` : ''}
          ${item.status !== 'lost' ? `<button class="admin-action-btn btn-mark-lost" onclick="adminStatus(${item.id},'lost')">Reopen</button>` : ''}
        </td>
      </tr>`).join('');
  } catch(e) { tbody.innerHTML = '<tr><td colspan="7" style="color:#A32D2D;padding:16px;">Access denied or failed to load.</td></tr>'; }
}

async function adminStatus(id, status) {
  try {
    await api('PUT', `/api/admin/items/${id}/status`, { status });
    loadAdminItems();
    loadStats();
  } catch(e) { alert('Error: ' + e.message); }
}

async function loadUsers() {
  try {
    const users = await api('GET', '/api/admin/users');
    document.getElementById('users-tbody').innerHTML = users.map(u => `
      <tr>
        <td>${esc(u.name)}</td><td>${esc(u.email)}</td>
        <td><span class="status-tag ${u.role==='admin'?'tag-claimed':'tag-found'}">${u.role.toUpperCase()}</span></td>
        <td>${esc(u.department || '—')}</td>
        <td>${new Date(u.created_at).toLocaleDateString()}</td>
      </tr>`).join('');
  } catch(e) {}
}

// ─── UTILS ───
function esc(str) {
  if (!str) return '';
  return String(str).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
}

// ─── AUTO LOGIN IF TOKEN EXISTS ───
if (TOKEN && CURRENT_USER) {
  document.getElementById('auth-screen').style.display = 'none';
  initApp();
} else {
  document.getElementById('auth-screen').style.display = 'flex';
  document.getElementById('app-screen').style.display = 'none';
}
