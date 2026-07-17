from database.connection import get_connection


def get_dashboard_stats():

    db = get_connection()
    cursor = db.cursor(dictionary=True)

    # Revenue This Month
    cursor.execute("""
        SELECT IFNULL(SUM(amount),0) AS total
        FROM payments
        WHERE payment_status='paid'
        AND YEAR(payment_date)=YEAR(CURDATE())
        AND MONTH(payment_date)=MONTH(CURDATE())
    """)

    monthly_revenue = cursor.fetchone()["total"]

    # Orders Today
    cursor.execute("""
        SELECT COUNT(*) AS total
        FROM orders
        WHERE DATE(order_date)=CURDATE()
    """)

    today_orders = cursor.fetchone()["total"]

    # Reservations Today
    cursor.execute("""
        SELECT COUNT(*) AS total
        FROM reservations
        WHERE DATE(reservation_date)=CURDATE()
    """)

    today_reservations = cursor.fetchone()["total"]

    # Pending Reservations
    cursor.execute("""
        SELECT COUNT(*) AS total
        FROM reservations
        WHERE status='pending'
    """)

    pending_reservations = cursor.fetchone()["total"]

    # Low Stock Items
    cursor.execute("""
    SELECT COUNT(*) AS total
    FROM inventory
    WHERE
        is_active = TRUE
        AND quantity <= low_stock_threshold
    """)

    low_stock = cursor.fetchone()["total"]

    # Total Customers
    cursor.execute("""
        SELECT COUNT(*) AS total
        FROM users
        WHERE role='customer'
    """)

    total_customers = cursor.fetchone()["total"]

    cursor.close()
    db.close()

    return {

        "monthly_revenue": float(monthly_revenue),

        "today_orders": today_orders,

        "today_reservations": today_reservations,

        "pending_reservations": pending_reservations,

        "low_stock": low_stock,

        "total_customers": total_customers

    }


# =========================
# MONTHLY ORDERS
# =========================

def get_monthly_orders():

    db = get_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            MONTH(order_date) AS month,
            COUNT(*) AS total
        FROM orders
        WHERE YEAR(order_date)=YEAR(CURDATE())
        GROUP BY MONTH(order_date)
        ORDER BY MONTH(order_date)
    """)

    data = cursor.fetchall()

    cursor.close()
    db.close()

    return data


# =========================
# MONTHLY REVENUE
# =========================

def get_monthly_revenue():

    db = get_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            MONTH(payment_date) AS month,
            SUM(amount) AS total
        FROM payments
        WHERE payment_status='paid'
        AND YEAR(payment_date)=YEAR(CURDATE())
        GROUP BY MONTH(payment_date)
        ORDER BY MONTH(payment_date)
    """)

    data = cursor.fetchall()

    cursor.close()
    db.close()

    return data


# =========================
# ORDER STATUS CHART
# =========================

def get_order_status_chart():

    db = get_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            status,
            COUNT(*) AS total
        FROM orders
        GROUP BY status
    """)

    data = cursor.fetchall()

    cursor.close()
    db.close()

    return data

def get_low_stock_alerts():

    db = get_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            item_name,
            quantity,
            unit
        FROM inventory
        WHERE
            is_active = TRUE
            AND quantity <= low_stock_threshold
        ORDER BY quantity ASC
    """)

    alerts = cursor.fetchall()

    cursor.close()
    db.close()

    return alerts

def get_recent_orders():

    db = get_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT

            orders.order_id,

            users.name,

            orders.status,

            orders.total_amount

        FROM orders

        JOIN users
            ON users.user_id = orders.user_id

        ORDER BY orders.order_date DESC

        LIMIT 5
    """)

    data = cursor.fetchall()

    cursor.close()
    db.close()

    return data

def get_recent_reservations():

    db = get_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT

            reservations.table_number,

            reservations.status,

            users.name

        FROM reservations

        JOIN users
            ON users.user_id = reservations.user_id

        ORDER BY reservations.created_at DESC

        LIMIT 5
    """)

    data = cursor.fetchall()

    cursor.close()
    db.close()

    return data

# =========================
# OUT OF STOCK ALERTS
# =========================

def get_out_of_stock_alerts():

    db = get_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT *
        FROM inventory
        WHERE is_active = TRUE
        AND quantity = 0
        ORDER BY item_name
    """)

    items = cursor.fetchall()

    cursor.close()
    db.close()

    return items


# =========================
# EXPIRING ITEMS
# =========================

def get_expiring_inventory():

    db = get_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT *,
               DATEDIFF(expiration_date, CURDATE()) AS days_left
        FROM inventory
        WHERE is_active = TRUE
        AND expiration_date IS NOT NULL
        AND expiration_date <= DATE_ADD(CURDATE(), INTERVAL 7 DAY)
        ORDER BY expiration_date
    """)

    items = cursor.fetchall()

    cursor.close()
    db.close()

    return items

# =========================
# RECENT DASHBOARD ALERTS
# =========================

def get_dashboard_notifications():

    notifications = []

    # Low Stock
    low_stock = get_low_stock_alerts()

    for item in low_stock:

        notifications.append({

            "icon": "⚠️",

            "title": "Low Stock",

            "message": f"{item['item_name']} has only {item['quantity']} {item['unit']} left.",

            "color": "warning"

        })

    # Out of Stock
    out_stock = get_out_of_stock_alerts()

    for item in out_stock:

        notifications.append({

            "icon": "🚫",

            "title": "Out of Stock",

            "message": f"{item['item_name']} is OUT OF STOCK.",

            "color": "danger"

        })

    # Expiring Soon
    expiring = get_expiring_inventory()

    for item in expiring:

        notifications.append({

            "icon": "⏰",

            "title": "Expiring Soon",

            "message": f"{item['item_name']} expires in {item['days_left']} day(s).",

            "color": "info"

        })

    return notifications[:5]