-- ============================================================
--  Live admin notifications: stream product & shop INSERTs over Realtime
--  so the admin gets a toast + badge the moment a seller adds a product
--  or creates a shop. (The ADMIN-link badge also refreshes on page load
--  without this, but this enables the instant toast.)
--  Run in Supabase -> SQL Editor.
-- ============================================================
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_publication_tables
                 WHERE pubname = 'supabase_realtime' AND tablename = 'products') THEN
    ALTER PUBLICATION supabase_realtime ADD TABLE products;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_publication_tables
                 WHERE pubname = 'supabase_realtime' AND tablename = 'shops') THEN
    ALTER PUBLICATION supabase_realtime ADD TABLE shops;
  END IF;
END $$;
