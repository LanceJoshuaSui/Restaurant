from database.connection import get_connection

def get_receipt_data(order_id):

    db = get_connection()

    cursor = db.cursor(
        dictionary=True
    )

    cursor.execute("""
        SELECT
            orders.order_id,
            orders.total_amount,
            orders.order_date,
            orders.status,
            orders.payment_status,
            users.name,
            payments.payment_method

        FROM orders

        JOIN users
        ON orders.user_id = users.user_id

        LEFT JOIN payments
        ON orders.order_id = payments.order_id

        WHERE orders.order_id = %s
    """, (
        order_id,
    ))

    order = cursor.fetchone()

    cursor.execute("""
        SELECT
            menu_items.name,
            order_details.quantity,
            order_details.subtotal

        FROM order_details

        JOIN menu_items
        ON order_details.item_id =
        menu_items.item_id

        WHERE order_details.order_id = %s
    """, (
        order_id,
    ))

    items = cursor.fetchall()

    cursor.close()
    db.close()

    return order, items