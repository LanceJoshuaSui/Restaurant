from database.connection import get_connection
from database.notifications import create_notification
from database.inventory_logs import add_inventory_log

def get_all_orders():

    db = get_connection()

    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            orders.order_id,
            users.name,
            orders.total_amount,
            orders.status,
            orders.order_date

        FROM orders

        JOIN users
        ON orders.user_id = users.user_id

        ORDER BY orders.order_date DESC
    """)

    orders = cursor.fetchall()

    cursor.close()
    db.close()

    return orders

def update_order_status(order_id, status):

    print("Updating Order:", order_id, status)

    db = get_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT status
        FROM orders
        WHERE order_id = %s
    """, (order_id,))

    order = cursor.fetchone()

    old_status = order["status"]

    cursor.execute("""
        UPDATE orders
        SET status=%s
        WHERE order_id=%s
    """, (
        status,
        order_id
    ))

    db.commit()

    print("Old:", old_status)
    print("New:", status)

    if old_status != "completed" and status == "completed":
        print("Calling deduct_inventory()")
        deduct_inventory(order_id)

    cursor.close()
    db.close()


def deduct_inventory(order_id):

    db = get_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            item_id,
            quantity
        FROM order_details
        WHERE order_id=%s
    """, (order_id,))

    order_items = cursor.fetchall()

    for item in order_items:

        cursor.execute("""
            SELECT
                inventory_id,
                quantity_needed
            FROM menu_inventory
            WHERE item_id=%s
        """, (
            item["item_id"],
        ))

        recipe = cursor.fetchall()

        for ingredient in recipe:

            used = (
                ingredient["quantity_needed"]
                * item["quantity"]
            )

            # BEFORE
            cursor.execute("""
                SELECT quantity
                FROM inventory
                WHERE inventory_id=%s
            """, (
                ingredient["inventory_id"],
            ))

            before = cursor.fetchone()

            # UPDATE
            cursor.execute("""
                UPDATE inventory
                SET quantity = quantity - %s
                WHERE inventory_id=%s
            """, (
                float(used),
                ingredient["inventory_id"]
            ))

            # AFTER
            cursor.execute("""
                SELECT quantity
                FROM inventory
                WHERE inventory_id=%s
            """, (
                ingredient["inventory_id"],
            ))

            after = cursor.fetchone()
            
    db.commit()

    print("DONE")
    print("=" * 60)

    cursor.close()
    db.close()