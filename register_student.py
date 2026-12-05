import re
from pathlib import Path

import cv2
import face_recognition
import numpy as np

from src.database import init_db
from src.students import add_student, roll_exists

PHOTOS_NEEDED = 5
PHOTO_FOLDER = Path("data") / "photos"

# If one photo is too different from the others, we reject the set.
MAX_SPREAD = 0.45


def ask_details():
    """Ask for the student's details in the terminal."""
    print("\n=== AttendX AI - Register a student ===\n")

    while True:
        roll_no = input("Roll number: ").strip().upper()
        if not re.fullmatch(r"[A-Z0-9_-]+", roll_no):
            print("Use only letters, numbers, - or _ (no spaces).")
        elif roll_exists(roll_no):
            print(f"Roll number {roll_no} is already registered.")
        else:
            break

    while True:
        name = input("Full name: ").strip()
        if name:
            break
        print("Name cannot be empty.")

    while True:
        department = input("Department: ").strip()
        if department:
            break
        print("Department cannot be empty.")

    print("\nCONSENT: The student's face photos and a face encoding will be")
    print("stored on this computer to mark attendance.")
    answer = input("Does the student agree? (yes/no): ").strip().lower()
    if answer != "yes":
        print("No consent given. Registration cancelled.")
        return None

    return roll_no, name, department


def capture_faces():
    """Open the webcam and capture the photos.
    Returns (frames, encodings), or None if cancelled or failed."""
    camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    if not camera.isOpened():
        print("ERROR: Could not open the webcam.")
        return None

    frames = []
    encodings = []
    face_boxes = []
    frame_count = 0
    message = "Look at the camera and press SPACE"

    try:
        while len(encodings) < PHOTOS_NEEDED:
            success, frame = camera.read()
            if not success:
                print("ERROR: Could not read from the webcam.")
                return None

            frame = cv2.flip(frame, 1)   # mirror view
            clean = frame.copy()         # untouched copy for saving

            # Live preview: find faces on every 3rd frame, on a smaller picture
            frame_count += 1
            if frame_count % 3 == 0:
                small = cv2.resize(frame, (0, 0), fx=0.5, fy=0.5)
                small_rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
                found = face_recognition.face_locations(small_rgb)
                face_boxes = [(t * 2, r * 2, b * 2, l * 2) for (t, r, b, l) in found]

            # Green box if exactly one face, red otherwise
            color = (0, 255, 0) if len(face_boxes) == 1 else (0, 0, 255)
            for (top, right, bottom, left) in face_boxes:
                cv2.rectangle(frame, (left, top), (right, bottom), color, 2)

            cv2.putText(
                frame,
                f"Photos: {len(encodings)}/{PHOTOS_NEEDED}   SPACE = capture   Q = cancel",
                (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2,
            )
            cv2.putText(
                frame, message, (10, 55),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2,
            )

            cv2.imshow("AttendX AI - Register", frame)
            key = cv2.waitKey(1) & 0xFF

            if key == ord("q"):
                print("Registration cancelled.")
                return None

            if key == 32:  # SPACE bar
                rgb = cv2.cvtColor(clean, cv2.COLOR_BGR2RGB)
                locations = face_recognition.face_locations(rgb)

                if len(locations) == 0:
                    message = "No face found. Look at the camera."
                elif len(locations) > 1:
                    message = "Only ONE person should be in the picture."
                else:
                    encoding = face_recognition.face_encodings(rgb, locations)[0]
                    encodings.append(encoding)
                    frames.append(clean)
                    message = "Saved! Turn your head slightly for the next one."

        return frames, encodings

    finally:
        camera.release()
        cv2.destroyAllWindows()


def save_photos(roll_no, frames):
    """Save the photos in data/photos/<roll_no>/ (private, ignored by Git)."""
    folder = PHOTO_FOLDER / roll_no
    folder.mkdir(parents=True, exist_ok=True)
    for number, frame in enumerate(frames, start=1):
        cv2.imwrite(str(folder / f"{number}.jpg"), frame)


def main():
    init_db()

    details = ask_details()
    if details is None:
        return
    roll_no, name, department = details

    print("\nThe camera window will open. It may appear behind VS Code,")
    print("so check the taskbar. Press SPACE to take each photo.\n")

    result = capture_faces()
    if result is None:
        return
    frames, encodings = result

    # Combine the photos into one average encoding
    average = np.mean(encodings, axis=0)
    spread = face_recognition.face_distance(encodings, average).max()
    if spread > MAX_SPREAD:
        print("The photos do not look like the same person. Please try again.")
        return

    ok, message = add_student(roll_no, name, department, average, consent_given=True)
    print(message)

    if ok:
        save_photos(roll_no, frames)
        print(f"Photos saved in {PHOTO_FOLDER / roll_no}")


if __name__ == "__main__":
    main()