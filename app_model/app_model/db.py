"""
db.py - Week 10: how the rest of the project connects to the database.
"""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "DATA" / "app.db"
def connect_database(path=DB_PATH):
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)

    from app_model.schema import create_user_table
    from app_model.records import load_csv

    create_user_table(conn)

    csv_path = path.parent / "raw.csv"

    columns = {
        row[1] for row in conn.execute("PRAGMA table_info(records)").fetchall()
    }

    required_columns = {"latitude", "longitude", "mag"}

    if not required_columns.issubset(columns):
        if csv_path.exists():
            load_csv(conn, csv_path)
        else:
            raise FileNotFoundError("DATA/raw.csv is missing from the deployment.")

    return conn