const express     = require('express');
const db          = require('../db/init');
const requireAuth = require('../middleware/auth');

const router = express.Router();

/* ── GET /api/orders ── (buyer: own orders | seller: orders for their shop) */
router.get('/', requireAuth, (req, res) => {
  let rows;
  if (req.user.role === 'seller') {
    const shop = db.prepare('SELECT id FROM shops WHERE owner_id = ?').get(req.user.id);
    if (!shop) return res.json([]);
    rows = db.prepare("SELECT * FROM orders WHERE items LIKE ? ORDER BY created_at DESC")
             .all(`%"shop_id":${shop.id}%`);
  } else {
    rows = db.prepare('SELECT * FROM orders WHERE user_id = ? ORDER BY created_at DESC').all(req.user.id);
  }
  res.json(rows.map(r => ({ ...r, items: JSON.parse(r.items) })));
});

/* ── GET /api/orders/:id ── */
router.get('/:id', requireAuth, (req, res) => {
  const order = db.prepare('SELECT * FROM orders WHERE id = ?').get(req.params.id);
  if (!order) return res.status(404).json({ error: 'Order not found' });
  if (order.user_id !== req.user.id && req.user.role !== 'seller') {
    return res.status(403).json({ error: 'Access denied' });
  }
  res.json({ ...order, items: JSON.parse(order.items) });
});

/* ── POST /api/orders ── (buyer) */
router.post('/', requireAuth, (req, res) => {
  const { items, total, delivery_city, delivery_address, payment_method } = req.body;
  if (!items || !items.length || !total) {
    return res.status(400).json({ error: 'items and total are required' });
  }

  const checkStock  = db.prepare('SELECT stock, name FROM products WHERE id = ?');
  const deductStock = db.prepare('UPDATE products SET stock = stock - ?, sold = sold + ? WHERE id = ? AND stock >= ?');
  const insertOrder = db.prepare(
    'INSERT INTO orders (user_id, items, total, delivery_city, delivery_address, payment_method) VALUES (?, ?, ?, ?, ?, ?)'
  );

  try {
    db.exec('BEGIN');

    for (const item of items) {
      const prod = checkStock.get(item.id);
      if (!prod) throw new Error(`Product ${item.id} not found`);
      if (prod.stock < item.qty) throw new Error(`Not enough stock for "${prod.name}"`);
      deductStock.run(item.qty, item.qty, item.id, item.qty);
    }

    const result = insertOrder.run(
      req.user.id, JSON.stringify(items), total,
      delivery_city || null, delivery_address || null, payment_method || null
    );

    db.exec('COMMIT');

    const order = db.prepare('SELECT * FROM orders WHERE id = ?').get(result.lastInsertRowid);
    res.status(201).json({ ...order, items: JSON.parse(order.items) });

  } catch (err) {
    db.exec('ROLLBACK');
    res.status(400).json({ error: err.message });
  }
});

/* ── PUT /api/orders/:id/status ── (seller only) */
router.put('/:id/status', requireAuth, (req, res) => {
  if (req.user.role !== 'seller') return res.status(403).json({ error: 'Sellers only' });
  const { status } = req.body;
  const allowed = ['pending', 'confirmed', 'shipped', 'delivered', 'cancelled'];
  if (!allowed.includes(status)) return res.status(400).json({ error: `status must be one of: ${allowed.join(', ')}` });

  const order = db.prepare('SELECT * FROM orders WHERE id = ?').get(req.params.id);
  if (!order) return res.status(404).json({ error: 'Order not found' });

  db.prepare('UPDATE orders SET status = ? WHERE id = ?').run(status, order.id);
  const updated = db.prepare('SELECT * FROM orders WHERE id = ?').get(order.id);
  res.json({ ...updated, items: JSON.parse(updated.items) });
});

module.exports = router;
