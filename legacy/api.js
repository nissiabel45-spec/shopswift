/* â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
   ShopSwift API helper
   All pages import this via <script src="api.js">
   Base URL auto-detects: same origin in production,
   localhost:3000 when opening files directly.
   â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€ */

const API_BASE = (location.protocol === 'file:')
  ? 'http://localhost:3000/api'
  : '/api';

/* â”€â”€ Token helpers â”€â”€ */
const Auth = {
  getToken() { return localStorage.getItem('cammarket_token'); },
  setToken(t) { localStorage.setItem('cammarket_token', t); },
  removeToken() { localStorage.removeItem('cammarket_token'); },

  setUser(u) { localStorage.setItem('cammarket_user', JSON.stringify(u)); },
  getUser() {
    try { return JSON.parse(localStorage.getItem('cammarket_user')); }
    catch { return null; }
  },
  removeUser() { localStorage.removeItem('cammarket_user'); },

  isLoggedIn() { return !!this.getToken(); },
  isSeller()   { const u = this.getUser(); return u && u.role === 'seller'; },

  logout() {
    this.removeToken();
    this.removeUser();
    localStorage.removeItem('cammarket_active_shop');
  }
};

/* â”€â”€ Core fetch wrapper â”€â”€ */
async function apiFetch(path, options = {}) {
  const headers = { 'Content-Type': 'application/json', ...(options.headers || {}) };
  const token   = Auth.getToken();
  if (token) headers['Authorization'] = `Bearer ${token}`;

  const res = await fetch(API_BASE + path, { ...options, headers });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw Object.assign(new Error(data.error || 'Request failed'), { status: res.status, data });
  return data;
}

/* â”€â”€ Auth API â”€â”€ */
const AuthAPI = {
  async register(payload) {
    const { token, user } = await apiFetch('/auth/register', { method: 'POST', body: JSON.stringify(payload) });
    Auth.setToken(token);
    Auth.setUser(user);
    return user;
  },

  async login(email, password) {
    const { token, user } = await apiFetch('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) });
    Auth.setToken(token);
    Auth.setUser(user);
    return user;
  },

  async me() {
    return apiFetch('/auth/me');
  }
};

/* â”€â”€ Shops API â”€â”€ */
const ShopsAPI = {
  list(params = {}) {
    const qs = new URLSearchParams(params).toString();
    return apiFetch('/shops' + (qs ? '?' + qs : ''));
  },
  get(id)    { return apiFetch(`/shops/${id}`); },
  create(payload) { return apiFetch('/shops', { method: 'POST', body: JSON.stringify(payload) }); },
  update(id, payload) { return apiFetch(`/shops/${id}`, { method: 'PUT', body: JSON.stringify(payload) }); },
  delete(id) { return apiFetch(`/shops/${id}`, { method: 'DELETE' }); },
  products(id) { return apiFetch(`/shops/${id}/products`); }
};

/* â”€â”€ Products API â”€â”€ */
const ProductsAPI = {
  list(params = {}) {
    const qs = new URLSearchParams(params).toString();
    return apiFetch('/products' + (qs ? '?' + qs : ''));
  },
  get(id)  { return apiFetch(`/products/${id}`); },
  create(payload) { return apiFetch('/products', { method: 'POST', body: JSON.stringify(payload) }); },
  update(id, payload) { return apiFetch(`/products/${id}`, { method: 'PUT', body: JSON.stringify(payload) }); },
  delete(id) { return apiFetch(`/products/${id}`, { method: 'DELETE' }); }
};

/* â”€â”€ Cart API â”€â”€ */
const CartAPI = {
  get()               { return apiFetch('/cart'); },
  add(product_id, qty=1) { return apiFetch('/cart', { method: 'POST', body: JSON.stringify({ product_id, qty }) }); },
  update(productId, qty)  { return apiFetch(`/cart/${productId}`, { method: 'PUT', body: JSON.stringify({ qty }) }); },
  remove(productId)       { return apiFetch(`/cart/${productId}`, { method: 'DELETE' }); },
  clear()                 { return apiFetch('/cart', { method: 'DELETE' }); }
};

/* â”€â”€ Orders API â”€â”€ */
const OrdersAPI = {
  list()   { return apiFetch('/orders'); },
  get(id)  { return apiFetch(`/orders/${id}`); },
  create(payload) { return apiFetch('/orders', { method: 'POST', body: JSON.stringify(payload) }); },
  updateStatus(id, status) { return apiFetch(`/orders/${id}/status`, { method: 'PUT', body: JSON.stringify({ status }) }); }
};

/* -- Reviews API -- */
const ReviewsAPI = {
  list(shopId)           { return apiFetch(`/reviews?shopId=${shopId}`); },
  create(payload)        { return apiFetch('/reviews', { method: 'POST', body: JSON.stringify(payload) }); },
  report(id)             { return apiFetch(`/reviews/${id}/report`, { method: 'POST' }); },
  delete(id)             { return apiFetch(`/reviews/${id}`, { method: 'DELETE' }); },
  my()                  { return apiFetch('/reviews/my'); }
};

/* -- Messages API -- */
const MessagesAPI = {
  threads(shopId)                { return apiFetch(`/messages?shopId=${shopId}`); },
  conversation(shopId)           { return apiFetch(`/messages?shopId=${shopId}`); },
  send(shopId, text, receiverId) {
    return apiFetch('/messages', { method: 'POST', body: JSON.stringify({ shopId, text, receiverId }) });
  },
  unreadCount(shopId) { return apiFetch(`/messages/unread-count?shopId=${shopId}`); },
  unreadTotal()       { return apiFetch('/messages/unread-total'); }
};

/* -- Header badge refresh -- */
async function refreshBadges() {
  if (!Auth.isLoggedIn()) return;

  // Cart badge (all users)
  try {
    const cartEl = document.getElementById('cart-badge');
    if (cartEl) {
      const items = await CartAPI.get();
      const total = items.reduce((s, i) => s + (i.qty || 1), 0);
      cartEl.textContent = total > 99 ? '99+' : total;
      cartEl.style.display = total > 0 ? 'flex' : 'none';
    }
  } catch(e) {}

  // Notification badge (sellers only)
  const user = Auth.getUser();
  if (user && user.role === 'seller') {
    try {
      const notifEl = document.getElementById('notif-badge');
      if (notifEl) {
        const data = await MessagesAPI.unreadTotal();
        notifEl.textContent = data.count > 99 ? '99+' : data.count;
        notifEl.style.display = data.count > 0 ? 'flex' : 'none';
      }
    } catch(e) {}
  }
}

/* Auto-refresh badges once the header is injected into #header-placeholder */
document.addEventListener('DOMContentLoaded', () => {
  const placeholder = document.getElementById('header-placeholder');
  if (!placeholder) return;
  const obs = new MutationObserver(() => {
    if (document.getElementById('cart-badge')) {
      refreshBadges();
      obs.disconnect();
    }
  });
  obs.observe(placeholder, { childList: true, subtree: true });
});