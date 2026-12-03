"""
YOUR FIRST APP
================
Not a script you run with `python` - a page you run with `streamlit run`.
Run:  streamlit run 01_your_first_app.py
"""

import streamlit as st

# --- 1. st.title, st.header, st.write - the basics ------------------

st.title("Ops Console")
st.header("Welcome")
st.write("This app monitors real repository data.")


# --- 2. Markdown works too ------------------------------------------

st.markdown("**Bold**, *italic*, and `code` all work here.")


# --- 3. st.write is the swiss-army display tool ----------------------
# It handles text, numbers, dicts, lists - almost anything - without you
# needing to pick a specific function.

st.write("It handles text, numbers,")
st.write({"repos": 5, "flagged": 2})
st.write([1, 2, 3])


# --- 4. Every st.something() call draws one element, top to bottom -------
# Your script runs like a normal Python file, start to finish - each line
# that calls streamlit adds one more thing to the page, in order.

st.write("This line...")
st.write("...comes after the one above, on the page, exactly like the code.")


# --- 5. Same idea, three fields ---------------------------------------------
# Same st.write() page, three audiences who never need to run any Python.

st.write("A dashboard someone can open without running any Python themselves.")  # AI / Data Science
st.write("An incident console a non-technical colleague can actually use.")       # Cyber Security
st.write("A status page anyone on the team can check, not just you.")             # IT


# --- TRY IT ------------------------------------------------------------------
# 1. Run this file with `streamlit run 01_your_first_app.py` and watch it
#    open in your browser.
# 2. Add your own st.title() and two st.write() calls below the existing ones.
# 3. Change some text and save the file - Streamlit offers to rerun. Try it.
