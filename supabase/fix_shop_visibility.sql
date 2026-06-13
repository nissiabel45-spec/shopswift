-- ================================================================
-- FIX: Make all shops visible to buyers
-- Run this in: Supabase Dashboard → SQL Editor → New query
-- ================================================================

-- 1. Mark ALL existing shops as verified so they appear on browse page
UPDATE shops SET verified = TRUE WHERE verified = FALSE OR verified IS NULL;

-- 2. Replace the restrictive SELECT policy with a fully open one
--    (verified column becomes a display badge only, not a visibility gate)
DROP POLICY IF EXISTS "shops_read" ON shops;
CREATE POLICY "shops_read" ON shops FOR SELECT USING (TRUE);
