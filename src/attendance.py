import sqlite3
from datetime import datetime

from src.database import get_connection


def mark_attendance(student_id, method="face", date_text=None, time_text=None):
    """Mark a student present.

    method:    "face" (camera) or "manual"
    date_text: "YYYY-MM-DD" (default: today)
    time_text: "HH:MM:SS"   (default: now)

    Returns (marked, time):
      marked = True  -> a new record was saved
      marked = False -> already marked that day ('time' is the earlier time)
    """
    now = datetime.now()
    day = date_text or now.strftime("%Y-%m-%d")
    current_time = time_text or now.strftime("%H:%M:%S")

    connection = get_connection()
    try:
        # Was this student already marked on that day?
        row = connection.execute(
            "SELECT time FROM attendance WHERE student_id = ? AND date = ?",
            (student_id, day),
        ).fetchone()
        if row is not None:
            return False, row[0]

        connection.execute(
            "INSERT INTO attendance (student_id, date, time, method) "
            "VALUES (?, ?, ?, ?)",
            (student_id, day, current_time, method),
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


def remove_attendance(student_id, date_text):
    """Delete one attendance record (for example a wrong recognition).

    Returns True if a record was deleted, False if there was none.
    """
    connection = get_connection()
    cursor = connection.execute(
        "DELETE FROM attendance WHERE student_id = ? AND date = ?",
        (student_id, date_text),
    )
    connection.commit()
    deleted = cursor.rowcount > 0
    connection.close()
    return deleted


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
        