// ============================================================
//  ShopSwift — MTN/Orange Mobile Money escrow via MeSomb
//  (Supabase Edge Function)
// ============================================================
//  Secrets are read from the environment — NEVER hardcode keys here.
//  Set them once (use your ROTATED MeSomb keys, not the leaked ones):
//
//    supabase secrets set MESOMB_APPLICATION_KEY=<application key>
//    supabase secrets set MESOMB_ACCESS_KEY=<access key>
//    supabase secrets set MESOMB_SECRET_KEY=<secret key>
//    # SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are injected automatically.
//
//  Deploy:  supabase functions deploy momo-payment --no-verify-jwt
//
//  Escrow flow (MeSomb holds the collected funds in your application balance):
//    initiate -> makeCollect: buyer pays into the PLATFORM MeSomb account
//                 => on success, order.payment_status = 'held'
//    release  -> makeDeposit: pay the seller, but ONLY after the buyer has
//                 confirmed delivery => order.payment_status = 'released'
// ============================================================
import { createClient } from "https://esm.sh/@supabase/supabase-js@2";
import { PaymentOperation, RandomGenerator } from "https://esm.sh/@hachther/mesomb@1.1.4";

const APP_KEY    = Deno.env.get("MESOMB_APPLICATION_KEY") ?? "";
const ACCESS_KEY = Deno.env.get("MESOMB_ACCESS_KEY") ?? "";
const SECRET_KEY = Deno.env.get("MESOMB_SECRET_KEY") ?? "";
const SB_URL     = Deno.env.get("SUPABASE_URL") ?? "";
const SB_SERVICE = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY") ?? "";

const admin = createClient(SB_URL, SB_SERVICE);
const payment = new PaymentOperation({ applicationKey: APP_KEY, accessKey: ACCESS_KEY, secretKey: SECRET_KEY });

const cors = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, content-type",
};
const json = (b: unknown, status = 200) =>
  new Response(JSON.stringify(b), { status, headers: { ...cors, "Content-Type": "application/json" } });

// Map the order's payment_method / a passed value to a MeSomb service code.
function toService(v?: string): "MTN" | "ORANGE" {
  return String(v ?? "").toLowerCase().includes("orange") ? "ORANGE" : "MTN";
}

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: cors });
  const body = await req.json().catch(() => ({}));
  const url = new URL(req.url);
  const action = url.searchParams.get("action") ?? body.action;

  try {
    // ── 1. Buyer pays → collect into the platform account (escrow hold) ──
    if (action === "initiate") {
      const { order_id, amount, phone, service } = body;
      if (!order_id || !amount || !phone) return json({ ok: false, error: "order_id, amount, phone required" }, 400);

      let resp;
      try {
        resp = await payment.makeCollect({
          amount: Number(amount),
          service: toService(service),
          payer: String(phone),
          nonce: RandomGenerator.nonce(),
          trxID: String(order_id),
        });
      } catch (e) {
        await admin.from("payments").insert({ order_id, direction: "collection", amount, status: "failed", raw: { error: String(e) } });
        await admin.from("orders").update({ payment_status: "failed" }).eq("id", order_id);
        return json({ ok: false, error: String(e) }, 402);
      }

      const success = resp.isOperationSuccess() && resp.isTransactionSuccess();
      const tx = resp.transaction ?? {};
      await admin.from("payments").insert({
        order_id, direction: "collection", amount,
        provider_ref: tx.pk ?? null, status: success ? "successful" : "failed", raw: tx,
      });
      await admin.from("orders").update({
        payment_status: success ? "held" : "failed",
        payment_ref: tx.pk ?? null,
      }).eq("id", order_id);

      return json({ ok: success, held: success, transaction: tx });
    }

    // ── 2. Buyer confirmed delivery → release funds to the seller ──
    if (action === "release") {
      const { order_id } = body;
      const { data: order } = await admin.from("orders").select("*").eq("id", order_id).single();
      if (!order) return json({ ok: false, error: "order not found" }, 404);
      if (order.payment_status !== "held") return json({ ok: false, error: "payment is not held" }, 400);
      if (!order.buyer_confirmed || order.status !== "delivered")
        return json({ ok: false, error: "buyer has not confirmed delivery" }, 400);

      // Seller payout number: order.items snapshot carries shop_id; read the shop.
      const shopId = order.items?.[0]?.shop_id;
      const { data: shop } = await admin.from("shops").select("phone, whatsapp").eq("id", shopId).single();
      const sellerPhone = shop?.whatsapp || shop?.phone;
      if (!sellerPhone) return json({ ok: false, error: "seller payout number missing" }, 400);

      let resp;
      try {
        resp = await payment.makeDeposit({
          amount: Number(order.total),
          service: toService(order.payment_method),
          receiver: String(sellerPhone),
          nonce: RandomGenerator.nonce(),
          trxID: `REL-${order_id}`,
        });
      } catch (e) {
        await admin.from("payments").insert({ order_id, direction: "disbursement", amount: order.total, status: "failed", raw: { error: String(e) } });
        return json({ ok: false, error: String(e) }, 402);
      }

      const success = resp.isOperationSuccess() && resp.isTransactionSuccess();
      const tx = resp.transaction ?? {};
      await admin.from("payments").insert({
        order_id, direction: "disbursement", amount: order.total,
        provider_ref: tx.pk ?? null, status: success ? "successful" : "failed", raw: tx,
      });
      if (success) await admin.from("orders").update({ payment_status: "released" }).eq("id", order_id);

      return json({ ok: success, released: success, transaction: tx });
    }

    return json({ ok: false, error: "unknown action" }, 400);
  } catch (e) {
    return json({ ok: false, error: String(e) }, 500);
  }
});
