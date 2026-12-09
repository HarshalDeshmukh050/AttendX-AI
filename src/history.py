from src.database import get_connection


def get_history(start_date, end_date, search=""):
    """Return attendance records between two dates (inclusive), newest first.

    start_date, end_date: text like "2026-12-05"
    search: part of a name or roll number (not case-sensitive)
    """
    # Make special characters in the search text harmless
    safe = search.strip()
    safe = safe.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    like = f"%{safe}%"

    connection = get_connection()
    rows = connection.execute(
        """
        SELECT a.date, a.time, s.roll_no, s.name, s.department, a.method
        FROM attendance a
        JOIN students s ON s.id = a.student_id
        WHERE a.date BETWEEN ? AND ?
          AND (s.name LIKE ? ESCAPE '\\' OR s.roll_no LIKE ? ESCAPE '\\')
        ORDER BY a.date DESC, a.time DESC
        """,
        (start_date, end_date, like, like),
    ).fetchall()
    connection.close()
    return rows