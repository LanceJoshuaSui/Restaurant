from database.connection import get_connection


def create_notification(title, message, notification_type="low_stock"):

    db = get_connection()
    cursor = db.cursor()

    cursor.execute("""
        INSERT INTO notifications
        (
            title,
            message,
            type
        )
        VALUES
        (
            %s,
            %s,
            %s
        )
    """, (
        title,
        message,
        notification_type
    ))

    db.commit()

    cursor.close()
    db.close()


def get_notifications():

    db = get_connection()

    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT *
        FROM notifications
        ORDER BY created_at DESC
    """)

    notifications = cursor.fetchall()

    cursor.close()
    db.close()

    return notifications


def get_unread_notification_count():

    db = get_connection()

    cursor = db.cursor()

    cursor.execute("""
        SELECT COUNT(*)
        FROM notifications
        WHERE is_read = FALSE
    """)

    count = cursor.fetchone()[0]

    cursor.close()
    db.close()

    return count


def mark_notification_read(notification_id):

    db = get_connection()

    cursor = db.cursor()

    cursor.execute("""
        UPDATE notifications
        SET is_read = TRUE
        WHERE notification_id = %s
    """, (
        notification_id,
    ))

    db.commit()

    cursor.close()
    db.close()