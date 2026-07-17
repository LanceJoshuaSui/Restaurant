from database.connection import get_connection


def get_user_reservations(user_id):

    db = get_connection()

    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            reservation_id,
            table_number,
            reservation_date,
            guests,
            status
        FROM reservations
        WHERE user_id = %s
        ORDER BY reservation_date DESC
    """, (user_id,))

    reservations = cursor.fetchall()

    cursor.close()
    db.close()

    return reservations