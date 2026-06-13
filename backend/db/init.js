const { DatabaseSync } = require('node:sqlite');
const path = require('path');

const DB_PATH = path.join(__dirname, 'cammarket.db');
const db = new DatabaseSync(DB_PATH);

db.exec('PRAGMA journal_mode = WAL');
db.exec('PRAGMA foreign_keys = ON');

db.exec(`
  CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT    NOT NULL,
    email         TEXT    UNIQUE NOT NULL,
    phone         TEXT,
    city          TEXT,
    role          TEXT    NOT NULL DEFAULT 'buyer',
    password_hash TEXT    NOT NULL,
    created_at    TEXT    DEFAULT (datetime('now'))
  );

  CREATE TABLE IF NOT EXISTS shops (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_id       INTEGER NOT NULL,
    name           TEXT    NOT NULL,
    cat            TEXT    NOT NULL,
    loc            TEXT    NOT NULL,
    description    TEXT,
    emoji          TEXT    DEFAULT '🏪',
    logo           TEXT,
    phone          TEXT,
    whatsapp       TEXT,
    address        TEXT,
    landmark       TEXT,
    hours          TEXT,
    delivery       TEXT,
    verif_answers  TEXT,
    verif_photo    TEXT,
    rating         REAL    DEFAULT 5.0,
    reviews        INTEGER DEFAULT 0,
    featured       INTEGER DEFAULT 0,
    verified       INTEGER DEFAULT 1,
    created_at     TEXT    DEFAULT (datetime('now')),
    FOREIGN KEY (owner_id) REFERENCES users(id)
  );

  CREATE TABLE IF NOT EXISTS products (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    shop_id     INTEGER NOT NULL,
    name        TEXT    NOT NULL,
    price       REAL    NOT NULL,
    stock       INTEGER DEFAULT 1,
    sold        INTEGER DEFAULT 0,
    emoji       TEXT    DEFAULT '🛍️',
    cat         TEXT,
    description TEXT,
    image       TEXT,
    created_at  TEXT    DEFAULT (datetime('now')),
    FOREIGN KEY (shop_id) REFERENCES shops(id) ON DELETE CASCADE
  );

  CREATE TABLE IF NOT EXISTS reviews (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    shop_id    INTEGER NOT NULL,
    user_id    INTEGER NOT NULL,
    email      TEXT    NOT NULL,
    author     TEXT    NOT NULL,
    rating     INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
    text       TEXT    NOT NULL,
    reported   INTEGER DEFAULT 0,
    created_at TEXT    DEFAULT (datetime('now')),
    UNIQUE(shop_id, email),
    FOREIGN KEY (shop_id) REFERENCES shops(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id)
  );

  CREATE TABLE IF NOT EXISTS cart_items (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    qty        INTEGER DEFAULT 1,
    UNIQUE(user_id, product_id),
    FOREIGN KEY (user_id)    REFERENCES users(id)    ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
  );

  CREATE TABLE IF NOT EXISTS orders (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id          INTEGER,
    items            TEXT    NOT NULL,
    total            REAL    NOT NULL,
    status           TEXT    DEFAULT 'pending',
    delivery_city    TEXT,
    delivery_address TEXT,
    payment_method   TEXT,
    created_at       TEXT    DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(id)
  );

  CREATE TABLE IF NOT EXISTS messages (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    shop_id     INTEGER NOT NULL,
    sender_id   INTEGER NOT NULL,
    receiver_id INTEGER NOT NULL,
    text        TEXT    NOT NULL,
    read        INTEGER DEFAULT 0,
    created_at  TEXT    DEFAULT (datetime('now')),
    FOREIGN KEY (shop_id)     REFERENCES shops(id),
    FOREIGN KEY (sender_id)   REFERENCES users(id),
    FOREIGN KEY (receiver_id) REFERENCES users(id)
  );
`);

/* Add new columns to existing shops table if upgrading from old schema */
const shopCols = db.prepare("PRAGMA table_info(shops)").all().map(r => r.name);
const newShopCols = { logo:'TEXT', whatsapp:'TEXT', address:'TEXT', landmark:'TEXT',
                      hours:'TEXT', delivery:'TEXT', verif_answers:'TEXT', verif_photo:'TEXT' };
for (const [col, type] of Object.entries(newShopCols)) {
  if (!shopCols.includes(col)) {
    db.exec(`ALTER TABLE shops ADD COLUMN ${col} ${type}`);
  }
}

/* Add reviews table columns guard */
try {
  db.exec(`ALTER TABLE reviews ADD COLUMN reported INTEGER DEFAULT 0`);
} catch {}

console.log('Database ready at', DB_PATH);
module.exports = db;
