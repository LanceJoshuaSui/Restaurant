import mysql.connector

def get_connection():

    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="Ljsui080603#",
        database="restaurant"
    )