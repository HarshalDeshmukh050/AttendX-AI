import cv2

# Load OpenCV's built-in face detector (a trained model file)
model_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
face_detector = cv2.CascadeClassifier(model_path)

if face_detector.empty():
    print("ERROR: Could not load the face detector model.")
    raise SystemExit

# Open the webcam
camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)

if not camera.isOpened():
    print("ERROR: Could not open the webcam.")
    raise SystemExit

print("Face detection started. Press 'q' to quit.")

while True:
    success, frame = camera.read()
    if not success:
        print("ERROR: Could not read from the webcam.")
        break

    # Flip the picture so it behaves like a mirror
    frame = cv2.flip(frame, 1)

    # Face detection works on a black-and-white copy of the picture
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    # Find faces. Each face is returned as (x, y, width, height)
    faces = face_detector.detectMultiScale(
        gray,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(60, 60),
    )

    # Draw a green box around every face found
    for (x, y, w, h) in faces:
        cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

    # Show how many faces were found
    cv2.putText(
        frame,
        f"Faces: {len(faces)}",
        (10, 30),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        (0, 255, 0),
        2,
    )

    cv2.imshow("AttendX AI - Face Detection", frame)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

camera.release()
cv2.destroyAllWindows()
print("Face detection closed.")