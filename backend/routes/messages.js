const express     = require('express');
const db          = require('../db/init');
const requireAuth = require('../middleware/auth');

const router = express.Router();

/* ── GET /api/messages?shopId= ── (thread list for seller OR conversation for buyer) */
router.get('/', requireAuth, (req, res) => {
  const { shopId } = req.query;
  if (!shopId) return res.status(400).json({ error: 'shopId is required' });

  if (req.user.role === 'seller') {
    /* Seller sees list of distinct customers who messaged this shop */
    const threads = db.prepare(`
      SELECT DISTINCT
        CASE WHEN sender_id = (SELECT owner_id FROM shops WHERE id = ?) THEN receiver_id ELSE sender_id END AS customer_id,
        u.name AS customer_name,
        (SELECT text FROM messages m2
           WHERE m2.shop_id = ? AND (m2.sender_id = u.id OR m2.receiver_id = u.id)
           ORDER BY m2.created_at DESC LIMIT 1) AS last_message,
        (SELECT created_at FROM messages m3
           WHERE m3.shop_id = ? AND (m3.sender_id = u.id OR m3.receiver_id = u.id)
           ORDER BY m3.created_at DESC LIMIT 1) AS last_at,
        (SELECT COUNT(*) FROM messages m4
           WHERE m4.shop_id = ? AND m4.sender_id = u.id AND m4.read = 0) AS unread
      FROM messages msg
      JOIN users u ON u.id = CASE WHEN msg.sender_id = (SELECT owner_id FROM shops WHERE id = ?)
                                  THEN msg.receiver_id ELSE msg.sender_id END
      WHERE msg.shop_id = ?
      GROUP BY customer_id
      ORDER BY last_at DESC
    `).all(shopId, shopId, shopId, shopId, shopId, shopId);
    return res.json(threads);
  }

  /* Buyer sees their conversation with this shop */
  const shop = db.prepare('SELECT owner_id FROM shops WHERE id = ?').get(shopId);
  if (!shop) return res.status(404).json({ error: 'Shop not found' });

  const msgs = db.prepare(`
    SELECT m.id, m.sender_id, m.receiver_id, m.text, m.read, m.created_at,
           u.name AS sender_name
    FROM messages m JOIN users u ON m.sender_id = u.id
    WHERE m.shop_id = ? AND (
      (m.sender_id = ? AND m.receiver_id = ?) OR
      (m.sender_id = ? AND m.receiver_id = ?)
    )
    ORDER BY m.created_at ASC
  `).all(shopId, req.user.id, shop.owner_id, shop.owner_id, req.user.id);

  /* mark as read */
  db.prepare('UPDATE messages SET read = 1 WHERE shop_id = ? AND receiver_id = ? AND read = 0')
    .run(shopId, req.user.id);

  res.json(msgs);
});

/* ── POST /api/messages ── { shopId, text } */
router.post('/', requireAuth, (req, res) => {
  const { shopId, text, receiverId } = req.body;
  if (!shopId || !text) return res.status(400).json({ error: 'shopId and text are required' });

  const shop = db.prepare('SELECT owner_id FROM shops WHERE id = ?').get(shopId);
  if (!shop) return res.status(404).json({ error: 'Shop not found' });

  let receiver_id;
  if (req.user.role === 'seller') {
    /* seller replies to a specific customer */
    if (!receiverId) return res.status(400).json({ error: 'receiverId required for seller reply' });
    receiver_id = receiverId;
  } else {
    /* buyer messages the shop owner */
    receiver_id = shop.owner_id;
  }

  const info = db.prepare(
    'INSERT INTO messages (shop_id, sender_id, receiver_id, text) VALUES (?, ?, ?, ?)'
  ).run(shopId, req.user.id, receiver_id, text.trim());

  const msg = db.prepare('SELECT m.*, u.name AS sender_name FROM messages m JOIN users u ON m.sender_id = u.id WHERE m.id = ?').get(info.lastInsertRowid);
  res.status(201).json(msg);
});

/* ── GET /api/messages/unread-total ── (total unread for current user across all shops) */
router.get('/unread-total', requireAuth, (req, res) => {
  const row = db.prepare('SELECT COUNT(*) AS cnt FROM messages WHERE receiver_id = ? AND read = 0').get(req.user.id);
  res.json({ count: row.cnt });
});

/* ── GET /api/messages/unread-count?shopId= ── */
router.get('/unread-count', requireAuth, (req, res) => {
  const { shopId } = req.query;
  if (!shopId) return res.status(400).json({ error: 'shopId required' });
  const row = db.prepare('SELECT COUNT(*) AS cnt FROM messages WHERE shop_id = ? AND receiver_id = ? AND read = 0')
    .get(shopId, req.user.id);
  res.json({ count: row.cnt });
});

module.exports = router;
