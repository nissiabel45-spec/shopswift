-- ================================================================
-- MIGRATION: Dual-confirm delivery
-- Run this in: Supabase Dashboard → SQL Editor → New query
-- ================================================================

-- 1. Add buyer_confirmed column (seller marks delivered, buyer must also confirm)
ALTER TABLE orders ADD COLUMN IF NOT EXISTS buyer_confirmed BOOLEAN DEFAULT FALSE;

-- 2. RPC for buyer to confirm receipt
CREATE OR REPLACE FUNCTION buyer_confirm_delivery(p_order_id UUID)
RETURNS void LANGUAGE plpgsql SECURITY DEFINER AS $$
BEGIN
  -- Only the order's buyer can call this
  IF NOT EXISTS (
    SELECT 1 FROM orders WHERE id = p_order_id AND user_id = auth.uid()
  ) THEN
    RAISE EXCEPTION 'Not authorized: only the buyer of this order can confirm delivery';
  END IF;

  -- Seller must have already marked it delivered
  IF NOT EXISTS (
    SELECT 1 FROM orders WHERE id = p_order_id AND status = 'delivered'
  ) THEN
    RAISE EXCEPTION 'The seller has not yet marked this order as delivered';
  END IF;

  UPDATE orders SET buyer_confirmed = TRUE WHERE id = p_order_id;
END;
$$;

GRANT EXECUTE ON FUNCTION buyer_confirm_delivery(UUID) TO authenticated;
