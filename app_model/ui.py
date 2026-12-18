"""ui.py - small Streamlit pieces shared by main.py and the Profile page."""

import streamlit as st

from app_model.security import check_password_strength


def password_meter(password, username=""):
    """Live strength bar plus the rules still missing. Call it under a (non-form) password box."""
    if not password:
        return
    result = check_password_strength(password, username)
    st.progress((result["score"] + 1) / 5, text=f"Password strength: {result['label']}")
    for problem in result["problems"]:
        st.caption(f"• {problem}")
