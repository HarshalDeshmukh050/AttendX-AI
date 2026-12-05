import sqlite3

import face_recognition
import numpy as np

from src.database import get_connection

# Two faces closer than this are treated as the SAME person.
# Lower = stricter. 0.6 is the library default for matching.
DUPLICATE_TOLERANCE = 0.5


def _encoding_to_bytes(encoding):
    """Turn the 128 face numbers into bytes so SQLite can store them."""
    return np.asarray(encoding, dtype=np.float64).tobytes()


def _bytes_to_encoding(blob):
    """Turn stored bytes back into 128 face numbers."""
    return np.frombuffer(blob, dtype=np.float64)


def roll_exists(roll_no):
    """Return True if this roll number is already registered."""
    connection = get_connection()
    row = connection.execute(
        "SELECT 1 FROM students WHERE roll_no = ?", (roll_no,)
    ).fetchone()
    connection.close()
    return row is not None


def get_all_students():
    """Return every registered student as a list of dictionaries."""
    connection = get_connection()
    rows = connection.execute(
        "SELECT id, roll_no, name, department, face_encoding FROM students"
    ).fetchall()
    connection.close()

    students = []
    for student_id, roll_no, name, department, blob in rows:
        students.append(
            {
                "id": student_id,
                "roll_no": roll_no,
                "name": name,
                "department": department,
                "encoding": _bytes_to_encoding(blob),
            }
        )
    return students


def find_duplicate_face(encoding):
    """If this face already belongs to a registered student, return that student."""
    students = get_all_students()
    if not students:
        return None

    known = [s["encoding"] for s in students]
    distances = face_recognition.face_distance(known, encoding)
    best = int(np.argmin(distances))

    if distances[best] < DUPLICATE_TOLERANCE:
        return students[best]
    return None


def add_student(roll_no, name, department, encoding, consent_given):
    """Save a new student. Returns (True/False, message)."""
    if not consent_given:
        return False, "Consent is required before storing face data."

    if roll_exists(roll_no):
        return False, f"Roll number {roll_no} is already registered."

    duplicate = find_duplicate_face(encoding)
    if duplicate is not None:
        return False, (
            f"This face is already registered as "
            f"{duplicate['name']} (Roll {duplicate['roll_no']})."
        )

    connection = get_connection()
    try:
        connection.execute(
            """
            INSERT INTO students
                (roll_no, name, department, face_encoding, consent_given)
            VALUES (?, ?, ?, ?, 1)
            """,
            (roll_no, name, department, _encoding_to_bytes(encoding)),
        )
        connection.commit()
    except sqlite3.IntegrityError:
        return False, f"Roll number {roll_no} is already registered."
    finally:
        connection.close()

    return True, f"{name} (Roll {roll_no}) registered successfully."