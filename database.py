import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "data", "panjangnim.db")

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = get_conn()
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS workers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            position TEXT DEFAULT '',
            is_active INTEGER DEFAULT 1,
            created_at TEXT DEFAULT (date('now'))
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS daily_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            worker_id INTEGER NOT NULL,
            work_date TEXT NOT NULL,
            daily_wage REAL NOT NULL,
            FOREIGN KEY (worker_id) REFERENCES workers(id),
            UNIQUE(worker_id, work_date)
        )
    """)

    conn.commit()
    conn.close()

# --- WORKERS ---
def add_worker(name: str, position: str = "") -> int:
    conn = get_conn()
    c = conn.cursor()
    c.execute("INSERT INTO workers (name, position) VALUES (?, ?)", (name, position))
    worker_id = c.lastrowid
    conn.commit()
    conn.close()
    return worker_id

def get_all_workers(active_only=True) -> list:
    conn = get_conn()
    c = conn.cursor()
    if active_only:
        c.execute("SELECT * FROM workers WHERE is_active=1 ORDER BY name")
    else:
        c.execute("SELECT * FROM workers ORDER BY is_active DESC, name")
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows

def get_worker(worker_id: int) -> dict:
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT * FROM workers WHERE id=?", (worker_id,))
    row = c.fetchone()
    conn.close()
    return dict(row) if row else None

def update_worker(worker_id: int, name: str, position: str):
    conn = get_conn()
    c = conn.cursor()
    c.execute("UPDATE workers SET name=?, position=? WHERE id=?", (name, position, worker_id))
    conn.commit()
    conn.close()

def deactivate_worker(worker_id: int):
    conn = get_conn()
    c = conn.cursor()
    c.execute("UPDATE workers SET is_active=0 WHERE id=?", (worker_id,))
    conn.commit()
    conn.close()

def delete_worker(worker_id: int):
    conn = get_conn()
    c = conn.cursor()
    c.execute("DELETE FROM daily_records WHERE worker_id=?", (worker_id,))
    c.execute("DELETE FROM workers WHERE id=?", (worker_id,))
    conn.commit()
    conn.close()

# --- DAILY RECORDS ---
def save_daily_record(worker_id: int, work_date: str, daily_wage: float):
    conn = get_conn()
    c = conn.cursor()
    c.execute("""
        INSERT INTO daily_records (worker_id, work_date, daily_wage)
        VALUES (?, ?, ?)
        ON CONFLICT(worker_id, work_date) DO UPDATE SET daily_wage=excluded.daily_wage
    """, (worker_id, work_date, daily_wage))
    conn.commit()
    conn.close()

def delete_daily_record(worker_id: int, work_date: str):
    conn = get_conn()
    c = conn.cursor()
    c.execute("DELETE FROM daily_records WHERE worker_id=? AND work_date=?", (worker_id, work_date))
    conn.commit()
    conn.close()

def get_records_by_date(work_date: str) -> list:
    conn = get_conn()
    c = conn.cursor()
    c.execute("""
        SELECT dr.*, w.name as worker_name
        FROM daily_records dr
        JOIN workers w ON dr.worker_id = w.id
        WHERE dr.work_date = ?
        ORDER BY w.name
    """, (work_date,))
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows

def get_records_by_period(start_date: str, end_date: str) -> list:
    conn = get_conn()
    c = conn.cursor()
    c.execute("""
        SELECT dr.*, w.name as worker_name
        FROM daily_records dr
        JOIN workers w ON dr.worker_id = w.id
        WHERE dr.work_date BETWEEN ? AND ?
        ORDER BY dr.work_date, w.name
    """, (start_date, end_date))
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows

def get_dates_in_period(start_date: str, end_date: str) -> list:
    conn = get_conn()
    c = conn.cursor()
    c.execute("""
        SELECT DISTINCT work_date FROM daily_records
        WHERE work_date BETWEEN ? AND ?
        ORDER BY work_date
    """, (start_date, end_date))
    rows = [r["work_date"] for r in c.fetchall()]
    conn.close()
    return rows
