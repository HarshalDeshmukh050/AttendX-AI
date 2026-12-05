import cv2
import face_recognition
import numpy as np

from src.attendance import get_attendance_for_date, mark_attendance
from src.database import init_db
from src.students import get_all_students

TOLERANCE = 0.5       # lower = stricter (fewer wrong matches)
CONFIRM_FRAMES = 3    # same student must be seen this many times in a row
PROCESS_EVERY = 3     # analyse every 3rd frame so the video stays smooth
SCALE = 0.5           # analyse a smaller picture (faster)
SHOW_DISTANCE = False # set to True to see the match score again


def main():
    init_db()
    students = get_all_students()

    if not students:
        print("No students registered yet. Run register_student.py first.")
        return

    known_encodings = [s["encoding"] for s in students]
    present_today = len(get_attendance_for_date())
    print(f"Loaded {len(students)} registered student(s).")

    camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    if not camera.isOpened():
        print("ERROR: Could not open the webcam.")
        return

    print("Attendance started. Press 'q' in the video window to quit.")

    status = {}    # student id -> text shown after confirmation
    streaks = {}   # student id -> times seen in a row
    results = []
    frame_count = 0
    back = int(1 / SCALE)

    try:
        while True:
            success, frame = camera.read()
            if not success:
                print("ERROR: Could not read from the webcam.")
                break

            frame = cv2.flip(frame, 1)
            frame_count += 1

            if frame_count % PROCESS_EVERY == 0:
                small = cv2.resize(frame, (0, 0), fx=SCALE, fy=SCALE)
                rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)

                locations = face_recognition.face_locations(rgb)
                encodings = face_recognition.face_encodings(rgb, locations)

                results = []
                seen_ids = set()

                for (top, right, bottom, left), encoding in zip(locations, encodings):
                    distances = face_recognition.face_distance(known_encodings, encoding)
                    best = int(np.argmin(distances))
                    distance = float(distances[best])
                    box = (top * back, right * back, bottom * back, left * back)

                    if distance < TOLERANCE:
                        student = students[best]
                        sid = student["id"]
                        seen_ids.add(sid)
                        streaks[sid] = streaks.get(sid, 0) + 1

                        # Confirmed: save attendance once per session
                        if sid not in status and streaks[sid] >= CONFIRM_FRAMES:
                            marked, time_text = mark_attendance(sid, "face")
                            time_text = time_text or ""
                            if marked:
                                status[sid] = f"Marked present {time_text}"
                                present_today += 1
                                print(f"Marked: {student['name']} (Roll {student['roll_no']}) at {time_text}")
                            else:
                                status[sid] = f"Already marked {time_text}"

                        label = f"{student['name']} ({student['roll_no']})"
                        if SHOW_DISTANCE:
                            label += f"  d={distance:.2f}"
                        note = status.get(sid, f"Verifying {streaks[sid]}/{CONFIRM_FRAMES}")
                        results.append((box, label, note, (0, 255, 0)))
                    else:
                        label = "Unknown"
                        if SHOW_DISTANCE:
                            label += f"  d={distance:.2f}"
                        results.append((box, label, "", (0, 0, 255)))

                # Anyone not seen in this frame loses their streak
                for sid in list(streaks):
                    if sid not in seen_ids:
                        streaks[sid] = 0

            for (top, right, bottom, left), label, note, color in results:
                cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
                cv2.rectangle(frame, (left, bottom - 30), (right, bottom), color, cv2.FILLED)
                cv2.putText(
                    frame, label, (left + 6, bottom - 8),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1,
                )
                if note:
                    cv2.putText(
                        frame, note, (left, max(top - 10, 15)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2,
                    )

            cv2.putText(
                frame,
                f"Present today: {present_today}/{len(students)}   Q = quit",
                (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2,
            )

            cv2.imshow("AttendX AI - Take Attendance", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        camera.release()
        cv2.destroyAllWindows()
        print("Attendance closed.")


if __name__ == "__main__":
    main()