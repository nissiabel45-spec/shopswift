-- ============================================================
--  Escrow payment flow (MTN Mobile Money via Edge Function)
--  Money is collected to the PLATFORM account (payment_status = 'held')
--  and only released to the seller after the buyer confirms delivery
--  (payment_status = 'released'). Run in Supabase -> SQL Editor.
--
--  NOTE: secret API keys are NOT stored here or anywhere in the repo.
--  They are set as Edge Function secrets (see momo-payment/index.ts header).
-- ============================================================

-- 1. Escrow state on each order (separate from the fulfilment 'status' column)
ALTER TABLE public.orders ADD COLUMN IF NOT EXISTS payment_status TEXT NOT NULL DEFAULT 'pending'
  CHECK (payment_status IN ('pending','held','released','refunded','failed'));
ALTER TABLE public.orders ADD COLUMN IF NOT EXISTS payment_ref TEXT;

-- 2. Audit trail of every collection (buyer -> platform) and disbursement
--    (platform -> seller). Written only by the Edge Function (service role).
CREATE TABLE IF NOT EXISTS public.payments (
  id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  order_id     UUID REFERENCES public.orders(id) ON DELETE CASCADE,
  direction    TEXT NOT NULL CHECK (direction IN ('collection','disbursement')),
  provider_ref TEXT,
  amount       NUMERIC(12,2),
  status       TEXT NOT NULL DEFAULT 'pending',
  raw          JSONB,
  created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_payments_order ON public.payments(order_id);

-- 3. RLS: a buyer may read payment rows for their own orders. All writes go
--    through the Edge Function using the service-role key, which bypasses RLS.
ALTER TABLE public.payments ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "payments_read_own" ON public.payments;
CREATE POLICY "payments_read_own" ON public.payments FOR SELECT
  USING (EXISTS (SELECT 1 FROM orders o WHERE o.id = order_id AND o.user_id = auth.uid()));
