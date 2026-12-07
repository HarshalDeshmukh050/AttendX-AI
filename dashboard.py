from datetime import date, datetime, timedelta

import pandas as pd
import streamlit as st

from src.attendance import get_attendance_for_date, mark_attendance, remove_attendance
from src.database import get_connection, init_db
from src.students import get_all_students

st.set_page_config(page_title="AttendX AI", page_icon="🎓", layout="wide")
init_db()


def card(label, value, text_color, background):
    """Draw one coloured summary card."""
    html = (
        f'<div style="background:{background}; border-radius:12px; '
        f'padding:16px 18px; border:1px solid rgba(0,0,0,0.06);">'
        f'<div style="font-size:14px; font-weight:500; color:{text_color};">{label}</div>'
        f'<div style="font-size:34px; font-weight:600; color:{text_color};">{value}</div>'
        f"</div>"
    )
    st.markdown(html, unsafe_allow_html=True)


def get_daily_counts(end_date, days=7):
    """Number of students present on each of the last `days` days."""
    start_date = end_date - timedelta(days=days - 1)
    connection = get_connection()
    rows = connection.execute(
        "SELECT date, COUNT(*) FROM attendance "
        "WHERE date BETWEEN ? AND ? GROUP BY date",
        (start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d")),
    ).fetchall()
    connection.close()

    counts = dict(rows)
    day_list = [start_date + timedelta(days=i) for i in range(days)]
    return pd.DataFrame(
        {"Present": [counts.get(d.strftime("%Y-%m-%d"), 0) for d in day_list]},
        index=pd.to_datetime(day_list),
    )


# --- Message from the last action (manual mark / remove) -------------------
flash = st.session_state.pop("flash", None)
if flash:
    kind, message = flash
    if kind == "success":
        st.success(message)
    else:
        st.warning(message)

# --- Header and date -------------------------------------------------------
st.title("AttendX AI")
st.caption("Smart face recognition attendance dashboard")

left, right = st.columns([1, 3])
with left:
    selected = st.date_input("Date", value=date.today())
with right:
    st.write("")
    st.button("Refresh")  # clicking any button reloads the data

date_text = selected.strftime("%Y-%m-%d")

# --- Load data -------------------------------------------------------------
students = get_all_students()
records = get_attendance_for_date(date_text)

total = len(students)
present = len(records)
absent = total - present
percentage = (present / total * 100) if total else 0.0

# --- Coloured summary cards -----------------------------------------------
c1, c2, c3, c4 = st.columns(4)
with c1:
    card("Registered students", total, "#1F2937", "#FFFFFF")
with c2:
    card("Present", present, "#166534", "#DCFCE7")
with c3:
    card("Absent", absent, "#991B1B", "#FEE2E2")
with c4:
    card("Attendance", f"{percentage:.0f}%", "#185FA5", "#DBEAFE")

st.write("")

# --- Chart and absent list -------------------------------------------------
present_rolls = {row[0] for row in records}
chart_col, absent_col = st.columns([3, 2])

with chart_col:
    st.subheader("Last 7 days")
    st.bar_chart(get_daily_counts(selected), color="#185FA5")

with absent_col:
    st.subheader(f"Absent on {date_text}")
    absent_rows = [
        (s["roll_no"], s["name"], s["department"])
        for s in students
        if s["roll_no"] not in present_rolls
    ]
    if absent_rows:
        st.dataframe(
            pd.DataFrame(absent_rows, columns=["Roll No", "Name", "Department"]),
            hide_index=True,
        )
    elif total:
        st.success("Everyone is present.")
    else:
        st.info("No students registered yet.")

# --- Present table ---------------------------------------------------------
st.subheader(f"Present on {date_text}")
if records:
    st.dataframe(
        pd.DataFrame(
            records,
            columns=["Roll No", "Name", "Department", "Time", "Method"],
        ),
        hide_index=True,
    )
else:
    st.info("Nobody has been marked present on this date.")

# --- Manual attendance -----------------------------------------------------
st.divider()
st.subheader("Manual attendance")
st.caption("Use this when the camera missed a student, or to remove a wrong record.")

if not students:
    st.info("Register a student first.")
else:
    by_label = {f"{s['roll_no']} - {s['name']}": s for s in students}
    mark_col, remove_col = st.columns(2)

    with mark_col:
        with st.container(border=True):
            st.markdown("**Mark a student present**")
            chosen = st.selectbox("Student", list(by_label), key="manual_student")
            manual_date = st.date_input(
                "Date to mark",
                value=min(selected, date.today()),
                max_value=date.today(),
                key="manual_date",
            )
            manual_time = st.time_input(
                "Time",
                value=datetime.now().time().replace(second=0, microsecond=0),
                step=60,
                key="manual_time",
            )
            if st.button("Mark present", key="manual_mark"):
                student = by_label[chosen]
                marked, time_text = mark_attendance(
                    student["id"],
                    method="manual",
                    date_text=manual_date.strftime("%Y-%m-%d"),
                    time_text=manual_time.strftime("%H:%M:%S"),
                )
                if marked:
                    st.session_state["flash"] = (
                        "success",
                        f"Marked {student['name']} present (manual).",
                    )
                else:
                    st.session_state["flash"] = (
                        "warning",
                        f"{student['name']} is already marked present on that date "
                        f"(at {time_text}).",
                    )
                st.rerun()

    with remove_col:
        with st.container(border=True):
            st.markdown(f"**Remove a record on {date_text}**")
            present_labels = {
                f"{r[0]} - {r[1]} ({r[3]}, {r[4]})": r[0] for r in records
            }
            if present_labels:
                to_remove = st.selectbox(
                    "Record", list(present_labels), key="remove_record"
                )
                # The key changes after each removal, so the box un-ticks itself
                sure = st.checkbox(
                    "I am sure I want to delete this record",
                    key=f"sure_{date_text}_{len(records)}",
                )
                if st.button("Remove record", key="remove_btn", disabled=not sure):
                    roll = present_labels[to_remove]
                    student = next(s for s in students if s["roll_no"] == roll)
                    if remove_attendance(student["id"], date_text):
                        st.session_state["flash"] = (
                            "success",
                            f"Removed the record of {student['name']} on {date_text}.",
                        )
                    else:
                        st.session_state["flash"] = (
                            "warning",
                            "That record was not found.",
                        )
                    st.rerun()
            else:
                st.info("No records on this date.")