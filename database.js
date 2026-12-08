const fs = require("fs");
const path = require("path");
const { DatabaseSync } = require("node:sqlite");
const config = require("./config");

const PANELS_JSON_PATH = path.join(config.BASE_DIR, "panels.json");

function getConnection() {
  return new DatabaseSync(config.DB_PATH);
}

function formatDateToday() {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, "0");
  const d = String(now.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

function formatResellerDate(date = new Date()) {
  const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const day = String(date.getDate()).padStart(2, "0");
  const mon = months[date.getMonth()];
  const year = date.getFullYear();
  let hours = date.getHours();
  const ampm = hours >= 12 ? "PM" : "AM";
  hours = hours % 12;
  hours = hours ? hours : 12;
  const mins = String(date.getMinutes()).padStart(2, "0");
  return `${day} ${mon} ${year}, ${String(hours).padStart(2, "0")}:${mins} ${ampm}`;
}

function initDb() {
  const db = getConnection();

  db.exec(`
    CREATE TABLE IF NOT EXISTS users (
      user_id INTEGER PRIMARY KEY,
      username TEXT,
      first_name TEXT,
      wallet_balance REAL DEFAULT 0.0,
      total_spent REAL DEFAULT 0.0,
      total_orders INTEGER DEFAULT 0,
      referral_code TEXT UNIQUE,
      referred_by INTEGER,
      spins_available INTEGER DEFAULT 1,
      is_banned INTEGER DEFAULT 0,
      created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
  `);

  db.exec(`
    CREATE TABLE IF NOT EXISTS products (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      pid TEXT DEFAULT '',
      name TEXT NOT NULL,
      duration TEXT DEFAULT '1 Day',
      price REAL NOT NULL,
      category TEXT DEFAULT 'Free Fire Panel',
      description TEXT,
      external_service_id TEXT DEFAULT NULL,
      stock_keys TEXT DEFAULT '',
      is_active INTEGER DEFAULT 1
    )
  `);

  const pCols = db.prepare("PRAGMA table_info(products)").all().map((c) => c.name);
  if (!pCols.includes("pid")) db.exec("ALTER TABLE products ADD COLUMN pid TEXT DEFAULT ''");
  if (!pCols.includes("duration")) db.exec("ALTER TABLE products ADD COLUMN duration TEXT DEFAULT '1 Day'");
  if (!pCols.includes("download_link")) db.exec("ALTER TABLE products ADD COLUMN download_link TEXT DEFAULT ''");
  if (!pCols.includes("channel_link")) db.exec("ALTER TABLE products ADD COLUMN channel_link TEXT DEFAULT ''");
  if (!pCols.includes("features")) db.exec("ALTER TABLE products ADD COLUMN features TEXT DEFAULT ''");
  if (!pCols.includes("panel_status")) db.exec("ALTER TABLE products ADD COLUMN panel_status TEXT DEFAULT 'ACTIVE'");
  if (!pCols.includes("device")) db.exec("ALTER TABLE products ADD COLUMN device TEXT DEFAULT 'Android'");
  if (!pCols.includes("stock_status")) db.exec("ALTER TABLE products ADD COLUMN stock_status TEXT DEFAULT 'IN_STOCK'");

  db.exec("UPDATE products SET stock_status = 'IN_STOCK' WHERE stock_status IS NULL OR stock_status = ''");
  db.exec("UPDATE products SET device = 'Android' WHERE device IS NULL OR device = ''");

  const uCols = db.prepare("PRAGMA table_info(users)").all().map((c) => c.name);
  if (!uCols.includes("reseller_date")) db.exec("ALTER TABLE users ADD COLUMN reseller_date TEXT DEFAULT ''");
  if (!uCols.includes("is_banned")) db.exec("ALTER TABLE users ADD COLUMN is_banned INTEGER DEFAULT 0");
  if (!uCols.includes("is_reseller")) db.exec("ALTER TABLE users ADD COLUMN is_reseller INTEGER DEFAULT 0");
  if (!uCols.includes("last_spin_date")) db.exec("ALTER TABLE users ADD COLUMN last_spin_date TEXT DEFAULT ''");
  if (!uCols.includes("spins_used_today")) db.exec("ALTER TABLE users ADD COLUMN spins_used_today INTEGER DEFAULT 0");
  if (!uCols.includes("referral_spins_earned_today")) db.exec("ALTER TABLE users ADD COLUMN referral_spins_earned_today INTEGER DEFAULT 0");

  db.exec(`
    CREATE TABLE IF NOT EXISTS orders (
      order_id INTEGER PRIMARY KEY AUTOINCREMENT,
      user_id INTEGER NOT NULL,
      product_id INTEGER,
      product_name TEXT NOT NULL,
      amount REAL NOT NULL,
      delivered_key TEXT,
      status TEXT DEFAULT 'COMPLETED',
      created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
  `);

  db.exec(`
    CREATE TABLE IF NOT EXISTS payments (
      payment_id TEXT PRIMARY KEY,
      user_id INTEGER NOT NULL,
      amount REAL NOT NULL,
      upi_ref_utr TEXT UNIQUE,
      status TEXT DEFAULT 'PENDING',
      created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
      approved_at TIMESTAMP
    )
  `);

  db.exec(`
    CREATE TABLE IF NOT EXISTS settings (
      key TEXT PRIMARY KEY,
      value TEXT
    )
  `);

  db.exec(`
    CREATE TABLE IF NOT EXISTS flash_sale (
      id INTEGER PRIMARY KEY,
      is_active INTEGER DEFAULT 0,
      discount_percent INTEGER DEFAULT 20,
      title TEXT DEFAULT '🔥 FLASH SALE IS LIVE!',
      end_time TEXT DEFAULT ''
    )
  `);

  const flashCount = db.prepare("SELECT COUNT(*) as count FROM flash_sale WHERE id = 1").get().count;
  if (flashCount === 0) {
    db.prepare(
      "INSERT INTO flash_sale (id, is_active, discount_percent, title, end_time) VALUES (1, 0, 20, '🔥 SPECIAL FLASH SALE', '')"
    ).run();
  }

  const prodCount = db.prepare("SELECT COUNT(*) as count FROM products").get().count;
  if (prodCount === 0) {
    const insertSample = db.prepare(
      "INSERT INTO products (name, description, price, category, external_service_id, stock_keys) VALUES (?, ?, ?, ?, ?, ?)"
    );
    const samples = [
      ["⚡ VIP FF Panel (1 Day)", "1 Day Access - Full Headshot, Aimbot, ESP, Anti-Ban", 49.0, "Panels", "ff_1d", "KEY-VIP-1D-DEMO-A1\nKEY-VIP-1D-DEMO-A2"],
      ["🔥 VIP FF Panel (7 Days)", "7 Days Access - Full Headshot, Aimbot, ESP, 100% Safe", 199.0, "Panels", "ff_7d", "KEY-VIP-7D-DEMO-B1\nKEY-VIP-7D-DEMO-B2"],
      ["👑 VIP FF Panel (30 Days)", "30 Days Access - Premium VIP Mod with Auto-Updates", 499.0, "Panels", "ff_30d", "KEY-VIP-30D-DEMO-C1"],
      ["🛡️ Injector Mod APK", "Root & Non-Root Supported Android Injector", 149.0, "Injectors", "inj_ff", "KEY-INJ-DEMO-X1"],
    ];
    db.exec("BEGIN");
    try {
      for (const r of samples) insertSample.run(...r);
      db.exec("COMMIT");
    } catch (e) {
      db.exec("ROLLBACK");
      throw e;
    }
  }

  db.close();
}

function generateRefCode(length = 7) {
  const chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789";
  let result = "";
  for (let i = 0; i < length; i++) {
    result += chars.charAt(Math.floor(Math.random() * chars.length));
  }
  return result;
}

function getOrCreateUser(userId, username = "", firstName = "", referrerCode = null) {
  const db = getConnection();
  let user = db.prepare("SELECT * FROM users WHERE user_id = ?").get(userId);

  if (!user) {
    const refCode = generateRefCode();
    let referredById = null;

    if (referrerCode) {
      const refRow = db
        .prepare("SELECT user_id, last_spin_date, referral_spins_earned_today FROM users WHERE referral_code = ?")
        .get(referrerCode);
      if (refRow && refRow.user_id !== userId) {
        referredById = refRow.user_id;
        const todayStr = formatDateToday();
        const refLastDate = refRow.last_spin_date || "";
        let earnedToday = refRow.referral_spins_earned_today || 0;
        if (refLastDate !== todayStr) {
          earnedToday = 0;
        }
        if (earnedToday < 1) {
          db.prepare("UPDATE users SET referral_spins_earned_today = ?, last_spin_date = ? WHERE user_id = ?").run(
            earnedToday + 1,
            todayStr,
            referredById
          );
        }
      }
    }

    db.prepare(
      "INSERT INTO users (user_id, username, first_name, referral_code, referred_by, spins_available) VALUES (?, ?, ?, ?, ?, 1)"
    ).run(userId, username || "", firstName || "", refCode, referredById);

    user = db.prepare("SELECT * FROM users WHERE user_id = ?").get(userId);
  } else {
    db.prepare("UPDATE users SET username = ?, first_name = ? WHERE user_id = ?").run(
      username || "",
      firstName || "",
      userId
    );
  }

  db.close();
  return user;
}

function getUser(userId) {
  const db = getConnection();
  const user = db.prepare("SELECT * FROM users WHERE user_id = ?").get(userId);
  db.close();
  return user || null;
}

function updateWalletBalance(userId, delta) {
  const db = getConnection();
  db.prepare("UPDATE users SET wallet_balance = MAX(0, wallet_balance + ?) WHERE user_id = ?").run(delta, userId);
  db.close();
}

function syncPanelsFromJson() {
  if (!fs.existsSync(PANELS_JSON_PATH)) return;
  try {
    const raw = fs.readFileSync(PANELS_JSON_PATH, "utf-8");
    const panels = JSON.parse(raw);
    if (!Array.isArray(panels)) return;

    const db = getConnection();
    for (const p of panels) {
      const name = p.name;
      if (!name) continue;
      const price = parseFloat(p.price || 0);
      const category = p.category || "VIP Panel";
      const description = p.description || "";
      const keysList = p.stock_keys || [];
      const stockStr = Array.isArray(keysList)
        ? keysList.map((k) => String(k).trim()).filter(Boolean).join("\n")
        : String(keysList);
      const pid = String(p.pid || p.api_service_id || "");
      const duration = String(p.duration || "1 Day");

      const row = db.prepare("SELECT id, is_active FROM products WHERE name = ?").get(name);
      if (row) {
        db.prepare(
          "UPDATE products SET pid = ?, duration = ?, price = ?, category = ?, description = ?, external_service_id = ? WHERE id = ?"
        ).run(pid, duration, price, category, description, pid, row.id);
      } else {
        db.prepare(
          "INSERT INTO products (name, pid, duration, description, price, category, external_service_id, stock_keys, is_active) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)"
        ).run(name, pid, duration, description, price, category, pid, stockStr);
      }
    }
    db.close();
  } catch (e) {
    console.error("Error syncing panels.json:", e);
  }
}

function getAllProducts(category = null) {
  syncPanelsFromJson();
  const db = getConnection();
  const rows = category
    ? db.prepare("SELECT * FROM products WHERE is_active = 1 AND category = ?").all(category)
    : db.prepare("SELECT * FROM products WHERE is_active = 1").all();
  db.close();
  return rows;
}

function getProductsByPid(pid) {
  const db = getConnection();
  const res = db
    .prepare("SELECT * FROM products WHERE is_active = 1 AND pid = ? ORDER BY price ASC")
    .all(String(pid));
  db.close();

  if (res.length > 0) {
    const sharedDl = (res.find((r) => r.download_link) || {}).download_link || "";
    const sharedCh = (res.find((r) => r.channel_link) || {}).channel_link || "";
    const sharedFeat = (res.find((r) => r.features) || {}).features || "";
    const sharedStatus = (res.find((r) => r.panel_status) || {}).panel_status || "ACTIVE";
    const sharedDev = (res.find((r) => r.device) || {}).device || "Android";

    for (const r of res) {
      if (!r.download_link && sharedDl) r.download_link = sharedDl;
      if (!r.channel_link && sharedCh) r.channel_link = sharedCh;
      if (!r.features && sharedFeat) r.features = sharedFeat;
      if (!r.panel_status) r.panel_status = sharedStatus;
      if (!r.device) r.device = sharedDev;
    }
  }
  return res;
}

function getUniquePanels(includeAll = false, device = null) {
  const db = getConnection();
  const conditions = [];
  const params = [];

  if (!includeAll) {
    conditions.push("is_active = 1 AND (panel_status IS NULL OR panel_status != 'INACTIVE')");
  }
  if (device) {
    conditions.push("(device = ? OR (? = 'Android' AND (device IS NULL OR device = '')))");
    params.push(device, device);
  }

  const where = conditions.length > 0 ? "WHERE " + conditions.join(" AND ") : "";
  const res = db
    .prepare(
      `SELECT pid, name, category, description, download_link, channel_link, panel_status, COALESCE(device, 'Android') as device, MIN(price) as starting_price, COUNT(*) as plan_count
       FROM products ${where} GROUP BY pid ORDER BY id ASC`
    )
    .all(...params);
  db.close();

  for (const p of res) {
    if (!p.download_link || !p.channel_link || !p.device) {
      const plans = getProductsByPid(p.pid);
      if (plans.length > 0) {
        if (!p.download_link) p.download_link = plans[0].download_link || "";
        if (!p.channel_link) p.channel_link = plans[0].channel_link || "";
        if (!p.panel_status) p.panel_status = plans[0].panel_status || "ACTIVE";
        if (!p.device) p.device = plans[0].device || "Android";
      }
    }
  }
  return res;
}

function addProductToDb(name, price, category = "VIP Panel", extId = "", desc = "", keys = "") {
  const db = getConnection();
  const info = db
    .prepare(
      "INSERT INTO products (name, description, price, category, external_service_id, stock_keys) VALUES (?, ?, ?, ?, ?, ?)"
    )
    .run(name, desc, price, category, extId, keys);
  db.close();
  return Number(info.lastInsertRowid);
}

function deleteProductFromDb(productId) {
  const db = getConnection();
  const row = db.prepare("SELECT name FROM products WHERE id = ?").get(productId);
  const prodName = row ? row.name : null;

  db.prepare("UPDATE products SET is_active = 0 WHERE id = ?").run(productId);
  db.close();

  if (prodName && fs.existsSync(PANELS_JSON_PATH)) {
    try {
      const panels = JSON.parse(fs.readFileSync(PANELS_JSON_PATH, "utf-8"));
      if (Array.isArray(panels)) {
        const updated = panels.filter((p) => p.name !== prodName && String(p.id) !== String(productId));
        fs.writeFileSync(PANELS_JSON_PATH, JSON.stringify(updated, null, 2), "utf-8");
      }
    } catch (e) {
      console.error("Error updating panels.json on delete:", e);
    }
  }
}

function addStockKeysToDb(productId, newKeysStr) {
  const db = getConnection();
  const row = db
    .prepare("SELECT id, stock_keys FROM products WHERE id = ? OR pid = ?")
    .get(productId, String(productId));
  if (!row) {
    db.close();
    return false;
  }
  const current = row.stock_keys || "";
  const updated = `${current.trim()}\n${newKeysStr.trim()}`.trim();
  db.prepare("UPDATE products SET stock_keys = ? WHERE id = ? OR pid = ?").run(updated, row.id, String(productId));
  db.close();
  return true;
}

function getProduct(productId) {
  const db = getConnection();
  let row = db.prepare("SELECT * FROM products WHERE id = ?").get(productId);
  if (!row) {
    row = db.prepare("SELECT * FROM products WHERE pid = ? LIMIT 1").get(String(productId));
  }
  if (row) {
    if (!row.download_link || !row.channel_link || !row.features || !row.panel_status) {
      const cleanName = row.name.split("(")[0].trim();
      const sib = db
        .prepare(
          `SELECT download_link, channel_link, features, panel_status
           FROM products
           WHERE (pid = ? OR name LIKE ?) AND (download_link != '' OR channel_link != '' OR features != '' OR panel_status != 'ACTIVE')
           LIMIT 1`
        )
        .get(row.pid, `${cleanName}%`);
      if (sib) {
        if (!row.download_link && sib.download_link) row.download_link = sib.download_link;
        if (!row.channel_link && sib.channel_link) row.channel_link = sib.channel_link;
        if (!row.features && sib.features) row.features = sib.features;
        if (!row.panel_status && sib.panel_status) row.panel_status = sib.panel_status;
      }
    }
    db.close();
    return row;
  }
  db.close();
  return null;
}

function popProductKey(productId) {
  const db = getConnection();
  const row = db.prepare("SELECT stock_keys FROM products WHERE id = ?").get(productId);
  if (!row || !row.stock_keys) {
    db.close();
    return null;
  }
  const keys = row.stock_keys
    .split(/\r?\n/)
    .map((k) => k.trim())
    .filter(Boolean);
  if (keys.length === 0) {
    db.close();
    return null;
  }
  const deliveredKey = keys.shift();
  const newStock = keys.join("\n");
  db.prepare("UPDATE products SET stock_keys = ? WHERE id = ?").run(newStock, productId);
  db.close();
  return deliveredKey;
}

function recordOrder(userId, productId, productName, amount, deliveredKey) {
  const db = getConnection();
  const info = db
    .prepare(
      "INSERT INTO orders (user_id, product_id, product_name, amount, delivered_key) VALUES (?, ?, ?, ?, ?)"
    )
    .run(userId, productId, productName, amount, deliveredKey);
  db.prepare(
    "UPDATE users SET wallet_balance = wallet_balance - ?, total_spent = total_spent + ?, total_orders = total_orders + 1 WHERE user_id = ?"
  ).run(amount, amount, userId);
  const orderId = Number(info.lastInsertRowid);
  db.close();
  return orderId;
}

function getUserOrders(userId, limit = 5) {
  const db = getConnection();
  const rows = db.prepare("SELECT * FROM orders WHERE user_id = ? ORDER BY order_id DESC LIMIT ?").all(userId, limit);
  db.close();
  return rows;
}

function getTopBuyers(limit = 10) {
  const db = getConnection();
  const rows = db
    .prepare("SELECT first_name, username, total_spent FROM users WHERE total_spent > 0 ORDER BY total_spent DESC LIMIT ?")
    .all(limit);
  db.close();
  return rows;
}

function createPaymentRecord(paymentId, userId, amount) {
  const db = getConnection();
  db.prepare("INSERT INTO payments (payment_id, user_id, amount, status) VALUES (?, ?, ?, 'PENDING')").run(
    paymentId,
    userId,
    amount
  );
  db.close();
}

function submitUtr(paymentId, utr) {
  const db = getConnection();
  const existing = db.prepare("SELECT * FROM payments WHERE upi_ref_utr = ? AND status = 'APPROVED'").get(utr);
  if (existing) {
    db.close();
    return false;
  }
  db.prepare("UPDATE payments SET upi_ref_utr = ? WHERE payment_id = ?").run(utr, paymentId);
  db.close();
  return true;
}

function approvePayment(paymentId) {
  const db = getConnection();
  const payment = db.prepare("SELECT * FROM payments WHERE payment_id = ?").get(paymentId);
  if (!payment || payment.status === "APPROVED") {
    db.close();
    return null;
  }
  const amount = payment.amount;
  const userId = payment.user_id;

  db.prepare("UPDATE payments SET status = 'APPROVED', approved_at = CURRENT_TIMESTAMP WHERE payment_id = ?").run(
    paymentId
  );
  db.prepare("UPDATE users SET wallet_balance = wallet_balance + ? WHERE user_id = ?").run(amount, userId);
  db.close();
  return { user_id: userId, amount };
}

function rejectPayment(paymentId) {
  const db = getConnection();
  db.prepare("UPDATE payments SET status = 'REJECTED' WHERE payment_id = ?").run(paymentId);
  db.close();
}

function getReferralStats(userId) {
  const db = getConnection();
  const count = db.prepare("SELECT COUNT(*) as count FROM users WHERE referred_by = ?").get(userId).count;
  db.close();
  return count;
}

function getUserSpinStatus(userId) {
  const db = getConnection();
  const row = db
    .prepare(
      "SELECT wallet_balance, last_spin_date, spins_used_today, referral_spins_earned_today FROM users WHERE user_id = ?"
    )
    .get(userId);
  if (!row) {
    db.close();
    return null;
  }

  const todayStr = formatDateToday();
  const lastDate = row.last_spin_date || "";
  let spinsUsed = row.spins_used_today || 0;
  let refEarned = row.referral_spins_earned_today || 0;

  if (lastDate !== todayStr) {
    spinsUsed = 0;
    refEarned = 0;
    db.prepare(
      "UPDATE users SET last_spin_date = ?, spins_used_today = 0, referral_spins_earned_today = 0 WHERE user_id = ?"
    ).run(todayStr, userId);
  }
  db.close();

  const maxSpinsToday = 1 + Math.min(1, refEarned);
  const spinsRemaining = Math.max(0, maxSpinsToday - spinsUsed);

  return {
    today: todayStr,
    spins_used: spinsUsed,
    ref_earned: refEarned,
    max_today: maxSpinsToday,
    spins_remaining: spinsRemaining,
    has_daily_free: spinsUsed === 0,
    has_ref_spin: spinsUsed === 1 && refEarned >= 1,
  };
}

function useSpin(userId) {
  const status = getUserSpinStatus(userId);
  if (!status || status.spins_remaining <= 0) return null;

  const prizes = [
    { reward_type: "balance", value: 0.05, label: "₹0.05 Cash! 🪙", weight: 60 },
    { reward_type: "balance", value: 0.1, label: "₹0.10 Cash! ⚡", weight: 18 },
    { reward_type: "balance", value: 0.25, label: "₹0.25 Lucky! 🔥", weight: 10 },
    { reward_type: "balance", value: 0.5, label: "₹0.50 Bonus! 🎉", weight: 5 },
    { reward_type: "balance", value: 0.75, label: "₹0.75 Big Win! 🚀", weight: 3 },
    { reward_type: "balance", value: 1.0, label: "₹1.00 JACKPOT! 🏆", weight: 2 },
    { reward_type: "nothing", value: 0.0, label: "₹0.00 Try Again! 🍀", weight: 2 },
  ];

  const totalWeight = prizes.reduce((acc, p) => acc + p.weight, 0);
  let r = Math.random() * totalWeight;
  let chosen = prizes[0];
  for (const p of prizes) {
    r -= p.weight;
    if (r <= 0) {
      chosen = p;
      break;
    }
  }

  const db = getConnection();
  const newSpinsUsed = status.spins_used + 1;
  db.prepare("UPDATE users SET spins_used_today = ?, wallet_balance = wallet_balance + ? WHERE user_id = ?").run(
    newSpinsUsed,
    chosen.value,
    userId
  );
  db.close();
  return chosen;
}

function deductWalletBalance(userId, amount) {
  const db = getConnection();
  db.prepare("UPDATE users SET wallet_balance = MAX(0, wallet_balance - ?) WHERE user_id = ?").run(amount, userId);
  db.close();
}

function banUser(userId) {
  const db = getConnection();
  db.prepare("UPDATE users SET is_banned = 1 WHERE user_id = ?").run(userId);
  db.close();
}

function unbanUser(userId) {
  const db = getConnection();
  db.prepare("UPDATE users SET is_banned = 0 WHERE user_id = ?").run(userId);
  db.close();
}

function isUserBanned(userId) {
  const db = getConnection();
  const row = db.prepare("SELECT is_banned FROM users WHERE user_id = ?").get(userId);
  db.close();
  return row ? Boolean(row.is_banned) : false;
}

function getPendingPayments(limit = 10) {
  const db = getConnection();
  const rows = db
    .prepare("SELECT * FROM payments WHERE status = 'PENDING' ORDER BY created_at DESC LIMIT ?")
    .all(limit);
  db.close();
  return rows;
}

function getUserPendingPayments(userId) {
  const db = getConnection();
  const rows = db
    .prepare("SELECT * FROM payments WHERE user_id = ? AND status = 'PENDING' ORDER BY created_at DESC LIMIT 1")
    .all(userId);
  db.close();
  return rows;
}

function getAllUsersDetails(limit = 20, offset = 0, sortBy = "recent") {
  const db = getConnection();
  const orderClause = sortBy === "balance" ? "wallet_balance DESC" : "created_at DESC";
  const rows = db
    .prepare(
      `SELECT user_id, username, first_name, wallet_balance, total_spent, is_banned, is_reseller, reseller_date FROM users ORDER BY ${orderClause} LIMIT ? OFFSET ?`
    )
    .all(limit, offset);
  db.close();
  return rows;
}

function searchUsers(queryStr, limit = 10) {
  const db = getConnection();
  const q = String(queryStr).trim().replace(/^@+/, "");
  let rows;
  if (/^\d+$/.test(q)) {
    rows = db
      .prepare(
        `SELECT user_id, username, first_name, wallet_balance, total_spent, is_banned, is_reseller
         FROM users WHERE user_id = ? OR CAST(user_id AS TEXT) LIKE ?
         ORDER BY created_at DESC LIMIT ?`
      )
      .all(parseInt(q, 10), `%${q}%`, limit);
  } else {
    rows = db
      .prepare(
        `SELECT user_id, username, first_name, wallet_balance, total_spent, is_banned, is_reseller
         FROM users WHERE username LIKE ? OR first_name LIKE ?
         ORDER BY created_at DESC LIMIT ?`
      )
      .all(`%${q}%`, `%${q}%`, limit);
  }
  db.close();
  return rows;
}

function setUserReseller(userId, status = 1) {
  const db = getConnection();
  if (status === 1) {
    const dateStr = formatResellerDate();
    db.prepare("UPDATE users SET is_reseller = 1, reseller_date = ? WHERE user_id = ?").run(dateStr, userId);
  } else {
    db.prepare("UPDATE users SET is_reseller = 0, reseller_date = '' WHERE user_id = ?").run(userId);
  }
  db.close();
}

function getAllResellers() {
  const db = getConnection();
  const rows = db
    .prepare(
      `SELECT user_id, username, first_name, wallet_balance, total_spent, total_orders, is_banned, is_reseller, reseller_date
       FROM users WHERE is_reseller = 1 ORDER BY created_at DESC`
    )
    .all();
  db.close();
  return rows;
}

function isUserReseller(userId) {
  const db = getConnection();
  const row = db.prepare("SELECT is_reseller FROM users WHERE user_id = ?").get(userId);
  db.close();
  return row ? Boolean(row.is_reseller) : false;
}

function addPanelFull({
  name,
  pid,
  duration,
  price,
  category = "VIP Panel",
  desc = "",
  keys = "",
  downloadLink = "",
  channelLink = "",
  features = "",
  device = "Android",
}) {
  const db = getConnection();
  if (!features || !downloadLink || !channelLink) {
    const existing = db
      .prepare(
        "SELECT features, download_link, channel_link, device FROM products WHERE (pid = ? OR name = ?) AND (features != '' OR download_link != '' OR channel_link != '') LIMIT 1"
      )
      .get(pid, name);
    if (existing) {
      if (!features && existing.features) features = existing.features;
      if (!downloadLink && existing.download_link) downloadLink = existing.download_link;
      if (!channelLink && existing.channel_link) channelLink = existing.channel_link;
      if (!device && existing.device) device = existing.device;
    }
  }

  const info = db
    .prepare(
      `INSERT INTO products (name, pid, duration, price, category, description, external_service_id, stock_keys, download_link, channel_link, features, device)
       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`
    )
    .run(name, pid, duration, price, category, desc, pid, keys, downloadLink, channelLink, features, device);
  db.close();
  return Number(info.lastInsertRowid);
}

function updatePanelFeatures(productId, features) {
  const db = getConnection();
  const row = db
    .prepare("SELECT pid, name FROM products WHERE id = ? OR pid = ?")
    .get(productId, String(productId));
  const targetPid = row ? row.pid : String(productId);
  const targetName = row ? row.name : "";
  const cleanName = targetName ? targetName.split("(")[0].trim() : "";
  const pattern = cleanName ? `${cleanName}%` : "%";

  db.prepare(
    "UPDATE products SET features = ? WHERE id = ? OR (pid != '' AND pid = ?) OR (name LIKE ?)"
  ).run(features, productId, targetPid, pattern);
  db.close();
}

function updateFeaturesByPid(pid, features) {
  updatePanelFeatures(pid, features);
}

function updatePanelLinksByNameOrId(nameOrId, downloadLink = null, channelLink = null) {
  const db = getConnection();
  const target = String(nameOrId).trim();
  let row = null;
  if (/^\d+$/.test(target)) {
    row = db.prepare("SELECT id, pid, name FROM products WHERE id = ? OR pid = ?").get(parseInt(target, 10), target);
  }
  if (!row) {
    row = db
      .prepare("SELECT id, pid, name FROM products WHERE name LIKE ? ORDER BY id ASC LIMIT 1")
      .get(`%${target}%`);
  }
  if (!row) {
    db.close();
    return null;
  }

  const cleanBaseName = row.name.split("(")[0].trim();
  const targetPid = row.pid || "";
  const pattern = `%${cleanBaseName}%`;
  let info;

  if (downloadLink !== null && channelLink !== null) {
    info = db
      .prepare("UPDATE products SET download_link = ?, channel_link = ? WHERE (name LIKE ?) OR (pid != '' AND pid = ?)")
      .run(downloadLink, channelLink, pattern, targetPid);
  } else if (downloadLink !== null) {
    info = db
      .prepare("UPDATE products SET download_link = ? WHERE (name LIKE ?) OR (pid != '' AND pid = ?)")
      .run(downloadLink, pattern, targetPid);
  } else if (channelLink !== null) {
    info = db
      .prepare("UPDATE products SET channel_link = ? WHERE (name LIKE ?) OR (pid != '' AND pid = ?)")
      .run(channelLink, pattern, targetPid);
  }

  const affectedCount = info ? info.changes : 0;
  db.close();
  return { panel_name: cleanBaseName, pid: targetPid, count: affectedCount };
}

function updatePanelLinks(productId, downloadLink = null, channelLink = null) {
  return updatePanelLinksByNameOrId(String(productId), downloadLink, channelLink);
}

function setPanelStatus(pidOrId, newStatus) {
  const db = getConnection();
  const row = db
    .prepare("SELECT pid, name FROM products WHERE id = ? OR pid = ?")
    .get(pidOrId, String(pidOrId));
  const targetPid = row ? row.pid : String(pidOrId);
  const targetName = row ? row.name : "";
  const cleanName = targetName ? targetName.split("(")[0].trim() : "";
  const pattern = cleanName ? `${cleanName}%` : "%";
  const isAct = newStatus.toUpperCase() === "INACTIVE" ? 0 : 1;

  db.prepare(
    "UPDATE products SET panel_status = ?, is_active = ? WHERE id = ? OR (pid != '' AND pid = ?) OR (name LIKE ?)"
  ).run(newStatus.toUpperCase(), isAct, pidOrId, targetPid, pattern);
  db.close();
}

function setPlanStockStatus(productId, newStatus) {
  const db = getConnection();
  db.prepare("UPDATE products SET stock_status = ? WHERE id = ?").run(newStatus.toUpperCase(), productId);
  db.close();
}

function togglePlanStock(productId) {
  const db = getConnection();
  const row = db.prepare("SELECT stock_status FROM products WHERE id = ?").get(productId);
  const curr = (row && row.stock_status ? row.stock_status : "IN_STOCK").toUpperCase();
  const newSt = curr === "IN_STOCK" ? "OUT_OF_STOCK" : "IN_STOCK";
  db.prepare("UPDATE products SET stock_status = ? WHERE id = ?").run(newSt, productId);
  db.close();
  return newSt;
}

function setPanelDevice(pidOrId, newDevice) {
  const db = getConnection();
  const row = db
    .prepare("SELECT pid, name FROM products WHERE id = ? OR pid = ?")
    .get(pidOrId, String(pidOrId));
  const targetPid = row ? row.pid : String(pidOrId);
  const targetName = row ? row.name : "";
  const cleanName = targetName ? targetName.split("(")[0].trim() : "";
  const pattern = cleanName ? `${cleanName}%` : "%";

  db.prepare(
    "UPDATE products SET device = ? WHERE id = ? OR (pid != '' AND pid = ?) OR (name LIKE ?)"
  ).run(newDevice, pidOrId, targetPid, pattern);
  db.close();
}

function getAllPanelsForStatus() {
  const db = getConnection();
  const rows = db
    .prepare(
      `SELECT pid, name, COALESCE(panel_status, 'ACTIVE') as panel_status, COALESCE(device, 'Android') as device, is_active, MIN(price) as starting_price, COUNT(*) as plan_count
       FROM products GROUP BY pid ORDER BY id ASC`
    )
    .all();
  db.close();
  return rows;
}

function updatePanelDetails(productId, { name = null, price = null, duration = null, pid = null } = {}) {
  const db = getConnection();
  if (name !== null) db.prepare("UPDATE products SET name = ? WHERE id = ?").run(name, productId);
  if (price !== null) db.prepare("UPDATE products SET price = ? WHERE id = ?").run(price, productId);
  if (duration !== null) db.prepare("UPDATE products SET duration = ? WHERE id = ?").run(duration, productId);
  if (pid !== null) db.prepare("UPDATE products SET pid = ?, external_service_id = ? WHERE id = ?").run(pid, pid, productId);
  db.close();
}

function setFlashSale(isActive, discountPercent, title, durationHours) {
  const db = getConnection();
  let endTimeStr = "";
  if (isActive && durationHours > 0) {
    const endDt = new Date(Date.now() + durationHours * 3600 * 1000);
    endTimeStr = endDt.toISOString();
  }
  db.prepare("UPDATE flash_sale SET is_active = ?, discount_percent = ?, title = ?, end_time = ? WHERE id = 1").run(
    isActive,
    discountPercent,
    title,
    endTimeStr
  );
  db.close();
}

function getFlashSale() {
  const db = getConnection();
  const row = db.prepare("SELECT * FROM flash_sale WHERE id = 1").get();
  db.close();
  if (!row) {
    return { is_active: 0, discount_percent: 0, title: "", end_time: "", remaining_text: "", is_live: false };
  }

  const isActive = Boolean(row.is_active);
  const endStr = row.end_time || "";
  let isLive = false;
  let remainingText = "";

  if (isActive && endStr) {
    const endDt = new Date(endStr);
    const now = new Date();
    if (!Number.isNaN(endDt.getTime())) {
      if (endDt > now) {
        isLive = true;
        const totalSecs = Math.floor((endDt.getTime() - now.getTime()) / 1000);
        const hours = Math.floor(totalSecs / 3600);
        const minutes = Math.floor((totalSecs % 3600) / 60);
        const seconds = totalSecs % 60;
        remainingText = `${String(hours).padStart(2, "0")}h ${String(minutes).padStart(2, "0")}m ${String(seconds).padStart(2, "0")}s`;
      } else {
        setFlashSale(0, row.discount_percent, row.title, 0);
        isLive = false;
      }
    } else {
      isLive = isActive;
    }
  } else {
    isLive = isActive;
  }

  return {
    is_active: isLive ? 1 : 0,
    discount_percent: row.discount_percent,
    title: row.title,
    end_time: endStr,
    remaining_text: remainingText,
    is_live: isLive,
  };
}

function getStats() {
  const db = getConnection();
  const totalUsers = db.prepare("SELECT COUNT(*) as users_count FROM users").get().users_count;
  const orderStats = db.prepare("SELECT COUNT(*) as orders_count, COALESCE(SUM(amount), 0) as total_sales FROM orders").get();
  const pendingPayments = db.prepare("SELECT COUNT(*) as pending_count FROM payments WHERE status = 'PENDING'").get().pending_count;
  db.close();
  return {
    total_users: totalUsers,
    total_orders: orderStats.orders_count,
    total_sales: orderStats.total_sales,
    pending_payments: pendingPayments,
  };
}

function getSetting(key, defaultValue = "") {
  const db = getConnection();
  const row = db.prepare("SELECT value FROM settings WHERE key = ?").get(key);
  db.close();
  return row && row.value !== null && row.value !== undefined ? row.value : defaultValue;
}

function setSetting(key, value) {
  const db = getConnection();
  db.prepare(
    "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value"
  ).run(key, String(value));
  db.close();
}

function getAllUserIds() {
  const db = getConnection();
  const ids = db.prepare("SELECT user_id FROM users").all().map((r) => r.user_id);
  db.close();
  return ids;
}

module.exports = {
  initDb,
  getOrCreateUser,
  getUser,
  updateWalletBalance,
  syncPanelsFromJson,
  getAllProducts,
  getProductsByPid,
  getUniquePanels,
  addProductToDb,
  deleteProductFromDb,
  addStockKeysToDb,
  getProduct,
  popProductKey,
  recordOrder,
  getUserOrders,
  getTopBuyers,
  createPaymentRecord,
  submitUtr,
  approvePayment,
  rejectPayment,
  getReferralStats,
  getUserSpinStatus,
  useSpin,
  deductWalletBalance,
  banUser,
  unbanUser,
  isUserBanned,
  getPendingPayments,
  getUserPendingPayments,
  getAllUsersDetails,
  searchUsers,
  setUserReseller,
  getAllResellers,
  isUserReseller,
  addPanelFull,
  updatePanelFeatures,
  updateFeaturesByPid,
  updatePanelLinksByNameOrId,
  updatePanelLinks,
  setPanelStatus,
  setPlanStockStatus,
  togglePlanStock,
  setPanelDevice,
  getAllPanelsForStatus,
  updatePanelDetails,
  getFlashSale,
  setFlashSale,
  getStats,
  getSetting,
  setSetting,
  getAllUserIds,
};
