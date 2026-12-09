from datetime import date, timedelta

import pandas as pd
import streamlit as st

from src.history import get_history

st.title("Attendance history")
st.caption("Search by name or roll number, and filter by date.")

with st.container(border=True):
    c1, c2, c3 = st.columns([2, 1, 1])
    with c1:
        search = st.text_input("Search", placeholder="Name or roll number")
    with c2:
        start = st.date_input(
            "From", value=date.today() - timedelta(days=30), key="hist_from"
        )
    with c3:
        end = st.date_input("To", value=date.today(), key="hist_to")

if start > end:
    st.warning("The 'From' date must be on or before the 'To' date.")
    st.stop()

rows = get_history(start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d"), search)

st.write(f"**{len(rows)}** record(s) found")
if rows:
    table = pd.DataFrame(
        rows,
        columns=["Date", "Time", "Roll No", "Name", "Department", "Method"],
    )
    st.dataframe(table, hide_index=True)
else:
    st.info("No records match these filters.")
    