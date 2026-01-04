import sqlite3
from datetime import date
from app.config import DB_PATH


def get_conn():
    return sqlite3.connect(DB_PATH)


def init_db():
    with get_conn() as conn:
        c = conn.cursor()

        c.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            amount REAL,
            category TEXT,
            comment TEXT,
            date TEXT
        )
        """)

        c.execute("""
        CREATE TABLE IF NOT EXISTS incomes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            amount REAL,
            category TEXT,
            comment TEXT,
            date TEXT
        )
        """)


def add_expense(user_id, amount, category=""):
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO expenses (user_id, amount, category, date)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, amount, category, date.today().isoformat())
        )


def add_income(user_id, amount, category=""):
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO incomes (user_id, amount, category, date)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, amount, category, date.today().isoformat())
        )


def sum_table(table, user_id, days):
    query = f"""
        SELECT SUM(amount)
        FROM {table}
        WHERE user_id = ?
          AND date >= date('now', ?)
    """
    with get_conn() as conn:
        cur = conn.execute(query, (user_id, f"-{days} day"))
        res = cur.fetchone()[0]
        return res or 0



