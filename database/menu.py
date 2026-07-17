from database.connection import get_connection
from database.menu_inventory import (
    delete_menu_recipe,
    update_menu_recipe,
    save_menu_recipe
)

def get_menu_items():

    db = get_connection()

    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT * FROM menu_items")

    items = cursor.fetchall()

    cursor.close()
    db.close()

    return items

def get_menu_item(item_id):

    db = get_connection()

    cursor = db.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM menu_items WHERE item_id = %s",
        (item_id,)
    )

    item = cursor.fetchone()

    cursor.close()
    db.close()

    return item

def update_menu_item(
    item_id,
    name,
    description,
    price,
    category,
    image
):

    db = get_connection()

    cursor = db.cursor()

    cursor.execute("""
        UPDATE menu_items
        SET
            name=%s,
            description=%s,
            price=%s,
            category=%s,
            image=%s
        WHERE item_id=%s
    """, (
        name,
        description,
        price,
        category,
        image,
        item_id
    ))

    db.commit()

    cursor.close()
    db.close()

def delete_menu_item(item_id):

    delete_menu_recipe(item_id)

    db = get_connection()

    cursor = db.cursor()

    cursor.execute(
        """
        DELETE
        FROM menu_items
        WHERE item_id=%s
        """,
        (item_id,)
    )

    db.commit()

    cursor.close()
    db.close()

def add_menu_item(
    name,
    description,
    price,
    category,
    image
):

    db = get_connection()

    cursor = db.cursor()

    cursor.execute("""
        INSERT INTO menu_items
        (
            name,
            description,
            price,
            category,
            image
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
        name,
        description,
        price,
        category,
        image
    ))

    db.commit()

    item_id = cursor.lastrowid

    cursor.close()
    db.close()

    return item_id