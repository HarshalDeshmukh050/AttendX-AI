import cv2

# Open the laptop webcam (0 = the first camera)
camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)

# Check that the camera opened
if not camera.isOpened():
    print("ERROR: Could not open the webcam.")
    print("Close other apps using the camera and try again.")
    raise SystemExit

print("Webcam started. Press the letter 'q' to quit.")

while True:
    # Read one picture (frame) from the camera
    success, frame = camera.read()

    if not success:
        print("ERROR: Could not read from the webcam.")
        break

    # Show the picture in a window
    cv2.imshow("AttendX AI - Webcam Test", frame)

    # Wait 1 millisecond for a key; stop if 'q' is pressed
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

# Release the camera and close the window
camera.release()
cv2.destroyAllWindows()
print("Webcam closed.")