from database.connection import get_connection

def get_all_users():

    db = get_connection()

    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            user_id,
            name,
            email,
            role,
            created_at
        FROM users
        ORDER BY user_id DESC
    """)

    users = cursor.fetchall()

    cursor.close()
    db.close()

    return users

def update_user_role(user_id, role):

    db = get_connection()

    cursor = db.cursor()

    cursor.execute("""
        UPDATE users
        SET role = %s
        WHERE user_id = %s
    """, (
        role,
        user_id
    ))

    db.commit()

    cursor.close()
    db.close()

def delete_user(user_id):

    db = get_connection()

    cursor = db.cursor()

    cursor.execute("""
        DELETE FROM users
        WHERE user_id = %s
    """, (user_id,))

    db.commit()

    cursor.close()
    db.close()