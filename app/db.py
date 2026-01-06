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


def sum_table(table, user_id, date_from, date_to):
    query = f"""
        SELECT SUM(amount)
        FROM {table}
        WHERE user_id = ?
          AND date BETWEEN ? AND ?
    """
    with get_conn() as conn:
        cur = conn.execute(query, (user_id, date_from, date_to))
        return cur.fetchone()[0] or 0


def reset_user_data(user_id: int):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("DELETE FROM incomes WHERE user_id = ?", (user_id,))
    cursor.execute("DELETE FROM expenses WHERE user_id = ?", (user_id,))

    conn.commit()
    conn.close()

def get_last_operation(user_id):
    query = """
    SELECT id, amount, category, date, 'expense' as type
    FROM expenses
    WHERE user_id = ?
    UNION ALL
    SELECT id, amount, category, date, 'income' as type
    FROM incomes
    WHERE user_id = ?
    ORDER BY date DESC
    LIMIT 1
    """
    with get_conn() as conn:
        cur = conn.execute(query, (user_id, user_id))
        return cur.fetchone()

def delete_operation(op_type, op_id):
    table = "expenses" if op_type == "expense" else "incomes"
    with get_conn() as conn:
        conn.execute(f"DELETE FROM {table} WHERE id = ?", (op_id,))
        conn.commit()
    return True
