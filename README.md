# AttendX AI

AI-powered face recognition attendance system built with Python, OpenCV, dlib and Streamlit.

A student registers once (with consent). After that, the camera recognises them, marks attendance automatically (once per student per day) and a web dashboard shows who is present and absent.

Built by Harshal Deshmukh, B.Tech CSE (AI and ML), MGM College of Engineering and Technology, Navi Mumbai.

## Status

| Feature | Status |
|---|---|
| Webcam capture and live face detection | Done and tested |
| Student registration with consent, 5 photos and face encoding | Done and tested |
| Duplicate roll number and duplicate face blocking | Done and tested |
| Live face recognition (name and roll number, "Unknown" for others) | Done and tested |
| Automatic attendance, one record per student per day (SQLite) | Done and tested |
| Dashboard: registered, present, absent, attendance percentage, by date | Done and tested |
| Attendance history, search and date filter | Planned |
| Excel export and monthly reports | Planned |
| Group photo recognition | Planned |
| Manual attendance fallback | Planned |
| Accuracy evaluation on a test dataset | Planned |

## Limitations

- Tested so far with a very small number of registered students. No accuracy figure is claimed yet.
- Recognition depends on lighting and camera angle.
- Face recognition can make mistakes, so manual attendance will be added as a fallback.

## Privacy and responsible use

- Face photos are collected only after the student agrees (a consent step is required).
- Everything is stored locally in the `data/` folder (photos and SQLite database).
- The `data/` folder is listed in `.gitignore`, so student photos and face encodings are never uploaded to GitHub.
- Do not publish student face data.

## Tech stack

Python 3.12, OpenCV 4, dlib (dlib-bin), face_recognition, NumPy, pandas, SQLite, Streamlit, Git.

## Setup (Windows)

1. Install Python 3.12 and Git.
2. In a terminal inside the project folder:

        py -3.12 -m venv .venv
        .venv\Scripts\Activate.ps1
        python -m pip install --upgrade pip
        python -m pip install -r requirements.txt
        python -m pip install --no-deps face_recognition==1.3.0 face_recognition_models==0.3.0

Notes on versions (also written in requirements.txt):

- OpenCV must be version 4. Version 5 removed the classic face detector.
- pandas must be below 3.
- dlib-bin is a ready-made dlib build, so nothing needs compiling.
- face_recognition is installed with --no-deps so pip does not try to build dlib.

## Usage

Register a student:

    python register_student.py

Take attendance with the camera (press q to quit):

    python take_attendance.py

Open the dashboard:

    python -m streamlit run dashboard.py

Other scripts: `webcam_test.py` (camera test), `face_detect.py` (face detection demo), `recognize_live.py` (recognition without saving attendance).

## Project structure

    AttendX-AI/
    |-- register_student.py   register a student (consent, 5 photos, face encoding)
    |-- take_attendance.py    live recognition that saves attendance
    |-- recognize_live.py     live recognition demo
    |-- dashboard.py          Streamlit dashboard
    |-- src/
    |   |-- database.py       SQLite tables
    |   |-- students.py       save and load students, duplicate checks
    |   |-- attendance.py     save and read attendance
    |-- data/                 private data (not uploaded to GitHub)
    |-- requirements.txt