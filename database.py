import sqlite3
from datetime import datetime, date
from pathlib import Path

DB_PATH = "finance.db"

def connect():
    Path(DB_PATH).touch(exist_ok=True)
    return sqlite3.connect(DB_PATH)

def create_tables():
    conn = connect()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          amount REAL NOT NULL,
          category TEXT NOT NULL,
          description TEXT,
          date TEXT NOT NULL  -- ISO string "YYYY-MM-DD HH:MM:SS"
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS budgets (
          category TEXT PRIMARY KEY,
          monthly_limit REAL NOT NULL
        )
    """)
    conn.commit()
    conn.close()

def add_expense(amount: float, category: str, description: str):
    conn = connect()
    cur = conn.cursor()
    now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cur.execute(
        "INSERT INTO expenses (amount, category, description, date) VALUES (?, ?, ?, ?)",
        (amount, category.strip(), description.strip(), now_iso),
    )
    conn.commit()
    conn.close()

def view_expenses_all():
    conn = connect()
    cur = conn.cursor()
    cur.execute("SELECT id, amount, category, description, date FROM expenses ORDER BY date DESC, id DESC")
    rows = cur.fetchall()
    conn.close()
    return rows

def _current_year_month():
    today = date.today()
    return today.year, today.month

def view_expenses_current_month():
    y, m = _current_year_month()
    start = f"{y}-{m:02d}-01 00:00:00"
    # next month start
    if m == 12:
        end = f"{y+1}-01-01 00:00:00"
    else:
        end = f"{y}-{m+1:02d}-01 00:00:00"
    conn = connect()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, amount, category, description, date
        FROM expenses
        WHERE date >= ? AND date < ?
        ORDER BY date DESC, id DESC
    """, (start, end))
    rows = cur.fetchall()
    conn.close()
    return rows

def totals_by_category_current_month():
    y, m = _current_year_month()
    start = f"{y}-{m:02d}-01 00:00:00"
    if m == 12:
        end = f"{y+1}-01-01 00:00:00"
    else:
        end = f"{y}-{m+1:02d}-01 00:00:00"
    conn = connect()
    cur = conn.cursor()
    cur.execute("""
        SELECT category, SUM(amount) as total
        FROM expenses
        WHERE date >= ? AND date < ?
        GROUP BY category
        ORDER BY total DESC
    """, (start, end))
    rows = cur.fetchall()
    conn.close()
    return rows  # list[(category, total)]

# ---- Budgets ----
def set_budget(category: str, monthly_limit: float):
    conn = connect()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO budgets (category, monthly_limit)
        VALUES (?, ?)
        ON CONFLICT(category) DO UPDATE SET monthly_limit=excluded.monthly_limit
    """, (category.strip(), monthly_limit))
    conn.commit()
    conn.close()

def get_budgets():
    conn = connect()
    cur = conn.cursor()
    cur.execute("SELECT category, monthly_limit FROM budgets ORDER BY category")
    rows = cur.fetchall()
    conn.close()
    return rows

def budget_status(threshold: float = 0.8):
    """Return list of dicts: category, spent, limit, pct, warn"""
    spent = dict(totals_by_category_current_month())
    budgets = get_budgets()
    status = []
    for category, limit in budgets:
        s = spent.get(category, 0.0)
        pct = (s / limit) if limit > 0 else 0.0
        status.append({
            "category": category,
            "spent": s,
            "limit": limit,
            "pct": pct,
            "warn": pct >= threshold
        })
    return status

create_tables()
