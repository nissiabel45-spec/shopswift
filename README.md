# ShopSwift

Cameroon's online marketplace — a serverless, full-stack e-commerce web app. Shoppers
browse verified shops, pay with Mobile Money (MTN MoMo / Orange Money) or cash on
delivery, and track orders in real time; sellers manage shops and products; an admin
verifies shops, approves products, and moderates reviews.

It is a **static frontend** (HTML + CSS + vanilla JS) that talks directly to a
**Supabase** backend (PostgreSQL + Auth + Realtime + Storage). There is no build step.

## Tech stack
- **Frontend:** HTML5, CSS3 (`assets/edit.css` + `assets/design-system.css`), vanilla JS,
  [Motion One](https://motion.dev) for animation, Leaflet for maps, Tabler Icons.
- **Backend:** Supabase — PostgreSQL (RLS + SECURITY DEFINER RPCs), Auth, Realtime, Storage.
- **Payments:** MeSomb Mobile-Money escrow via a Supabase Edge Function (`supabase/functions/momo-payment`).

## Project structure
```
.
├── index.html                # entry point → redirects to home.html
├── home.html, shop.html, …   # all rendered pages (kept at root for relative links)
├── header.html, footer.html  # shared partials loaded via fetch()
├── supabase.js               # single Supabase API client used by every page
├── assets/                   # css, js (motion), images, icons
├── supabase/                 # database schema, SQL migrations, Edge Functions
├── docs/                     # project report + generators
├── backend/                  # legacy Express/SQLite prototype (NOT used in production)
└── legacy/                   # superseded api.js / script.js (reference only)
```
> The HTML pages stay at the repository root on purpose — every page links to the
> others with relative paths (`href="shop.html"`, `fetch('header.html')`), and the host
> serves them directly. Moving them into subfolders would break those links.

## Run locally
No dependencies needed — serve the folder with any static server:
```bash
python -m http.server 3000
# then open http://localhost:3000
```

## Deploy to Vercel
1. Push this repo to GitHub.
2. In Vercel, **Import** the GitHub repo.
3. Framework preset: **Other** · Build command: **(none)** · Output directory: **`./`** (root).
4. Deploy. Vercel serves the static files; `index.html` sends the root URL to `home.html`.

## Supabase setup
Run the SQL in `supabase/` (start with `schema.sql`, then the `add_*.sql` migrations) in the
Supabase SQL Editor, and create the storage buckets. The project URL and **public anon key**
live in `supabase.js`. Secret keys (e.g. MeSomb) belong only in Edge Function secrets — never
in the frontend.
