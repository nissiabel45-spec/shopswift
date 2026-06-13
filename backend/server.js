require('dotenv').config();
const express = require('express');
const cors    = require('cors');
const path    = require('path');

const app = express();

/* ── Middleware ── */
app.use(cors({ origin: '*' }));          // allow all origins during development
app.use(express.json({ limit: '10mb' })); // 10 MB to handle base64 product images
app.use(express.urlencoded({ extended: true }));

/* ── Serve frontend files from parent directory ── */
app.use(express.static(path.join(__dirname, '..')));

/* ── API routes ── */
app.use('/api/auth',     require('./routes/auth'));
app.use('/api/shops',    require('./routes/shops'));
app.use('/api/products', require('./routes/products'));
app.use('/api/orders',   require('./routes/orders'));
app.use('/api/cart',     require('./routes/cart'));
app.use('/api/reviews',  require('./routes/reviews'));
app.use('/api/messages', require('./routes/messages'));

/* ── Health check ── */
app.get('/api/health', (_req, res) => res.json({ status: 'ok', time: new Date().toISOString() }));

/* ── 404 for unknown API routes ── */
app.use('/api/*', (_req, res) => res.status(404).json({ error: 'API endpoint not found' }));

/* ── Fallback: serve index/home for any non-API route ── */
app.get('*', (_req, res) => {
  res.sendFile(path.join(__dirname, '..', 'home.html'));
});

/* ── Start ── */
const PORT = process.env.PORT || 3000;
app.listen(PORT, () => {
  console.log(`\n🚀 CamMarket server running at http://localhost:${PORT}`);
  console.log(`   API:  http://localhost:${PORT}/api/health`);
  console.log(`   App:  http://localhost:${PORT}/home.html\n`);
});
