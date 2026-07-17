from database.connection import get_connection


def get_user_orders(user_id):

    db = get_connection()

    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            order_id,
            total_amount,
            status,
            order_date
        FROM orders
        WHERE user_id = %s
        ORDER BY order_date DESC
    """, (user_id,))

    orders = cursor.fetchall()

    cursor.close()
    db.close()

    return orders