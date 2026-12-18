import pandas as pd
import streamlit as st

from app_model.db import connect_database
from app_model.records import add_record, delete_record, get_all_records, get_columns, update_record
from app_model.session import require_login

st.set_page_config(page_title="Manage", layout="wide")
require_login()

st.title("Manage the data")
conn = connect_database()

df = get_all_records(conn)
if df.empty:
    st.info("The database is empty. Run `python load_data.py` in the terminal first.")
    st.stop()

# Make sure row_id is a normal column (works whether it comes as a column or as the index)
if "row_id" not in df.columns:
    df = df.reset_index().rename(columns={df.index.name or "index": "row_id"})

columns = get_columns(conn)
is_number = {c: pd.api.types.is_numeric_dtype(df[c]) for c in columns}

# Bumping this number resets the table after a save/delete so it shows fresh data
if "editor_version" not in st.session_state:
    st.session_state.editor_version = 0


def to_python(value):
    """Convert numpy types to plain Python types for the database."""
    return value.item() if hasattr(value, "item") else value


def is_different(old, new):
    if pd.isna(old) and pd.isna(new):
        return False
    return old != new


# ---------- Editable table ----------
st.subheader("Data")
st.caption("Tap a cell to edit it, then press **Save changes**. Tick **Delete?** to mark rows for deletion.")

view = df[["row_id"] + columns].copy()
view.insert(1, "Delete?", False)

edited = st.data_editor(
    view,
    key=f"data_editor_{st.session_state.editor_version}",
    hide_index=True,
    use_container_width=True,
    num_rows="fixed",
    disabled=["row_id"],
    column_config={"Delete?": st.column_config.CheckboxColumn("Delete?", default=False)},
)

# Work out what changed (rows are in the same order as `view`)
changes = []  # (row_id, column, new_value)
for pos in range(len(view)):
    row_id = int(view.iloc[pos]["row_id"])
    for column in columns:
        old, new = view.iloc[pos][column], edited.iloc[pos][column]
        if is_different(old, new):
            changes.append((row_id, column, to_python(new)))

to_delete = [int(r) for r in edited.loc[edited["Delete?"], "row_id"]]

save_col, delete_col, _ = st.columns([1, 2, 3])

with save_col:
    if st.button("Save changes", type="primary", disabled=not changes):
        failed = 0
        for row_id, column, new in changes:
            if not update_record(conn, row_id, column, new):
                failed += 1
        if failed:
            st.error(f"{failed} change(s) could not be saved.")
        else:
            st.success(f"Saved {len(changes)} change(s).")
            st.session_state.editor_version += 1
            st.rerun()

with delete_col:
    sure = st.checkbox(f"Yes, delete the {len(to_delete)} ticked row(s) for good", disabled=not to_delete)
    if st.button("Delete ticked rows", disabled=not (to_delete and sure)):
        for row_id in to_delete:
            delete_record(conn, row_id)
        st.success(f"Deleted {len(to_delete)} row(s).")
        st.session_state.editor_version += 1
        st.rerun()

if changes:
    st.info(f"{len(changes)} unsaved change(s).")

# ---------- Add a row ----------
with st.expander("Add a row"):
    with st.form("add_form"):
        values = {}
        for column in columns:
            if is_number[column]:
                values[column] = st.number_input(column, value=0.0)
            else:
                values[column] = st.text_input(column)
        if st.form_submit_button("Add row"):
            add_record(conn, values)
            st.success("Row added.")
            st.session_state.editor_version += 1
            st.rerun()

conn.close()