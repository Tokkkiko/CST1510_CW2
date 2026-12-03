"""
pages/1_Second_page.py - a second page. It can read what the home page stored in session_state.
"""

import streamlit as st

st.set_page_config(page_title="Second page")
st.title("Second page")
st.write("Visits counted on the home page:", st.session_state.get("visits", 0))

if "visits" not in st.session_state:
    st.info("Go to the home page and press the button first.")


# --- TRY IT ------------------------------------------------------------------
# 1. Add a third page called 2_Third_page.py and look at the menu.
# 2. Make this page call st.stop() unless st.session_state["visits"] is above 0.
