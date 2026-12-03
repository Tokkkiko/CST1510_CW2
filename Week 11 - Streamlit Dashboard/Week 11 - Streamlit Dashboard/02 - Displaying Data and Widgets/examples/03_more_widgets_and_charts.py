"""
MORE WIDGETS AND CHARTS
===========================
st.multiselect lets the user pick several options, st.number_input takes a number,
and st.line_chart draws a line. The three together make a small filter-and-chart page.
Run:  streamlit run 03_more_widgets_and_charts.py
"""

import pandas as pd
import streamlit as st

df = pd.DataFrame({
    "day": pd.date_range("2026-01-01", periods=10),
    "city": ["Leeds", "York"] * 5,
    "sales": [12, 9, 15, 11, 18, 14, 20, 13, 22, 17],
})

st.title("Sales")

# Build the options from the data itself, and start with everything selected
cities = sorted(df["city"].unique())
chosen = st.multiselect("Cities", cities, default=cities)
minimum = st.number_input("Minimum sales", min_value=0, value=0, step=1)

filtered = df[df["city"].isin(chosen) & (df["sales"] >= minimum)]
st.metric("Rows shown", len(filtered))

if filtered.empty:
    st.warning("No rows match these filters.")
else:
    st.line_chart(filtered.set_index("day")["sales"])
    st.dataframe(filtered, hide_index=True)


# --- TRY IT ------------------------------------------------------------------
# 1. Add a st.bar_chart of the total sales per city (use groupby).
# 2. Choose no cities at all and check that the warning appears.
