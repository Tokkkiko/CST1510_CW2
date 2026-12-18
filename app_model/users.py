"""
users.py - Week 10: everything about users, now stored in the database.

generate_hash and is_valid_hash are the Week 9 functions, unchanged.
register_user and login_user keep the same shape: they return (True or False, message).
"""

import sqlite3

import bcrypt

import hashlib
import re
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app_model.security import (
    DUMMY_HASH,
    check_password_strength,
    hash_password,
    normalize_answer,
    normalize_email,
    process_profile_image,
    verify_password,
    verify_totp,
)

MAX_FAILED_ATTEMPTS = 5
LOCKOUT_MINUTES = 15
PASSWORD_HISTORY_LIMIT = 5      # a new password may not match any of the last 5
RESET_CODE_MINUTES = 15
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,30}$")
GENERIC_LOGIN_ERROR = "Wrong username or password."   # same text for both problems, on purpose


# ------------------------------------------------------------------ helpers --
# ---- passwords (Week 9) -----------------------------------------------------

def generate_hash(password):
    """Turn a password into a bcrypt hash (returned as text)."""
    byte_password = password.encode("utf-8")
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(byte_password, salt)
    return hashed.decode("utf-8")


def is_valid_hash(password, hashed):
    """True if the password matches the stored hash."""
    return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))


# ---- SQL: create, read, update, delete -------------------------------------

def add_user(conn, username, password_hash, role="user"):
    """INSERT one user. Raises sqlite3.IntegrityError if the username is taken."""
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
        (username, password_hash, role),
    )
    conn.commit()


def get_user(conn, username):
    """SELECT one user: (id, username, password_hash, role), or None."""
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE username = ?", (username,))
    return cur.fetchone()


def get_all_users(conn):
    """SELECT every user."""
    cur = conn.cursor()
    cur.execute("SELECT * FROM users")
    return cur.fetchall()


def update_role(conn, username, new_role):
    """UPDATE one user's role."""
    cur = conn.cursor()
    cur.execute("UPDATE users SET role = ? WHERE username = ?", (new_role, username))
    conn.commit()


def delete_user(conn, username):
    """DELETE one user. (Without the WHERE it would delete everybody!)"""
    cur = conn.cursor()
    cur.execute("DELETE FROM users WHERE username = ?", (username,))
    conn.commit()


# ---- register and log in (Week 9, now using the database) --------------------

def register_user(conn, username, password):
    """Add a new user. Returns (True or False, a message)."""
    username = username.strip()
    if username == "":
        return False, "Username cannot be empty."
    if len(password) < 8:
        return False, "Password must be at least 8 characters."
    try:
        add_user(conn, username, generate_hash(password))
    except sqlite3.IntegrityError:          # the UNIQUE rule on username
        return False, "That username is already taken."
    return True, "Registered. You can log in now."


def login_user(conn, username, password):
    """Check a username and password. Returns (True or False, a message)."""
    user = get_user(conn, username.strip())
    if user is not None and is_valid_hash(password, user[2]):
        return True, "Welcome back!"
    return False, "Wrong username or password."      # same message for both problems


def migrate_users_file(conn, path):
    """Copy the users from the Week 9 users.txt into the database. Returns how many were added."""
    if not path.exists():
        return 0
    added = 0
    with open(path, "r") as file:
        for line in file:
            name, password_hash = line.strip().split(",", 1)
            if get_user(conn, name) is None:
                add_user(conn, name, password_hash)
                added += 1
    return added


def _now():
    return datetime.now(timezone.utc)


def _to_text(moment):
    return moment.isoformat(timespec="seconds")


def _from_text(text):
    return datetime.fromisoformat(text)


def _one(conn, sql, params=()):
    """Run a query and return one row that can be read by name or by position."""
    cursor = conn.cursor()
    cursor.row_factory = sqlite3.Row
    return cursor.execute(sql, params).fetchone()


def _sha(code):
    return hashlib.sha256(code.encode("utf-8")).hexdigest()


def _weak_message(strength):
    return "Password is too weak. " + " ".join(strength["problems"])


# -------------------------------------------------------------------- lookup --

def get_user(conn, username):
    return _one(conn, "SELECT * FROM users WHERE username = ?", ((username or "").strip(),))


def get_user_by_id(conn, user_id):
    return _one(conn, "SELECT * FROM users WHERE id = ?", (user_id,))


def get_user_by_email(conn, email):
    return _one(conn, "SELECT * FROM users WHERE email = ?", ((email or "").strip().lower(),))


# ---------------------------------------------------------- password history --

def _add_history(conn, user_id, password_hash):
    conn.execute(
        "INSERT INTO password_history (user_id, password_hash) VALUES (?, ?)", (user_id, password_hash)
    )
    conn.execute(
        """DELETE FROM password_history WHERE user_id = ? AND id NOT IN
           (SELECT id FROM password_history WHERE user_id = ? ORDER BY id DESC LIMIT ?)""",
        (user_id, user_id, PASSWORD_HISTORY_LIMIT),
    )


def _password_reused(conn, user, new_password):
    """True if new_password matches the current password or any of the recent ones."""
    hashes = [user["password_hash"]]
    rows = conn.execute(
        "SELECT password_hash FROM password_history WHERE user_id = ? ORDER BY id DESC LIMIT ?",
        (user["id"], PASSWORD_HISTORY_LIMIT),
    ).fetchall()
    hashes += [row[0] for row in rows]
    return any(verify_password(new_password, old) for old in hashes)


def _set_password(conn, user_id, new_password):
    """Save a new password (already checked), record it in the history, clear any lockout."""
    new_hash = hash_password(new_password)
    conn.execute(
        """UPDATE users SET password_hash = ?, password_changed_at = ?,
           failed_attempts = 0, locked_until = NULL WHERE id = ?""",
        (new_hash, _to_text(_now()), user_id),
    )
    _add_history(conn, user_id, new_hash)
    conn.execute("UPDATE reset_codes SET used = 1 WHERE user_id = ?", (user_id,))   # old codes die
    conn.commit()


def _check_new_password(conn, user, new_password):
    """Strength + history rules. Returns an error message, or None if the password is fine."""
    strength = check_password_strength(new_password, user["username"])
    if not strength["ok"]:
        return _weak_message(strength)
    if _password_reused(conn, user, new_password):
        return f"You used that password recently. Choose one that is not among your last {PASSWORD_HISTORY_LIMIT}."
    return None


# ------------------------------------------------------------ register / log in --

def register_user(conn, username, password, email, question="", answer=""):
    """Create an account. Returns (True or False, a message)."""
    username = (username or "").strip()
    if not USERNAME_RE.match(username):
        return False, "Username must be 3-30 characters: letters, numbers, dot, dash or underscore."

    email = normalize_email(email)
    if email is None:
        return False, "Please enter a valid email address."

    answer_hash = None
    if (answer or "").strip():
        if not question:
            return False, "Choose a secret question."
        if len(normalize_answer(answer)) < 3:
            return False, "The secret answer must be at least 3 characters."
        answer_hash = hash_password(normalize_answer(answer))
    else:
        question = None

    strength = check_password_strength(password, username)
    if not strength["ok"]:
        return False, _weak_message(strength)

    if get_user(conn, username):
        return False, "That username is already taken."
    if get_user_by_email(conn, email):
        return False, "That email is already registered."

    password_hash = hash_password(password)
    now = _to_text(_now())
    try:
        cursor = conn.execute(
            """INSERT INTO users (username, password_hash, role, email, security_question,
                                  security_answer_hash, password_changed_at, created_at)
               VALUES (?, ?, 'user', ?, ?, ?, ?, ?)""",
            (username, password_hash, email, question, answer_hash, now, now),
        )
    except sqlite3.IntegrityError:
        return False, "That username or email is already taken."
    _add_history(conn, cursor.lastrowid, password_hash)
    conn.commit()
    return True, "Registered. You can log in now."


def _lock_message(remaining):
    minutes = max(1, -(-int(remaining.total_seconds()) // 60))     # round up
    return f"Account locked. Try again in {minutes} minute(s)."


def _check_lock(conn, user):
    """Return a message if the account is locked right now. An expired lock is cleared."""
    if not user["locked_until"]:
        return None
    remaining = _from_text(user["locked_until"]) - _now()
    if remaining.total_seconds() > 0:
        return _lock_message(remaining)
    conn.execute("UPDATE users SET failed_attempts = 0, locked_until = NULL WHERE id = ?", (user["id"],))
    conn.commit()
    return None


def _record_failure(conn, user_id, message):
    """Count one failed attempt; lock the account on the 5th. Returns the message to show."""
    conn.execute("UPDATE users SET failed_attempts = failed_attempts + 1 WHERE id = ?", (user_id,))
    attempts = conn.execute("SELECT failed_attempts FROM users WHERE id = ?", (user_id,)).fetchone()[0]
    if attempts >= MAX_FAILED_ATTEMPTS:
        until = _now() + timedelta(minutes=LOCKOUT_MINUTES)
        conn.execute("UPDATE users SET locked_until = ? WHERE id = ?", (_to_text(until), user_id))
        conn.commit()
        return f"Too many failed attempts. Account locked for {LOCKOUT_MINUTES} minutes."
    conn.commit()
    return message


def _clear_failures(conn, user_id):
    conn.execute("UPDATE users SET failed_attempts = 0, locked_until = NULL WHERE id = ?", (user_id,))
    conn.commit()


def login_user(conn, username, password):
    """
    Step 1 of logging in: check the password. Returns (True or False, a message).
    True means "password accepted". If the user has 2FA on (user["totp_enabled"]),
    the caller must now ask for a code and call verify_second_factor().
    """
    user = get_user(conn, username) if (username or "").strip() else None
    if user is None:
        verify_password(password or "", DUMMY_HASH)      # spend the same time as a real check
        return False, GENERIC_LOGIN_ERROR

    locked = _check_lock(conn, user)
    if locked:                                            # even the right password is refused
        return False, locked

    if not verify_password(password or "", user["password_hash"]):
        return False, _record_failure(conn, user["id"], GENERIC_LOGIN_ERROR)

    if not user["totp_enabled"]:
        _clear_failures(conn, user["id"])                 # with 2FA, cleared after the code is right
    return True, "Welcome back!"


def verify_second_factor(conn, username, code):
    """Step 2 (only when 2FA is on). Wrong codes count towards the lockout too."""
    user = get_user(conn, username)
    if user is None or not user["totp_enabled"]:
        return False, "Two-factor login is not active for this account."
    locked = _check_lock(conn, user)
    if locked:
        return False, locked
    if not verify_totp(user["totp_secret"], code):
        return False, _record_failure(conn, user["id"], "Invalid authentication code.")
    _clear_failures(conn, user["id"])
    return True, "Verified."


# ------------------------------------------------------------ forgot password --

def create_reset_code(conn, identifier):
    """
    Make a one-time reset code for the account with this username or email.
    Returns {"code", "email", "username"} or None. The UI must show the SAME message either way,
    so nobody can use this form to find out which accounts exist.
    """
    identifier = (identifier or "").strip()
    user = get_user_by_email(conn, identifier) if "@" in identifier else get_user(conn, identifier)
    if user is None or not user["email"]:
        return None
    conn.execute("UPDATE reset_codes SET used = 1 WHERE user_id = ? AND used = 0", (user["id"],))
    code = secrets.token_urlsafe(9)                       # 12 characters, ~72 bits
    expires = _now() + timedelta(minutes=RESET_CODE_MINUTES)
    conn.execute(
        "INSERT INTO reset_codes (user_id, code_hash, expires_at) VALUES (?, ?, ?)",
        (user["id"], _sha(code), _to_text(expires)),
    )
    conn.commit()
    return {"code": code, "email": user["email"], "username": user["username"]}


def _finish_reset(conn, user, new_password, totp_code):
    """Shared last step of both reset methods."""
    if user["totp_enabled"]:                              # a reset must not bypass 2FA
        if not (totp_code or "").strip():
            return False, "Enter the code from your authenticator app."
        locked = _check_lock(conn, user)
        if locked:
            return False, locked
        if not verify_totp(user["totp_secret"], totp_code):
            return False, _record_failure(conn, user["id"], "Invalid authentication code.")
    error = _check_new_password(conn, user, new_password)
    if error:
        return False, error
    _set_password(conn, user["id"], new_password)
    return True, "Password updated. You can log in now."


def reset_password_with_code(conn, code, new_password, totp_code=""):
    row = _one(conn, "SELECT * FROM reset_codes WHERE code_hash = ? AND used = 0", (_sha((code or "").strip()),))
    if row is None or _from_text(row["expires_at"]) < _now():
        return False, "That code is invalid or has expired."
    user = get_user_by_id(conn, row["user_id"])
    return _finish_reset(conn, user, new_password, totp_code)


def get_security_question(conn, username):
    user = get_user(conn, username)
    return user["security_question"] if user and user["security_answer_hash"] else None


def reset_password_with_answer(conn, username, answer, new_password, totp_code=""):
    user = get_user(conn, username)
    if user is None or not user["security_answer_hash"]:
        return False, "Could not verify your answer."
    locked = _check_lock(conn, user)
    if locked:
        return False, locked
    if not verify_password(normalize_answer(answer), user["security_answer_hash"]):
        return False, _record_failure(conn, user["id"], "That answer is not correct.")
    return _finish_reset(conn, user, new_password, totp_code)


# ------------------------------------------------------------------- profile --

def change_password(conn, user_id, current_password, new_password):
    user = get_user_by_id(conn, user_id)
    if not verify_password(current_password or "", user["password_hash"]):
        return False, "Your current password is not correct."
    error = _check_new_password(conn, user, new_password)
    if error:
        return False, error
    _set_password(conn, user_id, new_password)
    return True, "Password changed."


def change_username(conn, user_id, new_username):
    new_username = (new_username or "").strip()
    if not USERNAME_RE.match(new_username):
        return False, "Username must be 3-30 characters: letters, numbers, dot, dash or underscore."
    taken = _one(conn, "SELECT id FROM users WHERE username = ? AND id != ?", (new_username, user_id))
    if taken:
        return False, "That username is already taken."
    try:
        conn.execute("UPDATE users SET username = ? WHERE id = ?", (new_username, user_id))
    except sqlite3.IntegrityError:
        return False, "That username is already taken."
    conn.commit()
    return True, "Username changed."


def update_profile(conn, user_id, full_name, email, bio):
    email = normalize_email(email)
    if email is None:
        return False, "Please enter a valid email address."
    if len(bio or "") > 500:
        return False, "Bio can be at most 500 characters."
    if len((full_name or "").strip()) > 100:
        return False, "Name can be at most 100 characters."
    taken = _one(conn, "SELECT id FROM users WHERE email = ? AND id != ?", (email, user_id))
    if taken:
        return False, "That email is already used by another account."
    try:
        conn.execute(
            "UPDATE users SET full_name = ?, email = ?, bio = ? WHERE id = ?",
            ((full_name or "").strip() or None, email, (bio or "").strip() or None, user_id),
        )
    except sqlite3.IntegrityError:
        return False, "That email is already used by another account."
    conn.commit()
    return True, "Profile saved."


def set_profile_picture(conn, user_id, file_bytes):
    png, error = process_profile_image(file_bytes)
    if error:
        return False, error
    conn.execute("UPDATE users SET profile_picture = ? WHERE id = ?", (png, user_id))
    conn.commit()
    return True, "Profile picture updated."


def remove_profile_picture(conn, user_id):
    conn.execute("UPDATE users SET profile_picture = NULL WHERE id = ?", (user_id,))
    conn.commit()


def set_security_question(conn, user_id, current_password, question, answer):
    user = get_user_by_id(conn, user_id)
    if not verify_password(current_password or "", user["password_hash"]):
        return False, "Your current password is not correct."
    if not question or len(normalize_answer(answer)) < 3:
        return False, "Choose a question and give an answer of at least 3 characters."
    conn.execute(
        "UPDATE users SET security_question = ?, security_answer_hash = ? WHERE id = ?",
        (question, hash_password(normalize_answer(answer)), user_id),
    )
    conn.commit()
    return True, "Secret question saved."


def enable_2fa(conn, user_id, secret, code):
    """Turn 2FA on, but only after the user proves their app produces valid codes."""
    if not verify_totp(secret, code):
        return False, "That code is not correct. Check the app and try again."
    conn.execute("UPDATE users SET totp_secret = ?, totp_enabled = 1 WHERE id = ?", (secret, user_id))
    conn.commit()
    return True, "Two-factor authentication is now on."


def disable_2fa(conn, user_id, password):
    user = get_user_by_id(conn, user_id)
    if not verify_password(password or "", user["password_hash"]):
        return False, "Your password is not correct."
    conn.execute("UPDATE users SET totp_secret = NULL, totp_enabled = 0 WHERE id = ?", (user_id,))
    conn.commit()
    return True, "Two-factor authentication is now off."


# ------------------------------------------------------- old users.txt -> database --

def migrate_users_file(conn, path):
    """Move 'username,hash' lines from DATA/users.txt into the users table. Returns how many were moved."""
    path = Path(path)
    if not path.exists():
        return 0
    moved = 0
    now = _to_text(_now())
    with open(path, "r") as file:
        for line in file:
            line = line.strip()
            if not line or "," not in line:
                continue
            name, password_hash = line.split(",", 1)
            cursor = conn.execute(
                """INSERT OR IGNORE INTO users (username, password_hash, role, password_changed_at, created_at)
                   VALUES (?, ?, 'user', ?, ?)""",
                (name, password_hash, now, now),
            )
            if cursor.rowcount:
                _add_history(conn, cursor.lastrowid, password_hash)
                moved += 1
    conn.commit()
    return moved