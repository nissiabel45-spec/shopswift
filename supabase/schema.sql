-- =============================================================
-- ShopSwift — Supabase Schema
-- Run the entire file in: Supabase Dashboard → SQL Editor → New query
-- =============================================================

-- ── Extensions ────────────────────────────────────────────────
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ── Tables ────────────────────────────────────────────────────

-- Profiles (one row per auth.users row, created by trigger)
CREATE TABLE IF NOT EXISTS profiles (
  id          UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  name        TEXT NOT NULL,
  phone       TEXT,
  city        TEXT,
  role        TEXT NOT NULL DEFAULT 'buyer' CHECK (role IN ('buyer','seller')),
  avatar_url  TEXT,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Shops
CREATE TABLE IF NOT EXISTS shops (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  owner_id        UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  name            TEXT NOT NULL,
  cat             TEXT NOT NULL,
  loc             TEXT NOT NULL,
  description     TEXT,
  emoji           TEXT DEFAULT '🏪',
  logo_url        TEXT,
  phone           TEXT,
  whatsapp        TEXT,
  address         TEXT,
  landmark        TEXT,
  hours           TEXT,
  delivery        TEXT,
  verif_answers   JSONB,
  verif_photo_url TEXT,
  rating          NUMERIC(3,1) DEFAULT 5.0,
  review_count    INT DEFAULT 0,
  featured        BOOLEAN DEFAULT FALSE,
  verified        BOOLEAN DEFAULT FALSE,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Products
CREATE TABLE IF NOT EXISTS products (
  id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  shop_id     UUID NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
  name        TEXT NOT NULL,
  price       NUMERIC(12,2) NOT NULL,
  stock       INT DEFAULT 1,
  sold        INT DEFAULT 0,
  icon        TEXT DEFAULT 'package',
  cat         TEXT,
  description TEXT,
  image_url   TEXT,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Reviews (one per user per shop)
CREATE TABLE IF NOT EXISTS reviews (
  id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  shop_id    UUID NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
  user_id    UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  rating     INT NOT NULL CHECK (rating BETWEEN 1 AND 5),
  text       TEXT NOT NULL CHECK (length(text) >= 5),
  reported   INT DEFAULT 0,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (shop_id, user_id)
);

-- Cart items (per user, per product)
CREATE TABLE IF NOT EXISTS cart_items (
  id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id    UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  product_id UUID NOT NULL REFERENCES products(id) ON DELETE CASCADE,
  qty        INT NOT NULL DEFAULT 1 CHECK (qty > 0),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (user_id, product_id)
);

-- Orders
CREATE TABLE IF NOT EXISTS orders (
  id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id          UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  items            JSONB NOT NULL,
  total            NUMERIC(12,2) NOT NULL,
  status           TEXT NOT NULL DEFAULT 'pending'
                     CHECK (status IN ('pending','confirmed','shipped','delivered','cancelled')),
  delivery_city    TEXT,
  delivery_address TEXT,
  payment_method   TEXT,
  created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Messages
CREATE TABLE IF NOT EXISTS messages (
  id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  shop_id     UUID NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
  sender_id   UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  receiver_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  text        TEXT NOT NULL,
  read        BOOLEAN DEFAULT FALSE,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ── Indexes ───────────────────────────────────────────────────
CREATE INDEX IF NOT EXISTS idx_shops_owner    ON shops(owner_id);
CREATE INDEX IF NOT EXISTS idx_shops_cat      ON shops(cat);
CREATE INDEX IF NOT EXISTS idx_shops_verified ON shops(verified);
CREATE INDEX IF NOT EXISTS idx_products_shop  ON products(shop_id);
CREATE INDEX IF NOT EXISTS idx_products_cat   ON products(cat);
CREATE INDEX IF NOT EXISTS idx_reviews_shop   ON reviews(shop_id);
CREATE INDEX IF NOT EXISTS idx_reviews_user   ON reviews(user_id);
CREATE INDEX IF NOT EXISTS idx_cart_user      ON cart_items(user_id);
CREATE INDEX IF NOT EXISTS idx_orders_user    ON orders(user_id);
CREATE INDEX IF NOT EXISTS idx_messages_shop  ON messages(shop_id);
CREATE INDEX IF NOT EXISTS idx_messages_recv  ON messages(receiver_id, read);

-- ── Trigger: auto-create profile on signup ────────────────────
CREATE OR REPLACE FUNCTION handle_new_user()
RETURNS TRIGGER LANGUAGE plpgsql SECURITY DEFINER SET search_path = public AS $$
BEGIN
  INSERT INTO profiles (id, name, phone, city, role)
  VALUES (
    NEW.id,
    COALESCE(NEW.raw_user_meta_data->>'name', split_part(NEW.email, '@', 1)),
    NEW.raw_user_meta_data->>'phone',
    NEW.raw_user_meta_data->>'city',
    COALESCE(NEW.raw_user_meta_data->>'role', 'buyer')
  )
  ON CONFLICT (id) DO NOTHING;
  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
  AFTER INSERT ON auth.users
  FOR EACH ROW EXECUTE FUNCTION handle_new_user();

-- ── Trigger: recalculate shop rating on review add/remove ─────
CREATE OR REPLACE FUNCTION sync_shop_rating()
RETURNS TRIGGER LANGUAGE plpgsql SECURITY DEFINER AS $$
DECLARE
  v_shop_id UUID := COALESCE(NEW.shop_id, OLD.shop_id);
BEGIN
  UPDATE shops
  SET
    rating       = COALESCE((SELECT ROUND(AVG(rating)::NUMERIC, 1) FROM reviews WHERE shop_id = v_shop_id), 5.0),
    review_count = (SELECT COUNT(*) FROM reviews WHERE shop_id = v_shop_id)
  WHERE id = v_shop_id;
  RETURN COALESCE(NEW, OLD);
END;
$$;

DROP TRIGGER IF EXISTS after_review_change ON reviews;
CREATE TRIGGER after_review_change
  AFTER INSERT OR DELETE ON reviews
  FOR EACH ROW EXECUTE FUNCTION sync_shop_rating();

-- ── RPC: place_order (atomic stock-check + order insert + cart clear) ──
CREATE OR REPLACE FUNCTION place_order(
  p_items            JSONB,
  p_total            NUMERIC,
  p_delivery_city    TEXT    DEFAULT NULL,
  p_delivery_address TEXT    DEFAULT NULL,
  p_payment_method   TEXT    DEFAULT NULL
)
RETURNS JSONB LANGUAGE plpgsql SECURITY DEFINER AS $$
DECLARE
  item      JSONB;
  v_updated INT;
  v_name    TEXT;
  v_order_id UUID;
BEGIN
  IF auth.uid() IS NULL THEN
    RAISE EXCEPTION 'Not authenticated';
  END IF;

  -- Stock check + deduction (atomic per item)
  FOR item IN SELECT * FROM jsonb_array_elements(p_items) LOOP
    SELECT name INTO v_name FROM products WHERE id = (item->>'id')::UUID;
    IF v_name IS NULL THEN
      RAISE EXCEPTION 'Product not found: %', item->>'id';
    END IF;

    UPDATE products
    SET stock = stock - (item->>'qty')::INT,
        sold  = sold  + (item->>'qty')::INT
    WHERE id = (item->>'id')::UUID
      AND stock >= (item->>'qty')::INT;

    GET DIAGNOSTICS v_updated = ROW_COUNT;
    IF v_updated = 0 THEN
      RAISE EXCEPTION 'Not enough stock for "%"', v_name;
    END IF;
  END LOOP;

  -- Insert order
  INSERT INTO orders (user_id, items, total, delivery_city, delivery_address, payment_method)
  VALUES (auth.uid(), p_items, p_total, p_delivery_city, p_delivery_address, p_payment_method)
  RETURNING id INTO v_order_id;

  -- Clear cart
  DELETE FROM cart_items WHERE user_id = auth.uid();

  RETURN jsonb_build_object(
    'id',  v_order_id,
    'ref', 'CMK-' || upper(substring(v_order_id::TEXT, 1, 8))
  );
END;
$$;

-- ── RPC: get seller orders (reads items JSONB) ────────────────
CREATE OR REPLACE FUNCTION get_seller_orders()
RETURNS SETOF orders LANGUAGE plpgsql SECURITY DEFINER AS $$
DECLARE
  v_shop_id UUID;
BEGIN
  SELECT id INTO v_shop_id FROM shops WHERE owner_id = auth.uid() LIMIT 1;
  IF v_shop_id IS NULL THEN RETURN; END IF;

  RETURN QUERY
  SELECT DISTINCT o.*
  FROM orders o, jsonb_array_elements(o.items) item
  WHERE (item->>'shop_id') = v_shop_id::TEXT
  ORDER BY o.created_at DESC;
END;
$$;

-- ── RPC: update_order_status (seller only) ───────────────────
CREATE OR REPLACE FUNCTION update_order_status(p_order_id UUID, p_status TEXT)
RETURNS SETOF orders LANGUAGE plpgsql SECURITY DEFINER AS $$
BEGIN
  IF auth.uid() IS NULL THEN RAISE EXCEPTION 'Not authenticated'; END IF;
  IF NOT EXISTS (SELECT 1 FROM shops WHERE owner_id = auth.uid()) THEN
    RAISE EXCEPTION 'Only sellers can update order status';
  END IF;
  IF p_status NOT IN ('pending','confirmed','shipped','delivered','cancelled') THEN
    RAISE EXCEPTION 'Invalid status: %', p_status;
  END IF;

  UPDATE orders SET status = p_status WHERE id = p_order_id;
  RETURN QUERY SELECT * FROM orders WHERE id = p_order_id;
END;
$$;

-- ── RPC: report_review ───────────────────────────────────────
CREATE OR REPLACE FUNCTION report_review(p_review_id UUID)
RETURNS VOID LANGUAGE plpgsql SECURITY DEFINER AS $$
BEGIN
  IF auth.uid() IS NULL THEN RAISE EXCEPTION 'Not authenticated'; END IF;
  UPDATE reviews SET reported = reported + 1 WHERE id = p_review_id;
END;
$$;

-- ── RPC: get_message_threads (seller: list of customer threads) ─
CREATE OR REPLACE FUNCTION get_message_threads(p_shop_id UUID)
RETURNS TABLE(
  customer_id   UUID,
  customer_name TEXT,
  last_message  TEXT,
  last_at       TIMESTAMPTZ,
  unread        BIGINT
) LANGUAGE plpgsql SECURITY DEFINER AS $$
DECLARE v_owner UUID;
BEGIN
  SELECT owner_id INTO v_owner FROM shops WHERE id = p_shop_id;

  RETURN QUERY
  SELECT
    cid AS customer_id,
    p.name AS customer_name,
    (SELECT m2.text FROM messages m2
       WHERE m2.shop_id = p_shop_id AND (m2.sender_id = cid OR m2.receiver_id = cid)
       ORDER BY m2.created_at DESC LIMIT 1) AS last_message,
    (SELECT m3.created_at FROM messages m3
       WHERE m3.shop_id = p_shop_id AND (m3.sender_id = cid OR m3.receiver_id = cid)
       ORDER BY m3.created_at DESC LIMIT 1) AS last_at,
    (SELECT COUNT(*) FROM messages m4
       WHERE m4.shop_id = p_shop_id AND m4.sender_id = cid AND m4.read = FALSE) AS unread
  FROM (
    SELECT DISTINCT
      CASE WHEN sender_id = v_owner THEN receiver_id ELSE sender_id END AS cid
    FROM messages
    WHERE shop_id = p_shop_id
  ) t
  JOIN profiles p ON p.id = cid
  ORDER BY last_at DESC NULLS LAST;
END;
$$;

-- ── RPC: get_unread_total ────────────────────────────────────
CREATE OR REPLACE FUNCTION get_unread_total()
RETURNS INT LANGUAGE plpgsql SECURITY DEFINER AS $$
BEGIN
  RETURN (SELECT COUNT(*)::INT FROM messages WHERE receiver_id = auth.uid() AND read = FALSE);
END;
$$;

-- ── Row Level Security ────────────────────────────────────────
ALTER TABLE profiles   ENABLE ROW LEVEL SECURITY;
ALTER TABLE shops      ENABLE ROW LEVEL SECURITY;
ALTER TABLE products   ENABLE ROW LEVEL SECURITY;
ALTER TABLE reviews    ENABLE ROW LEVEL SECURITY;
ALTER TABLE cart_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE orders     ENABLE ROW LEVEL SECURITY;
ALTER TABLE messages   ENABLE ROW LEVEL SECURITY;

-- PROFILES
DROP POLICY IF EXISTS "profiles_read"   ON profiles;
DROP POLICY IF EXISTS "profiles_insert" ON profiles;
DROP POLICY IF EXISTS "profiles_update" ON profiles;
CREATE POLICY "profiles_read"   ON profiles FOR SELECT USING (TRUE);
CREATE POLICY "profiles_insert" ON profiles FOR INSERT WITH CHECK (auth.uid() = id);
CREATE POLICY "profiles_update" ON profiles FOR UPDATE USING (auth.uid() = id);

-- SHOPS: public can see verified; owner sees their own even if unverified
DROP POLICY IF EXISTS "shops_read"   ON shops;
DROP POLICY IF EXISTS "shops_insert" ON shops;
DROP POLICY IF EXISTS "shops_update" ON shops;
DROP POLICY IF EXISTS "shops_delete" ON shops;
CREATE POLICY "shops_read"   ON shops FOR SELECT
  USING (verified = TRUE OR owner_id = auth.uid());
CREATE POLICY "shops_insert" ON shops FOR INSERT
  WITH CHECK (
    auth.uid() = owner_id AND
    (SELECT role FROM profiles WHERE id = auth.uid()) = 'seller'
  );
CREATE POLICY "shops_update" ON shops FOR UPDATE USING (owner_id = auth.uid());
CREATE POLICY "shops_delete" ON shops FOR DELETE USING (owner_id = auth.uid());

-- PRODUCTS: public read; shop owner manages
DROP POLICY IF EXISTS "products_read"   ON products;
DROP POLICY IF EXISTS "products_write"  ON products;
CREATE POLICY "products_read"  ON products FOR SELECT USING (TRUE);
CREATE POLICY "products_write" ON products FOR ALL
  USING (EXISTS (SELECT 1 FROM shops WHERE id = shop_id AND owner_id = auth.uid()))
  WITH CHECK (EXISTS (SELECT 1 FROM shops WHERE id = shop_id AND owner_id = auth.uid()));

-- REVIEWS: public reads non-hidden; buyer inserts; owner deletes
DROP POLICY IF EXISTS "reviews_read"   ON reviews;
DROP POLICY IF EXISTS "reviews_insert" ON reviews;
DROP POLICY IF EXISTS "reviews_delete" ON reviews;
DROP POLICY IF EXISTS "reviews_update" ON reviews;
CREATE POLICY "reviews_read"   ON reviews FOR SELECT USING (reported < 3);
CREATE POLICY "reviews_insert" ON reviews FOR INSERT
  WITH CHECK (
    auth.uid() = user_id AND
    (SELECT role FROM profiles WHERE id = auth.uid()) = 'buyer'
  );
CREATE POLICY "reviews_delete" ON reviews FOR DELETE USING (user_id = auth.uid());
CREATE POLICY "reviews_update" ON reviews FOR UPDATE USING (TRUE); -- controlled by RPC

-- CART: users manage their own
DROP POLICY IF EXISTS "cart_own" ON cart_items;
CREATE POLICY "cart_own" ON cart_items FOR ALL
  USING (user_id = auth.uid())
  WITH CHECK (user_id = auth.uid());

-- ORDERS: buyers see own; sellers read via get_seller_orders() rpc (SECURITY DEFINER)
DROP POLICY IF EXISTS "orders_buyer_read"   ON orders;
DROP POLICY IF EXISTS "orders_buyer_insert" ON orders;
DROP POLICY IF EXISTS "orders_update"       ON orders;
CREATE POLICY "orders_buyer_read"   ON orders FOR SELECT USING (user_id = auth.uid());
CREATE POLICY "orders_buyer_insert" ON orders FOR INSERT
  WITH CHECK (auth.uid() = user_id);
CREATE POLICY "orders_update" ON orders FOR UPDATE USING (TRUE); -- via update_order_status RPC

-- MESSAGES: participants only
DROP POLICY IF EXISTS "messages_read"   ON messages;
DROP POLICY IF EXISTS "messages_insert" ON messages;
DROP POLICY IF EXISTS "messages_update" ON messages;
CREATE POLICY "messages_read"   ON messages FOR SELECT
  USING (sender_id = auth.uid() OR receiver_id = auth.uid());
CREATE POLICY "messages_insert" ON messages FOR INSERT
  WITH CHECK (sender_id = auth.uid());
CREATE POLICY "messages_update" ON messages FOR UPDATE
  USING (receiver_id = auth.uid());

-- ── Storage Buckets ──────────────────────────────────────────
-- Create these in Supabase Dashboard → Storage → New Bucket, then run policies below.
-- Bucket names: shop-images (public), product-images (public), verif-photos (private)

-- STORAGE POLICIES (run after creating buckets in the dashboard)
-- Replace INSERT with your actual bucket creation if using service role.

DO $$
BEGIN
  -- Shop images bucket
  INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
  VALUES ('shop-images', 'shop-images', TRUE, 5242880, ARRAY['image/jpeg','image/png','image/webp'])
  ON CONFLICT (id) DO NOTHING;

  -- Product images bucket
  INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
  VALUES ('product-images', 'product-images', TRUE, 5242880, ARRAY['image/jpeg','image/png','image/webp'])
  ON CONFLICT (id) DO NOTHING;

  -- Verification photos (private)
  INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
  VALUES ('verif-photos', 'verif-photos', FALSE, 10485760, ARRAY['image/jpeg','image/png','image/webp'])
  ON CONFLICT (id) DO NOTHING;
END $$;

-- Storage RLS
DROP POLICY IF EXISTS "shop_images_public_read"  ON storage.objects;
DROP POLICY IF EXISTS "shop_images_auth_write"   ON storage.objects;
DROP POLICY IF EXISTS "product_images_public_read" ON storage.objects;
DROP POLICY IF EXISTS "product_images_auth_write"  ON storage.objects;
DROP POLICY IF EXISTS "verif_photos_auth_read"   ON storage.objects;
DROP POLICY IF EXISTS "verif_photos_auth_write"  ON storage.objects;

CREATE POLICY "shop_images_public_read"    ON storage.objects FOR SELECT USING (bucket_id = 'shop-images');
CREATE POLICY "shop_images_auth_write"     ON storage.objects FOR INSERT WITH CHECK (bucket_id = 'shop-images' AND auth.uid() IS NOT NULL);
CREATE POLICY "product_images_public_read" ON storage.objects FOR SELECT USING (bucket_id = 'product-images');
CREATE POLICY "product_images_auth_write"  ON storage.objects FOR INSERT WITH CHECK (bucket_id = 'product-images' AND auth.uid() IS NOT NULL);
CREATE POLICY "verif_photos_auth_read"     ON storage.objects FOR SELECT USING (bucket_id = 'verif-photos' AND auth.uid() IS NOT NULL);
CREATE POLICY "verif_photos_auth_write"    ON storage.objects FOR INSERT WITH CHECK (bucket_id = 'verif-photos' AND auth.uid() IS NOT NULL);

-- ── Enable Realtime ──────────────────────────────────────────
-- In Supabase Dashboard → Database → Replication, enable these tables:
-- orders, messages
-- Or run:
DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_publication_tables
    WHERE pubname = 'supabase_realtime' AND tablename = 'orders'
  ) THEN
    ALTER PUBLICATION supabase_realtime ADD TABLE orders;
  END IF;

  IF NOT EXISTS (
    SELECT 1 FROM pg_publication_tables
    WHERE pubname = 'supabase_realtime' AND tablename = 'messages'
  ) THEN
    ALTER PUBLICATION supabase_realtime ADD TABLE messages;
  END IF;
END $$;
