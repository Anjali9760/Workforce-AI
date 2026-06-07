try:
    import cv2
except ModuleNotFoundError:
    print("OpenCV is not installed. Install it with: pip install opencv-python")
    raise

import mysql.connector
from datetime import datetime
import sys

# =========================
# DATABASE CONNECTION
# =========================
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="1234",
    database="workforceai"
)

cursor = db.cursor()

# =========================
# LOAD FACE CASCADE
# =========================
face_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades +
    "haarcascade_frontalface_default.xml"
)

# =========================
# EMPLOYEE ID INPUT
# =========================
if len(sys.argv) < 2:
    employee_id = input(
        "Enter Employee ID for Check-Out: "
    )
else:
    employee_id = sys.argv[1]

if not employee_id:
    print("Employee ID is required for checkout.")
    sys.exit(1)

print(f"\nStarting Check-Out Camera for Employee {employee_id}")

# =========================
# CAMERA START
# =========================
cap = cv2.VideoCapture(0)

checkout_done = False

while True:

    ret, frame = cap.read()

    if not ret:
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
            (255, 0, 0),
            2
        )

        now = datetime.now()

        today = now.strftime('%Y-%m-%d')

        checkout_time = now.strftime(
            '%Y-%m-%d %H:%M:%S'
        )

        # =========================
        # GET TODAY CHECK-IN
        # =========================
        cursor.execute("""
            SELECT id, check_in
            FROM attendance
            WHERE employee_id=%s
            AND attendance_date=%s
        """, (
            employee_id,
            today
        ))

        record = cursor.fetchone()

        if record and not checkout_done:

            attendance_id = record[0]

            checkin_time = record[1]

            # =========================
            # CALCULATE HOURS
            # =========================
            total_hours = (
                now - checkin_time
            ).total_seconds() / 3600

            overtime = max(
                0,
                total_hours - 8
            )

            # =========================
            # UPDATE CHECK-OUT
            # =========================
            cursor.execute("""
                UPDATE attendance

                SET
                check_out=%s,
                overtime_hours=%s

                WHERE id=%s
            """, (
                checkout_time,
                round(overtime, 2),
                attendance_id
            ))

            db.commit()

            checkout_done = True

            print(
                f"\nCheck-Out Marked for Employee {employee_id}"
            )

            print(
                f"Overtime Hours: {round(overtime, 2)}"
            )

            cv2.putText(
                frame,
                "Check-Out Marked",
                (x, y - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0, 255, 0),
                2
            )

    cv2.imshow(
        "WorkForceAI Check-Out System",
        frame
    )

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()

cv2.destroyAllWindows()

db.close()

print("\nSystem Closed Successfully")