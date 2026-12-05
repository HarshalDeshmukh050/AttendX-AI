from datetime import date

import pandas as pd
import streamlit as st

from src.attendance import get_attendance_for_date
from src.database import init_db
from src.students import get_all_students

st.set_page_config(page_title="AttendX AI", page_icon="🎓", layout="wide")
init_db()

st.title("AttendX AI")
st.caption("Smart face recognition attendance dashboard")

# --- Choose a date -------------------------------------------------------
left, right = st.columns([1, 3])
with left:
    selected = st.date_input("Date", value=date.today())
with right:
    st.write("")
    st.button("Refresh")  # clicking any button reloads the data

date_text = selected.strftime("%Y-%m-%d")

# --- Load data -----------------------------------------------------------
students = get_all_students()
records = get_attendance_for_date(date_text)

total = len(students)
present = len(records)
absent = total - present
percentage = (present / total * 100) if total else 0.0

# --- The four main numbers ----------------------------------------------
c1, c2, c3, c4 = st.columns(4)
c1.metric("Registered students", total)
c2.metric("Present", present)
c3.metric("Absent", absent)
c4.metric("Attendance", f"{percentage:.0f}%")

st.divider()

# --- Present and absent tables -------------------------------------------
present_rolls = {row[0] for row in records}

table_left, table_right = st.columns(2)

with table_left:
    st.subheader(f"Present on {date_text}")
    if records:
        present_table = pd.DataFrame(
            records,
            columns=["Roll No", "Name", "Department", "Time", "Method"],
        )
        st.dataframe(present_table, hide_index=True)
    else:
        st.info("Nobody has been marked present on this date.")

with table_right:
    st.subheader(f"Absent on {date_text}")
    absent_rows = [
        (s["roll_no"], s["name"], s["department"])
        for s in students
        if s["roll_no"] not in present_rolls
    ]
    if absent_rows:
        absent_table = pd.DataFrame(
            absent_rows, columns=["Roll No", "Name", "Department"]
        )
        st.dataframe(absent_table, hide_index=True)
    elif total:
        st.success("Everyone is present.")
    else:
        st.info("No students registered yet.")