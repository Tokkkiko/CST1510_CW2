"""
security.py - small pure functions: hashing, password strength, validation, 2FA, images.
Nothing here touches the database or Streamlit, so it is easy to test.
"""

import io
import re

import bcrypt

SECURITY_QUESTIONS = [
    "What was the name of your first pet?",
    "What was the name of your primary school?",
    "In what town or city were you born?",
    "What was the make of your first car?",
    "What is your favourite teacher's surname?",
]

# A short list for the demo. For real use, load a big list (e.g. the top 10,000 passwords).
COMMON_PASSWORDS = {
    "password", "password1", "password123", "passw0rd", "p@ssw0rd", "12345678", "123456789",
    "1234567890", "qwerty123", "qwertyuiop", "iloveyou", "admin123", "welcome1", "letmein123",
    "abc12345", "monkey123", "dragon123", "football1", "baseball1", "sunshine1", "princess1",
    "trustno1", "changeme", "changeme1", "11111111", "00000000", "qwerty12", "1q2w3e4r",
}

STRENGTH_LABELS = ["Very weak", "Weak", "Fair", "Strong", "Very strong"]


# ---------------------------------------------------------------- passwords --

def hash_password(password):
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password, hashed):
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))
    except ValueError:          # bad hash, or password over bcrypt's 72-byte limit
        return False


DUMMY_HASH = hash_password("not-a-real-password")   # used so "unknown user" takes as long as "wrong password"


def check_password_strength(password, username=""):
    """
    Returns {"ok": bool, "score": 0-4, "label": str, "problems": [str, ...]}.
    ok is True only when every rule is met; score drives the strength meter.
    """
    password = password or ""
    username = (username or "").strip().lower()
    problems = []

    long_enough = len(password) >= 8
    has_lower = bool(re.search(r"[a-z]", password))
    has_upper = bool(re.search(r"[A-Z]", password))
    has_digit = bool(re.search(r"[0-9]", password))
    has_symbol = bool(re.search(r"[^A-Za-z0-9]", password))
    common = password.lower() in COMMON_PASSWORDS

    if not long_enough:
        problems.append("Use at least 8 characters.")
    if len(password.encode("utf-8")) > 72:
        problems.append("Password is too long (72 bytes at most).")
    if not has_lower:
        problems.append("Add a lowercase letter.")
    if not has_upper:
        problems.append("Add an uppercase letter.")
    if not has_digit:
        problems.append("Add a number.")
    if not has_symbol:
        problems.append("Add a symbol such as ! ? # $.")
    if common:
        problems.append("That password is too common.")
    if len(username) >= 3 and username in password.lower():
        problems.append("Do not include your username.")

    points = sum([long_enough, has_lower, has_upper, has_digit, has_symbol])
    if problems:
        score = 0 if common else min(2, points // 2)
    else:
        score = 4 if len(password) >= 12 else 3
    return {"ok": not problems, "score": score, "label": STRENGTH_LABELS[score], "problems": problems}


def normalize_answer(answer):
    """'  Rex  the DOG ' and 'rex the dog' count as the same secret answer."""
    return " ".join((answer or "").lower().split())


# --------------------------------------------------------------- validation --

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_PHONE_RE = re.compile(r"^\+?[0-9]{7,15}$")


def normalize_email(email):
    """Lower-cased email, or None if it does not look like one."""
    email = (email or "").strip().lower()
    return email if len(email) <= 254 and _EMAIL_RE.match(email) else None


def normalize_phone(phone):
    """Phone with spaces/dashes/brackets removed (e.g. '+230 5123 4567' -> '+23051234567'), or None."""
    phone = re.sub(r"[\s\-().]", "", phone or "")
    return phone if _PHONE_RE.match(phone) else None


# --------------------------------------------------------------- 2FA (TOTP) --

def new_totp_secret():
    import pyotp
    return pyotp.random_base32()


def totp_uri(secret, username, issuer="CST1510 Data App"):
    import pyotp
    return pyotp.TOTP(secret).provisioning_uri(name=username, issuer_name=issuer)


def verify_totp(secret, code):
    import pyotp
    code = (code or "").strip().replace(" ", "")
    if not secret or not code.isdigit() or len(code) != 6:
        return False
    return pyotp.TOTP(secret).verify(code, valid_window=1)   # allow 30s of clock drift


def qr_png_bytes(data):
    import qrcode
    buffer = io.BytesIO()
    qrcode.make(data).save(buffer, format="PNG")
    return buffer.getvalue()


# ----------------------------------------------------------- profile picture --

MAX_IMAGE_BYTES = 2 * 1024 * 1024


def process_profile_image(data):
    """
    Validate an uploaded image and return (png_bytes, None) or (None, error).
    The picture is re-encoded as a 256x256 PNG, which also strips metadata and any hidden payload.
    """
    from PIL import Image, ImageOps, UnidentifiedImageError

    if len(data) > MAX_IMAGE_BYTES:
        return None, "Picture is too big (2 MB at most)."
    try:
        image = Image.open(io.BytesIO(data))
        image.load()
        image = ImageOps.exif_transpose(image).convert("RGB")
        image = ImageOps.fit(image, (256, 256))
        out = io.BytesIO()
        image.save(out, format="PNG")
        return out.getvalue(), None
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        return None, "That file is not a valid image."
