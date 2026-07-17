from database.connection import get_connection


def create_reservation(
    user_id,
    table_number,
    reservation_date,
    guests
):

    db = get_connection()
    cursor = db.cursor()

    cursor.execute("""
        INSERT INTO reservations
        (
            user_id,
            table_number,
            reservation_date,
            guests
        )
        VALUES
        (
            %s,
            %s,
            %s,
            %s
        )
    """, (
        user_id,
        table_number,
        reservation_date,
        guests
    ))

    db.commit()

    cursor.close()
    db.close()