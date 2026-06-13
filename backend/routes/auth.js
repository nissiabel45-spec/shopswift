const express  = require('express');
const bcrypt   = require('bcryptjs');
const jwt      = require('jsonwebtoken');
const db       = require('../db/init');
const requireAuth = require('../middleware/auth');

const router = express.Router();

/* ── POST /api/auth/register ── */
router.post('/register', (req, res) => {
  const { name, email, phone, city, role, password } = req.body;

  if (!name || !email || !password || !role) {
    return res.status(400).json({ error: 'name, email, password and role are required' });
  }
  if (!['buyer', 'seller'].includes(role)) {
    return res.status(400).json({ error: 'role must be buyer or seller' });
  }
  if (password.length < 6) {
    return res.status(400).json({ error: 'Password must be at least 6 characters' });
  }

  const existing = db.prepare('SELECT id FROM users WHERE email = ?').get(email);
  if (existing) return res.status(409).json({ error: 'Email already registered' });

  const hash = bcrypt.hashSync(password, 10);
  const info = db.prepare(
    'INSERT INTO users (name, email, phone, city, role, password_hash) VALUES (?, ?, ?, ?, ?, ?)'
  ).run(name, email, phone || null, city || null, role, hash);

  const user  = { id: info.lastInsertRowid, name, email, phone, city, role };
  const token = jwt.sign({ id: user.id, email, role }, process.env.JWT_SECRET, { expiresIn: process.env.JWT_EXPIRES_IN });

  res.status(201).json({ token, user });
});

/* ── POST /api/auth/login ── */
router.post('/login', (req, res) => {
  const { email, password } = req.body;
  if (!email || !password) return res.status(400).json({ error: 'email and password are required' });

  const row = db.prepare('SELECT * FROM users WHERE email = ?').get(email);
  if (!row || !bcrypt.compareSync(password, row.password_hash)) {
    return res.status(401).json({ error: 'Invalid email or password' });
  }

  const user  = { id: row.id, name: row.name, email: row.email, phone: row.phone, city: row.city, role: row.role };
  const token = jwt.sign({ id: user.id, email: user.email, role: user.role }, process.env.JWT_SECRET, { expiresIn: process.env.JWT_EXPIRES_IN });

  res.json({ token, user });
});

/* ── GET /api/auth/me ── (requires token) */
router.get('/me', requireAuth, (req, res) => {
  const row = db.prepare('SELECT id, name, email, phone, city, role, created_at FROM users WHERE id = ?').get(req.user.id);
  if (!row) return res.status(404).json({ error: 'User not found' });
  res.json(row);
});

module.exports = router;
