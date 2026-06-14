-- ── Migration: add map location columns to shops ────────────────
-- Run in: Supabase Dashboard → SQL Editor → New query

ALTER TABLE shops ADD COLUMN IF NOT EXISTS lat         DOUBLE PRECISION;
ALTER TABLE shops ADD COLUMN IF NOT EXISTS lng         DOUBLE PRECISION;
ALTER TABLE shops ADD COLUMN IF NOT EXISTS map_address TEXT;
