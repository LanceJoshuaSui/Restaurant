from database.connection import get_connection


def create_order(
    user_id,
    cart,
    total
):

    db = get_connection()
    cursor = db.cursor(dictionary=True)

    try:

        # -----------------------
        # Create Order
        # -----------------------

        cursor.execute("""
            INSERT INTO orders
            (
                user_id,
                total_amount,
                status,
                payment_status
            )
            VALUES
            (
                %s,
                %s,
                'pending',
                'pending'
            )
        """, (
            user_id,
            total
        ))

        order_id = cursor.lastrowid

        # -----------------------
        # Save Order Details
        # -----------------------

        for item in cart:

            subtotal = (
                item["price"]
                * item["quantity"]
            )

            cursor.execute("""
                INSERT INTO order_details
                (
                    order_id,
                    item_id,
                    quantity,
                    subtotal
                )
                VALUES
                (
                    %s,
                    %s,
                    %s,
                    %s
                )
            """, (
                order_id,
                item["item_id"],
                item["quantity"],
                subtotal
            ))

        # -----------------------
        # Payment
        # -----------------------

        cursor.execute("""
            INSERT INTO payments
            (
                order_id,
                amount,
                payment_method,
                payment_status
            )
            VALUES
            (
                %s,
                %s,
                'cash',
                'pending'
            )
        """, (
            order_id,
            total
        ))

        db.commit()

        return order_id

    except Exception:

        db.rollback()
        raise

    finally:

        cursor.close()
        db.close()