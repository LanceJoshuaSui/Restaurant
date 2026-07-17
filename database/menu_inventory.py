from database.connection import get_connection


# ==========================
# INVENTORY LIST
# ==========================

def get_all_inventory_items():

    db = get_connection()

    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            inventory_id,
            item_name,
            unit,
            quantity
        FROM inventory
        WHERE is_active = TRUE
        ORDER BY item_name
    """)

    items = cursor.fetchall()

    cursor.close()
    db.close()

    return items


# ==========================
# SAVE ONE INGREDIENT
# ==========================

def add_menu_ingredient(
    item_id,
    inventory_id,
    quantity_needed
):

    db = get_connection()

    cursor = db.cursor()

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
    """, (
        item_id,
        inventory_id,
        quantity_needed
    ))

    db.commit()

    cursor.close()
    db.close()


# ==========================
# SAVE MULTIPLE INGREDIENTS
# ==========================

def save_menu_recipe(
    item_id,
    inventory_ids,
    quantities
):

    db = get_connection()
    cursor = db.cursor()

    cursor.execute("""
        DELETE
        FROM menu_inventory
        WHERE item_id=%s
    """, (
        item_id,
    ))

    for inventory_id, quantity in zip(inventory_ids, quantities):

        if inventory_id and quantity:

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
            """, (
                item_id,
                inventory_id,
                quantity
            ))

    db.commit()

    cursor.close()
    db.close()


# ==========================
# LOAD RECIPE
# ==========================

def get_menu_recipe(item_id):

    db = get_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT

            mi.inventory_id,

            mi.quantity_needed,

            i.item_name,

            i.quantity,

            i.unit,

            i.low_stock_threshold

        FROM menu_inventory mi

        JOIN inventory i
            ON mi.inventory_id = i.inventory_id

        WHERE mi.item_id = %s

        ORDER BY i.item_name

    """, (
        item_id,
    ))

    recipe = cursor.fetchall()

    cursor.close()
    db.close()

    return recipe


# ==========================
# DELETE OLD RECIPE
# ==========================

def delete_menu_recipe(item_id):

    db = get_connection()

    cursor = db.cursor()

    cursor.execute("""
        DELETE
        FROM menu_inventory
        WHERE item_id=%s
    """, (
        item_id,
    ))

    db.commit()

    cursor.close()
    db.close()


# ==========================
# UPDATE RECIPE
# ==========================

def update_menu_recipe(
    item_id,
    inventory_ids,
    quantities
):

    delete_menu_recipe(item_id)

    save_menu_recipe(
        item_id,
        inventory_ids,
        quantities
    )


# ==========================
# MENU -> INVENTORY
# Used by Checkout
# ==========================

def get_recipe_for_checkout(item_id):

    db = get_connection()

    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT

            inventory.inventory_id,

            inventory.item_name,

            inventory.unit,

            inventory.quantity,

            menu_inventory.quantity_needed

        FROM menu_inventory

        JOIN inventory

        ON menu_inventory.inventory_id =
           inventory.inventory_id

        WHERE menu_inventory.item_id=%s
    """, (
        item_id,
    ))

    ingredients = cursor.fetchall()

    cursor.close()
    db.close()

    return ingredients