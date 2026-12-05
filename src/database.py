import sqlite3
from pathlib import Path

# The database file lives in the private "data" folder
DB_PATH = Path("data") / "attendx.db"


def get_connection():
    """Open a connection to the database file."""
    DB_PATH.parent.mkdir(exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db():
    """Create the tables if they do not exist yet."""
    connection = get_connection()
    cursor = connection.cursor()

    # Table 1: registered students
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            roll_no TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            department TEXT NOT NULL,
            face_encoding BLOB NOT NULL,
            consent_given INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Table 2: attendance records
    # UNIQUE(student_id, date) stops duplicate entries for the same day
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            time TEXT NOT NULL,
            method TEXT NOT NULL DEFAULT 'face',
            UNIQUE (student_id, date),
            FOREIGN KEY (student_id) REFERENCES students (id)
        )
    """)

    connection.commit()
    connection.close()


if __name__ == "__main__":
    init_db()
    print("Database ready:", DB_PATH.resolve())