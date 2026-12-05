import sqlite3
from datetime import datetime

from src.database import get_connection


def mark_attendance(student_id, method="face"):
    """Mark a student present for today.

    Returns (marked, time):
      marked = True  -> a new record was saved
      marked = False -> already marked today ('time' is the earlier time)
    """
    now = datetime.now()
    today = now.strftime("%Y-%m-%d")
    current_time = now.strftime("%H:%M:%S")

    connection = get_connection()
    try:
        # Was this student already marked today?
        row = connection.execute(
            "SELECT time FROM attendance WHERE student_id = ? AND date = ?",
            (student_id, today),
        ).fetchone()
        if row is not None:
            return False, row[0]

        connection.execute(
            "INSERT INTO attendance (student_id, date, time, method) "
            "VALUES (?, ?, ?, ?)",
            (student_id, today, current_time, method),
        )
        connection.commit()
        return True, current_time

    except sqlite3.IntegrityError as error:
        # Two programs marking at the same moment hit the UNIQUE rule
        if "UNIQUE" in str(error):
            return False, None
        raise
    finally:
        connection.close()


def get_attendance_for_date(date_text=None):
    """Return everyone marked present on a date (default: today)."""
    if date_text is None:
        date_text = datetime.now().strftime("%Y-%m-%d")

    connection = get_connection()
    rows = connection.execute(
        """
        SELECT s.roll_no, s.name, s.department, a.time, a.method
        FROM attendance a
        JOIN students s ON s.id = a.student_id
        WHERE a.date = ?
        ORDER BY a.time
        """,
        (date_text,),
    ).fetchall()
    connection.close()
    return rows


if __name__ == "__main__":
    records = get_attendance_for_date()
    print(f"Present today: {len(records)}")
    for roll_no, name, department, time_text, method in records:
        print(f"  {time_text}  Roll {roll_no}  {name}  ({department}, {method})")