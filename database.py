import mysql.connector

def get_connection():

    connection = mysql.connector.connect(
        host="localhost",
        user="root",
        password="Ljsui080603#",
        database="restaurant"
    )

    return connection

# Get all menu items
def get_menu_items():

    db = get_connection()

    cursor = db.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM menu_items"
    )

    items = cursor.fetchall()

    cursor.close()
    db.close()

    return items