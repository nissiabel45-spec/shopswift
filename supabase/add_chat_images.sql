-- ================================================================
-- MIGRATION: Allow image attachments in chat messages
-- Run this in: Supabase Dashboard → SQL Editor → New query
-- ================================================================

-- 1. Add image_url column to messages
ALTER TABLE messages ADD COLUMN IF NOT EXISTS image_url TEXT;

-- 2. Allow text to be NULL (image-only messages have no text)
ALTER TABLE messages ALTER COLUMN text DROP NOT NULL;

-- 3. Create the chat-images storage bucket (public read)
--    Also do this in Supabase Dashboard → Storage → New bucket
--    Name: chat-images, Public: ON
INSERT INTO storage.buckets (id, name, public)
VALUES ('chat-images', 'chat-images', true)
ON CONFLICT (id) DO NOTHING;

-- 4. Allow authenticated users to upload to chat-images
DROP POLICY IF EXISTS "chat_images_insert" ON storage.objects;
CREATE POLICY "chat_images_insert"
  ON storage.objects FOR INSERT
  TO authenticated
  WITH CHECK (bucket_id = 'chat-images');

-- 5. Allow public reads from chat-images
DROP POLICY IF EXISTS "chat_images_select" ON storage.objects;
CREATE POLICY "chat_images_select"
  ON storage.objects FOR SELECT
  USING (bucket_id = 'chat-images');
