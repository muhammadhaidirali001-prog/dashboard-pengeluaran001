import sqlite3
import hashlib
from datetime import date

DB_FILE = "moneymanagement.db"


def get_conn():
    conn = sqlite3.connect(DB_FILE, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            nama TEXT NOT NULL,
            created_at TEXT
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS pockets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            nama TEXT NOT NULL,
            saldo_awal REAL DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            pocket_id INTEGER NOT NULL,
            tipe TEXT NOT NULL,             -- 'Pemasukan' atau 'Pengeluaran'
            tanggal TEXT NOT NULL,
            kategori TEXT,
            sumber TEXT,                    -- sumber pemasukan / catatan
            jumlah REAL NOT NULL,
            catatan TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (pocket_id) REFERENCES pockets(id)
        )
    """)

    conn.commit()
    conn.close()


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


# ---------- User ----------

def create_user(username, password, nama):
    conn = get_conn()
    c = conn.cursor()
    try:
        c.execute(
            "INSERT INTO users (username, password_hash, nama, created_at) VALUES (?, ?, ?, ?)",
            (username.strip().lower(), hash_password(password), nama.strip(), str(date.today()))
        )
        conn.commit()
        user_id = c.lastrowid
        # Buat 2 kantong default: Cash & Rekening
        c.execute("INSERT INTO pockets (user_id, nama, saldo_awal) VALUES (?, ?, ?)", (user_id, "Cash", 0))
        c.execute("INSERT INTO pockets (user_id, nama, saldo_awal) VALUES (?, ?, ?)", (user_id, "Rekening", 0))
        conn.commit()
        return True, "Akun berhasil dibuat."
    except sqlite3.IntegrityError:
        return False, "Username sudah dipakai, silakan pilih username lain."
    finally:
        conn.close()


def verify_user(username, password):
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE username = ?", (username.strip().lower(),))
    row = c.fetchone()
    conn.close()
    if row and row["password_hash"] == hash_password(password):
        return dict(row)
    return None


# ---------- Pockets ----------

def get_pockets(user_id):
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT * FROM pockets WHERE user_id = ? ORDER BY id", (user_id,))
    rows = c.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_pocket(user_id, nama, saldo_awal=0):
    conn = get_conn()
    c = conn.cursor()
    c.execute("INSERT INTO pockets (user_id, nama, saldo_awal) VALUES (?, ?, ?)", (user_id, nama, saldo_awal))
    conn.commit()
    conn.close()


def delete_pocket(pocket_id, user_id):
    conn = get_conn()
    c = conn.cursor()
    c.execute("DELETE FROM transactions WHERE pocket_id = ? AND user_id = ?", (pocket_id, user_id))
    c.execute("DELETE FROM pockets WHERE id = ? AND user_id = ?", (pocket_id, user_id))
    conn.commit()
    conn.close()


# ---------- Transactions ----------

def add_transaction(user_id, pocket_id, tipe, tanggal, kategori, sumber, jumlah, catatan):
    conn = get_conn()
    c = conn.cursor()
    c.execute("""
        INSERT INTO transactions (user_id, pocket_id, tipe, tanggal, kategori, sumber, jumlah, catatan)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (user_id, pocket_id, tipe, str(tanggal), kategori, sumber, jumlah, catatan))
    conn.commit()
    conn.close()


def get_transactions(user_id):
    conn = get_conn()
    c = conn.cursor()
    c.execute("""
        SELECT t.*, p.nama AS nama_kantong
        FROM transactions t
        JOIN pockets p ON t.pocket_id = p.id
        WHERE t.user_id = ?
        ORDER BY t.tanggal DESC, t.id DESC
    """, (user_id,))
    rows = c.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def delete_transaction(trans_id, user_id):
    conn = get_conn()
    c = conn.cursor()
    c.execute("DELETE FROM transactions WHERE id = ? AND user_id = ?", (trans_id, user_id))
    conn.commit()
    conn.close()


def delete_all_transactions(user_id):
    conn = get_conn()
    c = conn.cursor()
    c.execute("DELETE FROM transactions WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()