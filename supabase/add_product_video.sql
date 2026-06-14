-- ── Migration: add video_url column to products ─────────────────
-- Run in: Supabase Dashboard → SQL Editor → New query

ALTER TABLE products ADD COLUMN IF NOT EXISTS video_url TEXT;

-- Create public product-videos storage bucket
INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES (
  'product-videos',
  'product-videos',
  TRUE,
  104857600,   -- 100 MB
  ARRAY['video/mp4','video/quicktime','video/webm','video/x-msvideo','video/avi']
)
ON CONFLICT (id) DO NOTHING;

-- Storage policies for product-videos
DROP POLICY IF EXISTS "product_videos_public_read"  ON storage.objects;
DROP POLICY IF EXISTS "product_videos_auth_write"   ON storage.objects;

CREATE POLICY "product_videos_public_read"
  ON storage.objects FOR SELECT
  USING (bucket_id = 'product-videos');

CREATE POLICY "product_videos_auth_write"
  ON storage.objects FOR INSERT
  WITH CHECK (bucket_id = 'product-videos' AND auth.uid() IS NOT NULL);
