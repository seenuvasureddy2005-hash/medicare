/* ============================================================================
   MediCare – Shared API Client, CSRF Handler, Toasts, Modals & Formatters
   ============================================================================ */

const MediCare = (() => {
  function getCsrfToken() {
    const meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? meta.getAttribute('content') : '';
  }

  function showLoader() {
    const el = document.getElementById('global-loader');
    if (el) el.classList.add('active');
  }

  function hideLoader() {
    const el = document.getElementById('global-loader');
    if (el) el.classList.remove('active');
  }

  function toast(message, type = 'info', duration = 3800) {
    let container = document.getElementById('toast-container');
    if (!container) {
      container = document.createElement('div');
      container.id = 'toast-container';
      container.className = 'toast-container';
      document.body.appendChild(container);
    }
    const el = document.createElement('div');
    el.className = `toast ${type}`;
    el.innerHTML = `<span>${escapeHtml(message)}</span>`;
    container.appendChild(el);
    setTimeout(() => {
      el.style.opacity = '0';
      el.style.transform = 'translateX(20px)';
      setTimeout(() => el.remove(), 220);
    }, duration);
  }

  async function api(url, options = {}) {
    const method = (options.method || 'GET').toUpperCase();
    const headers = Object.assign(
      { Accept: 'application/json' },
      options.headers || {}
    );
    if (options.body && !(options.body instanceof FormData)) {
      headers['Content-Type'] = 'application/json';
    }
    if (['POST', 'PUT', 'PATCH', 'DELETE'].includes(method)) {
      const token = getCsrfToken();
      if (token) headers['X-CSRFToken'] = token;
    }

    const useLoader = options.loader !== false;
    if (useLoader) showLoader();

    try {
      const res = await fetch(url, {
        method,
        headers,
        credentials: 'same-origin',
        body: options.body && !(options.body instanceof FormData)
          ? JSON.stringify(options.body)
          : options.body,
      });

      const contentType = res.headers.get('content-type') || '';
      const data = contentType.includes('application/json') ? await res.json() : {};

      if (res.status === 401 && !url.includes('/api/auth/login')) {
        toast('Your session has expired. Redirecting to login...', 'warning');
        setTimeout(() => {
          window.location.href = `/login?next=${encodeURIComponent(window.location.pathname)}`;
        }, 900);
        throw new Error(data.error || 'Authentication required.');
      }

      if (!res.ok || data.success === false) {
        throw new Error(data.error || `Request failed (${res.status})`);
      }
      return data;
    } finally {
      if (useLoader) hideLoader();
    }
  }

  function escapeHtml(str) {
    if (str === null || str === undefined) return '';
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function formatCurrency(val) {
    const num = Number(val || 0);
    return `₹${num.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  }

  function formatDate(iso) {
    if (!iso) return '—';
    const d = new Date(iso.includes('T') ? iso : `${iso}T00:00:00`);
    if (isNaN(d)) return iso;
    return d.toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' });
  }

  function statusBadge(status) {
    const s = String(status || '').toLowerCase();
    let cls = 'badge-role';
    if (s === 'pending' || s === 'unpaid') cls = 'badge-pending';
    else if (s === 'confirmed' || s.startsWith('partially')) cls = 'badge-confirmed';
    else if (s === 'completed' || s === 'paid' || s === 'active') cls = 'badge-completed';
    else if (s === 'cancelled' || s === 'rejected' || s === 'inactive') cls = 'badge-cancelled';
    return `<span class="badge ${cls}">${escapeHtml(status)}</span>`;
  }

  function initials(name) {
    const parts = String(name || 'MC').replace(/^Dr\.\s*/i, '').trim().split(/\s+/);
    return ((parts[0]?.[0] || '') + (parts[1]?.[0] || parts[0]?.[1] || '')).toUpperCase();
  }

  function openModal(id) {
    const el = document.getElementById(id);
    if (el) el.classList.add('open');
  }

  function closeModal(id) {
    const el = document.getElementById(id);
    if (el) el.classList.remove('open');
  }

  function confirmDialog(title, message) {
    return new Promise((resolve) => {
      const backdrop = document.getElementById('confirm-modal');
      if (!backdrop) {
        resolve(window.confirm(message));
        return;
      }
      document.getElementById('confirm-title').textContent = title;
      document.getElementById('confirm-message').textContent = message;
      backdrop.classList.add('open');

      const okBtn = document.getElementById('confirm-ok-btn');
      const cancelBtn = document.getElementById('confirm-cancel-btn');

      const cleanup = (result) => {
        backdrop.classList.remove('open');
        okBtn.removeEventListener('click', onOk);
        cancelBtn.removeEventListener('click', onCancel);
        resolve(result);
      };
      const onOk = () => cleanup(true);
      const onCancel = () => cleanup(false);

      okBtn.addEventListener('click', onOk);
      cancelBtn.addEventListener('click', onCancel);
    });
  }

  async function logout() {
    try {
      await api('/api/auth/logout', { method: 'POST' });
    } catch (_) {
      // Fall through to redirect
    }
    window.location.href = '/';
  }

  function bindGlobalChrome() {
    // Modal close buttons
    document.querySelectorAll('[data-close-modal]').forEach((btn) => {
      btn.addEventListener('click', () => closeModal(btn.getAttribute('data-close-modal')));
    });
    // Backdrop click close
    document.querySelectorAll('.modal-backdrop').forEach((bd) => {
      bd.addEventListener('click', (e) => {
        if (e.target === bd && bd.id !== 'confirm-modal') bd.classList.remove('open');
      });
    });
    // Sidebar mobile drawer
    const menuBtn = document.getElementById('mobile-menu-btn');
    const sidebar = document.getElementById('sidebar');
    const sidebarBackdrop = document.getElementById('sidebar-backdrop');
    if (menuBtn && sidebar && sidebarBackdrop) {
      menuBtn.addEventListener('click', () => {
        sidebar.classList.toggle('open');
        sidebarBackdrop.classList.toggle('open');
      });
      sidebarBackdrop.addEventListener('click', () => {
        sidebar.classList.remove('open');
        sidebarBackdrop.classList.remove('open');
      });
    }
    // Logout button
    const logoutBtn = document.getElementById('logout-btn');
    if (logoutBtn) logoutBtn.addEventListener('click', logout);
  }

  document.addEventListener('DOMContentLoaded', bindGlobalChrome);

  return {
    api,
    toast,
    escapeHtml,
    formatCurrency,
    formatDate,
    statusBadge,
    initials,
    openModal,
    closeModal,
    confirmDialog,
    logout,
  };
})();
