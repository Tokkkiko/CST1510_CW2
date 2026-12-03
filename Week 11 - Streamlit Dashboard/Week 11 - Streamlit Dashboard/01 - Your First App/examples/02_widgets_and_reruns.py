"""
WIDGETS AND THE RERUN MODEL
==============================
The single most important idea in Streamlit: every interaction reruns your
WHOLE script, top to bottom.
Run:  streamlit run 02_widgets_and_reruns.py
"""

import streamlit as st

# --- 1. Widgets return their current value ---------------------------

name = st.text_input("Your name")
count = st.slider("Threshold", 0, 100, 50)
choice = st.selectbox("Type", ["router", "switch", "access point"])

st.write(f"You picked: {choice}")
st.write(f"Threshold is {count}")


# --- 2. Moving a widget reruns the ENTIRE script from the top -----------
# Not just this line - every line above, again, from st.title() down.
# This keeps the mental model simple: no callbacks, no event handlers.

if st.button("Scan now"):
    st.write("Scanning...")


# --- 3. The catch: ordinary variables reset on every rerun -----------

if "count" not in st.session_state:
    st.session_state.count = 0

if st.button("Add one"):
    st.session_state.count += 1

st.write("Total clicks:", st.session_state.count)

# Without session_state, "Total clicks" would go back to 0 every single
# rerun - a plain variable does not survive the script running again.


# --- TRY IT ------------------------------------------------------------------
# 1. Add a checkbox and print whether it is checked.
# 2. Add your own st.session_state counter that decreases instead of increases.
# 3. Explain, in one sentence, why a plain Python variable cannot be used to
#    count clicks across reruns, but st.session_state can.
