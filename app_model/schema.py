"""
schema.py - Week 10: create the tables.
"""

# Every column the newer users.py needs, beyond id / username / password_hash.
# Used to upgrade a users table that was created by the old 4-column schema,
# because CREATE TABLE IF NOT EXISTS never adds columns to an existing table.
USER_COLUMNS = {
    "role": "TEXT DEFAULT 'user'",
    "email": "TEXT COLLATE NOCASE",
    "phone": "TEXT",
    "full_name": "TEXT",
    "bio": "TEXT",
    "profile_picture": "BLOB",
    "security_question": "TEXT",
    "security_answer_hash": "TEXT",
    "totp_secret": "TEXT",
    "totp_enabled": "INTEGER DEFAULT 0",
    "failed_attempts": "INTEGER DEFAULT 0",
    "locked_until": "TEXT",
    "password_changed_at": "TEXT",
    "created_at": "TEXT",
}


def create_user_table(conn):
    """Create the users, password_history and reset_codes tables if missing."""
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id                   INTEGER PRIMARY KEY AUTOINCREMENT,
            username             TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password_hash        TEXT NOT NULL,
            role                 TEXT DEFAULT 'user',
            email                TEXT UNIQUE COLLATE NOCASE,
            phone                TEXT,
            full_name            TEXT,
            bio                  TEXT,
            profile_picture      BLOB,
            security_question    TEXT,
            security_answer_hash TEXT,
            totp_secret           TEXT,
            totp_enabled          INTEGER DEFAULT 0,
            failed_attempts      INTEGER DEFAULT 0,
            locked_until         TEXT,
            password_changed_at  TEXT,
            created_at           TEXT
        )''')

    # Migrate databases created with the previous 2FA column names.
    columns = {
        row[1] for row in cur.execute("PRAGMA table_info(users)").fetchall()
    }

    if "twofA_secret" in columns and "totp_secret" not in columns:
        cur.execute(
            "ALTER TABLE users RENAME COLUMN twofA_secret TO totp_secret"
        )

    if "twofA_enabled" in columns and "totp_enabled" not in columns:
        cur.execute(
            "ALTER TABLE users RENAME COLUMN twofA_enabled TO totp_enabled"
        )

    # Upgrade a users table made by the old 4-column schema: add whatever is missing.
    columns = {
        row[1] for row in cur.execute("PRAGMA table_info(users)").fetchall()
    }
    for name, definition in USER_COLUMNS.items():
        if name not in columns:
            cur.execute(f"ALTER TABLE users ADD COLUMN {name} {definition}")

    # ALTER TABLE cannot add a UNIQUE column, so enforce unique emails with an index.
    # (SQLite allows many NULLs in a unique index, so users without an email are fine.)
    cur.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email ON users(email)")

    cur.execute('''
        CREATE TABLE IF NOT EXISTS password_history (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id       INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            password_hash TEXT NOT NULL
        )''')
    cur.execute('''
        CREATE TABLE IF NOT EXISTS reset_codes (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            code_hash  TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            used       INTEGER NOT NULL DEFAULT 0
        )''')
    conn.commit()