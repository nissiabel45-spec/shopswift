const express     = require('express');
const db          = require('../db/init');
const requireAuth = require('../middleware/auth');

const router = express.Router();

/* ── GET /api/shops ── (public, with optional ?cat=&city=&q=&verified=) */
router.get('/', (req, res) => {
  const { cat, city, q, verified } = req.query;
  let sql    = 'SELECT s.*, u.name AS owner_name FROM shops s JOIN users u ON s.owner_id = u.id WHERE 1=1';
  const args = [];

  if (verified !== 'false') { sql += ' AND s.verified = 1'; }
  if (cat)  { sql += ' AND s.cat = ?';                   args.push(cat); }
  if (city) { sql += ' AND s.loc LIKE ?';                args.push(`%${city}%`); }
  if (q)    { sql += ' AND s.name LIKE ?';               args.push(`%${q}%`); }

  sql += ' ORDER BY s.created_at DESC';

  const rows = db.prepare(sql).all(...args);
  res.json(rows);
});

/* ── GET /api/shops/:id ── (public) */
router.get('/:id', (req, res) => {
  const shop = db.prepare(
    'SELECT s.*, u.name AS owner_name, u.email AS owner_email FROM shops s JOIN users u ON s.owner_id = u.id WHERE s.id = ?'
  ).get(req.params.id);
  if (!shop) return res.status(404).json({ error: 'Shop not found' });

  const products = db.prepare(
    'SELECT id, name, price, stock, sold, emoji, cat, description, image FROM products WHERE shop_id = ?'
  ).all(shop.id);

  res.json({ ...shop, items: products });
});

/* ── POST /api/shops ── (seller only) */
router.post('/', requireAuth, (req, res) => {
  if (req.user.role !== 'seller') return res.status(403).json({ error: 'Only sellers can create shops' });

  const { name, cat, loc, description, emoji, logo, phone, whatsapp,
          address, landmark, hours, delivery, verif_answers, verif_photo } = req.body;
  if (!name || !cat || !loc) return res.status(400).json({ error: 'name, cat and loc are required' });

  const existing = db.prepare('SELECT id FROM shops WHERE owner_id = ?').get(req.user.id);
  if (existing) return res.status(409).json({ error: 'You already have a shop', shopId: existing.id });

  const info = db.prepare(`
    INSERT INTO shops
      (owner_id, name, cat, loc, description, emoji, logo, phone, whatsapp,
       address, landmark, hours, delivery, verif_answers, verif_photo)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
  `).run(req.user.id, name, cat, loc, description || null, emoji || '🏪',
         logo || null, phone || null, whatsapp || null,
         address || null, landmark || null, hours || null, delivery || null,
         verif_answers || null, verif_photo || null);

  const shop = db.prepare('SELECT * FROM shops WHERE id = ?').get(info.lastInsertRowid);
  res.status(201).json(shop);
});

/* ── PUT /api/shops/:id ── (owner only) */
router.put('/:id', requireAuth, (req, res) => {
  const shop = db.prepare('SELECT * FROM shops WHERE id = ?').get(req.params.id);
  if (!shop)                           return res.status(404).json({ error: 'Shop not found' });
  if (shop.owner_id !== req.user.id)   return res.status(403).json({ error: 'Not your shop' });

  const { name, cat, loc, description, emoji, logo, phone, whatsapp, address, landmark, hours, delivery } = req.body;
  db.prepare(`UPDATE shops SET name=?, cat=?, loc=?, description=?, emoji=?, logo=?,
    phone=?, whatsapp=?, address=?, landmark=?, hours=?, delivery=? WHERE id=?`
  ).run(
    name        || shop.name,
    cat         || shop.cat,
    loc         || shop.loc,
    description ?? shop.description,
    emoji       || shop.emoji,
    logo        ?? shop.logo,
    phone       ?? shop.phone,
    whatsapp    ?? shop.whatsapp,
    address     ?? shop.address,
    landmark    ?? shop.landmark,
    hours       ?? shop.hours,
    delivery    ?? shop.delivery,
    shop.id
  );

  res.json(db.prepare('SELECT * FROM shops WHERE id = ?').get(shop.id));
});

/* ── DELETE /api/shops/:id ── (owner only) */
router.delete('/:id', requireAuth, (req, res) => {
  const shop = db.prepare('SELECT * FROM shops WHERE id = ?').get(req.params.id);
  if (!shop)                          return res.status(404).json({ error: 'Shop not found' });
  if (shop.owner_id !== req.user.id)  return res.status(403).json({ error: 'Not your shop' });

  db.prepare('DELETE FROM shops WHERE id = ?').run(shop.id);
  res.json({ message: 'Shop deleted' });
});

/* ── GET /api/shops/:id/products ── (public) */
router.get('/:id/products', (req, res) => {
  const products = db.prepare(
    'SELECT * FROM products WHERE shop_id = ? ORDER BY created_at DESC'
  ).all(req.params.id);
  res.json(products);
});

module.exports = router;
