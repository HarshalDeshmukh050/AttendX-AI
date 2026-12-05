import cv2
import face_recognition
import numpy as np

from src.database import init_db
from src.students import get_all_students

TOLERANCE = 0.5       # lower = stricter (fewer wrong matches)
PROCESS_EVERY = 3     # analyse every 3rd frame so the video stays smooth
SCALE = 0.5           # analyse a smaller picture (faster)
SHOW_DISTANCE = True  # show the match score while we are testing


def main():
    init_db()
    students = get_all_students()

    if not students:
        print("No students registered yet. Run register_student.py first.")
        return

    known_encodings = [s["encoding"] for s in students]
    print(f"Loaded {len(students)} registered student(s).")

    camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    if not camera.isOpened():
        print("ERROR: Could not open the webcam.")
        return

    print("Recognition started. Press 'q' in the video window to quit.")

    results = []          # what we found in the latest analysed frame
    frame_count = 0
    back = int(1 / SCALE)  # to scale boxes back to the full-size picture

    try:
        while True:
            success, frame = camera.read()
            if not success:
                print("ERROR: Could not read from the webcam.")
                break

            frame = cv2.flip(frame, 1)  # mirror view
            frame_count += 1

            # Analyse only some frames (face work is heavy)
            if frame_count % PROCESS_EVERY == 0:
                small = cv2.resize(frame, (0, 0), fx=SCALE, fy=SCALE)
                rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)

                locations = face_recognition.face_locations(rgb)
                encodings = face_recognition.face_encodings(rgb, locations)

                results = []
                for (top, right, bottom, left), encoding in zip(locations, encodings):
                    distances = face_recognition.face_distance(known_encodings, encoding)
                    best = int(np.argmin(distances))
                    distance = float(distances[best])

                    if distance < TOLERANCE:
                        student = students[best]
                        label = f"{student['name']} ({student['roll_no']})"
                        color = (0, 255, 0)      # green
                    else:
                        label = "Unknown"
                        color = (0, 0, 255)      # red

                    if SHOW_DISTANCE:
                        label += f"  d={distance:.2f}"

                    box = (top * back, right * back, bottom * back, left * back)
                    results.append((box, label, color))

            # Draw the latest results on every frame
            for (top, right, bottom, left), label, color in results:
                cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
                cv2.rectangle(frame, (left, bottom - 30), (right, bottom), color, cv2.FILLED)
                cv2.putText(
                    frame, label, (left + 6, bottom - 8),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1,
                )

            cv2.putText(
                frame, f"Registered: {len(students)}   Q = quit", (10, 25),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2,
            )

            cv2.imshow("AttendX AI - Live Recognition", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        camera.release()
        cv2.destroyAllWindows()
        print("Recognition closed.")


if __name__ == "__main__":
    main()
    