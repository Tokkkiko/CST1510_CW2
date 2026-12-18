"""notify.py - sending the reset email. Uses SMTP details from .streamlit/secrets.toml."""

import smtplib
from email.message import EmailMessage

import streamlit as st

from app_model.users import RESET_CODE_MINUTES


def _smtp_settings():
    try:
        cfg = st.secrets["smtp"]
        if all(key in cfg for key in ("host", "port", "user", "password", "sender")):
            return dict(cfg)
    except Exception: 
        pass
    return None


def smtp_configured():
    return _smtp_settings() is not None


def send_reset_email(to_address, username, code):
    """Returns (sent, error_text). Never put the code in logs or error messages."""
    cfg = _smtp_settings()
    if cfg is None:
        return False, "Email is not configured."
    message = EmailMessage()
    message["Subject"] = "Your password reset code"
    message["From"] = cfg["sender"]
    message["To"] = to_address
    message.set_content(
        f"Hi {username},\n\nYour password reset code is:\n\n    {code}\n\n"
        f"It works once and expires in {RESET_CODE_MINUTES} minutes. "
        "If you did not ask for this, you can ignore this email.\n"
    )
    try:
        with smtplib.SMTP(cfg["host"], int(cfg["port"]), timeout=15) as server:
            server.starttls()
            server.login(cfg["user"], cfg["password"])
            server.send_message(message)
        return True, ""
    except (smtplib.SMTPException, OSError):
        return False, "The email could not be sent."
