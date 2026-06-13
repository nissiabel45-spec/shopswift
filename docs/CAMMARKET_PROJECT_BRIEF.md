# CamMarket — Full Project Briefing
### AI Handover Document · June 2026

---

## 1. Project Overview

**CamMarket** is a Cameroon-focused e-commerce marketplace website built with plain HTML, CSS, and vanilla JavaScript — no frameworks, no build tools, no backend. All pages link to a single shared stylesheet (`edit.css`) and a shared header fragment (`header.html`).

The platform connects two user types:
- **Sellers** — individuals who create shops, upload products, manage orders, and chat with customers
- **Buyers/Customers** — who browse shops, place orders, track deliveries, and message sellers

The site is Cameroon-specific in its: location data (Cameroonian cities and regions), payment options (MTN Mobile Money, Orange Money), product categories reflecting local commerce, and brand colors drawn from the Cameroonian flag.

---

## 2. Design System

All styling lives in **`edit.css`**. Every page links it via:
```html
<link rel="stylesheet" href="edit.css">
```

### Colors (CSS custom properties in `:root`)
| Variable | Value | Usage |
|---|---|---|
| `--green` | `#1a6b3a` | Primary brand color, buttons, active states |
| `--green-light` | `#e8f5ee` | Hover backgrounds, badges |
| `--green-mid` | `#2d8a50` | Button hover states |
| `--red` | `#c0392b` | Cameroon flag red, error/cancel states |
| `--gold` | `#d4a017` | Cameroon flag gold, star ratings, featured banners |
| `--accent` | `#7494ec` | Secondary accent (sign-in button, links) |
| `--accent-dark` | `#6884d3` | Accent hover |
| `--text` | `#1c1c1c` | Body text |
| `--muted` | `#6b7280` | Secondary text, placeholders |
| `--border` | `rgb(228,228,228)` | All borders |
| `--bg` | `#f9f8f6` | Page background |
| `--white` | `#ffffff` | Card/panel backgrounds |

### Typography
- **Headings / display:** `Playfair Display` (Google Fonts, weights 400 and 600)
- **Body / UI:** `DM Sans` (Google Fonts, weights 300–600), fallback `Roboto, Arial`
- Both fonts are imported at the top of `edit.css` via `@import`

### Spacing / Radius
- `--card-radius: 14px` used on all cards and panels
- `--shadow: 0 2px 12px rgba(0,0,0,0.07)`
- `--shadow-hover: 0 8px 32px rgba(0,0,0,0.13)`

---

## 3. File Architecture

All files sit in the **same flat folder** — no subdirectories.

```
/
├── edit.css                  ← Single shared stylesheet for ALL pages
├── header.html               ← Reusable header fragment (fetched via JS)
├── index.html                ← Home page  [DONE]
├── login.html                ← Login / sign-in page  [DONE]
├── browse.html               ← Search & browse shops  [DONE]
├── seller-dashboard.html     ← Seller dashboard  [DONE — CSS issue, see §6]
├── shop.html                 ← Public shop storefront  [NOT YET BUILT]
├── register.html             ← Registration / onboarding  [NOT YET BUILT]
├── cart.html                 ← Shopping cart  [NOT YET BUILT]
├── checkout.html             ← Checkout with MoMo payment  [NOT YET BUILT]
├── order-tracking.html       ← Customer order status  [NOT YET BUILT]
└── product.html              ← Product detail page  [NOT YET BUILT]
```

---

## 4. Header System

The header is split into **two rows** and lives in `header.html` as a reusable fragment:

### Row 1 — `.header` (fixed, 55px tall)
- Left: SVG logo with Cameroon flag strip + "Cam**Market**" wordmark (green + red)
- Middle: `.middle-section` — search bar (`.search-bar`) + Search button (`.search-button`) + voice button (`.voice-button`)
- Right: `.right-section` — cart icon, notification bell with red badge count, Sign in button (`.signin-button`)
- Mobile: hamburger button (`.hamburger`) replaces middle/right sections

### Row 2 — `.second-header` (fixed, 48px tall, top: 55px)
- Left nav: Home link, "Browse Shops" link, Categories dropdown (`.category-wrapper`), "Sell on CamMarket", "Deals"
- Right: "Sign in / Register" link
- On mobile: becomes a hamburger drawer; `second-header.open` class toggles visibility

### How header is loaded
Every page has:
```html
<div id="header-placeholder"></div>
```
And at the bottom of each page's `<script>`:
```js
fetch('header.html')
  .then(r => r.text())
  .then(html => {
    document.getElementById('header-placeholder').innerHTML = html;
    // On seller-dashboard.html only, also add:
    const nav = document.getElementById('second-header');
    if (nav) nav.style.display = 'none';
  })
  .catch(() => console.warn('header.html could not be loaded.'));
```

> **Important:** `fetch()` requires a local HTTP server (VS Code Live Server, XAMPP, `python -m http.server`). Opening HTML files directly as `file://` will cause CORS errors and the header won't load.

### Body padding
`body` in `edit.css` has `padding-top: 110px` to clear both fixed header rows. The dashboard overrides this with `body.dash { padding-top: 55px }` because it hides the second header.

---

## 5. Completed Pages

### 5.1 Home Page — `index.html`

**Body class:** `page-content` (applied to main content div, not body)

**Sections:**
- Hero slideshow (`.slideshow`) — 4 slides with gradient backgrounds, auto-advance, prev/next arrows, dot indicators
- "Featured Shops" section — 8 shop cards (`.shop-card`) in a `.shops-grid`
- Promo banner (`.promo-banner`) — CTA to become a seller
- "By Category" section — category browse grid
- Header loaded via `header.html` fetch

**Shop cards** on the home page use a different structure than browse cards:
- `.shop-banner` (110px gradient cover) with absolute-positioned `.shop-avatar`
- `.shop-info` (name, category, meta)
- `.shop-visit-btn` — "Visit Shop" button

---

### 5.2 Login Page — `login.html`

**Body class:** `entire-body` (centers content, gradient background)

**Structure:**
- `.container` > two `.form-box` panels (only `.active` one is shown)
- Sign-in form: email + password inputs, "Sign in" button, "Forgot password?" link, toggle to register
- Register form: name, email, phone, password inputs
- Toggle between panels via JS: `showForm('login')` / `showForm('register')`

**Relevant CSS classes:** `.entire-body`, `.container`, `.form-box`, `.form-box.active`

---

### 5.3 Browse / Search Page — `browse.html`

**Body class:** `search-and-browse`

**Structure:**
```
header-placeholder (fetched)
.page-hero
  .page-hero-inner
    h1, p
    .search-bar-hero  ← 3 inputs + search button
    .filter-tabs      ← category pill buttons
.main
  aside.sidebar       ← region filter, rating filter, verified toggle
  div                 ← results header + shop grid + pagination
```

**Key CSS classes:**
- `.page-hero`, `.page-hero-inner` — white bar at top with search
- `.search-bar-hero` — flex row of search field + two selects + button
- `.search-field`, `.select-wrap`, `.filter-select` — individual filter elements
- `.btn-search` — green search button
- `.filter-tabs`, `.tab-pill`, `.tab-pill.active` — category pills row
- `.main` — 2-col grid (260px sidebar + 1fr content)
- `.sidebar`, `.sidebar-section`, `.sidebar-label`, `.sidebar-option`, `.sidebar-option.active`, `.count`
- `.sidebar-divider`
- `.results-header`, `.results-count`, `.sort-select`, `.view-toggle`, `.view-btn`
- `.active-filters`, `.filter-chip`, `.chip-remove`
- `.shop-grid` — auto-fill grid of shop cards
- `.shop-card`, `.shop-cover`, `.cover-pattern`, `.shop-cover-emoji`, `.shop-avatar`, `.shop-body`
- `.shop-top-row`, `.shop-name`, `.shop-cat-badge`, `.shop-location`, `.shop-meta`, `.shop-meta-item`
- `.shop-rating`, `.product-preview`, `.product-thumb`, `.featured-banner`
- `.badge-food`, `.badge-fashion`, `.badge-electronics`, `.badge-crafts`, `.badge-services`, `.badge-agriculture`, `.badge-beauty`, `.badge-home`
- `.empty-state`, `.empty-icon`
- `.pagination`, `.page-btn`, `.page-btn.active`, `.page-btn.arrow`

**JavaScript (all inline in browse.html):**
- `shops[]` array — 12 sample shops with id, name, cat, loc, rating, reviews, products, emoji, items[], featured, verified, desc
- `filterShops()` — reads all three filter inputs, calls `applyFilters()`
- `applyFilters()` — filters `shops[]` by query, category, location; calls `renderShops()` + `renderActiveFilters()`
- `selectTab(el, cat)` — category pill click handler
- `filterByLoc(el, loc)` — sidebar region click
- `toggleSidebar(el)` — rating/verified toggle (visual only, not wired to data yet)
- `sortShops(val)` — sorts filtered results by popular/newest/rating/az
- `setView(view, btn)` — grid vs list toggle (changes `grid-template-columns`)
- `syncHeaderSearch(val)` — syncs header search bar with hero search input
- `triggerSearch()` — called by header search button

**URL parameter support:** `?cat=food`, `?cat=fashion`, etc. (mapped to full category names) — lets the Categories dropdown in the header link directly to a filtered browse page.

---

### 5.4 Seller Dashboard — `seller-dashboard.html`

**Body class:** `dash` ← **IMPORTANT: this is the current body class in the HTML**

**⚠️ KNOWN ISSUE — CSS/HTML CLASS MISMATCH:**
The HTML (document provided by the developer) uses `dash-` prefixed class names throughout:
- `dash-stat-card`, `dash-stat-value`, `dash-chart-wrap`, `dash-chart-bar`, `dash-order-list`, etc.

However, the section appended to `edit.css` during our last session used the **old unprefixed names** (no `dash-` prefix): `stat-card`, `chart-wrap`, `chart-bar`, etc.

**The fix required:** The section of `edit.css` from line ~951 onwards (the `body.body-dashboard` block and everything after it) must be **replaced** with the prefixed CSS from the developer's document (document 5 in the last conversation). The developer provided the correct CSS with all `dash-` prefixed class names. This replacement has not been done yet.

**Dashboard layout:**
```
body.dash
  #header-placeholder (fetch → row 1 only, row 2 hidden)
  .dash-shell
    nav.dash-nav          ← fixed dark-green sidebar (230px)
    main.dash-main        ← scrollable content area (margin-left: 230px)
      .dash-tabs          ← 5 tab buttons
      .dash-tab-panel     ← one per tab (only .active shown)
```

**Five tabs and their panel IDs:**
1. `#panel-overview` — stat cards + chart + recent orders + top products table
2. `#panel-orders` — filterable orders table with status update actions
3. `#panel-products` — searchable/filterable products table with edit/delete
4. `#panel-chat` — 2-column chat: thread list + message window
5. `#panel-settings` — 2-column settings form for shop profile, location, payments, preferences

**Sidebar nav items** and their `showPanel()` targets:
- Overview → `overview`
- Orders → `orders` (badge: 4)
- Products → `products` (badge: 34)
- Messages → `chat` (badge: 2)
- Shop Settings → `settings`
- View My Shop → `browse.html` (anchor link)
- Log out → (no action wired yet)

**Dashboard CSS class naming convention** (all have `dash-` prefix):
- Layout: `.dash-shell`, `.dash-nav`, `.dash-main`
- Nav: `.dash-nav-shop`, `.dash-nav-shop-avatar`, `.dash-nav-shop-name`, `.dash-nav-shop-status`, `.dash-nav-section`, `.dash-nav-label`, `.dash-nav-item`, `.dash-nav-icon`, `.dash-nav-badge`, `.dash-nav-badge.green`, `.dash-nav-footer`
- Tabs: `.dash-tabs`, `.dash-tab`, `.dash-tab.active`, `.dash-tab-count`, `.dash-tab-panel`, `.dash-tab-panel.active`
- Page headers: `.dash-page-header`, `.dash-page-title`, `.dash-page-sub`, `.dash-header-actions`
- Buttons: `.dash-btn-primary`, `.dash-btn-outline`
- Stats: `.dash-stats-grid`, `.dash-stat-card`, `.dash-stat-card.green/blue/gold/red`, `.dash-stat-icon`, `.dash-stat-label`, `.dash-stat-value`, `.dash-stat-delta`, `.dash-delta-up`, `.dash-delta-down`
- Overview: `.dash-overview-grid`, `.dash-card`, `.dash-card-header`, `.dash-card-title`, `.dash-card-action`
- Chart: `.dash-chart-wrap`, `.dash-chart-bar-group`, `.dash-chart-bar.revenue`, `.dash-chart-bar.orders`, `.dash-chart-label`, `.dash-chart-legend`, `.dash-legend-dot`, `.dash-legend-item`
- Orders: `.dash-order-list`, `.dash-order-row`, `.dash-order-avatar`, `.dash-order-info`, `.dash-order-name`, `.dash-order-meta`, `.dash-order-amount`, `.dash-status-pill`, `.dash-status-pending`, `.dash-status-shipped`, `.dash-status-done`, `.dash-status-cancelled`
- Tables: `.dash-table-toolbar`, `.dash-table-search`, `.dash-table-filter-select`, `.dash-data-table`, `.dash-product-row-thumb`, `.dash-product-row-name`, `.dash-product-row-sku`, `.dash-stock-badge`, `.dash-stock-ok`, `.dash-stock-low`, `.dash-stock-out`, `.dash-row-actions`, `.dash-icon-btn`, `.dash-icon-btn.danger`
- Order status filter: `.dash-order-status-tabs`, `.dash-ostab`, `.dash-ostab.active`
- Chat: `.dash-chat-shell`, `.dash-chat-list`, `.dash-chat-list-header`, `.dash-chat-thread`, `.dash-chat-thread.active`, `.dash-chat-thread-avatar`, `.dash-chat-thread-name`, `.dash-chat-thread-preview`, `.dash-chat-thread-time`, `.dash-chat-unread`, `.dash-chat-window`, `.dash-chat-window-header`, `.dash-chat-window-name`, `.dash-chat-window-status`, `.dash-chat-messages`, `.dash-msg`, `.dash-msg.mine`, `.dash-msg.theirs`, `.dash-msg-bubble`, `.dash-msg-time`, `.dash-chat-input-bar`, `.dash-chat-input`, `.dash-chat-send-btn`
- Settings: `.dash-settings-grid`, `.dash-form-group`, `.dash-form-label`, `.dash-form-input`, `.dash-form-textarea`, `.dash-form-select`, `.dash-shop-logo-upload`, `.dash-logo-preview`, `.dash-upload-hint`
- Animation: `@keyframes dashFadeUp` used by `.dash-tab-panel`

**JavaScript data (inline in seller-dashboard.html):**
```js
products[] // 8 items: {id, name, cat, price, stock, sold, emoji}
orders[]   // 8 orders: {id, customer, product, qty, amount, status, date, avatar}
conversations[] // 4 conversations: {id, name, initial, preview, time, unread, messages[]}
```

**JavaScript functions:**
- `showTab(name)` / `showPanel(name, el)` — tab + sidebar sync
- `buildChart()` — renders bar chart from 7-day data array
- `buildRecentOrders()` — renders 5 most recent orders in overview panel
- `buildTopProducts()` — renders top 5 by `sold` in overview panel
- `renderOrdersTable(list)` — renders orders to `#ordersTable`
- `filterOrders(status, el)` / `searchOrders(q)` / `applyOrderFilters()` — filter logic
- `updateOrderStatus(id, status)` — mutates order in array, re-renders
- `renderProductsTable(list)` — renders products to `#productsTable`
- `searchProducts(q)` / `filterProducts(c)` / `filterByStock(s)` / `applyProductFilters()`
- `editProduct(id)` — stub alert
- `deleteProduct(id)` — removes from array, re-renders
- `openAddProduct()` — stub alert
- `buildChatThreads()` — renders conversation list
- `openConv(id)` — loads a conversation into the chat window
- `renderMessages(msgs)` — renders message bubbles
- `sendMessage()` — appends new message to active conversation
- `saveSettings()` — shows green "Saved!" confirmation on button

---

## 6. Outstanding Issues

### 🔴 Critical — Dashboard CSS mismatch
The `edit.css` dashboard section (appended during the last session) uses the old **unprefixed** class names. The HTML uses **`dash-` prefixed** names. Nothing in the dashboard renders correctly until this is fixed.

**What to do:** In `edit.css`, find the section starting at the comment:
```css
/* ═══════════════════════════════════════════
   SELLER DASHBOARD — body override
   Use <body class="body-dashboard"> on seller-dashboard.html
═══════════════════════════════════════════ */
```
Delete everything from that comment to the end of the file, then append the full dashboard CSS block from the developer's document (document 5 from the last conversation). That CSS already has all the `dash-` prefixed class names and is written to match the HTML exactly.

Also note the body class discrepancy:
- `edit.css` currently targets `body.body-dashboard`
- `seller-dashboard.html` actually uses `<body class="dash">`

The CSS must use `body.dash { ... }` (or change the HTML to `body.body-dashboard` — pick one and be consistent).

---

## 7. Pages Not Yet Built

The following pages have been planned and discussed but not yet created. Each needs its own `.html` file linking `edit.css` and fetching `header.html`.

### 7.1 Registration Page — `register.html`
- Two-step flow: Step 1 — choose role (Buyer or Seller); Step 2 — fill in details
- Buyer fields: name, email, phone, city, password
- Seller fields: all buyer fields + shop name, shop category, shop description, city/town
- Link from login page ("Don't have an account?")
- After registration: buyer → browse page; seller → seller dashboard
- Body class suggestion: `entire-body` (same centered layout as login page)

### 7.2 Public Shop Page — `shop.html`
- Loaded from browse.html via `window.location.href = 'shop.html?id=N'`
- Reads `?id=N` from URL to identify which shop to display
- Layout:
  - Full-width cover/banner image area
  - Shop avatar + name + verified badge + location + category badge
  - Star rating + review count + "Message Seller" button + "Follow Shop" button
  - Tab bar: All Products | Categories | Reviews | About
  - Products grid (same card style as browse page but smaller)
  - Product cards link to `product.html?id=N`

### 7.3 Product Detail Page — `product.html`
- Reads `?id=N` to show a specific product
- Left: product image(s) carousel
- Right: name, price (₣ CFA), shop name (link back to shop), description, stock status, quantity selector, "Add to Cart" and "Buy Now" buttons
- Below: seller info card, related products

### 7.4 Cart Page — `cart.html`
- List of added products with quantity adjusters and remove buttons
- Subtotal, delivery fee, total in ₣ CFA
- "Proceed to Checkout" button → `checkout.html`

### 7.5 Checkout Page — `checkout.html`
- Delivery address (Cameroonian cities dropdown)
- Payment section: MTN Mobile Money (number input + confirm), Orange Money (number input + confirm), Cash on Delivery toggle
- Order summary sidebar
- "Place Order" button → `order-tracking.html`

### 7.6 Order Tracking Page — `order-tracking.html`
- Timeline: Ordered → Confirmed → Shipped → Delivered
- Current status highlighted
- Order details: items, total, seller info
- "Contact Seller" button

### 7.7 Customer Profile Page — `profile.html`
- Order history table (links to tracking)
- Saved/followed shops
- Account settings (name, email, phone, city)

---

## 8. Data Architecture (Current — Client-Side Only)

All data is currently hardcoded in JS arrays inside each HTML file. There is no backend or database. When a real backend is added, these arrays should be replaced with `fetch()` calls to an API.

### Shared shop data (duplicated in browse.html and seller-dashboard.html)
```js
// 12 shops in browse.html
{ id, name, cat, loc, rating, reviews, products, emoji, items[], featured, verified, desc }

// 8 products in seller-dashboard.html
{ id, name, cat, price, stock, sold, emoji }

// 8 orders in seller-dashboard.html
{ id, customer, product, qty, amount, status, date, avatar }

// 4 conversations in seller-dashboard.html
{ id, name, initial, preview, time, unread, messages[] }
```

### Cameroonian cities used throughout
`Buea, Douala, Yaoundé, Bafoussam, Bamenda, Limbe, Ngaoundéré, Maroua, Garoua, Kribi, Kumba, Ebolowa`

### Categories used throughout
`Food & Drinks, Fashion & Clothing, Electronics, Crafts & Art, Services, Agriculture, Beauty & Health, Home & Garden`

---

## 9. Conventions & Rules to Follow

1. **All CSS goes in `edit.css`** — no `<style>` blocks in HTML files
2. **All dashboard CSS classes are prefixed with `dash-`** — do not use unprefixed names for dashboard components
3. **Page-specific body scoping:** `body.search-and-browse` for browse page, `body.dash` for dashboard, `body.entire-body` equivalent for login/register
4. **Header is always loaded via fetch** — never copy the header HTML inline into a page
5. **Fonts must be imported** — `edit.css` already has the `@import` at line 7; don't add it again
6. **CSS variables** — always use `var(--green)`, `var(--red)`, `var(--gold)` etc. — never hardcode `#1a6b3a`
7. **Currency** — always display as `₣ X,XXX` (CFA francs) — no dollar signs
8. **Navigation links** — home → `index.html`, browse → `browse.html`, dashboard → `seller-dashboard.html`, login → `login.html`
9. **Incremental approach** — Abel builds one page at a time; always ask which page to tackle next rather than building multiple at once

---

## 10. Technical Environment

- **Stack:** HTML5 + CSS3 + Vanilla JavaScript only — no React, Vue, Angular, or any JS framework
- **No build process** — files are served as-is
- **Must be served via HTTP** — not opened as `file://` (fetch calls will fail)
- **Fonts:** Loaded from Google Fonts via `@import` in `edit.css`
- **No external JS libraries** — all charts, tables, and interactivity are built from scratch
- **No icon libraries** — all icons are inline SVG paths
- **Browser target:** Modern browsers (Chrome, Firefox, Safari, Edge)

---

## 11. Immediate Next Steps (Priority Order)

1. **Fix `edit.css` dashboard section** — replace the unprefixed dashboard CSS block (from `body.body-dashboard` to end of file) with the `dash-` prefixed version. Also ensure the body selector matches `body.dash` to align with the HTML
2. **Build `register.html`** — completes the auth flow (login → register → dashboard or browse)
3. **Build `shop.html`** — the public-facing shop storefront; connects browse page cards to actual shop content
4. **Build `product.html`** — product detail with Add to Cart
5. **Build `cart.html` and `checkout.html`** — complete the purchase flow with MTN/Orange Money payment options

---

## 12. Developer Notes & Preferences

- Abel works incrementally — one page per session
- When sharing existing code, Abel pastes the current HTML and CSS so the AI has the ground truth
- Abel's preferred workflow: AI generates the HTML file + any new CSS additions needed in `edit.css`
- Always output HTML files ready to drop into the folder — no instructions-only responses when code is requested
- When CSS is being updated, be precise about which section to replace/append rather than rewriting the entire file
- The project is being built in Buea, Cameroon
