from database.connection import get_connection

def get_all_payments():

    db = get_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            payments.payment_id,
            payments.order_id,
            users.name,
            payments.amount,
            payments.payment_method,
            payments.payment_status,
            payments.payment_date
        FROM payments
        JOIN orders
            ON payments.order_id = orders.order_id
        JOIN users
            ON orders.user_id = users.user_id
        ORDER BY payments.payment_date DESC
    """)

    payments = cursor.fetchall()

    cursor.close()
    db.close()

    return payments


def payment_exists(order_id):

    db = get_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT payment_id
        FROM payments
        WHERE order_id = %s
    """, (
        order_id,
    ))

    payment = cursor.fetchone()

    cursor.close()
    db.close()

    return payment


def create_payment(
    order_id,
    amount,
    payment_method
):

    db = get_connection()
    cursor = db.cursor()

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
            %s,
            'paid'
        )
    """, (
        order_id,
        amount,
        payment_method
    ))

    db.commit()

    payment_id = cursor.lastrowid

    cursor.close()
    db.close()

    return payment_id

def get_payment_stats():

    db = get_connection()

    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT

            COUNT(*) AS total_payments,

            COALESCE(SUM(amount),0) AS total_revenue,

            SUM(payment_status='paid') AS paid,

            SUM(payment_status='pending') AS pending,

            SUM(payment_status='failed') AS failed

        FROM payments
    """)

    stats = cursor.fetchone()

    cursor.close()
    db.close()

    return stats

def complete_payment(order_id, payment_method):

    db = get_connection()
    cursor = db.cursor()

    cursor.execute("""
        UPDATE payments
        SET
            payment_method = %s,
            payment_status = 'paid'
        WHERE order_id = %s
    """, (
        payment_method,
        order_id
    ))

    cursor.execute("""
        UPDATE orders
        SET payment_status = 'paid'
        WHERE order_id = %s
    """, (
        order_id,
    ))

    db.commit()

    cursor.close()
    db.close()