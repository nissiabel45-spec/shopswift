const express     = require('express');
const db          = require('../db/init');
const requireAuth = require('../middleware/auth');

const router = express.Router();

function getCart(userId) {
  return db.prepare(`
    SELECT ci.id, ci.qty, p.id AS product_id, p.name, p.price, p.stock, p.emoji, p.image, s.name AS shop_name
    FROM cart_items ci
    JOIN products p ON ci.product_id = p.id
    JOIN shops    s ON p.shop_id = s.id
    WHERE ci.user_id = ?
  `).all(userId);
}

/* ── GET /api/cart ── */
router.get('/', requireAuth, (req, res) => {
  res.json(getCart(req.user.id));
});

/* ── POST /api/cart ── { product_id, qty } */
router.post('/', requireAuth, (req, res) => {
  const { product_id, qty = 1 } = req.body;
  if (!product_id) return res.status(400).json({ error: 'product_id is required' });

  const prod = db.prepare('SELECT id, stock FROM products WHERE id = ?').get(product_id);
  if (!prod)           return res.status(404).json({ error: 'Product not found' });
  if (prod.stock < 1)  return res.status(400).json({ error: 'Out of stock' });

  db.prepare(`
    INSERT INTO cart_items (user_id, product_id, qty) VALUES (?, ?, ?)
    ON CONFLICT(user_id, product_id) DO UPDATE SET qty = qty + excluded.qty
  `).run(req.user.id, product_id, Number(qty));

  res.json(getCart(req.user.id));
});

/* ── PUT /api/cart/:productId ── { qty } */
router.put('/:productId', requireAuth, (req, res) => {
  const qty = Number(req.body.qty);
  if (qty < 1) {
    db.prepare('DELETE FROM cart_items WHERE user_id = ? AND product_id = ?').run(req.user.id, req.params.productId);
  } else {
    db.prepare('UPDATE cart_items SET qty = ? WHERE user_id = ? AND product_id = ?').run(qty, req.user.id, req.params.productId);
  }
  res.json(getCart(req.user.id));
});

/* ── DELETE /api/cart/:productId ── */
router.delete('/:productId', requireAuth, (req, res) => {
  db.prepare('DELETE FROM cart_items WHERE user_id = ? AND product_id = ?').run(req.user.id, req.params.productId);
  res.json(getCart(req.user.id));
});

/* ── DELETE /api/cart ── clear entire cart */
router.delete('/', requireAuth, (req, res) => {
  db.prepare('DELETE FROM cart_items WHERE user_id = ?').run(req.user.id);
  res.json([]);
});

module.exports = router;
