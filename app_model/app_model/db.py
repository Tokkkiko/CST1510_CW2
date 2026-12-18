"""
db.py - Week 10: how the rest of the project connects to the database.
"""

def connect_database(path=DB_PATH):
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)

    from app_model.schema import create_user_table
    from app_model.records import load_csv, count_records

    create_user_table(conn)

    csv_path = path.parent / "raw.csv"

    try:
        records_exist = count_records(conn) > 0
    except sqlite3.Error:
        records_exist = False

    if not records_exist and csv_path.exists():
        load_csv(conn, csv_path)

    return conn

