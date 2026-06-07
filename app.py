print("STARTING APP")
from flask import Flask, render_template, request, redirect, session, jsonify, make_response
import mysql.connector
import subprocess
import os
import sys
import io
from datetime import datetime

app = Flask(__name__)

print("FLASK CREATED")

app.secret_key = "workforceai_secret"

# =========================
# MYSQL CONNECTION
# =========================
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="1234",
    database="workforceai"
)
print("MYSQL DONE")
print("MySQL Connected Successfully")

# =========================
# LOGIN PAGE
# =========================
@app.route('/')
def login():

    return render_template('login.html')


# =========================
# LOGIN SYSTEM
# =========================
@app.route('/login', methods=['POST'])
def login_user():

    username = request.form['username']
    password = request.form['password']

    cursor = db.cursor(dictionary=True,buffered=True)

    cursor.execute("""
        SELECT *
        FROM users
        WHERE username=%s
        AND password=%s
    """, (username, password))

    user = cursor.fetchone()

    cursor.close()

    if user:

        session['user'] = username
        session['role'] = user['role']

        if user['role'] == 'admin':
            return redirect('/dashboard')

        else:
            return redirect('/employee_dashboard')

    else:
        return "Invalid Username or Password"

# =========================
# SIGNUP PAGE
# =========================

@app.route('/signup', methods=['GET','POST'])
def signup():

    if request.method == 'GET':

        return render_template(
            'signup.html'
        )

    try:

        username = request.form['username']
        password = request.form['password']
        role = request.form['role']
        employee_id = request.form['employee_id']

        email = request.form.get(
            'email',
            ''
        )

        cursor = db.cursor(
            buffered=True
        )

        cursor.execute("""

        SELECT *

        FROM users

        WHERE username=%s

        """,(username,))

        existing = cursor.fetchone()

        if existing:

            cursor.close()

            return "Username already exists"


        cursor.execute("""

        INSERT INTO users
        (
        username,
        password,
        role,
        employee_id,
        email
        )

        VALUES
        (%s,%s,%s,%s,%s)

        """,(

        username,
        password,
        role,
        employee_id,
        email

        ))

        db.commit()

        cursor.close()

        return redirect('/')

    except Exception as e:

        return str(e)
# =========================
# DASHBOARD
# =========================
@app.route('/dashboard')
def dashboard():

    if 'user' not in session:

        return redirect('/')

    cursor = db.cursor(
        dictionary=True,
        buffered=True
    )

    # Total Employees

    cursor.execute("""
    SELECT COUNT(*) AS total
    FROM employees
    """)

    total_employees = cursor.fetchone()['total']

    cursor.execute("""
    SELECT COUNT(*) total
    FROM attendance
    """)

    total_attendance = cursor.fetchone()['total']

    # Today's Attendance

    cursor.execute("""

    SELECT COUNT(*) AS total

    FROM attendance

    WHERE attendance_date=CURDATE()

    """)

    today_att = cursor.fetchone()['total']

    pending_leaves = 0

    cursor.close()

    return render_template(

        'admin/dashboard.html',

        total_employees=total_employees,

        today_attendance=today_att,
        total_attendance=total_attendance,
        pending_leaves=pending_leaves

    )


# =========================
# EMPLOYEE DASHBOARD
# =========================
@app.route('/employee_dashboard')
def employee_dashboard():

    if 'user' not in session:
        return redirect('/')

    username = session['user']
    cursor = db.cursor(dictionary=True, buffered=True)

    # Get employee_id from users table
    cursor.execute("""
        SELECT employee_id
        FROM users
        WHERE username=%s
    """, (username,))

    user = cursor.fetchone()

    if not user:
        cursor.close()
        return redirect('/')

    employee_id = user['employee_id']

    # Get employee details
    cursor.execute("""
        SELECT *
        FROM employees
        WHERE employee_id=%s
    """, (employee_id,))

    employee = cursor.fetchone()

    # Get latest salary info
    cursor.execute("""
        SELECT net_salary, payroll_month
        FROM payroll
        WHERE employee_id=%s
        ORDER BY payroll_month DESC
        LIMIT 1
    """, (employee_id,))

    salary_info = cursor.fetchone()

    # Get today's attendance
    cursor.execute("""
        SELECT status, check_in, check_out
        FROM attendance
        WHERE employee_id=%s
        AND attendance_date=CURDATE()
    """, (employee_id,))

    attendance = cursor.fetchone()

    cursor.close()

    return render_template(
        'admin/employee_dashboard.html',
        employee=employee,
        salary_info=salary_info,
        attendance=attendance
    )


# =========================
# ADD EMPLOYEE PAGE
# =========================
@app.route('/add_employee')
def add_employee():

    if 'user' not in session:
        return redirect('/')

    return render_template(
        'admin/add_employee.html'
    )


# =========================
# SAVE EMPLOYEE
# =========================
@app.route('/save_employee', methods=['POST'])
def save_employee():

    try:

        employee_id = request.form['employee_id']
        name = request.form['name']
        department = request.form['department']
        designation = request.form['designation']
        salary = request.form['salary']

        cursor = db.cursor()

        cursor.execute("""
            SELECT *
            FROM employees
            WHERE employee_id=%s
        """, (employee_id,))

        existing = cursor.fetchone()

        if existing:

            return "Employee ID Already Exists"

        cursor.execute("""
            INSERT INTO employees
            (
                employee_id,
                name,
                department,
                designation,
                basic_salary
            )

            VALUES (%s, %s, %s, %s, %s)
        """, (
            employee_id,
            name,
            department,
            designation,
            salary
        ))

        db.commit()

        return redirect('/employees')

    except Exception as e:

        return f"Error: {str(e)}"


# =========================
# VIEW EMPLOYEES
# =========================
@app.route('/employees')
def employees():

    if 'user' not in session:
        return redirect('/')

    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT *
        FROM employees
        ORDER BY employee_id ASC
    """)

    data = cursor.fetchall()

    return render_template(
        'admin/employees.html',
        employees=data
    )


# =========================
# DELETE EMPLOYEE
# =========================
@app.route('/delete_employee/<id>')
def delete_employee(id):

    cursor = db.cursor()

    cursor.execute("""
        DELETE FROM employees
        WHERE id=%s
    """, (id,))

    db.commit()

    return redirect('/employees')


# =========================
# EDIT EMPLOYEE PAGE
# =========================
@app.route('/edit_employee/<id>')
def edit_employee(id):

    if 'user' not in session:
        return redirect('/')

    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT *
        FROM employees
        WHERE id=%s
    """, (id,))

    employee = cursor.fetchone()

    return render_template(
        'admin/edit_employee.html',
        employee=employee
    )


# =========================
# UPDATE EMPLOYEE
# =========================
@app.route('/update_employee/<id>', methods=['POST'])
def update_employee(id):

    try:

        name = request.form['name']
        department = request.form['department']
        designation = request.form['designation']
        salary = request.form['salary']

        cursor = db.cursor()

        cursor.execute("""
            UPDATE employees
            SET
            name=%s,
            department=%s,
            designation=%s,
            basic_salary=%s
            WHERE id=%s
        """, (
            name,
            department,
            designation,
            salary,
            id
        ))

        db.commit()

        return redirect('/employees')

    except Exception as e:

        return f"Error: {str(e)}"
# =========================
# ATTENDANCE PAGE
# =========================

@app.route('/attendance')
def attendance():

    if 'user' not in session:

        return redirect('/')

    return render_template(
        'admin/attendance.html'
    )

# =========================
# ADD ATTENDANCE
# =========================
@app.route('/add_attendance', methods=['POST'])
def add_attendance():

    try:

        data = request.get_json()

        print(data)   #ADDTHIS

        employee_id = data['employee_id']
        attendance_date = data['attendance_date']
        check_in = data['check_in'] 
        check_out = data['check_out'] 
        overtime_hours = data['overtime_hours']
        status = data['status'].strip().capitalize()

        allowed = [
            "Present",
            "Absent",
            "Late"
        ]

        if status not in allowed:
            return jsonify({
                "error": "Invalid Status"
            })

        cursor = db.cursor(buffered=True)

        cursor.execute("""
            SELECT *
            FROM attendance
            WHERE employee_id=%s
            AND attendance_date=%s
        """, (employee_id, attendance_date))

        existing = cursor.fetchone()

        if existing:
            cursor.close()
            return jsonify({
                "error": "Attendance Already Exists"
            })

        cursor.execute("""
            INSERT INTO attendance
            (
                employee_id,
                attendance_date,
                check_in,
                check_out,
                overtime_hours,
                status
            )

            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            employee_id,
            attendance_date,
            check_in,
            check_out,
            overtime_hours,
            status
        ))

        db.commit()

        cursor.close()

        return jsonify({
            "message": "Attendance Added Successfully"
        })

    except Exception as e:

        print(e)   #ADD THIS

        return jsonify({
            "error": str(e)
        })


# =========================
# GET ATTENDANCE
# =========================
@app.route('/get_attendance')
def get_attendance():

    cursor = db.cursor(dictionary=True,buffered=True)

    cursor.execute("""
        SELECT *
        FROM attendance
        ORDER BY id DESC
    """)

    data = cursor.fetchall()

    cursor.close()

    for row in data:

        if row['attendance_date']:
            row['attendance_date'] = str(row['attendance_date'])

        if row['check_in']:
            row['check_in'] = str(row['check_in'])

        if row['check_out']:
            row['check_out'] = str(row['check_out'])

    return jsonify(data)


# =========================
# PAYROLL PAGE
# =========================
@app.route('/payroll')
def payroll():

    if 'user' not in session:
        return redirect('/')

    cursor = db.cursor(dictionary=True,buffered=True)

    cursor.execute("""
        SELECT *
        FROM payroll
    """)

    data = cursor.fetchall()

    cursor.close()

    return render_template(
        'admin/payroll.html',
        payroll=data
    )
# =========================
# ADD PAYROLL
# =========================
@app.route('/add_payroll', methods=['POST'])
def add_payroll():

    data = request.get_json()

    employee_id = data['employee_id']
    payroll_month = data['payroll_month']

    basic_salary = float(data['basic_salary'])
    bonus = float(data['bonus'])
    deductions = float(data['deductions'])
    overtime_pay = float(data['overtime_pay'])

    net_salary = (
        basic_salary +
        bonus +
        overtime_pay -
        deductions
    )

    cursor = db.cursor(buffered=True)

    cursor.execute("""

    INSERT INTO payroll(

    employee_id,
    payroll_month,
    basic_salary,
    bonus,
    deductions,
    overtime_pay,
    net_salary

    )

    VALUES(%s,%s,%s,%s,%s,%s,%s)

    """,(

    employee_id,
    payroll_month,
    basic_salary,
    bonus,
    deductions,
    overtime_pay,
    net_salary

    ))

    db.commit()

    cursor.close()

    return jsonify({
        "message":"Payroll Generated"
    })
# =========================
# GET EMPLOYEE SALARY
# =========================

@app.route('/get_employee_salary/<employee_id>')
def get_employee_salary(employee_id):

    cursor = db.cursor(
        dictionary=True,
        buffered=True
    )

    cursor.execute("""

    SELECT basic_salary
    FROM employees
    WHERE employee_id=%s

    """,(employee_id,))

    employee = cursor.fetchone()

    cursor.close()

    if employee:

        return jsonify(employee)

    return jsonify({
        "basic_salary":""
    })

# =========================
# GET PAYROLL
# =========================
@app.route('/get_payroll')
def get_payroll():

    cursor = db.cursor(
        dictionary=True,
        buffered=True
    )

    cursor.execute("""
    SELECT *
    FROM payroll
    ORDER BY id DESC
    """)

    data = cursor.fetchall()

    cursor.close()

    return jsonify(data)


# =========================
# DELETE PAYROLL
# =========================
@app.route('/delete_payroll/<id>', methods=['DELETE'])
def delete_payroll(id):

    cursor = db.cursor(buffered=True)

    cursor.execute("""

    DELETE FROM payroll
    WHERE id=%s

    """,(id,))

    db.commit()

    cursor.close()

    return jsonify({
        "message":"Deleted"
    })


# =========================
# UPDATE PAYROLL
# =========================
@app.route('/update_payroll/<id>', methods=['PUT'])
def update_payroll(id):

    data = request.get_json()

    basic_salary=float(data['basic_salary'])
    bonus=float(data['bonus'])
    deductions=float(data['deductions'])
    overtime_pay=float(data['overtime_pay'])

    net_salary = (
        basic_salary +
        bonus +
        overtime_pay -
        deductions
    )

    cursor=db.cursor(buffered=True)

    cursor.execute("""

    UPDATE payroll

    SET

    basic_salary=%s,
    bonus=%s,
    deductions=%s,
    overtime_pay=%s,
    net_salary=%s

    WHERE id=%s

    """,(

    basic_salary,
    bonus,
    deductions,
    overtime_pay,
    net_salary,
    id

    ))

    db.commit()

    cursor.close()

    return jsonify({
        "message":"Updated"
    })
    # =========================
# DOWNLOAD PAYSLIP
# =========================

@app.route('/download_payslip/<int:id>')
def download_payslip(id):

    cursor = db.cursor(dictionary=True, buffered=True)
    cursor.execute("""
    SELECT *
    FROM payroll
    WHERE id=%s
    """, (id,))
    pay = cursor.fetchone()

    if not pay:
        cursor.close()
        return "Payslip not found", 404

    cursor.execute(
        "SELECT name, department, designation FROM employees WHERE employee_id=%s",
        (pay['employee_id'],)
    )
    employee = cursor.fetchone() or {}
    cursor.close()

    generated_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    data = [
        ["Employee ID", pay['employee_id']],
        ["Employee Name", employee.get('name', 'NA')],
        ["Department", employee.get('department', 'NA')],
        ["Designation", employee.get('designation', 'Employee')],
        ["Basic Salary", str(pay['basic_salary'])],
        ["Bonus", str(pay['bonus'])],
        ["Overtime", str(pay['overtime_pay'])],
        ["Deductions", str(pay['deductions'])],
        ["Net Salary", str(pay['net_salary'])],
    ]

    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        styles = getSampleStyleSheet()
        story = []

        story.append(Paragraph("WorkForceAI Payslip", styles['Title']))
        story.append(Paragraph(f"Generated At: {generated_at}", styles['Normal']))
        story.append(Spacer(1, 12))

        table = Table(data, colWidths=[180, 280])
        table.setStyle(
            TableStyle([
                ('BACKGROUND',(0,0),(-1,0),colors.lightblue),
                ('GRID',(0,0),(-1,-1),1,colors.black),
                ('FONTNAME',(0,0),(-1,-1),'Helvetica'),
                ('PADDING',(0,0),(-1,-1),10),
            ])
        )

        story.append(table)
        story.append(Spacer(1, 20))
        story.append(Paragraph("Authorized Signature __________________", styles['Normal']))
        story.append(Paragraph("Generated by WorkForceAI", styles['Normal']))

        doc.build(story)

        buffer.seek(0)
        response = make_response(buffer.read())
        response.headers["Content-Disposition"] = (
            f"attachment; filename=payslip_{pay['employee_id']}_{pay['payroll_month']}.pdf"
        )
        response.headers["Content-Type"] = "application/pdf"
        return response
    except Exception:
        # Fallback to plain text if ReportLab or Pillow is unavailable
        content = """
=====================================
          WorkForceAI Payslip
=====================================
"""
        content += f"Generated At: {generated_at}\n"
        content += f"Employee ID : {pay['employee_id']}\n"
        content += f"Employee Name : {employee.get('name', 'NA')}\n"
        content += f"Department : {employee.get('department', 'NA')}\n"
        content += f"Designation : {employee.get('designation', 'Employee')}\n"
        content += "-------------------------------------\n"
        content += f"Basic Salary: Rs {pay['basic_salary']}\n"
        content += f"Bonus       : Rs {pay['bonus']}\n"
        content += f"Deductions  : Rs {pay['deductions']}\n"
        content += f"Overtime Pay: Rs {pay['overtime_pay']}\n"
        content += "-------------------------------------\n"
        content += f"Net Salary  : Rs {pay['net_salary']}\n"
        content += "=====================================\n"
        content += "Thank you for your dedication and hard work!\n"

        response = make_response(content)
        response.headers["Content-Disposition"] = (
            f"attachment; filename=payslip_{pay['employee_id']}_{pay['payroll_month']}.txt"
        )
        response.headers["Content-Type"] = "text/plain"
        return response
# =========================
# ANALYTICS PAGE
# =========================

@app.route('/analytics')
def analytics():

    if 'user' not in session:
        return redirect('/')

    return render_template(
        'admin/analytics.html'
    )
    # =========================
# CHATBOT PAGE
# =========================

@app.route('/chatbot')
def chatbot():

    if 'user' not in session:
        return redirect('/')

    return render_template(
        'admin/chatbot.html'
    )
# =========================
# CHATBOT MESSAGE API
# =========================
@app.route('/chatbot_message', methods=['POST'])
def chatbot_message():

    data = request.get_json()

    message = data['message'].lower()

    reply = ""

    # =====================
    # SALARY QUERY
    # =====================

    if "salary" in message:

        try:

            import re

            numbers = re.findall(r'\d+', message)

            if numbers:

                emp_id = numbers[0]

            else:

                return jsonify({
                    "reply": "Please provide employee ID"
                })

            cursor=db.cursor(
                dictionary=True,
                buffered=True
            )

            cursor.execute("""

            SELECT
            employee_id,
            name,
            basic_salary

            FROM employees

            WHERE employee_id=%s

            """,(emp_id,))

            employee=cursor.fetchone()

            cursor.close()

            if employee:

                reply=f"""
Employee: {employee['name']}
Employee ID: {employee['employee_id']}
Salary: Rs{employee['basic_salary']}
"""

            else:

                reply="Employee not found"

        except:

            reply="Write: salary of employee id 101"



    # =====================
    # ATTENDANCE QUERY
    # =====================


    elif "attendance" in message and "employee id" in message:

        try:

            emp_id = message.split("employee id")[1].strip()

            cursor = db.cursor(dictionary=True, buffered=True)

            cursor.execute("""
            SELECT *
            FROM attendance
            WHERE employee_id=%s
            ORDER BY attendance_date DESC
            LIMIT 1
            """, (emp_id,))

            att = cursor.fetchone()

            cursor.close()

            if att:
                reply = f"""
Employee ID: {att['employee_id']}

Status: {att['status']}

Date: {att['attendance_date']}

Check In: {att['check_in']}

Check Out: {att['check_out']}
"""

            else:

                reply = "Attendance record not found"

        except Exception:

            reply = "Write: attendance of employee id 101"


    elif "total employees" in message:

        cursor = db.cursor(
            dictionary=True,
            buffered=True
        )

        cursor.execute(
            "SELECT COUNT(*) AS total FROM employees"
        )

        total = cursor.fetchone()['total']
        cursor.close()

        return jsonify({
            "reply": f"Total Employees: {total}"
        })


    elif "today attendance" in message:

        cursor = db.cursor(
            dictionary=True,
            buffered=True
        )

        cursor.execute("""
        SELECT COUNT(*) AS count
        FROM attendance
        WHERE attendance_date = CURDATE()
        """)

        count = cursor.fetchone()['count']
        cursor.close()

        return jsonify({
            "reply": f"Today's Attendance: {count}"
        })


    # =====================
    # EMPLOYEE DETAILS
    # =====================

    elif "employee details" in message:

        try:
            parts = message.split()
            employee_id = parts[-1]

            cursor = db.cursor(dictionary=True, buffered=True)
            cursor.execute("""
            SELECT *
            FROM employees
            WHERE employee_id=%s
            """, (employee_id,))

            employee = cursor.fetchone()
            cursor.close()

            if employee:
                reply = f"""
Employee ID : {employee['employee_id']}

Name : {employee['name']}

Salary : {employee['basic_salary']}
"""
            else:
                reply = "Employee Not Found"

        except Exception:
            reply = "Write: employee details <employee_id>"

    elif "employee" in message and "employee id" in message:

        try:

            emp_id = message.split(
                "employee id"
            )[1].strip()

            cursor=db.cursor(
                dictionary=True,
                buffered=True
            )

            cursor.execute("""

            SELECT *

            FROM employees

            WHERE employee_id=%s

            """,(emp_id,))

            emp=cursor.fetchone()

            cursor.close()

            if emp:

                reply=f"""
Name: {emp['name']}

Department: {emp['department']}

Designation: {emp['designation']}
"""

            else:

                reply="Employee not found"

        except:

            reply="Write: employee details of employee id 101"



    elif "leave" in message:

        reply="Please contact HR for leave approval."


    elif "hello" in message or "hi" in message:

        reply="Hello! How can I help you?"


    else:

        reply="""
Try asking:

salary of employee id 101

attendance of employee id 101

employee details of employee id 101
"""

    return jsonify({
        "reply":reply
    })
    # =========================
# ATTENDANCE ANALYTICS PAGE
# =========================

@app.route('/attendance_analytics')
def attendance_analytics():

    if 'user' not in session:
        return redirect('/')
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
    SELECT
    status,
    COUNT(*) total
    FROM attendance
    GROUP BY status
    """)

    data = cursor.fetchall()

    cursor.close()

    return render_template(
        "admin/attendance_analytics.html",
        data=data
    )
    # =========================
# ATTENDANCE ANALYTICS DATA
# =========================

@app.route('/attendance_analytics_data')
def attendance_analytics_data():

    cursor = db.cursor(
        dictionary=True,
        buffered=True
    )

    cursor.execute("""

    SELECT
        employee_id,
        overtime_hours,
        status,
        attendance_date
    FROM attendance

    """)

    attendance = cursor.fetchall()

    # Sort attendance by date so monthly metrics appear chronologically
    attendance.sort(key=lambda row: row['attendance_date'] or datetime.min)

    cursor.close()

    totalEmployees = len(
        set(
            row['employee_id']
            for row in attendance
        )
    )

    presentEmployees = len([
        row for row in attendance
        if str(row['status']).lower() == 'present'
    ])

    totalOvertime = sum(
        float(row['overtime_hours'] or 0)
        for row in attendance
    )

    # Monthly attendance and overtime aggregation
    month_metrics = {}

    for row in attendance:
        if not row['attendance_date']:
            continue

        month_label = row['attendance_date'].strftime('%b %Y')

        if month_label not in month_metrics:
            month_metrics[month_label] = {
                'present': 0,
                'total': 0,
                'overtime': 0
            }

        month_metrics[month_label]['total'] += 1
        month_metrics[month_label]['overtime'] += float(row['overtime_hours'] or 0)

        if str(row['status']).lower() == 'present':
            month_metrics[month_label]['present'] += 1

    month_labels = list(month_metrics.keys())
    monthly_present = [month_metrics[m]['present'] for m in month_labels]
    monthly_overtime = [month_metrics[m]['overtime'] for m in month_labels]
    monthly_total = [month_metrics[m]['total'] for m in month_labels]

    return jsonify({
        'totalEmployees': totalEmployees,
        'presentEmployees': presentEmployees,
        'totalOvertime': totalOvertime,
        'monthLabels': month_labels,
        'monthlyPresent': monthly_present,
        'monthlyOvertime': monthly_overtime,
        'monthlyTotalAttendance': monthly_total
    })
# =========================
# DELETE ATTENDANCE
# =========================
@app.route('/delete_attendance/<id>')
def delete_attendance(id):

    cursor = db.cursor()

    cursor.execute("""
        DELETE FROM attendance
        WHERE id=%s
    """, (id,))

    db.commit()

    cursor.close()

    return jsonify({
        "message": "Attendance Deleted"
    })
    # =========================
# FACE ATTENDANCE BUTTON
# =========================
@app.route('/face_attendance')
def face_attendance():

    if 'user' not in session:
        return redirect('/')

    return render_template(
        'admin/face_attendance.html'
    )
# =========================
# FACE ATTENDANCE CHECK IN 
# =========================
@app.route('/face_attendance_check-In', methods=['GET','POST'])

def start_face_attendance_checkin():

    if request.method=="POST":

        employee_id=request.form.get(
            'employee_id'
        )

        attendance_script=os.path.join(

            os.path.dirname(
                os.path.abspath(__file__)
            ),

            'face_attendance.py'

        )

        subprocess.Popen([

            sys.executable,

            attendance_script,

            employee_id

        ])

        return '''

        <h2>Face Attendance Started</h2>

        <p>Camera Opened Successfully</p>

        <a href="/dashboard">

        Back Dashboard

        </a>

        '''

    return render_template(
        'face_attendance.html'
    )

# =========================
# FACE CHECKOUT PAGE
@app.route('/face_checkout')
def face_checkout():

    if 'user' not in session:
        return redirect('/')

    return render_template(
        'admin/face_checkout.html'
    )

# =========================
# FACE CHECKOUT START
@app.route('/start_face_checkout', methods=['GET', 'POST'])
def start_face_checkout():

    employee_id = None

    if request.method == "POST":
        employee_id = request.form.get('employee_id')
    else:
        employee_id = request.args.get('employee_id')

    if employee_id:
        checkout_script = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            'face_checkout.py'
        )

        try:
            subprocess.Popen([
                sys.executable,
                checkout_script,
                employee_id
            ])
        except Exception as e:
            return f"Error starting face checkout: {e}", 500

        return '''
        <h2>Face Checkout Started</h2>
        <p>Camera process is running. Press Q to exit the camera window.</p>
        <a href="/dashboard">Back Dashboard</a>
        '''

    return render_template(
        'admin/face_checkout.html'
    )

# =========================
# UPDATE ATTENDANCE
# =========================
@app.route('/update_attendance/<id>', methods=['POST'])
def update_attendance(id):

    data = request.get_json()

    overtime_hours = data['overtime_hours']
    status = data['status']

    cursor = db.cursor(buffered=True)

    cursor.execute("""
        UPDATE attendance
        SET
        overtime_hours=%s,
        status=%s
        WHERE id=%s
    """, (
        overtime_hours,
        status,
        id
    ))

    db.commit()

    return jsonify({
        "message": "Attendance Updated"
    })

# =========================
# LOGOUT
# =========================
@app.route('/logout')
def logout():

    session.clear()

    return redirect('/')
                                 
                                
# =========================
# RUN APP
# =========================

if __name__ == '__main__':
    print("RUNNING SERVER")
    app.run(debug=True)
