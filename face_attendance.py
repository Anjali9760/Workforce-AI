try:
    import cv2
except ModuleNotFoundError:
    print("OpenCV is not installed. Install it with: pip install opencv-python")
    raise

import mysql.connector
from datetime import datetime
import sys

# ==========================
# DATABASE CONNECTION
# ==========================

db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="1234",
    database="workforceai"
)

cursor = db.cursor(buffered=True)

# ==========================
# LOAD FACE CASCADE
# ==========================
face_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades +
    "haarcascade_frontalface_default.xml"
)

# ==========================
# EMPLOYEE ID INPUT
# ==========================
if len(sys.argv) < 2:
    print("Usage: python face_attendance.py <employee_id>")
    sys.exit(1)

employee_id = sys.argv[1]

# ==========================
# START CAMERA
# ==========================

cap = cv2.VideoCapture(0)

marked_today = []

print("\nCamera Started")
print("Press Q to Exit\n")

while True:

    ret, frame = cap.read()

    if not ret:

        print("Camera Error")
        break

    gray = cv2.cvtColor(
        frame,
        cv2.COLOR_BGR2GRAY
    )

    faces = face_cascade.detectMultiScale(
        gray,
        scaleFactor=1.3,
        minNeighbors=5
    )

    for (x, y, w, h) in faces:

        cv2.rectangle(
            frame,
            (x, y),
            (x + w, y + h),
            (0, 255, 0),
            2
        )

        if employee_id not in marked_today:

            now = datetime.now()

            date = now.strftime("%Y-%m-%d")

            checkin = now.strftime("%Y-%m-%d %H:%M:%S")

            cursor.execute("""
                SELECT id
                FROM attendance
                WHERE employee_id=%s
                AND attendance_date=%s
            """, (
                employee_id,
                date
            ))

            existing = cursor.fetchone()

            if not existing:

                cursor.execute("""
                    INSERT INTO attendance(
                        employee_id,
                        attendance_date,
                        check_in,
                        status
                    )
                    VALUES(%s, %s, %s, %s)
                """, (
                    employee_id,
                    date,
                    checkin,
                    "Present"
                ))

                print("INSERTING...")
                print(employee_id)
                db.commit()
                print("DATABASE SAVED")
                print("Employee ID =", employee_id)
                print("Attendance inserted successfully")

            marked_today.append(employee_id)

        cv2.putText(
            frame,
            f"{employee_id} Check-In",
            (x, y - 10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 255, 0),
            2
        )

    cv2.imshow(
        "WorkForceAI Face Attendance",
        frame
    )

    if cv2.waitKey(1) & 0xFF==ord('q'):

        break

cap.release()

cv2.destroyAllWindows()

cursor.close()

db.close()

print("System Closed")