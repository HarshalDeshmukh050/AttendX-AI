import numpy as np
import pandas as pd
import face_recognition
import streamlit as st
from camera_input_live import camera_input_live
from PIL import Image, ImageDraw, ImageFont, ImageOps

from src.attendance import mark_attendance
from src.students import get_all_students

TOLERANCE = 0.45      # a face closer than this counts as a possible match
MARGIN = 0.05         # the best match must beat the second best by this much
CONFIRM_CHECKS = 2    # same student must be recognised this many times in a row
MAX_WIDTH = 320       # bigger pictures are shrunk to this width
COLORS = {"Match": "#16A34A", "Unsure": "#F59E0B", "Unknown": "#DC2626"}

st.title("Live attendance")
st.caption(
    "Look at the camera. Attendance is marked automatically after the same "
    "student is recognised 3 times in a row. Pictures are processed in memory "
    "and not saved by AttendX."
)

students = get_all_students()
if not students:
    st.info("No students registered yet.")
    st.stop()

known = [s["encoding"] for s in students]

# Things we remember while this page is open
if "live_streaks" not in st.session_state:
    st.session_state["live_streaks"] = {}   # student id -> checks in a row
    st.session_state["live_done"] = {}      # student id -> message after marking
    st.session_state["live_log"] = []       # rows for the table below

streaks = st.session_state["live_streaks"]
done = st.session_state["live_done"]
log = st.session_state["live_log"]


def recognise(image):
    """Find every face and compare it with the registered students."""
    array = np.array(image)
    locations = face_recognition.face_locations(array)
    encodings = face_recognition.face_encodings(array, locations)

    found = []
    for box, encoding in zip(locations, encodings):
        distances = face_recognition.face_distance(known, encoding)
        order = np.argsort(distances)
        best = int(order[0])
        best_distance = float(distances[best])

        status = "Unknown"
        student = None
        if best_distance < TOLERANCE:
            too_close = (
                len(order) > 1
                and float(distances[order[1]]) - best_distance < MARGIN
            )
            if too_close:
                status = "Unsure"
            else:
                status = "Match"
                student = students[best]

        found.append(
            {
                "box": box,
                "status": status,
                "student": student,
                "closest": students[best],
                "distance": best_distance,
            }
        )
    return found


def draw(image, found):
    """Draw a numbered coloured box around every face."""
    picture = image.copy()
    pen = ImageDraw.Draw(picture)
    font = ImageFont.load_default(size=max(18, picture.width // 30))
    line = max(3, picture.width // 150)
    for number, item in enumerate(found, start=1):
        top, right, bottom, left = item["box"]
        colour = COLORS[item["status"]]
        pen.rectangle([left, top, right, bottom], outline=colour, width=line)
        pen.text((left + 4, max(top - 26, 0)), str(number), fill=colour, font=font)
    return picture


# The camera. It sends a new picture about once a second, and every new
# picture runs this page again, so nobody has to click "Take photo".
picture_file = camera_input_live(
    debounce=500, height=360, width=480, show_controls=True, key="live_cam"
)

if picture_file is None:
    st.info("Waiting for the camera. Click Start and allow camera access in the browser.")
else:
    image = ImageOps.exif_transpose(Image.open(picture_file)).convert("RGB")
    if image.width > MAX_WIDTH:
        ratio = MAX_WIDTH / image.width
        image = image.resize((MAX_WIDTH, int(image.height * ratio)))

    found = recognise(image)

    # Count how many checks in a row each student has been a clear Match
    seen = set()
    rows = []
    for number, item in enumerate(found, start=1):
        note = ""
        student = item["student"]
        if item["status"] == "Match":
            sid = student["id"]
            seen.add(sid)
            streaks[sid] = streaks.get(sid, 0) + 1

            if sid not in done and streaks[sid] >= CONFIRM_CHECKS:
                marked, time_text = mark_attendance(sid, "face")
                if marked:
                    done[sid] = f"Marked present at {time_text}"
                    log.insert(
                        0,
                        {
                            "Time": time_text,
                            "Roll No": student["roll_no"],
                            "Name": student["name"],
                            "Result": "Marked present",
                        },
                    )
                else:
                    done[sid] = f"Already marked earlier (at {time_text})"

            note = done.get(sid, f"Verifying {streaks[sid]}/{CONFIRM_CHECKS}")

        near = item["closest"]
        rows.append(
            {
                "Face": number,
                "Result": item["status"],
                "Student": (
                    f"{student['roll_no']} - {student['name']}" if student else "-"
                ),
                "Status": note,
                "Distance": round(item["distance"], 2),
            }
        )

    # Anyone who was not a clear Match this time starts counting again
    for sid in list(streaks):
        if sid not in seen:
            streaks[sid] = 0

    if found:
        st.image(draw(image, found), caption="Latest check. The numbers match the table.")
        st.dataframe(pd.DataFrame(rows), hide_index=True)
    else:
        st.caption("No face found in the latest picture.")

st.subheader("Marked in this session")
if log:
    st.dataframe(pd.DataFrame(log), hide_index=True)
else:
    st.caption("Nobody marked yet.")
