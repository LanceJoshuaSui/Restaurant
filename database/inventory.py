from database.connection import get_connection
from database.inventory_logs import add_inventory_log
from database.notifications import create_notification


def get_all_inventory(search="", category="", sort="name", page=1, per_page=10):

    db = get_connection()
    cursor = db.cursor(dictionary=True)

    query = """
        SELECT
            *,
            DATEDIFF(expiration_date, CURDATE()) AS days_until_expiry
        FROM inventory
        WHERE is_active = TRUE
    """

    values = []

    if search:

        query += """
            AND
            (
                item_name LIKE %s
                OR category LIKE %s
            )
        """

        values.extend([
            f"%{search}%",
            f"%{search}%"
        ])

    if category:

        query += " AND category = %s"

        values.append(category)

    if sort == "quantity":

        query += " ORDER BY quantity ASC"

    elif sort == "lowest":

        query += """
            ORDER BY
            quantity <= low_stock_threshold DESC,
            quantity ASC
        """

    elif sort == "newest":

        query += " ORDER BY inventory_id DESC"

    else:

        query += " ORDER BY item_name ASC"

    # Always calculate pagination
    offset = (page - 1) * per_page

    query += " LIMIT %s OFFSET %s"

    values.extend([
        per_page,
        offset
    ])

    cursor.execute(query, values)

    items = cursor.fetchall()

    # Stock percentage for progress bar
    for item in items:

        if item["low_stock_threshold"] > 0:

            item["stock_percent"] = min(
                round(
                    (item["quantity"] /
                     (item["low_stock_threshold"] * 3)) * 100
                ),
                100
            )

        else:

            item["stock_percent"] = 100

    cursor.close()
    db.close()

    return items


def add_inventory_item(
    item_name,
    category,
    quantity,
    unit,
    threshold,
    expiration_date,
    received_date,
    performed_by
):

    db = get_connection()
    cursor = db.cursor()

    cursor.execute("""
        INSERT INTO inventory
        (
            item_name,
            category,
            quantity,
            unit,
            low_stock_threshold,
            expiration_date,
            received_date,
            is_active
        )
        VALUES
        (
            %s,
            %s,
            %s,
            %s,
            %s,
            %s,
            %s,
            TRUE
        )
    """, (
        item_name,
        category,
        quantity,
        unit,
        threshold,
        expiration_date,
        received_date
    ))

    inventory_id = cursor.lastrowid

    db.commit()

    add_inventory_log(
        inventory_id,
        "added",
        quantity,
        performed_by,
        "New inventory item added"
    )

    cursor.close()
    db.close()


def get_inventory_item(inventory_id):

    db = get_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            *,
            DATEDIFF(expiration_date, CURDATE()) AS days_until_expiry
        FROM inventory
        WHERE inventory_id = %s
    """, (
        inventory_id,
    ))

    item = cursor.fetchone()

    if item:

        if item["low_stock_threshold"] > 0:

            item["stock_percent"] = min(
                round(
                    (item["quantity"] /
                     (item["low_stock_threshold"] * 3)) * 100
                ),
                100
            )

        else:

            item["stock_percent"] = 100

    cursor.close()
    db.close()

    return item


def update_inventory_item(
    inventory_id,
    item_name,
    category,
    quantity,
    unit,
    threshold,
    expiration_date,
    received_date,
    performed_by
):

    db = get_connection()

    cursor = db.cursor()

    cursor.execute("""
        UPDATE inventory
        SET
            item_name = %s,
            category = %s,
            quantity = %s,
            unit = %s,
            low_stock_threshold = %s,
            expiration_date = %s,
            received_date = %s
        WHERE inventory_id = %s
    """, (
        item_name,
        category,
        quantity,
        unit,
        threshold,
        expiration_date,
        received_date,
        inventory_id
    ))

    db.commit()

    add_inventory_log(
        inventory_id,
        "edited",
        0,
        performed_by,
        "Inventory details updated"
    )

    cursor.close()
    db.close()


def restock_inventory(
    inventory_id,
    quantity,
    performed_by
):

    db = get_connection()
    cursor = db.cursor()

    cursor.execute("""
        UPDATE inventory
        SET quantity = quantity + %s
        WHERE inventory_id = %s
    """, (
        quantity,
        inventory_id
    ))

    db.commit()

    item = get_inventory_item(inventory_id)

    if item["quantity"] == 0:

        create_notification(

            "Out of Stock",

            f"{item['item_name']} is OUT OF STOCK.",

            "out_of_stock"

        )

    elif item["quantity"] <= item["low_stock_threshold"]:

        create_notification(

            "Low Stock",

            f"{item['item_name']} only has {item['quantity']} {item['unit']} remaining.",

            "low_stock"

        )

    add_inventory_log(
        inventory_id,
        "restocked",
        quantity,
        performed_by,
        f"Restocked {quantity}"
    )

    cursor.close()
    db.close()


def delete_inventory_item(
    inventory_id,
    performed_by
):

    db = get_connection()
    cursor = db.cursor()

    cursor.execute("""
        UPDATE inventory
        SET is_active = FALSE
        WHERE inventory_id = %s
    """, (
        inventory_id,
    ))

    db.commit()

    add_inventory_log(
        inventory_id,
        "deleted",
        0,
        performed_by,
        "Inventory item removed"
    )

    cursor.close()
    db.close()

def get_inventory_categories():

    db = get_connection()

    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT DISTINCT category
        FROM inventory
        WHERE is_active = TRUE
        ORDER BY category
    """)

    categories = cursor.fetchall()

    cursor.close()
    db.close()

    return categories

def get_inventory_stats():

    db = get_connection()

    cursor = db.cursor(dictionary=True)

    cursor.execute("""

        SELECT

            COUNT(*) AS total_items,

            SUM(
                CASE
                    WHEN quantity > low_stock_threshold
                    THEN 1
                    ELSE 0
                END
            ) AS in_stock,

            SUM(
                CASE
                    WHEN quantity <= low_stock_threshold
                    AND quantity > 0
                    THEN 1
                    ELSE 0
                END
            ) AS low_stock,

            SUM(
                CASE
                    WHEN quantity = 0
                    THEN 1
                    ELSE 0
                END
            ) AS out_of_stock,

            COUNT(DISTINCT category) AS total_categories,

            COALESCE(SUM(quantity),0) AS total_quantity

        FROM inventory

        WHERE is_active = TRUE

    """)

    stats = cursor.fetchone()

    cursor.close()
    db.close()

    return stats

def get_inventory_count(search="", category=""):

    db = get_connection()

    cursor = db.cursor(dictionary=True)

    query = """
        SELECT COUNT(*) AS total
        FROM inventory
        WHERE is_active = TRUE
    """

    values = []

    if search:

        query += """
            AND (
                item_name LIKE %s
                OR category LIKE %s
            )
        """

        values.extend([
            f"%{search}%",
            f"%{search}%"
        ])

    if category:

        query += " AND category=%s"

        values.append(category)

    cursor.execute(query, values)

    total = cursor.fetchone()["total"]

    cursor.close()

    db.close()

    return total

# =========================
# EXPIRING INVENTORY
# =========================

def get_expiring_items(days=7):

    db = get_connection()

    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            inventory_id,
            item_name,
            quantity,
            unit,
            expiration_date,
            DATEDIFF(expiration_date, CURDATE()) AS days_until_expiry
        FROM inventory
        WHERE
            is_active = TRUE
            AND expiration_date IS NOT NULL
            AND DATEDIFF(expiration_date, CURDATE()) BETWEEN 0 AND %s
        ORDER BY
            expiration_date ASC
    """, (
        days,
    ))

    items = cursor.fetchall()

    cursor.close()
    db.close()

    return items

def check_inventory_available(cart):

    db = get_connection()

    cursor = db.cursor(dictionary=True)

    insufficient = []

    for item in cart:

        cursor.execute("""
            SELECT
                i.inventory_id,
                i.item_name,
                i.quantity,
                mi.quantity_needed,
                i.unit
            FROM menu_inventory mi
            JOIN inventory i
                ON mi.inventory_id=i.inventory_id
            WHERE mi.item_id=%s
        """, (
            item["item_id"],
        ))

        ingredients = cursor.fetchall()

        for ingredient in ingredients:

            needed = (
                ingredient["quantity_needed"]
                * item["quantity"]
            )

            if ingredient["quantity"] < needed:

                insufficient.append({

                    "item_name":
                    ingredient["item_name"],

                    "available":
                    ingredient["quantity"],

                    "needed":
                    needed,

                    "unit":
                    ingredient["unit"]

                })

    cursor.close()
    db.close()

    return insufficient