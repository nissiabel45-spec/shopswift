const express     = require('express');
const db          = require('../db/init');
const requireAuth = require('../middleware/auth');

const router = express.Router();

/* ── GET /api/products ── (public, ?shopId=&cat=&q=&minPrice=&maxPrice=) */
router.get('/', (req, res) => {
  const { shopId, cat, q, minPrice, maxPrice } = req.query;
  let sql = 'SELECT p.*, s.name AS shop_name, s.loc AS shop_loc FROM products p JOIN shops s ON p.shop_id = s.id WHERE 1=1';
  const args = [];

  if (shopId)   { sql += ' AND p.shop_id = ?';     args.push(shopId); }
  if (cat)      { sql += ' AND p.cat = ?';          args.push(cat); }
  if (q)        { sql += ' AND p.name LIKE ?';      args.push(`%${q}%`); }
  if (minPrice) { sql += ' AND p.price >= ?';       args.push(Number(minPrice)); }
  if (maxPrice) { sql += ' AND p.price <= ?';       args.push(Number(maxPrice)); }

  sql += ' ORDER BY p.created_at DESC';
  res.json(db.prepare(sql).all(...args));
});

/* ── GET /api/products/:id ── (public) */
router.get('/:id', (req, res) => {
  const row = db.prepare(
    'SELECT p.*, s.name AS shop_name, s.loc AS shop_loc FROM products p JOIN shops s ON p.shop_id = s.id WHERE p.id = ?'
  ).get(req.params.id);
  if (!row) return res.status(404).json({ error: 'Product not found' });
  res.json(row);
});

/* ── POST /api/products ── (seller, must own the shop) */
router.post('/', requireAuth, (req, res) => {
  const { shop_id, name, price, stock, emoji, cat, description, image } = req.body;
  if (!shop_id || !name || price == null) {
    return res.status(400).json({ error: 'shop_id, name and price are required' });
  }

  const shop = db.prepare('SELECT owner_id FROM shops WHERE id = ?').get(shop_id);
  if (!shop)                          return res.status(404).json({ error: 'Shop not found' });
  if (shop.owner_id !== req.user.id)  return res.status(403).json({ error: 'Not your shop' });

  const info = db.prepare(
    'INSERT INTO products (shop_id, name, price, stock, emoji, cat, description, image) VALUES (?, ?, ?, ?, ?, ?, ?, ?)'
  ).run(shop_id, name, Number(price), Number(stock) || 1, emoji || '🛍️', cat || null, description || null, image || null);

  res.status(201).json(db.prepare('SELECT * FROM products WHERE id = ?').get(info.lastInsertRowid));
});

/* ── PUT /api/products/:id ── (seller, must own the shop) */
router.put('/:id', requireAuth, (req, res) => {
  const product = db.prepare('SELECT p.*, s.owner_id FROM products p JOIN shops s ON p.shop_id = s.id WHERE p.id = ?').get(req.params.id);
  if (!product)                           return res.status(404).json({ error: 'Product not found' });
  if (product.owner_id !== req.user.id)   return res.status(403).json({ error: 'Not your product' });

  const { name, price, stock, emoji, cat, description, image } = req.body;
  db.prepare(
    'UPDATE products SET name=?, price=?, stock=?, emoji=?, cat=?, description=?, image=? WHERE id=?'
  ).run(
    name        || product.name,
    price  != null ? Number(price)  : product.price,
    stock  != null ? Number(stock)  : product.stock,
    emoji       || product.emoji,
    cat         ?? product.cat,
    description ?? product.description,
    image       ?? product.image,
    product.id
  );

  res.json(db.prepare('SELECT * FROM products WHERE id = ?').get(product.id));
});

/* ── DELETE /api/products/:id ── (seller, must own the shop) */
router.delete('/:id', requireAuth, (req, res) => {
  const product = db.prepare('SELECT p.*, s.owner_id FROM products p JOIN shops s ON p.shop_id = s.id WHERE p.id = ?').get(req.params.id);
  if (!product)                          return res.status(404).json({ error: 'Product not found' });
  if (product.owner_id !== req.user.id)  return res.status(403).json({ error: 'Not your product' });

  db.prepare('DELETE FROM products WHERE id = ?').run(product.id);
  res.json({ message: 'Product deleted' });
});

module.exports = router;
