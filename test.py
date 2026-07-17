import mysql.connector

db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="Ljsui080603#",
    database="restaurant"
)

print("Connected!")