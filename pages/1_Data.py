import streamlit as st 

from app_model.db import connect_database
from app_model.records import count_records, get_all_records, get_columns, search_records
from app_model.session import require_login
from app_model.globe import show_earthquake_globe

st.set_page_config(page_title="Data", layout="wide")
require_login()

st.title("Data")
conn = connect_database()

try:
    df = get_all_records(conn)
except Exception:          # the records table does not exist yet
    st.info("The database has no data yet. Run `python load_data.py` in the terminal first.")
    st.stop()

# search
left, right = st.columns([1, 2])
search_column = left.selectbox("Search in column", get_columns(conn))
search_text = right.text_input("Contains")
if search_text:
    df = search_records(conn, search_column, search_text)

low, high = float(df["mag"].min()), float(df["mag"].max())
chosen = st.slider("mag range", low, high, (low, high))
df = df[df["mag"].between(*chosen)]

# sort
sort_column = st.selectbox("Sort by", df.columns)
largest_first = st.checkbox("Largest first", value=True)
df = df.sort_values(sort_column, ascending=not largest_first)

row_range = st.slider(
    "The rows above:",
    min_value=0,
    max_value=len(df),
    value=(0, min(100, len(df)))
)

df = df.iloc[row_range[0]:row_range[1]]

st.write("You're scheduled for:", row_range)

st.caption(f"Showing {len(df)} of {count_records(conn)} rows")
st.dataframe(df, hide_index=True)
show_earthquake_globe(conn) 
conn.close()