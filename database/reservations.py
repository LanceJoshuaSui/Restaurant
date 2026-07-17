from database.connection import get_connection

def get_all_reservations():

    db = get_connection()

    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            reservations.reservation_id,
            users.name,
            reservations.table_number,
            reservations.reservation_date,
            reservations.guests,
            reservations.status

        FROM reservations

        JOIN users
        ON reservations.user_id = users.user_id

        ORDER BY reservations.reservation_date DESC
    """)

    reservations = cursor.fetchall()

    cursor.close()
    db.close()

    return reservations

def update_reservation_status(
    reservation_id,
    status
):

    db = get_connection()

    cursor = db.cursor()

    cursor.execute("""
        UPDATE reservations
        SET status = %s
        WHERE reservation_id = %s
    """, (
        status,
        reservation_id
    ))

    db.commit()

    cursor.close()
    db.close()