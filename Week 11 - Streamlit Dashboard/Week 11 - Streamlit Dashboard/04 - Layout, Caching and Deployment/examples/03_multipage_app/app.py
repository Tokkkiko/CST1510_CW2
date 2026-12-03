"""
A MULTIPAGE APP
===================
Any .py file inside a folder called pages/, next to this file, becomes a page in the menu
on the left. The number at the start of the file name sets the order.
Run (from inside this folder):  streamlit run app.py
"""

import streamlit as st

st.set_page_config(page_title="Home")
st.title("Home page")
st.write("Open 'Second page' from the menu on the left.")

# session_state is shared by every page of the app
if "visits" not in st.session_state:
    st.session_state["visits"] = 0
if st.button("Count a visit"):
    st.session_state["visits"] += 1
st.write("Visits counted:", st.session_state["visits"])
