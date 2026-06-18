/* supabase.js — ShopSwift Supabase client (drop-in replacement for api.js) */
const SUPABASE_URL  = 'https://zknnutdeftmgenynncdf.supabase.co';
const SUPABASE_ANON = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Inprbm51dGRlZnRtZ2VueW5uY2RmIiwicm9sZSI6ImFub24iLCJpYXQiOjE3ODEyODA4OTIsImV4cCI6MjA5Njg1Njg5Mn0.ShMaffvhov23-iYJ-CpKIQ9qKG_cNt8DIFKQVDFUPPg';
const sb = supabase.createClient(SUPABASE_URL, SUPABASE_ANON, {
  auth: { persistSession: true, autoRefreshToken: true }
});

/* ── Auth helpers ─────────────────────────────────────────────────── */
const Auth = {
  getUser()    { return JSON.parse(localStorage.getItem('cammarket_user') || 'null'); },
  setUser(u)   { localStorage.setItem('cammarket_user', JSON.stringify(u)); },
  clearUser()  { localStorage.removeItem('cammarket_user'); },
  isLoggedIn() { return !!this.getUser(); },
  isSeller()   { const u = this.getUser(); return u && u.role === 'seller'; },
  isAdmin()    { const u = this.getUser(); return u && u.role === 'admin'; },
  async logout() {
    await sb.auth.signOut();
    this.clearUser();
    localStorage.removeItem('cammarket_active_shop');
  },
  /* back-compat: old code called Auth.getToken() / Auth.setToken() */
  getToken() { return null; },
  setToken() {}
};

/* Global Realtime channel for new-message badge updates */
let _notifChannel = null;

function _subscribeToNotifs(userId) {
  if (_notifChannel) return;
  _notifChannel = sb.channel('notif-' + userId)
    .on('postgres_changes', {
      event: 'INSERT', schema: 'public', table: 'messages',
      filter: `receiver_id=eq.${userId}`
    }, () => refreshBadges())
    .subscribe();
}

/* Keep cammarket_user in sync with Supabase session */
sb.auth.onAuthStateChange(async (event, session) => {
  if (event === 'SIGNED_OUT') {
    Auth.clearUser();
    if (_notifChannel) { _notifChannel.unsubscribe(); _notifChannel = null; }
    refreshBadges();
    return;
  }
  if ((event === 'SIGNED_IN' || event === 'TOKEN_REFRESHED') && session) {
    if (!Auth.getUser()) {
      const { data: prof } = await sb.from('profiles').select('*').eq('id', session.user.id).single();
      if (prof) {
        Auth.setUser({ id: prof.id, name: prof.name, email: session.user.email,
          phone: prof.phone, city: prof.city, role: prof.role });
      }
    }
    refreshBadges();
    _subscribeToNotifs(session.user.id);
  }
});

/* ── AuthAPI ──────────────────────────────────────────────────────── */
const AuthAPI = {
  async register({ name, email, password, phone, city, role = 'buyer' }) {
    const { data, error } = await sb.auth.signUp({
      email, password,
      options: { data: { name, phone, city, role } }
    });
    if (error) throw new Error(error.message);
    /* If no session, Supabase requires email confirmation before sign-in */
    if (!data.session) {
      return { needsConfirmation: true, email };
    }
    /* profile created by trigger — fetch it */
    const { data: prof } = await sb.from('profiles').select('*').eq('id', data.user.id).single();
    const user = { id: data.user.id, name: prof?.name || name, email,
      phone: prof?.phone || phone, city: prof?.city || city, role: prof?.role || role };
    Auth.setUser(user);
    return user;
  },

  async login({ email, password }) {
    const { data, error } = await sb.auth.signInWithPassword({ email, password });
    if (error) throw new Error(error.message);
    const { data: prof } = await sb.from('profiles').select('*').eq('id', data.user.id).single();
    const user = { id: data.user.id, name: prof?.name || data.user.email,
      email: data.user.email, phone: prof?.phone, city: prof?.city, role: prof?.role || 'buyer' };
    Auth.setUser(user);
    if (user.role === 'seller') {
      const { data: shop } = await sb.from('shops').select('id').eq('owner_id', user.id).single();
      if (shop) localStorage.setItem('cammarket_active_shop', shop.id);
    }
    return user;
  },

  async me() { return Auth.getUser(); },

  async updateProfile({ name, phone, city }) {
    const user = Auth.getUser();
    if (!user) throw new Error('Not authenticated');
    const { error } = await sb.from('profiles').update({ name, phone, city }).eq('id', user.id);
    if (error) throw new Error(error.message);
    Auth.setUser({ ...user, name, phone, city });
  },

  async changePassword(newPassword) {
    const { error } = await sb.auth.updateUser({ password: newPassword });
    if (error) throw new Error(error.message);
  }
};

/* ── ShopsAPI ─────────────────────────────────────────────────────── */
const ShopsAPI = {
  async list({ cat, search, limit = 50, offset = 0, verifiedOnly = false } = {}) {
    let q = sb.from('shops').select('*').range(offset, offset + limit - 1);
    if (verifiedOnly) q = q.eq('verified', true);
    if (cat) q = q.eq('cat', cat);
    if (search) q = q.ilike('name', `%${search}%`);
    const { data, error } = await q.order('rating', { ascending: false });
    if (error) throw new Error(error.message);
    return data || [];
  },

  async get(id) {
    const { data, error } = await sb.from('shops').select('*').eq('id', id).single();
    if (error) throw new Error(error.message);
    return data;
  },

  async getByOwner(ownerId) {
    const { data, error } = await sb.from('shops').select('*').eq('owner_id', ownerId).single();
    if (error) return null;
    return data;
  },

  async create(shopData) {
    const { data: sd } = await sb.auth.getSession();
    const session = sd?.session;
    if (!session) throw new Error('Session expired. Please sign in again.');
    const { verified = false, ...rest } = shopData;
    const { data, error } = await sb.from('shops')
      .insert({ ...rest, owner_id: session.user.id, verified })
      .select().single();
    if (error) throw new Error(error.message);
    localStorage.setItem('cammarket_active_shop', data.id);
    const user = Auth.getUser();
    if (user && !user.id) Auth.setUser({ ...user, id: session.user.id });
    return data;
  },

  async update(id, shopData) {
    const { data, error } = await sb.from('shops').update(shopData).eq('id', id).select().single();
    if (error) throw new Error(error.message);
    return data;
  },

  async delete(id) {
    const { error } = await sb.from('shops').delete().eq('id', id);
    if (error) throw new Error(error.message);
  },

  async products(shopId) {
    const { data, error } = await sb.from('products').select('*').eq('shop_id', shopId).order('created_at', { ascending: false });
    if (error) throw new Error(error.message);
    return data || [];
  },

  async uploadLogo(shopId, file) {
    const ext  = file.name.split('.').pop();
    const path = `${shopId}/logo.${ext}`;
    const { error } = await sb.storage.from('shop-images').upload(path, file, { upsert: true });
    if (error) throw new Error(error.message);
    const { data } = sb.storage.from('shop-images').getPublicUrl(path);
    return data.publicUrl;
  }
};

/* ── ProductsAPI ──────────────────────────────────────────────────── */
const ProductsAPI = {
  async list({ shopId, cat, search } = {}) {
    let q = sb.from('products').select('*, shops(name, emoji)');
    if (shopId) q = q.eq('shop_id', shopId);
    if (cat)    q = q.eq('cat', cat);
    if (search) q = q.ilike('name', `%${search}%`);
    const { data, error } = await q.order('created_at', { ascending: false });
    if (error) throw new Error(error.message);
    return data || [];
  },

  async get(id) {
    const { data, error } = await sb.from('products')
      .select('*, shops(id, name, emoji, loc, phone, rating, review_count, owner_id)')
      .eq('id', id).single();
    if (error) throw new Error(error.message);
    return data;
  },

  async create(productData) {
    const { data, error } = await sb.from('products').insert(productData).select().single();
    if (error) throw new Error(error.message);
    return data;
  },

  async update(id, productData) {
    const { data, error } = await sb.from('products').update(productData).eq('id', id).select().single();
    if (error) throw new Error(error.message);
    return data;
  },

  async delete(id) {
    const { error } = await sb.from('products').delete().eq('id', id);
    if (error) throw new Error(error.message);
  },

  async count() {
    const { count } = await sb.from('products').select('id', { count: 'exact', head: true });
    return count || 0;
  },

  async uploadImage(productId, file) {
    const ext  = file.name.split('.').pop();
    const path = `${productId}/image.${ext}`;
    const { error } = await sb.storage.from('product-images').upload(path, file, { upsert: true });
    if (error) throw new Error(error.message);
    const { data } = sb.storage.from('product-images').getPublicUrl(path);
    return data.publicUrl;
  },

  async uploadVideo(productId, file) {
    const ext  = (file.name.split('.').pop() || 'mp4').toLowerCase();
    const path = `${productId}/video.${ext}`;
    const { error } = await sb.storage.from('product-videos').upload(path, file, { upsert: true });
    if (error) throw new Error(error.message);
    const { data } = sb.storage.from('product-videos').getPublicUrl(path);
    return data.publicUrl;
  }
};

/* ── CartAPI ──────────────────────────────────────────────────────── */
const CartAPI = {
  async get() {
    const { data, error } = await sb.from('cart_items')
      .select('*, products(id, name, price, icon, image_url, stock, shop_id, shops(id, name, emoji))')
      .order('created_at', { ascending: true });
    if (error) throw new Error(error.message);
    return (data || []).map(row => ({
      cartItemId: row.id,
      id:         row.product_id,
      name:       row.products.name,
      price:      row.products.price,
      qty:        row.qty,
      icon:       row.products.icon || 'package',
      image_url:  row.products.image_url,
      shopId:     row.products.shop_id,
      shopName:   row.products.shops?.name || '',
      shopEmoji:  row.products.shops?.emoji || '🏪',
      stock:      row.products.stock
    }));
  },

  async add(productId, qty = 1) {
    const { data: existing } = await sb.from('cart_items')
      .select('id, qty').eq('product_id', productId).maybeSingle();
    if (existing) {
      const { error } = await sb.from('cart_items')
        .update({ qty: existing.qty + qty }).eq('id', existing.id);
      if (error) throw new Error(error.message);
    } else {
      const { error } = await sb.from('cart_items')
        .insert({ product_id: productId, qty, user_id: Auth.getUser()?.id });
      if (error) throw new Error(error.message);
    }
    await refreshBadges();
  },

  async update(productId, qty) {
    if (qty < 1) return this.remove(productId);
    const { error } = await sb.from('cart_items')
      .update({ qty }).eq('product_id', productId);
    if (error) throw new Error(error.message);
    await refreshBadges();
  },

  async remove(productId) {
    const { error } = await sb.from('cart_items').delete().eq('product_id', productId);
    if (error) throw new Error(error.message);
    await refreshBadges();
  },

  async clear() {
    const { error } = await sb.from('cart_items').delete().neq('qty', 0);
    if (error) throw new Error(error.message);
    await refreshBadges();
  },

  async count() {
    if (!Auth.isLoggedIn()) return 0;
    const { count } = await sb.from('cart_items').select('id', { count: 'exact', head: true });
    return count || 0;
  }
};

/* ── OrdersAPI ────────────────────────────────────────────────────── */
const OrdersAPI = {
  async list() {
    const { data, error } = await sb.from('orders').select('*').order('created_at', { ascending: false });
    if (error) throw new Error(error.message);
    return data || [];
  },

  async get(id) {
    const { data, error } = await sb.from('orders').select('*').eq('id', id).single();
    if (error) throw new Error(error.message);
    return data;
  },

  async create({ items, total, delivery_city, delivery_address, payment_method }) {
    const { data, error } = await sb.rpc('place_order', {
      p_items: items, p_total: total,
      p_delivery_city: delivery_city,
      p_delivery_address: delivery_address,
      p_payment_method: payment_method
    });
    if (error) throw new Error(error.message);
    return data;
  },

  async updateStatus(orderId, status) {
    const { data, error } = await sb.rpc('update_order_status', {
      p_order_id: orderId, p_status: status
    });
    if (error) throw new Error(error.message);
    return data;
  },

  async getSellerOrders() {
    const { data, error } = await sb.rpc('get_seller_orders');
    if (error) throw new Error(error.message);
    return data || [];
  },

  async confirmDelivery(orderId) {
    const { data, error } = await sb.rpc('buyer_confirm_delivery', { p_order_id: orderId });
    if (error) throw new Error(error.message);
    return data;
  },

  subscribeToOrder(orderId, callback) {
    return sb.channel(`order-${orderId}`)
      .on('postgres_changes', {
        event: 'UPDATE', schema: 'public', table: 'orders',
        filter: `id=eq.${orderId}`
      }, payload => callback(payload.new))
      .subscribe();
  }
};

/* ── AdminAPI ─────────────────────────────────────────────────────── */
/* Dashboard data. Reads use normal RLS (shops/profiles are public; admins &
   owners can see unapproved products). Every mutation and the reported-review
   read go through SECURITY DEFINER RPCs gated on is_admin(). */
const AdminAPI = {
  /* — Overview — */
  async stats() {
    const { data, error } = await sb.rpc('admin_stats');
    if (error) throw new Error(error.message);
    return data || {};
  },

  /* — Shops & users — */
  async allShops() {
    const { data, error } = await sb.from('shops').select('*').order('created_at', { ascending: false });
    if (error) throw new Error(error.message);
    return data || [];
  },
  async users() {
    const { data, error } = await sb.from('profiles').select('*').order('created_at', { ascending: false });
    if (error) throw new Error(error.message);
    return data || [];
  },
  async setVerified(shopId, verified) {
    const { error } = await sb.rpc('admin_set_shop_verified', { p_shop_id: shopId, p_verified: verified });
    if (error) throw new Error(error.message);
  },
  async deleteShop(shopId) {
    const { error } = await sb.rpc('admin_delete_shop', { p_shop_id: shopId });
    if (error) throw new Error(error.message);
  },
  async verifPhotoUrl(path) {
    if (!path) return null;
    if (/^https?:\/\//.test(path)) return path;
    const { data, error } = await sb.storage.from('verif-photos').createSignedUrl(path, 3600);
    if (error) return null;
    return data?.signedUrl || null;
  },

  /* — Product approval — */
  async pendingProducts() {
    const { data, error } = await sb.from('products')
      .select('*, shops(name, emoji)')
      .eq('approved', false)
      .order('created_at', { ascending: false });
    if (error) throw new Error(error.message);
    return data || [];
  },
  async approveProduct(productId) {
    const { error } = await sb.rpc('admin_set_product_approved', { p_product_id: productId, p_approved: true });
    if (error) throw new Error(error.message);
  },
  async rejectProduct(productId) {
    const { error } = await sb.rpc('admin_delete_product', { p_product_id: productId });
    if (error) throw new Error(error.message);
  },

  /* — Reported reviews — */
  async reportedReviews() {
    const { data, error } = await sb.rpc('admin_list_reported_reviews');
    if (error) throw new Error(error.message);
    return data || [];
  },
  async deleteReview(reviewId) {
    const { error } = await sb.rpc('admin_delete_review', { p_review_id: reviewId });
    if (error) throw new Error(error.message);
  },
  async dismissReports(reviewId) {
    const { error } = await sb.rpc('admin_dismiss_review_reports', { p_review_id: reviewId });
    if (error) throw new Error(error.message);
  }
};

/* ── PaymentAPI ───────────────────────────────────────────────────── */
/* Calls the momo-payment Edge Function (MeSomb). The secret keys live ONLY
   in the function's environment — never in the browser. */
const PaymentAPI = {
  // Buyer pays -> funds collected & held in escrow. service: 'MTN' | 'ORANGE'.
  async initiate(orderId, amount, phone, service) {
    const { data, error } = await sb.functions.invoke('momo-payment', {
      body: { action: 'initiate', order_id: orderId, amount, phone, service }
    });
    if (error) throw new Error(error.message || 'Payment service unavailable');
    if (!data || data.ok === false) throw new Error((data && data.error) || 'Payment was not approved');
    return data;
  },
  // Buyer confirmed delivery -> release held funds to the seller.
  async release(orderId) {
    const { data, error } = await sb.functions.invoke('momo-payment', {
      body: { action: 'release', order_id: orderId }
    });
    if (error) throw new Error(error.message || 'Payment service unavailable');
    if (!data || data.ok === false) throw new Error((data && data.error) || 'Release failed');
    return data;
  }
};

/* ── ReviewsAPI ───────────────────────────────────────────────────── */
const ReviewsAPI = {
  async list(shopId) {
    const { data, error } = await sb.from('reviews')
      .select('*, profiles(name)')
      .eq('shop_id', shopId)
      .order('created_at', { ascending: false });
    if (error) throw new Error(error.message);
    return (data || []).map(r => ({ ...r, reviewerName: r.profiles?.name || 'Anonymous' }));
  },

  async create({ shop_id, rating, text }) {
    const user = Auth.getUser();
    if (!user) throw new Error('Not authenticated');
    const { data, error } = await sb.from('reviews')
      .insert({ shop_id, rating, text, user_id: user.id })
      .select().single();
    if (error) throw new Error(error.message);
    return data;
  },

  async report(reviewId) {
    const { error } = await sb.rpc('report_review', { p_review_id: reviewId });
    if (error) throw new Error(error.message);
  },

  async delete(reviewId) {
    const { error } = await sb.from('reviews').delete().eq('id', reviewId);
    if (error) throw new Error(error.message);
  },

  async my() {
    const user = Auth.getUser();
    if (!user) return [];
    const { data, error } = await sb.from('reviews')
      .select('*, shops(name)')
      .eq('user_id', user.id)
      .order('created_at', { ascending: false });
    if (error) throw new Error(error.message);
    return (data || []).map(r => ({ ...r, shopName: r.shops?.name || '' }));
  }
};

/* ── MessagesAPI ──────────────────────────────────────────────────── */
const MessagesAPI = {
  async threads(shopId) {
    const { data, error } = await sb.rpc('get_message_threads', { p_shop_id: shopId });
    if (error) throw new Error(error.message);
    return data || [];
  },

  async conversation(shopId, otherUserId) {
    const user = Auth.getUser();
    if (!user) throw new Error('Not authenticated');
    const { data, error } = await sb.from('messages')
      .select('*')
      .eq('shop_id', shopId)
      .or(`and(sender_id.eq.${user.id},receiver_id.eq.${otherUserId}),and(sender_id.eq.${otherUserId},receiver_id.eq.${user.id})`)
      .order('created_at', { ascending: true });
    if (error) throw new Error(error.message);
    /* mark received messages as read */
    await sb.from('messages')
      .update({ read: true })
      .eq('shop_id', shopId)
      .eq('sender_id', otherUserId)
      .eq('receiver_id', user.id)
      .eq('read', false);
    return data || [];
  },

  async send({ shop_id, receiver_id, text = '', image_url = null }) {
    const user = Auth.getUser();
    if (!user) throw new Error('Not authenticated');
    const payload = { shop_id, sender_id: user.id, receiver_id, text };
    if (image_url) payload.image_url = image_url;
    const { data, error } = await sb.from('messages')
      .insert(payload)
      .select().single();
    if (error) throw new Error(error.message);
    return data;
  },

  async uploadImage(file) {
    const ext  = (file.name.split('.').pop() || 'jpg').toLowerCase();
    const path = `${Date.now()}-${Math.random().toString(36).slice(2)}.${ext}`;
    const { error } = await sb.storage.from('chat-images').upload(path, file, { upsert: false });
    if (error) throw new Error(error.message);
    const { data } = sb.storage.from('chat-images').getPublicUrl(path);
    return data.publicUrl;
  },

  async unreadCount(shopId) {
    const user = Auth.getUser();
    if (!user) return 0;
    const { count } = await sb.from('messages')
      .select('id', { count: 'exact', head: true })
      .eq('shop_id', shopId)
      .eq('receiver_id', user.id)
      .eq('read', false);
    return count || 0;
  },

  async unreadTotal() {
    const { data, error } = await sb.rpc('get_unread_total');
    if (error) return 0;
    return data || 0;
  },

  async recentNotifs(limit = 8) {
    const user = Auth.getUser();
    if (!user) return [];
    const { data } = await sb
      .from('messages')
      .select('id, text, image_url, created_at, read, shop_id, sender_id, shops(name, emoji), sender:profiles!sender_id(name)')
      .eq('receiver_id', user.id)
      .order('created_at', { ascending: false })
      .limit(limit);
    const seen = new Set();
    return (data || []).filter(m => {
      const key = m.shop_id + '|' + m.sender_id;
      if (seen.has(key)) return false;
      seen.add(key);
      return true;
    });
  },

  subscribe(shopId, userId, callback) {
    return sb.channel(`messages-${shopId}-${userId}`)
      .on('postgres_changes', {
        event: 'INSERT', schema: 'public', table: 'messages',
        filter: `shop_id=eq.${shopId}`
      }, payload => callback(payload.new))
      .subscribe();
  }
};

/* ── refreshBadges ────────────────────────────────────────────────── */
async function refreshBadges() {
  const cartBadge  = document.getElementById('cart-count');
  const notifBadge = document.getElementById('notif-count');
  if (!Auth.isLoggedIn()) {
    if (cartBadge)  { cartBadge.textContent  = '0'; cartBadge.style.display  = 'none'; }
    if (notifBadge) { notifBadge.textContent = '0'; notifBadge.style.display = 'none'; }
    return;
  }
  try {
    const [cartCount, unread] = await Promise.all([CartAPI.count(), MessagesAPI.unreadTotal()]);
    if (cartBadge) {
      cartBadge.textContent = cartCount;
      cartBadge.style.display = cartCount > 0 ? 'inline-flex' : 'none';
    }
    if (notifBadge) {
      notifBadge.textContent = unread;
      notifBadge.style.display = unread > 0 ? 'inline-flex' : 'none';
    }
  } catch (_) { /* ignore badge errors silently */ }
}

/* ── addToCartAndNotify (helper for shop/product pages) ──────────── */
async function addToCartAndNotify(productId, qty = 1, btnEl = null) {
  if (!Auth.isLoggedIn()) {
    if (typeof showSigninPrompt === 'function') {
      showSigninPrompt('Sign in to add items to your cart');
    } else {
      window.location.href = `project.html?redirect=${encodeURIComponent(window.location.href)}`;
    }
    return;
  }
  const orig = btnEl ? btnEl.innerHTML : null;
  if (btnEl) { btnEl.disabled = true; btnEl.innerHTML = 'Adding…'; }
  try {
    await CartAPI.add(productId, qty);
    if (btnEl) { btnEl.innerHTML = '✓ Added'; setTimeout(() => { btnEl.innerHTML = orig; btnEl.disabled = false; }, 1500); }
  } catch (err) {
    alert(err.message || 'Could not add to cart.');
    if (btnEl) { btnEl.innerHTML = orig; btnEl.disabled = false; }
  }
}

/* Run badges on load */
document.addEventListener('DOMContentLoaded', refreshBadges);
