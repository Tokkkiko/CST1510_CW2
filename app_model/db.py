"""
db.py - Week 10: how the rest of the project connects to the database.
"""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "DATA" / "app.db"


def connect_database(path=DB_PATH):
    """Open the database file (it is created if it does not exist) and return the connection.

    On every connect we make sure the user tables exist (and are upgraded if they came from
    an older schema) and that the earthquake table is filled. This is what makes a fresh
    machine, such as Streamlit Cloud, work without running load_data.py by hand.
    """
    path.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(path)

    # Imported here to avoid circular imports at module load time.
    from app_model.schema import create_user_table

    create_user_table(conn)   # creates or upgrades users, password_history, reset_codes
    return conn