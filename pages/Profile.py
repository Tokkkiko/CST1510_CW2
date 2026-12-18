import streamlit as st

from app_model.db import connect_database
from app_model.schema import create_user_table
from app_model.security import SECURITY_QUESTIONS, new_totp_secret, qr_png_bytes, totp_uri
from app_model.session import init_session, log_out
from app_model.ui import password_meter
from app_model.users import (
    PASSWORD_HISTORY_LIMIT,
    change_password,
    change_username,
    disable_2fa,
    enable_2fa,
    get_user,
    remove_profile_picture,
    set_profile_picture,
    set_security_question,
    update_profile,
)

st.set_page_config(page_title="My profile", layout="wide")
init_session()

if not st.session_state["logged_in"]:
    st.warning("Please log in on the main page first.")
    st.stop()

conn = connect_database()
create_user_table(conn)
user = get_user(conn, st.session_state["username"])
if user is None:                       # e.g. the account was removed
    log_out()
    st.rerun()


def done(message):
    """Show a success message after the page reloads with the new data."""
    st.session_state["flash"] = message
    st.rerun()


st.title("My profile")
if "flash" in st.session_state:
    st.success(st.session_state.pop("flash"))

tab_profile, tab_password, tab_recovery, tab_2fa = st.tabs(
    ["Profile", "Password", "Recovery question", "Two-factor authentication"]
)

# ------------------------------------------------------------------- profile --
with tab_profile:
    left, right = st.columns([1, 2])

    with left:
        if user["profile_picture"]:
            st.image(user["profile_picture"], width=200)
        else:
            st.info("No profile picture yet.")
        upload = st.file_uploader("New picture", type=["png", "jpg", "jpeg", "webp"])
        if upload is not None and st.button("Use this picture"):
            ok, message = set_profile_picture(conn, user["id"], upload.getvalue())
            done(message) if ok else st.error(message)
        if user["profile_picture"] and st.button("Remove picture"):
            remove_profile_picture(conn, user["id"])
            done("Profile picture removed.")

    with right:
        with st.form("username_form"):
            new_username = st.text_input("Username", value=user["username"])
            rename = st.form_submit_button("Change username")
        if rename:
            ok, message = change_username(conn, user["id"], new_username)
            if ok:
                st.session_state["username"] = new_username.strip()
                done(message)
            else:
                st.error(message)

        with st.form("details_form"):
            full_name = st.text_input("Full name", value=user["full_name"] or "")
            email = st.text_input("Email", value=user["email"] or "")
            bio = st.text_area("About me", value=user["bio"] or "", max_chars=500)
            save = st.form_submit_button("Save details")
        if save:
            ok, message = update_profile(conn, user["id"], full_name, email, bio)
            done(message) if ok else st.error(message)

# ------------------------------------------------------------------ password --
with tab_password:
    st.caption(f"You cannot reuse any of your last {PASSWORD_HISTORY_LIMIT} passwords.")
    current = st.text_input("Current password", type="password", key="pw_current")
    new_pw = st.text_input("New password", type="password", key="pw_new")
    password_meter(new_pw, user["username"])
    confirm_pw = st.text_input("Confirm new password", type="password", key="pw_confirm")
    if st.button("Change password"):
        if new_pw != confirm_pw:
            st.error("The two passwords do not match.")
        else:
            ok, message = change_password(conn, user["id"], current, new_pw)
            if ok:
                for key in ("pw_current", "pw_new", "pw_confirm"):
                    del st.session_state[key]
                done(message)
            else:
                st.error(message)

# ---------------------------------------------------------- recovery question --
with tab_recovery:
    if user["security_question"]:
        st.write(f"Current question: **{user['security_question']}**")
    else:
        st.info("You have not set a secret question yet.")
    with st.form("question_form"):
        question = st.selectbox("Secret question", SECURITY_QUESTIONS)
        answer = st.text_input("Answer")
        pw = st.text_input("Your password (to confirm it is you)", type="password")
        save_q = st.form_submit_button("Save question")
    if save_q:
        ok, message = set_security_question(conn, user["id"], pw, question, answer)
        done(message) if ok else st.error(message)

# ----------------------------------------------------------------------- 2FA --
with tab_2fa:
    if user["totp_enabled"]:
        st.success("Two-factor authentication is ON.")
        with st.form("disable_form"):
            pw = st.text_input("Password (to turn it off)", type="password")
            off = st.form_submit_button("Turn off two-factor")
        if off:
            ok, message = disable_2fa(conn, user["id"], pw)
            done(message) if ok else st.error(message)
    else:
        st.write("Add a second step to logging in with an authenticator app "
                 "(Google Authenticator, Microsoft Authenticator, Authy, 1Password...).")
        secret = st.session_state.get("totp_setup_secret")
        if secret is None:
            if st.button("Set up two-factor"):
                st.session_state["totp_setup_secret"] = new_totp_secret()
                st.rerun()
        else:
            st.write("**1.** Scan this QR code with your app, or type the key in by hand:")
            st.image(qr_png_bytes(totp_uri(secret, user["username"])), width=220)
            st.code(secret)
            st.write("**2.** Enter the 6-digit code the app shows to finish:")
            with st.form("enable_form"):
                code = st.text_input("Code", max_chars=6)
                on = st.form_submit_button("Turn on two-factor")
            if on:
                ok, message = enable_2fa(conn, user["id"], secret, code)
                if ok:
                    st.session_state.pop("totp_setup_secret", None)
                    done(message)
                else:
                    st.error(message)
            if st.button("Cancel set-up"):
                st.session_state.pop("totp_setup_secret", None)
                st.rerun()

conn.close()
