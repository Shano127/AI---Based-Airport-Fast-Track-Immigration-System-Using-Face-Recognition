import cv2
import numpy as np
from db import get_connection

def verify_face(passport):
    db = get_connection()
    cur = db.cursor()
    cur.execute("""
        SELECT FaceImage FROM BiometricProfile B
        JOIN Passenger P ON B.PassengerID=P.PassengerID
        WHERE P.PassportNumber=%s
    """, (passport,))

    data = cur.fetchone()
    if not data:
        return "NO BIOMETRIC DATA"

    # Capture live image
    cam = cv2.VideoCapture(0)
    ret, live = cam.read()
    cam.release()

    # Simple check: face detected or not
    gray = cv2.cvtColor(live, cv2.COLOR_BGR2GRAY)
    face_cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    )
    faces = face_cascade.detectMultiScale(gray, 1.3, 5)

    decision = "APPROVED" if len(faces) > 0 else "MANUAL"

    cur.execute("""
        INSERT INTO ImmigrationProcess (TravelID, GateNumber, CheckTime, DecisionStatus)
        VALUES (
            (SELECT TravelID FROM Travel WHERE PassengerID=
                (SELECT PassengerID FROM Passenger WHERE PassportNumber=%s)
             ORDER BY TravelID DESC LIMIT 1),
            'G1', NOW(), %s
        )
    """, (passport, decision))

    db.commit()
    return decision
