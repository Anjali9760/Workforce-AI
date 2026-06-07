import mysql.connector

db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="1234",
    database="workforceai"
)

cursor = db.cursor()

print("MySQL Connected Successfully")