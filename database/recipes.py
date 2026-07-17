from database.connection import get_connection


def get_all_recipes():

    db = get_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            m.item_id,
            m.name,
            COUNT(mi.inventory_id) AS ingredients
        FROM menu_items m
        LEFT JOIN menu_inventory mi
            ON m.item_id = mi.item_id
        GROUP BY m.item_id
        ORDER BY m.name
    """)

    recipes = cursor.fetchall()

    cursor.close()
    db.close()

    return recipes


def get_recipe(item_id):

    db = get_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            mi.id,
            i.inventory_id,
            i.item_name,
            i.unit,
            mi.quantity_needed
        FROM menu_inventory mi
        JOIN inventory i
            ON mi.inventory_id=i.inventory_id
        WHERE mi.item_id=%s
    """,(item_id,))

    recipe = cursor.fetchall()

    cursor.close()
    db.close()

    return recipe


def save_recipe(item_id, ingredients):

    db = get_connection()
    cursor = db.cursor()

    cursor.execute("""
        DELETE FROM menu_inventory
        WHERE item_id=%s
    """,(item_id,))

    for ingredient in ingredients:

        cursor.execute("""
            INSERT INTO menu_inventory
            (
                item_id,
                inventory_id,
                quantity_needed
            )
            VALUES
            (
                %s,
                %s,
                %s
            )
        """,(
            item_id,
            ingredient["inventory_id"],
            ingredient["quantity_needed"]
        ))

    db.commit()

    cursor.close()
    db.close()