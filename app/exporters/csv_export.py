import csv
import os
from datetime import datetime
from app.db import get_conn

EXPORT_DIR = "exports"


def export_table_to_csv(table, user_id, date_from, date_to):
    os.makedirs(EXPORT_DIR, exist_ok=True)

    filename = f"{table}_{user_id}_{date_from}_{date_to}.csv"
    filepath = os.path.join(EXPORT_DIR, filename)

    query = f"""
        SELECT amount, category, date
        FROM {table}
        WHERE user_id = ?
          AND date BETWEEN ? AND ?
        ORDER BY date
    """

    with get_conn() as conn, open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["amount", "category", "date"])

        for row in conn.execute(query, (user_id, date_from, date_to)):
            writer.writerow(row)

    return filepath


