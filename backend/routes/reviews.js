const express     = require('express');
const db          = require('../db/init');
const requireAuth = require('../middleware/auth');

const router = express.Router();

/* ── GET /api/reviews/my ── (logged-in buyer: their own reviews) */
router.get('/my', requireAuth, (req, res) => {
  const rows = db.prepare(`
    SELECT r.*, s.name AS shop_name
    FROM reviews r
    JOIN shops s ON s.id = r.shop_id
    WHERE r.user_id = ?
    ORDER BY r.created_at DESC
  `).all(req.user.id);
  res.json(rows);
});

/* ── GET /api/reviews?shopId= ── (public) */
router.get('/', (req, res) => {
  const { shopId } = req.query;
  if (!shopId) return res.status(400).json({ error: 'shopId is required' });
  const rows = db.prepare(
    'SELECT id, author, rating, text, reported, created_at FROM reviews WHERE shop_id = ? AND reported < 3 ORDER BY created_at DESC'
  ).all(shopId);
  res.json(rows);
});

/* ── POST /api/reviews ── (buyer only, one per shop per email) */
router.post('/', requireAuth, (req, res) => {
  if (req.user.role !== 'buyer') return res.status(403).json({ error: 'Only customers can leave reviews' });

  const { shop_id, rating, text } = req.body;
  if (!shop_id || !rating || !text) return res.status(400).json({ error: 'shop_id, rating and text are required' });
  if (rating < 1 || rating > 5)     return res.status(400).json({ error: 'rating must be 1–5' });
  if (text.trim().length < 5)       return res.status(400).json({ error: 'Review is too short' });

  const user = db.prepare('SELECT name, email FROM users WHERE id = ?').get(req.user.id);
  if (!user) return res.status(404).json({ error: 'User not found' });

  const existing = db.prepare('SELECT id FROM reviews WHERE shop_id = ? AND email = ?').get(shop_id, user.email);
  if (existing) return res.status(409).json({ error: 'You have already reviewed this shop' });

  try {
    const info = db.prepare(
      'INSERT INTO reviews (shop_id, user_id, email, author, rating, text) VALUES (?, ?, ?, ?, ?, ?)'
    ).run(shop_id, req.user.id, user.email, user.name, Number(rating), text.trim());

    /* update shop average rating */
    const avg = db.prepare('SELECT AVG(rating) AS avg, COUNT(*) AS cnt FROM reviews WHERE shop_id = ?').get(shop_id);
    db.prepare('UPDATE shops SET rating = ?, reviews = ? WHERE id = ?')
      .run(Math.round(avg.avg * 10) / 10, avg.cnt, shop_id);

    res.status(201).json(db.prepare('SELECT * FROM reviews WHERE id = ?').get(info.lastInsertRowid));
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

/* ── POST /api/reviews/:id/report ── (any logged-in user) */
router.post('/:id/report', requireAuth, (req, res) => {
  const review = db.prepare('SELECT * FROM reviews WHERE id = ?').get(req.params.id);
  if (!review) return res.status(404).json({ error: 'Review not found' });
  db.prepare('UPDATE reviews SET reported = reported + 1 WHERE id = ?').run(review.id);
  res.json({ message: 'Review reported. Thank you.' });
});

/* ── DELETE /api/reviews/:id ── (review owner only) */
router.delete('/:id', requireAuth, (req, res) => {
  const review = db.prepare('SELECT * FROM reviews WHERE id = ?').get(req.params.id);
  if (!review)                          return res.status(404).json({ error: 'Review not found' });
  if (review.user_id !== req.user.id)   return res.status(403).json({ error: 'Not your review' });
  db.prepare('DELETE FROM reviews WHERE id = ?').run(review.id);

  const avg = db.prepare('SELECT AVG(rating) AS avg, COUNT(*) AS cnt FROM reviews WHERE shop_id = ?').get(review.shop_id);
  db.prepare('UPDATE shops SET rating = ?, reviews = ? WHERE id = ?')
    .run(avg.avg ? Math.round(avg.avg * 10) / 10 : 5.0, avg.cnt, review.shop_id);

  res.json({ message: 'Review deleted' });
});

module.exports = router;
