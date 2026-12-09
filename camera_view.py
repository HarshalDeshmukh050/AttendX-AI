import numpy as np
import pandas as pd
import face_recognition
import streamlit as st
from PIL import Image, ImageDraw, ImageFont, ImageOps

from src.attendance import mark_attendance
from src.students import get_all_students

TOLERANCE = 0.5   # a face closer than this counts as a possible match
MARGIN = 0.05     # the best match must beat the second best by at least this
MAX_WIDTH = 1600  # big photos are shrunk to this width to stay fast
COLORS = {"Match": "#16A34A", "Unsure": "#F59E0B", "Unknown": "#DC2626"}

st.title("Take attendance")
st.caption(
    "Take a photo or upload a group photo. "
    "Photos are processed in memory and not saved by AttendX."
)

students = get_all_students()
if not students:
    st.info("No students registered yet.")
    st.stop()

known = [s["encoding"] for s in students]


def load_image(file):
    """Open the photo, fix its rotation and shrink it if it is very large."""
    image = ImageOps.exif_transpose(Image.open(file)).convert("RGB")
    if image.width > MAX_WIDTH:
        ratio = MAX_WIDTH / image.width
        image = image.resize((MAX_WIDTH, int(image.height * ratio)))    
    return image


def recognise(image):
    """Find every face in the photo and compare it with the registered students."""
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
    font = ImageFont.load_default(size=max(18, picture.width // 40))
    line = max(3, picture.width // 200)
    for number, item in enumerate(found, start=1):
        top, right, bottom, left = item["box"]
        colour = COLORS[item["status"]]
        pen.rectangle([left, top, right, bottom], outline=colour, width=line)
        pen.text((left + 4, max(top - 30, 0)), str(number), fill=colour, font=font)
    return picture


def process(file, key):
    image = load_image(file)
    with st.spinner("Recognising faces..."):
        found = recognise(image)

    if not found:
        st.warning("No face found. Try again with the face clearly visible and good light.")
        return

    st.image(draw(image, found), caption="The numbers match the table below.")

    rows = []
    for number, item in enumerate(found, start=1):
        near = item["closest"]
        closest_text = (
            f"{near['roll_no']} - {near['name']}" if item["distance"] < 0.6 else "-"
        )
        rows.append(
            {
                "Face": number,
                "Result": item["status"],
                "Closest registered student": closest_text,
                "Distance": round(item["distance"], 2),
            }
        )
    st.dataframe(pd.DataFrame(rows), hide_index=True)
    st.caption(
        "Match = clearly one student. Unsure = two students look very similar. "
        "Unknown = nobody close enough. Smaller distance means more similar."
    )

    matches = {}
    for item in found:
        if item["status"] == "Match":
            matches[item["student"]["id"]] = item["student"]

    if not matches:
        st.info(
            "Nobody was matched with confidence. "
            "You can mark attendance manually on the Dashboard page."
        )
        return

    with st.form(f"confirm_{key}"):
        st.markdown("**Confirm who to mark present**")
        picks = {}
        for sid, student in matches.items():
            picks[sid] = st.checkbox(
                f"{student['roll_no']} - {student['name']}",
                value=True,
                key=f"pick_{key}_{sid}",
            )
        submitted = st.form_submit_button("Mark selected as present")

    if submitted:
        for sid, ticked in picks.items():
            if not ticked:
                continue
            student = matches[sid]
            marked, time_text = mark_attendance(sid, "face")
            if marked:
                st.success(f"Marked {student['name']} present at {time_text}.")
            else:
                st.info(f"{student['name']} was already marked present (at {time_text}).")


tab_camera, tab_upload = st.tabs(["Camera", "Upload a photo"])

with tab_camera:
    photo = st.camera_input("Take a photo")
    if photo:
        process(photo, "camera")

with tab_upload:
    uploaded = st.file_uploader(
        "Upload a photo or a group photo", type=["jpg", "jpeg", "png"]
    )
    if uploaded:
        process(uploaded, "upload")