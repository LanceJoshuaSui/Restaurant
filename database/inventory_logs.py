from database.connection import get_connection


def add_inventory_log(
    inventory_id,
    action,
    quantity_change,
    performed_by,
    notes=""
):

    db = get_connection()

    cursor = db.cursor()

    cursor.execute("""

        INSERT INTO inventory_logs

        (

            inventory_id,

            action,

            quantity_change,

            performed_by,

            notes

        )

        VALUES

        (

            %s,

            %s,

            %s,

            %s,

            %s

        )

    """, (

        inventory_id,

        action,

        quantity_change,

        performed_by,

        notes

    ))

    db.commit()
    cursor.close()
    db.close()

def get_inventory_logs():

    db = get_connection()

    cursor = db.cursor(dictionary=True)

    cursor.execute("""

        SELECT

            inventory_logs.*,

            inventory.item_name,

            users.name

        FROM inventory_logs

        LEFT JOIN inventory

            ON inventory.inventory_id =
            inventory_logs.inventory_id

        LEFT JOIN users

            ON users.user_id =
            inventory_logs.performed_by

        ORDER BY created_at DESC

    """)

    logs = cursor.fetchall()

    cursor.close()

    db.close()

    return logs

def get_inventory_log_stats():

    db = get_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT

            COUNT(*) AS total_actions,

            SUM(action='added') AS added,

            SUM(action='edited') AS edited,

            SUM(action='restocked') AS restocked,

            SUM(action='deleted') AS deleted,

            SUM(action='used') AS used,

            COALESCE(
                SUM(
                    CASE
                        WHEN action='restocked'
                        THEN quantity_change
                        ELSE 0
                    END
                ),
                0
            ) AS total_restocked

        FROM inventory_logs
    """)

    stats = cursor.fetchone()

    cursor.close()
    db.close()

    return stats