import mysql.connector

# =========================
# MYSQL CONNECTION
# =========================
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="1234",
    database="workforceai"
)

cursor = db.cursor(dictionary=True)

print("\n===== WorkForceAI HR Chatbot =====")
print("Type 'exit' to stop\n")

while True:

    question = input("You: ").lower()

    if question == "exit":
        print("\nChatbot Closed")
        break

    # =========================
    # SALARY QUERY
    # =========================
    elif "salary of employee" in question:

        employee_id = question.split()[-1]

        cursor.execute("""
            SELECT net_salary
            FROM payroll
            WHERE employee_id=%s
        """, (employee_id,))

        result = cursor.fetchone()

        if result:

            print(
                f"\nBot: Employee {employee_id} salary is ₹{result['net_salary']}"
            )

        else:

            print("\nBot: Employee not found")

    # =========================
    # ATTENDANCE QUERY
    # =========================
    elif "attendance of employee" in question:

        employee_id = question.split()[-1]

        cursor.execute("""
            SELECT status,
            attendance_date
            FROM attendance
            WHERE employee_id=%s
            ORDER BY id DESC
            LIMIT 1
        """, (employee_id,))

        result = cursor.fetchone()

        if result:

            print(
                f"\nBot: Employee {employee_id} was {result['status']} on {result['attendance_date']}"
            )

        else:

            print("\nBot: Attendance not found")

    # =========================
    # LEAVE QUERY
    # =========================
    elif "leave" in question:

        print(
            "\nBot: Leave Management Module Active"
        )

    # =========================
    # DEFAULT RESPONSE
    # =========================
    else:

        print(
            "\nBot: Sorry, I only understand HR-related queries."
        )