import streamlit as st

from app_model.db import connect_database
from app_model.notify import send_reset_email, smtp_configured        # NEW
from app_model.schema import create_user_table
from app_model.session import init_session, log_in, log_out
from app_model.users import (                                            # NEW (longer import)
    create_reset_code,
    get_security_question,
    get_user,
    login_user,
    register_user,
    reset_password_with_answer,
    reset_password_with_code,
    verify_second_factor,
)

st.set_page_config(page_title="CST1510 Data App", layout="wide")
init_session()


conn = connect_database()
create_user_table(conn)

st.title("CST1510 Data App")

if st.session_state["logged_in"]:
    st.success(f"You are logged in as {st.session_state['username']}.")
    st.write("Use the menu on the left: **Data**, **Dashboard**, **Manage** and **Profile**.")
    if st.button("Log out"):
        log_out()
        st.rerun()

elif st.session_state.get("pending_2fa_user"):
    st.info("Open your authenticator app and enter the 6-digit code for this account.")
    with st.form("second_factor_form"):
        code = st.text_input("Authentication code", max_chars=6)
        verify = st.form_submit_button("Verify")
    if verify:
        pending = st.session_state["pending_2fa_user"]
        ok, message = verify_second_factor(conn, pending, code)
        if ok:
            user = get_user(conn, pending)
            log_in(user["username"], user["role"])
            st.rerun()
        else:
            st.error(message)
    if st.button("Cancel"):
        st.session_state["pending_2fa_user"] = None
        st.rerun()

# NEW: the screen the "Forgot password?" button switches to
elif st.session_state.get("show_reset"):
    st.subheader("Reset your password")
    if st.button("← Back to log in"):
        st.session_state["show_reset"] = False
        st.session_state.pop("sq_user", None)
        st.rerun()

    method = st.radio("Reset using", ["An emailed code", "My secret question"], horizontal=True)

    if method == "An emailed code":
        with st.form("request_code_form"):
            who = st.text_input("Username or email")
            send = st.form_submit_button("Send me a code")
        if send:
            info = create_reset_code(conn, who)
            if info and smtp_configured():
                sent, _ = send_reset_email(info["email"], info["username"], info["code"])
                if not sent:
                    st.error("We could not send the email right now.")
            # the same message whether or not the account exists
            st.info("If an account matches, a code has been sent. It expires in 15 minutes.")

        with st.form("use_code_form"):
            code = st.text_input("Reset code")
            pw1 = st.text_input("New password", type="password")
            pw2 = st.text_input("Confirm new password", type="password")
            totp = st.text_input("Authenticator code (only if you turned on two-factor)", max_chars=6)
            go = st.form_submit_button("Set new password")
        if go:
            if pw1 != pw2:
                st.error("The two passwords do not match.")
            else:
                ok, message = reset_password_with_code(conn, code, pw1, totp)
                (st.success if ok else st.error)(message)

    else:
        with st.form("find_question_form"):
            sq_name = st.text_input("Username")
            find = st.form_submit_button("Show my secret question")
        if find:
            st.session_state["sq_user"] = sq_name.strip()
        sq_user = st.session_state.get("sq_user")
        if sq_user:
            question_text = get_security_question(conn, sq_user)
            if question_text is None:
                st.error("No secret question is set for that account. Try the emailed code.")
            else:
                with st.form("answer_form"):
                    st.write(f"**{question_text}**")
                    ans = st.text_input("Your answer")
                    pw1 = st.text_input("New password", type="password")
                    pw2 = st.text_input("Confirm new password", type="password")
                    totp = st.text_input("Authenticator code (only if you turned on two-factor)", max_chars=6)
                    go = st.form_submit_button("Set new password")
                if go:
                    if pw1 != pw2:
                        st.error("The two passwords do not match.")
                    else:
                        ok, message = reset_password_with_answer(conn, sq_user, ans, pw1, totp)
                        if ok:
                            st.session_state.pop("sq_user", None)
                        (st.success if ok else st.error)(message)

else:
    login_tab, register_tab = st.tabs(["Log in", "Register"])

    with login_tab:
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Log in")
        if submitted:
            ok, message = login_user(conn, username, password)
            if ok:
                user = get_user(conn, username.strip())
                if user["totp_enabled"]:                                  # NEW
                    st.session_state["pending_2fa_user"] = user["username"]
                else:
                    log_in(user[1], user[3])      # the username and role stored in the database
                st.rerun()
            else:
                st.error(message)

        if st.button("Forgot password?"):                                 # NEW
            st.session_state["show_reset"] = True
            st.rerun()

    with register_tab:
        with st.form("register_form"):
            new_name = st.text_input("Choose a username")
            new_email = st.text_input("Email (used to reset your password)")    # NEW
            new_password = st.text_input("Choose a password (8+ characters)", type="password")
            confirm = st.text_input("Confirm password", type="password")
            registered = st.form_submit_button("Register")
        if registered:
            if new_password != confirm:
                st.error("The two passwords do not match.")
            else:
                ok, message = register_user(conn, new_name, new_password, new_email)   # NEW: email added
                if ok:
                    st.success(message)
                else:
                    st.error(message)

conn.close()