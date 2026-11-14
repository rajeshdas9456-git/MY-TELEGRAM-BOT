import sqlite3
import random
import string
import json
import datetime
from config import DB_PATH, BASE_DIR

PANELS_JSON_PATH = BASE_DIR / "panels.json"

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    # Users table
    cursor.execute("""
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
    """)

    # Products table (Panels, Keys, Mods)
    cursor.execute("""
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
    """)

    # Ensure columns exist if table was already created
    cursor.execute("PRAGMA table_info(products)")
    p_cols = [col[1] for col in cursor.fetchall()]
    if "pid" not in p_cols:
        cursor.execute("ALTER TABLE products ADD COLUMN pid TEXT DEFAULT ''")
    if "duration" not in p_cols:
        cursor.execute("ALTER TABLE products ADD COLUMN duration TEXT DEFAULT '1 Day'")
    if "download_link" not in p_cols:
        cursor.execute("ALTER TABLE products ADD COLUMN download_link TEXT DEFAULT ''")
    if "channel_link" not in p_cols:
        cursor.execute("ALTER TABLE products ADD COLUMN channel_link TEXT DEFAULT ''")
    if "features" not in p_cols:
        cursor.execute("ALTER TABLE products ADD COLUMN features TEXT DEFAULT ''")
    if "panel_status" not in p_cols:
        cursor.execute("ALTER TABLE products ADD COLUMN panel_status TEXT DEFAULT 'ACTIVE'")
    if "device" not in p_cols:
        cursor.execute("ALTER TABLE products ADD COLUMN device TEXT DEFAULT 'Android'")
    if "stock_status" not in p_cols:
        cursor.execute("ALTER TABLE products ADD COLUMN stock_status TEXT DEFAULT 'IN_STOCK'")
    cursor.execute("UPDATE products SET stock_status = 'IN_STOCK' WHERE stock_status IS NULL OR stock_status = ''")
    cursor.execute("PRAGMA table_info(users)")
    u_cols = [c[1] for c in cursor.fetchall()]
    if "reseller_date" not in u_cols:
        cursor.execute("ALTER TABLE users ADD COLUMN reseller_date TEXT DEFAULT ''")
    cursor.execute("UPDATE products SET device = 'Android' WHERE device IS NULL OR device = ''")

    cursor.execute("PRAGMA table_info(users)")
    u_cols = [col[1] for col in cursor.fetchall()]
    if "is_banned" not in u_cols:
        cursor.execute("ALTER TABLE users ADD COLUMN is_banned INTEGER DEFAULT 0")
    if "is_reseller" not in u_cols:
        cursor.execute("ALTER TABLE users ADD COLUMN is_reseller INTEGER DEFAULT 0")
    if "last_spin_date" not in u_cols:
        cursor.execute("ALTER TABLE users ADD COLUMN last_spin_date TEXT DEFAULT ''")
    if "spins_used_today" not in u_cols:
        cursor.execute("ALTER TABLE users ADD COLUMN spins_used_today INTEGER DEFAULT 0")
    if "referral_spins_earned_today" not in u_cols:
        cursor.execute("ALTER TABLE users ADD COLUMN referral_spins_earned_today INTEGER DEFAULT 0")

    # Orders table
    cursor.execute("""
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
    """)

    # Payments / Top-up table (FamPay & UPI deposits)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS payments (
        payment_id TEXT PRIMARY KEY,
        user_id INTEGER NOT NULL,
        amount REAL NOT NULL,
        upi_ref_utr TEXT UNIQUE,
        status TEXT DEFAULT 'PENDING', -- PENDING, APPROVED, REJECTED
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        approved_at TIMESTAMP
    )
    """)

    # Flash Sale / Countdown Offer settings table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS flash_sale (
        id INTEGER PRIMARY KEY,
        is_active INTEGER DEFAULT 0,
        discount_percent INTEGER DEFAULT 20,
        title TEXT DEFAULT '🔥 FLASH SALE IS LIVE!',
        end_time TEXT DEFAULT ''
    )
    """)
    cursor.execute("SELECT COUNT(*) as count FROM flash_sale WHERE id = 1")
    if cursor.fetchone()["count"] == 0:
        cursor.execute("INSERT INTO flash_sale (id, is_active, discount_percent, title, end_time) VALUES (1, 0, 20, '🔥 SPECIAL FLASH SALE', '')")

    # Populate sample products if empty
    cursor.execute("SELECT COUNT(*) as count FROM products")
    if cursor.fetchone()["count"] == 0:
        sample_products = [
            ("⚡ VIP FF Panel (1 Day)", "1 Day Access - Full Headshot, Aimbot, ESP, Anti-Ban", 49.0, "Panels", "ff_1d", "KEY-VIP-1D-DEMO-A1\nKEY-VIP-1D-DEMO-A2"),
            ("🔥 VIP FF Panel (7 Days)", "7 Days Access - Full Headshot, Aimbot, ESP, 100% Safe", 199.0, "Panels", "ff_7d", "KEY-VIP-7D-DEMO-B1\nKEY-VIP-7D-DEMO-B2"),
            ("👑 VIP FF Panel (30 Days)", "30 Days Access - Premium VIP Mod with Auto-Updates", 499.0, "Panels", "ff_30d", "KEY-VIP-30D-DEMO-C1"),
            ("🛡️ Injector Mod APK", "Root & Non-Root Supported Android Injector", 149.0, "Injectors", "inj_ff", "KEY-INJ-DEMO-X1")
        ]
        cursor.executemany(
            "INSERT INTO products (name, description, price, category, external_service_id, stock_keys) VALUES (?, ?, ?, ?, ?, ?)",
            sample_products
        )

    conn.commit()
    conn.close()

def generate_ref_code(length=7):
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=length))

def get_or_create_user(user_id: int, username: str = "", first_name: str = "", referrer_code: str = None):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    user = cursor.fetchone()

    if not user:
        ref_code = generate_ref_code()
        referred_by_id = None

        if referrer_code:
            cursor.execute("SELECT user_id, last_spin_date, referral_spins_earned_today FROM users WHERE referral_code = ?", (referrer_code,))
            ref_row = cursor.fetchone()
            if ref_row and ref_row["user_id"] != user_id:
                referred_by_id = ref_row["user_id"]
                today_str = datetime.datetime.now().strftime("%Y-%m-%d")
                ref_last_date = ref_row["last_spin_date"] or ""
                earned_today = ref_row["referral_spins_earned_today"] or 0
                if ref_last_date != today_str:
                    earned_today = 0
                
                # Max 1 extra referral spin per day
                if earned_today < 1:
                    cursor.execute("""
                        UPDATE users 
                        SET referral_spins_earned_today = ?, last_spin_date = ? 
                        WHERE user_id = ?
                    """, (earned_today + 1, today_str, referred_by_id))

        cursor.execute("""
            INSERT INTO users (user_id, username, first_name, referral_code, referred_by, spins_available)
            VALUES (?, ?, ?, ?, ?, 1)
        """, (user_id, username or "", first_name or "", ref_code, referred_by_id))
        conn.commit()

        cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        user = cursor.fetchone()
    else:
        # Update username/first_name if changed
        cursor.execute("UPDATE users SET username = ?, first_name = ? WHERE user_id = ?", (username or "", first_name or "", user_id))
        conn.commit()

    conn.close()
    return dict(user)

def get_user(user_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    user = cursor.fetchone()
    conn.close()
    return dict(user) if user else None

def update_wallet_balance(user_id: int, delta: float):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET wallet_balance = MAX(0, wallet_balance + ?) WHERE user_id = ?", (delta, user_id))
    conn.commit()
    conn.close()

def sync_panels_from_json():
    """Syncs panels from panels.json if it exists, without reactivating deleted panels."""
    if not PANELS_JSON_PATH.exists():
        return
    try:
        with open(PANELS_JSON_PATH, "r", encoding="utf-8") as f:
            panels = json.load(f)
        if not isinstance(panels, list):
            return

        conn = get_connection()
        cursor = conn.cursor()
        for p in panels:
            name = p.get("name")
            if not name:
                continue
            price = float(p.get("price", 0.0))
            category = p.get("category", "VIP Panel")
            description = p.get("description", "")
            ext_id = str(p.get("api_service_id") or "")
            keys_list = p.get("stock_keys", [])
            stock_str = "\n".join([k.strip() for k in keys_list if k.strip()]) if isinstance(keys_list, list) else str(keys_list)

            pid = str(p.get("pid") or p.get("api_service_id") or "")
            duration = str(p.get("duration") or "1 Day")

            # Check if product with same name exists
            cursor.execute("SELECT id, is_active FROM products WHERE name = ?", (name,))
            row = cursor.fetchone()
            if row:
                # Do NOT force is_active = 1 if user intentionally deleted it!
                cursor.execute("""
                    UPDATE products 
                    SET pid = ?, duration = ?, price = ?, category = ?, description = ?, external_service_id = ?
                    WHERE id = ?
                """, (pid, duration, price, category, description, pid, row["id"]))
            else:
                cursor.execute("""
                    INSERT INTO products (name, pid, duration, description, price, category, external_service_id, stock_keys, is_active)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)
                """, (name, pid, duration, description, price, category, pid, stock_str))

        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Error syncing panels.json: {e}")

def get_all_products(category: str = None):
    sync_panels_from_json()
    conn = get_connection()
    cursor = conn.cursor()
    if category:
        cursor.execute("SELECT * FROM products WHERE is_active = 1 AND category = ?", (category,))
    else:
        cursor.execute("SELECT * FROM products WHERE is_active = 1")
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_products_by_pid(pid: str):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM products WHERE is_active = 1 AND pid = ? ORDER BY price ASC", (str(pid),))
    rows = cursor.fetchall()
    conn.close()
    res = [dict(r) for r in rows]
    if res:
        # Propagate download_link, channel_link, features, panel_status, and device across all plans of same panel
        shared_dl = next((r["download_link"] for r in res if r.get("download_link")), "")
        shared_ch = next((r["channel_link"] for r in res if r.get("channel_link")), "")
        shared_feat = next((r["features"] for r in res if r.get("features")), "")
        shared_status = next((r.get("panel_status") for r in res if r.get("panel_status")), "ACTIVE")
        shared_dev = next((r.get("device") for r in res if r.get("device")), "Android")
        for r in res:
            if not r.get("download_link") and shared_dl:
                r["download_link"] = shared_dl
            if not r.get("channel_link") and shared_ch:
                r["channel_link"] = shared_ch
            if not r.get("features") and shared_feat:
                r["features"] = shared_feat
            if not r.get("panel_status"):
                r["panel_status"] = shared_status
            if not r.get("device"):
                r["device"] = shared_dev
    return res

def get_unique_panels(include_all: bool = False, device: str = None):
    """Returns unique panel identities grouped by PID, optionally filtered by device."""
    conn = get_connection()
    cursor = conn.cursor()
    conditions = []
    params = []
    if not include_all:
        conditions.append("is_active = 1 AND (panel_status IS NULL OR panel_status != 'INACTIVE')")
    if device:
        conditions.append("(device = ? OR (? = 'Android' AND (device IS NULL OR device = '')))")
        params.extend([device, device])
    
    where = ("WHERE " + " AND ".join(conditions)) if conditions else ""
    cursor.execute(f"""
        SELECT pid, name, category, description, download_link, channel_link, panel_status, COALESCE(device, 'Android') as device, MIN(price) as starting_price, COUNT(*) as plan_count
        FROM products 
        {where}
        GROUP BY pid
        ORDER BY id ASC
    """, params)
    rows = cursor.fetchall()
    conn.close()
    res = [dict(r) for r in rows]
    # Sibling link propagation for unique panels
    for p in res:
        if not p.get("download_link") or not p.get("channel_link") or not p.get("device"):
            plans = get_products_by_pid(p["pid"])
            if plans:
                if not p.get("download_link"):
                    p["download_link"] = plans[0].get("download_link", "")
                if not p.get("channel_link"):
                    p["channel_link"] = plans[0].get("channel_link", "")
                if not p.get("panel_status"):
                    p["panel_status"] = plans[0].get("panel_status", "ACTIVE")
                if not p.get("device"):
                    p["device"] = plans[0].get("device", "Android")
    return res

def add_product_to_db(name: str, price: float, category: str = "VIP Panel", ext_id: str = "", desc: str = "", keys: str = ""):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO products (name, description, price, category, external_service_id, stock_keys)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (name, desc, price, category, ext_id, keys))
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return new_id

def delete_product_from_db(product_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    # Fetch product name before removing
    cursor.execute("SELECT name FROM products WHERE id = ?", (product_id,))
    row = cursor.fetchone()
    prod_name = row["name"] if row else None

    # Mark inactive in database
    cursor.execute("UPDATE products SET is_active = 0 WHERE id = ?", (product_id,))
    conn.commit()
    conn.close()

    # Also remove from panels.json if present
    if prod_name and PANELS_JSON_PATH.exists():
        try:
            with open(PANELS_JSON_PATH, "r", encoding="utf-8") as f:
                panels = json.load(f)
            if isinstance(panels, list):
                updated_panels = [p for p in panels if p.get("name") != prod_name and str(p.get("id")) != str(product_id)]
                with open(PANELS_JSON_PATH, "w", encoding="utf-8") as f:
                    json.dump(updated_panels, f, indent=2)
        except Exception as e:
            print(f"Error updating panels.json on delete: {e}")

def add_stock_keys_to_db(product_id: int, new_keys_str: str):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, stock_keys FROM products WHERE id = ? OR pid = ?", (product_id, str(product_id)))
    row = cursor.fetchone()
    if not row:
        conn.close()
        return False
    current = row["stock_keys"] or ""
    updated = (current.strip() + "\n" + new_keys_str.strip()).strip()
    cursor.execute("UPDATE products SET stock_keys = ? WHERE id = ? OR pid = ?", (updated, row["id"], str(product_id)))
    conn.commit()
    conn.close()
    return True

def get_product(product_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM products WHERE id = ?", (product_id,))
    row = cursor.fetchone()
    if not row:
        cursor.execute("SELECT * FROM products WHERE pid = ? LIMIT 1", (str(product_id),))
        row = cursor.fetchone()
    if row:
        res = dict(row)
        # Sibling link, feature & status fallback
        if not res.get("download_link") or not res.get("channel_link") or not res.get("features") or not res.get("panel_status"):
            clean_name = res["name"].split("(")[0].strip()
            cursor.execute("""
                SELECT download_link, channel_link, features, panel_status 
                FROM products 
                WHERE (pid = ? OR name LIKE ?) AND (download_link != '' OR channel_link != '' OR features != '' OR panel_status != 'ACTIVE')
                LIMIT 1
            """, (res.get("pid"), f"{clean_name}%"))
            sib = cursor.fetchone()
            if sib:
                if not res.get("download_link") and sib["download_link"]:
                    res["download_link"] = sib["download_link"]
                if not res.get("channel_link") and sib["channel_link"]:
                    res["channel_link"] = sib["channel_link"]
                if not res.get("features") and sib["features"]:
                    res["features"] = sib["features"]
                if not res.get("panel_status") and sib["panel_status"]:
                    res["panel_status"] = sib["panel_status"]
        conn.close()
        return res
    conn.close()
    return None

def pop_product_key(product_id: int) -> str:
    """Retrieves one license key from stock and removes it from available stock."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT stock_keys FROM products WHERE id = ?", (product_id,))
    row = cursor.fetchone()
    if not row or not row["stock_keys"]:
        conn.close()
        return None
    keys = [k.strip() for k in row["stock_keys"].splitlines() if k.strip()]
    if not keys:
        conn.close()
        return None
    delivered_key = keys.pop(0)
    new_stock = "\n".join(keys)
    cursor.execute("UPDATE products SET stock_keys = ? WHERE id = ?", (new_stock, product_id))
    conn.commit()
    conn.close()
    return delivered_key

def record_order(user_id: int, product_id: int, product_name: str, amount: float, delivered_key: str):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO orders (user_id, product_id, product_name, amount, delivered_key)
        VALUES (?, ?, ?, ?, ?)
    """, (user_id, product_id, product_name, amount, delivered_key))
    cursor.execute("""
        UPDATE users 
        SET wallet_balance = wallet_balance - ?, 
            total_spent = total_spent + ?, 
            total_orders = total_orders + 1 
        WHERE user_id = ?
    """, (amount, amount, user_id))
    conn.commit()
    order_id = cursor.lastrowid
    conn.close()
    return order_id

def get_user_orders(user_id: int, limit: int = 5):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM orders WHERE user_id = ? ORDER BY order_id DESC LIMIT ?", (user_id, limit))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_top_buyers(limit: int = 10):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT first_name, username, total_spent FROM users WHERE total_spent > 0 ORDER BY total_spent DESC LIMIT ?", (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def create_payment_record(payment_id: str, user_id: int, amount: float):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO payments (payment_id, user_id, amount, status)
        VALUES (?, ?, ?, 'PENDING')
    """, (payment_id, user_id, amount))
    conn.commit()
    conn.close()

def submit_utr(payment_id: str, utr: str) -> bool:
    conn = get_connection()
    cursor = conn.cursor()
    # Check if UTR already exists in approved payments
    cursor.execute("SELECT * FROM payments WHERE upi_ref_utr = ? AND status = 'APPROVED'", (utr,))
    if cursor.fetchone():
        conn.close()
        return False
    
    cursor.execute("UPDATE payments SET upi_ref_utr = ? WHERE payment_id = ?", (utr, payment_id))
    conn.commit()
    conn.close()
    return True

def approve_payment(payment_id: str):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM payments WHERE payment_id = ?", (payment_id,))
    payment = cursor.fetchone()
    if not payment or payment["status"] == "APPROVED":
        conn.close()
        return None
    
    amount = payment["amount"]
    user_id = payment["user_id"]

    cursor.execute("UPDATE payments SET status = 'APPROVED', approved_at = CURRENT_TIMESTAMP WHERE payment_id = ?", (payment_id,))
    cursor.execute("UPDATE users SET wallet_balance = wallet_balance + ? WHERE user_id = ?", (amount, user_id))
    conn.commit()
    conn.close()
    return {"user_id": user_id, "amount": amount}

def reject_payment(payment_id: str):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE payments SET status = 'REJECTED' WHERE payment_id = ?", (payment_id,))
    conn.commit()
    conn.close()

def get_referral_stats(user_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) as count FROM users WHERE referred_by = ?", (user_id,))
    count = cursor.fetchone()["count"]
    conn.close()
    return count

def get_user_spin_status(user_id: int):
    """
    Returns user's spin quota status for today:
    Daily max = 2 spins total (1 free daily + 1 referral unlocked).
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT wallet_balance, last_spin_date, spins_used_today, referral_spins_earned_today 
        FROM users WHERE user_id = ?
    """, (user_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        return None

    today_str = datetime.datetime.now().strftime("%Y-%m-%d")
    last_date = row["last_spin_date"] or ""
    spins_used = row["spins_used_today"] or 0
    ref_earned = row["referral_spins_earned_today"] or 0

    if last_date != today_str:
        spins_used = 0
        ref_earned = 0
        cursor.execute("""
            UPDATE users 
            SET last_spin_date = ?, spins_used_today = 0, referral_spins_earned_today = 0 
            WHERE user_id = ?
        """, (today_str, user_id))
        conn.commit()

    conn.close()

    # Total quota allowed today: 1 free + (1 if referral earned today)
    max_spins_today = 1 + min(1, ref_earned)
    spins_remaining = max(0, max_spins_today - spins_used)
    has_daily_free = (spins_used == 0)
    has_ref_spin = (spins_used == 1 and ref_earned >= 1)

    return {
        "today": today_str,
        "spins_used": spins_used,
        "ref_earned": ref_earned,
        "max_today": max_spins_today,
        "spins_remaining": spins_remaining,
        "has_daily_free": has_daily_free,
        "has_ref_spin": has_ref_spin
    }

def use_spin(user_id: int):
    status = get_user_spin_status(user_id)
    if not status or status["spins_remaining"] <= 0:
        return None

    conn = get_connection()
    cursor = conn.cursor()

    # Reward between 0 and 1: (₹0.00 to ₹1.00)
    # Realistic wheel segments: 0.10, 0.25, 0.50, 0.75, 1.00, and 0 (hard luck)
    prizes = [
        {"reward_type": "balance", "value": 0.05, "label": "₹0.05 Cash! 🪙", "weight": 60},
        {"reward_type": "balance", "value": 0.10, "label": "₹0.10 Cash! ⚡", "weight": 18},
        {"reward_type": "balance", "value": 0.25, "label": "₹0.25 Lucky! 🔥", "weight": 10},
        {"reward_type": "balance", "value": 0.50, "label": "₹0.50 Bonus! 🎉", "weight": 5},
        {"reward_type": "balance", "value": 0.75, "label": "₹0.75 Big Win! 🚀", "weight": 3},
        {"reward_type": "balance", "value": 1.00, "label": "₹1.00 JACKPOT! 🏆", "weight": 2},
        {"reward_type": "nothing", "value": 0.00, "label": "₹0.00 Try Again! 🍀", "weight": 2},
    ]

    weights = [p["weight"] for p in prizes]
    chosen_prize = random.choices(prizes, weights=weights, k=1)[0]

    # Update spins used today
    new_spins_used = status["spins_used"] + 1
    cursor.execute("""
        UPDATE users 
        SET spins_used_today = ?, wallet_balance = wallet_balance + ? 
        WHERE user_id = ?
    """, (new_spins_used, chosen_prize["value"], user_id))

    conn.commit()
    conn.close()
    return chosen_prize

def deduct_wallet_balance(user_id: int, amount: float):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET wallet_balance = MAX(0, wallet_balance - ?) WHERE user_id = ?", (amount, user_id))
    conn.commit()
    conn.close()

def ban_user(user_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET is_banned = 1 WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()

def unban_user(user_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET is_banned = 0 WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()

def is_user_banned(user_id: int) -> bool:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT is_banned FROM users WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()
    return bool(row["is_banned"]) if row else False

def get_pending_payments(limit: int = 10):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM payments WHERE status = 'PENDING' ORDER BY created_at DESC LIMIT ?", (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_user_pending_payments(user_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM payments WHERE user_id = ? AND status = 'PENDING' ORDER BY created_at DESC LIMIT 1", (user_id,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_all_users_details(limit: int = 20, offset: int = 0, sort_by: str = "recent"):
    conn = get_connection()
    cursor = conn.cursor()
    order_clause = "wallet_balance DESC" if sort_by == "balance" else "created_at DESC"
    cursor.execute(f"SELECT user_id, username, first_name, wallet_balance, total_spent, is_banned, is_reseller, reseller_date FROM users ORDER BY {order_clause} LIMIT ? OFFSET ?", (limit, offset))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def search_users(query_str: str, limit: int = 10):
    """Searches users by numeric User ID, exact/partial username, or first_name."""
    conn = get_connection()
    cursor = conn.cursor()
    q = str(query_str).strip().lstrip('@')
    if q.isdigit():
        cursor.execute("""
            SELECT user_id, username, first_name, wallet_balance, total_spent, is_banned, is_reseller 
            FROM users 
            WHERE user_id = ? OR CAST(user_id AS TEXT) LIKE ?
            ORDER BY created_at DESC LIMIT ?
        """, (int(q), f"%{q}%", limit))
    else:
        cursor.execute("""
            SELECT user_id, username, first_name, wallet_balance, total_spent, is_banned, is_reseller 
            FROM users 
            WHERE username LIKE ? OR first_name LIKE ?
            ORDER BY created_at DESC LIMIT ?
        """, (f"%{q}%", f"%{q}%", limit))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def set_user_reseller(user_id: int, status: int = 1):
    conn = get_connection()
    cursor = conn.cursor()
    if status == 1:
        date_str = datetime.datetime.now().strftime("%d %b %Y, %I:%M %p")
        cursor.execute("UPDATE users SET is_reseller = 1, reseller_date = ? WHERE user_id = ?", (date_str, user_id))
    else:
        cursor.execute("UPDATE users SET is_reseller = 0, reseller_date = '' WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()

def get_all_resellers():
    """Fetches all active VIP resellers with details and joining dates."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT user_id, username, first_name, wallet_balance, total_spent, total_orders, is_banned, is_reseller, reseller_date 
        FROM users 
        WHERE is_reseller = 1 
        ORDER BY created_at DESC
    """)
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def is_user_reseller(user_id: int) -> bool:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT is_reseller FROM users WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()
    return bool(row["is_reseller"]) if row and "is_reseller" in row.keys() else False

def add_panel_full(name: str, pid: str, duration: str, price: float, category: str = "VIP Panel", desc: str = "", keys: str = "", download_link: str = "", channel_link: str = "", features: str = "", device: str = "Android"):
    conn = get_connection()
    cursor = conn.cursor()
    # If features not provided, copy features and links from existing plan with same name/PID
    if not features or not download_link or not channel_link:
        cursor.execute("SELECT features, download_link, channel_link, device FROM products WHERE (pid = ? OR name = ?) AND (features != '' OR download_link != '' OR channel_link != '') LIMIT 1", (pid, name))
        existing = cursor.fetchone()
        if existing:
            if not features and existing["features"]:
                features = existing["features"]
            if not download_link and existing["download_link"]:
                download_link = existing["download_link"]
            if not channel_link and existing["channel_link"]:
                channel_link = existing["channel_link"]
            if not device and existing["device"]:
                device = existing["device"]

    cursor.execute("""
        INSERT INTO products (name, pid, duration, price, category, description, external_service_id, stock_keys, download_link, channel_link, features, device)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (name, pid, duration, price, category, desc, pid, keys, download_link, channel_link, features, device))
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return new_id

def update_panel_features(product_id: int, features: str):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT pid, name FROM products WHERE id = ? OR pid = ?", (product_id, str(product_id)))
    row = cursor.fetchone()
    target_pid = row["pid"] if row else str(product_id)
    target_name = row["name"] if row else ""
    clean_name = target_name.split("(")[0].strip() if target_name else ""
    pattern = f"{clean_name}%" if clean_name else "%"

    cursor.execute("""
        UPDATE products 
        SET features = ? 
        WHERE id = ? OR (pid != '' AND pid = ?) OR (name LIKE ?)
    """, (features, product_id, target_pid, pattern))
    conn.commit()
    conn.close()

def update_features_by_pid(pid: str, features: str):
    update_panel_features(pid, features)

def update_panel_links_by_name_or_id(name_or_id: str, download_link: str = None, channel_link: str = None):
    """Updates download_link and channel_link across ALL plans sharing the same panel name or PID."""
    conn = get_connection()
    cursor = conn.cursor()
    target = str(name_or_id).strip()

    # Find matching products by ID, PID, or partial/exact Name
    row = None
    if target.isdigit():
        cursor.execute("SELECT id, pid, name FROM products WHERE id = ? OR pid = ?", (int(target), target))
        row = cursor.fetchone()

    if not row:
        cursor.execute("SELECT id, pid, name FROM products WHERE name LIKE ? ORDER BY id ASC LIMIT 1", (f"%{target}%",))
        row = cursor.fetchone()

    if not row:
        conn.close()
        return None

    matched_name = row["name"]
    clean_base_name = matched_name.split("(")[0].strip()
    target_pid = row["pid"] or ""
    pattern = f"%{clean_base_name}%"

    if download_link is not None and channel_link is not None:
        cursor.execute("""
            UPDATE products 
            SET download_link = ?, channel_link = ? 
            WHERE (name LIKE ?) OR (pid != '' AND pid = ?)
        """, (download_link, channel_link, pattern, target_pid))
    elif download_link is not None:
        cursor.execute("""
            UPDATE products 
            SET download_link = ? 
            WHERE (name LIKE ?) OR (pid != '' AND pid = ?)
        """, (download_link, pattern, target_pid))
    elif channel_link is not None:
        cursor.execute("""
            UPDATE products 
            SET channel_link = ? 
            WHERE (name LIKE ?) OR (pid != '' AND pid = ?)
        """, (channel_link, pattern, target_pid))

    affected_count = cursor.rowcount
    conn.commit()
    conn.close()
    return {"panel_name": clean_base_name, "pid": target_pid, "count": affected_count}

def update_panel_links(product_id: int, download_link: str = None, channel_link: str = None):
    return update_panel_links_by_name_or_id(str(product_id), download_link, channel_link)

def set_panel_status(pid_or_id: str, new_status: str):
    """Sets panel status to ACTIVE, MAINTENANCE, or INACTIVE across all plans of that panel."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT pid, name FROM products WHERE id = ? OR pid = ?", (pid_or_id, str(pid_or_id)))
    row = cursor.fetchone()
    target_pid = row["pid"] if row else str(pid_or_id)
    target_name = row["name"] if row else ""
    clean_name = target_name.split("(")[0].strip() if target_name else ""
    pattern = f"{clean_name}%" if clean_name else "%"

    is_act = 0 if new_status.upper() == 'INACTIVE' else 1
    cursor.execute("""
        UPDATE products 
        SET panel_status = ?, is_active = ? 
        WHERE id = ? OR (pid != '' AND pid = ?) OR (name LIKE ?)
    """, (new_status.upper(), is_act, pid_or_id, target_pid, pattern))
    conn.commit()
    conn.close()


def set_plan_stock_status(product_id: int, new_status: str):
    """Sets stock_status for a single timing plan to 'IN_STOCK' or 'OUT_OF_STOCK'."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE products SET stock_status = ? WHERE id = ?", (new_status.upper(), product_id))
    conn.commit()
    conn.close()

def toggle_plan_stock(product_id: int) -> str:
    """Toggles stock_status of a plan between IN_STOCK and OUT_OF_STOCK."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT stock_status FROM products WHERE id = ?", (product_id,))
    row = cursor.fetchone()
    curr = (row["stock_status"] if row and row["stock_status"] else "IN_STOCK").upper()
    new_st = "OUT_OF_STOCK" if curr == "IN_STOCK" else "IN_STOCK"
    cursor.execute("UPDATE products SET stock_status = ? WHERE id = ?", (new_st, product_id))
    conn.commit()
    conn.close()
    return new_st

def set_panel_device(pid_or_id: str, new_device: str):
    """Sets panel device (Android, iOS, PC) across all plans of that panel."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT pid, name FROM products WHERE id = ? OR pid = ?", (pid_or_id, str(pid_or_id)))
    row = cursor.fetchone()
    target_pid = row["pid"] if row else str(pid_or_id)
    target_name = row["name"] if row else ""
    clean_name = target_name.split("(")[0].strip() if target_name else ""
    pattern = f"{clean_name}%" if clean_name else "%"

    cursor.execute("""
        UPDATE products 
        SET device = ? 
        WHERE id = ? OR (pid != '' AND pid = ?) OR (name LIKE ?)
    """, (new_device, pid_or_id, target_pid, pattern))
    conn.commit()
    conn.close()

def get_all_panels_for_status():
    """Returns all panels with their current status and device for admin management."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT pid, name, COALESCE(panel_status, 'ACTIVE') as panel_status, COALESCE(device, 'Android') as device, is_active, MIN(price) as starting_price, COUNT(*) as plan_count
        FROM products
        GROUP BY pid
        ORDER BY id ASC
    """)
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def update_panel_details(product_id: int, name: str = None, price: float = None, duration: str = None, pid: str = None):
    conn = get_connection()
    cursor = conn.cursor()
    if name is not None:
        cursor.execute("UPDATE products SET name = ? WHERE id = ?", (name, product_id))
    if price is not None:
        cursor.execute("UPDATE products SET price = ? WHERE id = ?", (price, product_id))
    if duration is not None:
        cursor.execute("UPDATE products SET duration = ? WHERE id = ?", (duration, product_id))
    if pid is not None:
        cursor.execute("UPDATE products SET pid = ?, external_service_id = ? WHERE id = ?", (pid, pid, product_id))
    conn.commit()
    conn.close()

# Admin helpers
def get_flash_sale():
    """Returns the current flash sale status and details."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM flash_sale WHERE id = 1")
    row = cursor.fetchone()
    conn.close()
    if not row:
        return {"is_active": 0, "discount_percent": 0, "title": "", "end_time": "", "remaining_text": "", "is_live": False}
    
    is_active = bool(row["is_active"])
    end_str = row["end_time"] or ""
    is_live = False
    remaining_text = ""
    
    if is_active and end_str:
        try:
            end_dt = datetime.datetime.fromisoformat(end_str)
            now = datetime.datetime.now()
            if end_dt > now:
                is_live = True
                diff = end_dt - now
                hours, remainder = divmod(int(diff.total_seconds()), 3600)
                minutes, seconds = divmod(remainder, 60)
                remaining_text = f"{hours:02d}h {minutes:02d}m {seconds:02d}s"
            else:
                # Expired, deactivate
                set_flash_sale(0, row["discount_percent"], row["title"], 0)
                is_live = False
        except Exception:
            is_live = is_active
    else:
        is_live = is_active

    return {
        "is_active": int(is_live),
        "discount_percent": row["discount_percent"],
        "title": row["title"],
        "end_time": end_str,
        "remaining_text": remaining_text,
        "is_live": is_live
    }

def set_flash_sale(is_active: int, discount_percent: int, title: str, duration_hours: float):
    """Sets or disables flash sale with a countdown."""
    conn = get_connection()
    cursor = conn.cursor()
    end_time_str = ""
    if is_active and duration_hours > 0:
        end_dt = datetime.datetime.now() + datetime.timedelta(hours=duration_hours)
        end_time_str = end_dt.isoformat()
    
    cursor.execute("""
        UPDATE flash_sale 
        SET is_active = ?, discount_percent = ?, title = ?, end_time = ?
        WHERE id = 1
    """, (is_active, discount_percent, title, end_time_str))
    conn.commit()
    conn.close()

def get_stats():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) as users_count FROM users")
    total_users = cursor.fetchone()["users_count"]
    cursor.execute("SELECT COUNT(*) as orders_count, COALESCE(SUM(amount), 0) as total_sales FROM orders")
    order_stats = cursor.fetchone()
    cursor.execute("SELECT COUNT(*) as pending_count FROM payments WHERE status = 'PENDING'")
    pending_payments = cursor.fetchone()["pending_count"]
    conn.close()
    return {
        "total_users": total_users,
        "total_orders": order_stats["orders_count"],
        "total_sales": order_stats["total_sales"],
        "pending_payments": pending_payments
    }

def get_all_user_ids():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT user_id FROM users")
    ids = [row["user_id"] for row in cursor.fetchall()]
    conn.close()
    return ids

