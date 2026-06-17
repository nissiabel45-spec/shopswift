-- ============================================================
--  ShopSwift Admin Dashboard — full backend
--  Adds an admin role and every procedure the dashboard uses:
--  product approval, shop verification, and review moderation.
--  Idempotent & non-destructive. Run in Supabase -> SQL Editor.
-- ============================================================

-- 1. Allow an 'admin' role on profiles
ALTER TABLE public.profiles DROP CONSTRAINT IF EXISTS profiles_role_check;
ALTER TABLE public.profiles
  ADD CONSTRAINT profiles_role_check CHECK (role IN ('buyer','seller','admin'));

-- 2. Columns the application reads/writes
ALTER TABLE public.products ADD COLUMN IF NOT EXISTS approved        BOOLEAN DEFAULT FALSE;
ALTER TABLE public.products ADD COLUMN IF NOT EXISTS image_url       TEXT;
ALTER TABLE public.products ADD COLUMN IF NOT EXISTS video_url       TEXT;
ALTER TABLE public.shops    ADD COLUMN IF NOT EXISTS verif_answers   JSONB;
ALTER TABLE public.shops    ADD COLUMN IF NOT EXISTS verif_photo_url TEXT;
ALTER TABLE public.reviews  ADD COLUMN IF NOT EXISTS reported        INT DEFAULT 0;

-- 3. Grandfather existing products as approved so the live site is not emptied
UPDATE public.products SET approved = TRUE WHERE approved IS NOT TRUE;

-- 4. Admin check helper
CREATE OR REPLACE FUNCTION is_admin()
RETURNS BOOLEAN LANGUAGE sql SECURITY DEFINER SET search_path = public AS $$
  SELECT EXISTS (SELECT 1 FROM profiles WHERE id = auth.uid() AND role = 'admin');
$$;

-- 5. Products: public sees only approved; owner sees own; admin sees all
DROP POLICY IF EXISTS "products_read" ON public.products;
CREATE POLICY "products_read" ON public.products FOR SELECT
  USING (
    approved = TRUE
    OR EXISTS (SELECT 1 FROM shops WHERE id = shop_id AND owner_id = auth.uid())
    OR is_admin()
  );

-- 6. Product approval procedures
CREATE OR REPLACE FUNCTION admin_set_product_approved(p_product_id UUID, p_approved BOOLEAN)
RETURNS VOID LANGUAGE plpgsql SECURITY DEFINER SET search_path = public AS $$
BEGIN
  IF NOT is_admin() THEN RAISE EXCEPTION 'Not authorized'; END IF;
  UPDATE products SET approved = p_approved WHERE id = p_product_id;
END;
$$;

CREATE OR REPLACE FUNCTION admin_delete_product(p_product_id UUID)
RETURNS VOID LANGUAGE plpgsql SECURITY DEFINER SET search_path = public AS $$
BEGIN
  IF NOT is_admin() THEN RAISE EXCEPTION 'Not authorized'; END IF;
  DELETE FROM products WHERE id = p_product_id;
END;
$$;

-- 7. Shop verification procedures
CREATE OR REPLACE FUNCTION admin_set_shop_verified(p_shop_id UUID, p_verified BOOLEAN)
RETURNS VOID LANGUAGE plpgsql SECURITY DEFINER SET search_path = public AS $$
BEGIN
  IF NOT is_admin() THEN RAISE EXCEPTION 'Not authorized'; END IF;
  UPDATE shops SET verified = p_verified WHERE id = p_shop_id;
END;
$$;

CREATE OR REPLACE FUNCTION admin_delete_shop(p_shop_id UUID)
RETURNS VOID LANGUAGE plpgsql SECURITY DEFINER SET search_path = public AS $$
BEGIN
  IF NOT is_admin() THEN RAISE EXCEPTION 'Not authorized'; END IF;
  DELETE FROM shops WHERE id = p_shop_id;
END;
$$;

-- 8. Reported-review moderation (bypasses the public "reported < 3" read rule)
CREATE OR REPLACE FUNCTION admin_list_reported_reviews()
RETURNS TABLE (
  id UUID, shop_id UUID, shop_name TEXT, reviewer_name TEXT,
  rating INT, text TEXT, reported INT, created_at TIMESTAMPTZ
)
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public AS $$
BEGIN
  IF NOT is_admin() THEN RAISE EXCEPTION 'Not authorized'; END IF;
  RETURN QUERY
  SELECT r.id, r.shop_id, s.name, p.name, r.rating, r.text, r.reported, r.created_at
  FROM reviews r
  LEFT JOIN shops s    ON s.id = r.shop_id
  LEFT JOIN profiles p ON p.id = r.user_id
  WHERE r.reported > 0
  ORDER BY r.reported DESC, r.created_at DESC;
END;
$$;

CREATE OR REPLACE FUNCTION admin_delete_review(p_review_id UUID)
RETURNS VOID LANGUAGE plpgsql SECURITY DEFINER SET search_path = public AS $$
BEGIN
  IF NOT is_admin() THEN RAISE EXCEPTION 'Not authorized'; END IF;
  DELETE FROM reviews WHERE id = p_review_id;
END;
$$;

CREATE OR REPLACE FUNCTION admin_dismiss_review_reports(p_review_id UUID)
RETURNS VOID LANGUAGE plpgsql SECURITY DEFINER SET search_path = public AS $$
BEGIN
  IF NOT is_admin() THEN RAISE EXCEPTION 'Not authorized'; END IF;
  UPDATE reviews SET reported = 0 WHERE id = p_review_id;
END;
$$;

-- 9. Dashboard overview counts
CREATE OR REPLACE FUNCTION admin_stats()
RETURNS JSON LANGUAGE plpgsql SECURITY DEFINER SET search_path = public AS $$
DECLARE result JSON;
BEGIN
  IF NOT is_admin() THEN RAISE EXCEPTION 'Not authorized'; END IF;
  SELECT json_build_object(
    'shops',             (SELECT COUNT(*) FROM shops),
    'verified_shops',    (SELECT COUNT(*) FROM shops WHERE verified),
    'pending_shops',     (SELECT COUNT(*) FROM shops WHERE NOT verified),
    'users',             (SELECT COUNT(*) FROM profiles),
    'sellers',           (SELECT COUNT(*) FROM profiles WHERE role = 'seller'),
    'buyers',            (SELECT COUNT(*) FROM profiles WHERE role = 'buyer'),
    'products',          (SELECT COUNT(*) FROM products),
    'approved_products', (SELECT COUNT(*) FROM products WHERE approved),
    'pending_products',  (SELECT COUNT(*) FROM products WHERE NOT approved),
    'orders',            (SELECT COUNT(*) FROM orders),
    'reviews',           (SELECT COUNT(*) FROM reviews),
    'reported_reviews',  (SELECT COUNT(*) FROM reviews WHERE reported > 0)
  ) INTO result;
  RETURN result;
END;
$$;

-- 10. Execution grants (each function still checks is_admin() internally)
GRANT EXECUTE ON FUNCTION is_admin()                                TO authenticated;
GRANT EXECUTE ON FUNCTION admin_set_product_approved(UUID, BOOLEAN) TO authenticated;
GRANT EXECUTE ON FUNCTION admin_delete_product(UUID)                TO authenticated;
GRANT EXECUTE ON FUNCTION admin_set_shop_verified(UUID, BOOLEAN)    TO authenticated;
GRANT EXECUTE ON FUNCTION admin_delete_shop(UUID)                   TO authenticated;
GRANT EXECUTE ON FUNCTION admin_list_reported_reviews()             TO authenticated;
GRANT EXECUTE ON FUNCTION admin_delete_review(UUID)                 TO authenticated;
GRANT EXECUTE ON FUNCTION admin_dismiss_review_reports(UUID)        TO authenticated;
GRANT EXECUTE ON FUNCTION admin_stats()                             TO authenticated;

-- ============================================================
--  Promote a user to admin (run once, replace the email):
-- UPDATE public.profiles SET role = 'admin'
--   WHERE id = (SELECT id FROM auth.users WHERE email = 'you@example.com');
-- ============================================================
