from database.connection import get_connection
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

def create_default_admin():

    db = get_connection()

    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT user_id
        FROM users
        WHERE role = 'admin'
        LIMIT 1
    """)

    admin = cursor.fetchone()

    if not admin:

        hashed_password = generate_password_hash(
            'admin123'
        )

        cursor.execute("""
            INSERT INTO users
            (
                name,
                email,
                password,
                role
            )
            VALUES
            (
                %s,
                %s,
                %s,
                %s
            )
        """, (
            'Administrator',
            'admin@restaurant.com',
            hashed_password,
            'admin'
        ))

        db.commit()

    cursor.close()
    db.close()

def register_user(name, email, password):

    db = get_connection()

    cursor = db.cursor(dictionary=True)

    cursor.execute(
        "SELECT user_id FROM users WHERE email=%s LIMIT 1",
        (email,)
    )

    existing_user = cursor.fetchone()

    if existing_user:

        cursor.close()
        db.close()

        return False

    hashed_password = generate_password_hash(
        password
    )

    cursor.execute("""
        INSERT INTO users
        (
            name,
            email,
            password
        )
        VALUES
        (
            %s,
            %s,
            %s
        )
    """, (
        name,
        email,
        hashed_password
    ))

    db.commit()

    cursor.close()
    db.close()

    return True

def login_user(email, password):

    db = get_connection()

    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT *
        FROM users
        WHERE email = %s
    """, (
        email,
    ))

    user = cursor.fetchone()

    cursor.close()
    db.close()

    if user and check_password_hash(
        user['password'],
        password
    ):
        return user

    return None