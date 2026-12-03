"""
FORMS AND SESSION STATE
==========================
Turning Week 9's register_user/login_user into a real web form.
Run:  streamlit run 01_forms_and_session_state.py
"""

import streamlit as st
import bcrypt

# --- A tiny in-memory user store, just for this example ------------------
# In your real project this is Week 10's database, not a plain dict.

if "users" not in st.session_state:
    st.session_state.users = {}     # username -> hashed password


def register(username, password):
    if username in st.session_state.users:
        return False
    st.session_state.users[username] = bcrypt.hashpw(password.encode(), bcrypt.gensalt())
    return True


def login(username, password):
    hashed = st.session_state.users.get(username)
    if hashed is None:
        return False
    return bcrypt.checkpw(password.encode(), hashed)


# --- 1. st.form() - batch inputs, nothing reruns until submit ---------
# Without a form, EVERY keystroke in a text_input reruns the whole script.
# Inside a form, nothing happens until the submit button is pressed.

with st.form("register_form"):
    new_username = st.text_input("Choose a username")
    new_password = st.text_input("Choose a password", type="password")
    submitted = st.form_submit_button("Register")

if submitted:
    if register(new_username, new_password):
        st.success(f"Registered {new_username}.")
    else:
        st.error("That username is already taken.")


# --- 2. A login form, storing the result in session_state ----------------

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if not st.session_state.logged_in:
    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        login_submitted = st.form_submit_button("Log in")

    if login_submitted:
        if login(username, password):
            st.session_state.logged_in = True
            st.rerun()
        else:
            st.error("Incorrect login.")
else:
    st.success("You are logged in.")


# --- 3. Same idea, three fields ---------------------------------------------
# The exact login flow above gates whatever sits behind it - three domains.

if st.session_state.logged_in:
    st.write("Shared dataset unlocked.")                    # AI / Data Science
    st.write("Incident console unlocked.")                  # Cyber Security
    st.write("Monitoring dashboard unlocked for this staff member.")  # IT


# --- TRY IT ------------------------------------------------------------------
# 1. Register a user through the form, then log in as them.
# 2. Try registering the same username twice and confirm it is refused.
# 3. Explain, in one sentence, why the form's inputs do not trigger a rerun
#    on every keystroke, unlike a plain st.text_input() outside a form.
