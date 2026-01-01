import cv2
from db import get_connection

def enroll_face(passport_number):
    cam = cv2.VideoCapture(0)
    print("Press 'S' to capture face")

    while True:
        ret, frame = cam.read()
        cv2.imshow("Face Enrollment - Press S", frame)

        if cv2.waitKey(1) & 0xFF == ord('s'):
            _, img_bytes = cv2.imencode(".jpg", frame)

            db = get_connection()
            cursor = db.cursor()
            cursor.execute("""
                INSERT INTO BiometricProfile (PassengerID, FaceImage, EnrollmentDate)
                SELECT PassengerID, %s, CURDATE()
                FROM Passenger
                WHERE PassportNumber=%s
            """, (img_bytes.tobytes(), passport_number))

            db.commit()
            break

    cam.release()
    cv2.destroyAllWindows()
