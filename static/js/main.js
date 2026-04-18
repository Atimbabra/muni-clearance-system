/**
 * Muni University Arua — Online Clearance System
 * main.js
 *
 * Sidebar: open by default on desktop (>768px), closed by default on mobile.
 * Hamburger is ALWAYS visible on both.
 */

'use strict';

/* ── Sidebar ──────────────────────────────────────────────────────────────── */
const sidebar    = document.getElementById('sidebar');
const mainWrap   = document.getElementById('mainWrap');
const sbOverlay  = document.getElementById('sbOverlay');
const hamburger  = document.getElementById('hamburgerBtn');

const MOBILE_BP  = 768;

// State: open on desktop, closed on mobile — always
let sidebarOpen  = window.innerWidth > MOBILE_BP;

function isMobile() {
  return window.innerWidth <= MOBILE_BP;
}

function applySidebar(animate) {
  if (!sidebar) return;

  // Temporarily disable transitions for instant initial paint
  if (!animate) {
    sidebar.style.transition = 'none';
    if (mainWrap) mainWrap.style.transition = 'none';
  }

  if (isMobile()) {
    // ── Mobile: sidebar slides over content, never pushes it
    sidebar.classList.toggle('sb-open', sidebarOpen);
    sidebar.classList.remove('collapsed');
    if (sbOverlay) sbOverlay.classList.toggle('active', sidebarOpen);
    if (mainWrap) mainWrap.style.marginLeft = '0';
  } else {
    // ── Desktop: sidebar pushes content, no overlay
    sidebar.classList.remove('sb-open');
    sidebar.classList.toggle('collapsed', !sidebarOpen);
    if (sbOverlay) sbOverlay.classList.remove('active');
    if (mainWrap) mainWrap.style.marginLeft = sidebarOpen ? 'var(--sw)' : '0';
  }

  // Update hamburger icon
  if (hamburger) {
    const icon = hamburger.querySelector('i');
    if (icon) {
      icon.className = (!isMobile() && sidebarOpen)
        ? 'bi bi-layout-sidebar'   // desktop open → sidebar icon
        : 'bi bi-list';            // closed or mobile → hamburger
    }
  }

  // Re-enable transitions after next paint
  if (!animate) {
    requestAnimationFrame(() => {
      if (sidebar) sidebar.style.transition = '';
      if (mainWrap) mainWrap.style.transition = '';
    });
  }
}

// Hamburger always visible and always toggles
if (hamburger) {
  hamburger.addEventListener('click', () => {
    sidebarOpen = !sidebarOpen;
    applySidebar(true);
  });
}

// Overlay closes sidebar on mobile
if (sbOverlay) {
  sbOverlay.addEventListener('click', () => {
    sidebarOpen = false;
    applySidebar(true);
  });
}

// Escape key closes sidebar
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && sidebarOpen) {
    sidebarOpen = false;
    applySidebar(true);
  }
});

// On resize: auto-open on desktop, auto-close on mobile
let prevMobile = isMobile();
window.addEventListener('resize', () => {
  const nowMobile = isMobile();
  if (nowMobile !== prevMobile) {
    sidebarOpen = !nowMobile;   // open if just became desktop
    prevMobile  = nowMobile;
  }
  applySidebar(false);
});

// Initial paint — no animation
applySidebar(false);


/* ── Flash auto-dismiss (5 s) ─────────────────────────────────────────────── */
document.querySelectorAll('.flash').forEach(el => {
  setTimeout(() => {
    el.style.transition = 'opacity .4s';
    el.style.opacity    = '0';
    setTimeout(() => el.remove(), 450);
  }, 5000);
});


/* ── Notification panel ───────────────────────────────────────────────────── */
const notifBtn   = document.getElementById('notifBtn');
const notifPanel = document.getElementById('notifPanel');
const notifBadge = document.getElementById('notifBadge');

if (notifBtn) {
  notifBtn.addEventListener('click', async (e) => {
    e.stopPropagation();
    notifPanel.classList.toggle('open');
    if (notifPanel.classList.contains('open')) await loadNotifications();
  });

  document.addEventListener('click', (e) => {
    if (notifPanel && !notifPanel.contains(e.target) && e.target !== notifBtn) {
      notifPanel.classList.remove('open');
    }
  });
}

async function loadNotifications() {
  try {
    const res  = await fetch('/api/notifications');
    const data = await res.json();
    const list = document.getElementById('npList');
    if (!data.length) {
      list.innerHTML = '<div class="np-empty">No notifications yet.</div>';
      return;
    }
    list.innerHTML = data.map(n => `
      <div class="np-item ${n.is_read ? '' : 'unread'}"
           onclick="goNotif(${n.id}, '${n.link || ''}')">
        <div class="np-msg">${n.message}</div>
        <div class="np-time">${n.created_at.slice(11, 16)}</div>
      </div>`).join('');
  } catch (err) {
    console.error('Notification load error:', err);
  }
}

async function goNotif(id, link) {
  await fetch(`/api/notifications/read/${id}`, { method: 'POST' });
  if (notifPanel) notifPanel.classList.remove('open');
  if (link) window.location = link;
}

async function markAllRead() {
  await fetch('/api/notifications/read-all', { method: 'POST' });
  if (notifBadge) { notifBadge.classList.add('hidden'); notifBadge.textContent = '0'; }
  document.querySelectorAll('.np-item').forEach(el => el.classList.remove('unread'));
}


/* ── Shared utilities ─────────────────────────────────────────────────────── */

/** Toggle password visibility */
function togglePwd(inputId, iconId) {
  const inp = document.getElementById(inputId);
  const ico = document.getElementById(iconId);
  inp.type      = inp.type === 'password' ? 'text' : 'password';
  ico.className = inp.type === 'password' ? 'bi bi-eye' : 'bi bi-eye-slash';
}

/** Open / close Bootstrap-style modal */
function openModal(id)  { document.getElementById(id).classList.add('open');    }
function closeModal(id) { document.getElementById(id).classList.remove('open'); }

/** Password strength — returns { score, color, label } */
function calcPasswordStrength(value) {
  let score = 0;
  if (value.length >= 8)           score += 30;
  if (/[A-Z]/.test(value))         score += 20;
  if (/[0-9]/.test(value))         score += 25;
  if (/[^A-Za-z0-9]/.test(value)) score += 25;
  const color = score >= 70 ? 'var(--green)' : score >= 40 ? 'var(--gold)' : 'var(--red)';
  const label = score >= 70 ? 'Strong'       : score >= 40 ? 'Moderate'    : 'Weak';
  return { score, color, label };
}

/** Toast notification */
function showToast(msg, color) {
  color = color || 'var(--blue)';
  const container = document.getElementById('toast-container');
  if (!container) return;
  const div = document.createElement('div');
  div.className = 'toast';
  div.style.borderLeftColor = color;
  div.innerHTML = `<div class="toast-msg">${msg}</div>
    <button class="toast-close" onclick="this.closest('.toast').remove()">✕</button>`;
  container.appendChild(div);
  if (notifBadge) {
    const cur = parseInt(notifBadge.textContent || '0');
    notifBadge.textContent = cur + 1;
    notifBadge.classList.remove('hidden');
  }
  setTimeout(() => {
    div.style.opacity    = '0';
    div.style.transition = 'opacity .3s';
    setTimeout(() => div.remove(), 350);
  }, 6000);
}

/** Logout confirmation */
document.querySelectorAll('#logoutLink, #dropdownLogout').forEach(link => {
  link.addEventListener('click', e => {
    if (!confirm('Are you sure you want to logout?')) e.preventDefault();
  });
});
