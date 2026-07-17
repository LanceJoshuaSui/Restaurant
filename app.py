from reportlab.lib.utils import ImageReader
from database.receipt import get_receipt_data
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    session,
    url_for,
    flash
)

from flask import send_file
from reportlab.pdfgen import canvas
import io

from flask_socketio import SocketIO

from functools import wraps

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

import os

from database.connection import get_connection

from database.notifications import (
    create_notification,
    get_notifications,
    get_unread_notification_count
)

from database.inventory import (
    get_all_inventory,
    add_inventory_item,
    get_inventory_item,
    update_inventory_item,
    restock_inventory,
    delete_inventory_item,
    get_inventory_categories,
    get_inventory_stats,
    get_inventory_count,
    get_expiring_items,
    check_inventory_available
)

from database.auth import (
    login_user,
    register_user
)

from database.recipes import (
    get_all_recipes,
    get_recipe,
    save_recipe
)

from database.menu import (
    get_menu_items,
    get_menu_item,
    update_menu_item,
    delete_menu_item,
    add_menu_item,
)


from database.menu_inventory import (
    get_all_inventory_items,
    save_menu_recipe,
    get_menu_recipe,
    delete_menu_recipe
)

from database.dashboard import (
    get_dashboard_stats,
    get_monthly_orders,
    get_monthly_revenue,
    get_order_status_chart,
    get_low_stock_alerts,
    get_recent_orders,
    get_recent_reservations,
    get_out_of_stock_alerts,
    get_expiring_inventory,
    get_dashboard_notifications
)

from database.orders import (
    get_all_orders,
    update_order_status
)

from database.checkout import (
    create_order
)

from database.orders_history import (
    get_user_orders
)

from database.payments import (
    get_all_payments,
    get_payment_stats,
    complete_payment
)

from database.reservations import (
    get_all_reservations,
    update_reservation_status
)

from database.reservation_booking import (
    create_reservation
)

from database.my_reservations import (
    get_user_reservations
)

from database.users import (
    get_all_users,
    update_user_role,
    delete_user
)

from utils.auth import (
    login_required,
    admin_required,
    staff_required
)

from database.inventory_logs import (
    get_inventory_logs,
    get_inventory_log_stats
)

app = Flask(__name__)

socketio = SocketIO(app)
from database.auth import create_default_admin

create_default_admin()
app.secret_key = "restaurant_secret_key_2026"


@app.context_processor
def inject_notifications():

    try:
        db_notifications = get_unread_notification_count()

        live_low = len(get_low_stock_alerts())

        live_out = len(get_out_of_stock_alerts())

        live_expire = len(get_expiring_inventory())

        unread_notifications = (
            db_notifications +
            live_low +
            live_out +
            live_expire
        )
    except:
        unread_notifications = 0

    return dict(
        unread_notifications=unread_notifications
    )

# Payment
@app.route(
    '/payment/<int:order_id>',
    methods=['GET', 'POST']
)
def payment(order_id):

    db = get_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT total_amount
        FROM orders
        WHERE order_id = %s
    """, (
        order_id,
    ))

    order = cursor.fetchone()

    cursor.close()
    db.close()

    if not order:
        return redirect('/')

    if request.method == 'POST':

        payment_method = request.form['payment_method']

        complete_payment(
            order_id,
            payment_method
        )

        return redirect(
            f'/payment-success/{order_id}'
        )

    return render_template(
        'payment.html',
        order_id=order_id,
        amount=order['total_amount']
    )

@app.route(
    '/payment-success/<int:order_id>'
)
def payment_success(order_id):

    return render_template(
        'payment_success.html',
        order_id=order_id
    )

# Recipe Page
@app.route("/admin/recipes")
@admin_required
def admin_recipes():

    recipes = get_all_recipes()

    return render_template(
        "admin/recipes.html",
        recipes=recipes,
        active_page="recipes"
    )

@app.route(
    "/admin/recipes/<int:item_id>",
    methods=["GET", "POST"]
)
@admin_required
def edit_recipe(item_id):

    stats = get_dashboard_stats()

    menu = get_menu_item(item_id)

    if not menu:

        flash(
            "Menu item not found.",
            "error"
        )

        return redirect("/admin/recipes")

    if request.method == "POST":

        inventory_ids = request.form.getlist("inventory_id[]")

        quantities = request.form.getlist("quantity_needed[]")

        # Remove old recipe
        delete_menu_recipe(item_id)

        # Save new recipe
        save_menu_recipe(
            item_id,
            inventory_ids,
            quantities
        )

        flash(
            "Recipe updated successfully!",
            "success"
        )

        return redirect("/admin/recipes")

    ingredients = get_menu_recipe(item_id)

    inventory = get_all_inventory(
        per_page=1000
    )

    return render_template(

        "admin/edit_recipe.html",

        menu=menu,

        ingredients=ingredients,

        inventory=inventory,

        stats=stats,

        active_page="recipes"

    )

# Cart Page
@app.route('/cart')
def cart():

    cart = session.get('cart', [])

    total = sum(
        item['price'] * item['quantity']
        for item in cart
    )

    return render_template(
        'cart.html',
        cart=cart,
        total=total,
        active_page='cart'
    )

@app.route(
    '/cart/add/<int:item_id>',
    methods=['POST']
)
def add_to_cart(item_id):

    item = get_menu_item(item_id)

    if not item:
        return redirect('/menu')

    cart = session.get('cart', [])

    found = False

    for cart_item in cart:

        if cart_item['item_id'] == item_id:

            cart_item['quantity'] += 1

            found = True

            break

    if not found:

        cart.append({
            'item_id': item['item_id'],
            'name': item['name'],
            'price': float(item['price']),
            'quantity': 1,
            'image': item['image']
        })

    session['cart'] = cart

    return redirect('/menu')

@app.context_processor
def cart_count():

    cart = session.get('cart', [])

    count = sum(
        item['quantity']
        for item in cart
    )

    return dict(cart_count=count)

@app.route('/cart/increase/<int:item_id>')
def increase_cart(item_id):

    cart = session.get('cart', [])

    for item in cart:

        if item['item_id'] == item_id:

            item['quantity'] += 1
            break

    session['cart'] = cart

    return redirect('/cart')

@app.route('/cart/decrease/<int:item_id>')
def decrease_cart(item_id):

    cart = session.get('cart', [])

    for item in cart:

        if item['item_id'] == item_id:

            item['quantity'] -= 1

            if item['quantity'] <= 0:
                cart.remove(item)

            break

    session['cart'] = cart

    return redirect('/cart')

@app.route('/cart/remove/<int:item_id>')
def remove_cart(item_id):

    cart = session.get('cart', [])

    cart = [
        item
        for item in cart
        if item['item_id'] != item_id
    ]

    session['cart'] = cart

    return redirect('/cart')

# Profile
@app.route('/profile')
def profile():

    if 'user_id' not in session:
        return redirect('/login')

    db = get_connection()

    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT *
        FROM users
        WHERE user_id = %s
    """, (
        session['user_id'],
    ))

    user = cursor.fetchone()

    cursor.close()
    db.close()

    return render_template(
        'profile.html',
        user=user,
        active_page='profile'
    )

@app.route(
    '/profile/update',
    methods=['POST']
)
def update_profile():

    if 'user_id' not in session:
        return redirect('/login')

    name = request.form['name']

    db = get_connection()
    cursor = db.cursor()

    cursor.execute("""
        UPDATE users
        SET name = %s
        WHERE user_id = %s
    """, (
        name,
        session['user_id']
    ))

    db.commit()

    cursor.close()
    db.close()

    session['name'] = name

    flash(
        'Profile updated successfully!',
        'success'
    )

    return redirect('/profile')

@app.route(
    '/profile/password',
    methods=['POST']
)
def change_password():

    if 'user_id' not in session:
        return redirect('/login')

    current_password = request.form['current_password']
    new_password = request.form['new_password']
    confirm_password = request.form['confirm_password']

    db = get_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT *
        FROM users
        WHERE user_id = %s
    """, (
        session['user_id'],
    ))

    user = cursor.fetchone()
    

    if not check_password_hash(
        user['password'],
        current_password
    ):

        cursor.close()
        db.close()

        flash(
            'Current password is incorrect.',
            'error'
        )

        return redirect('/profile')
    
    if new_password != confirm_password:

        cursor.close()
        db.close()

        flash(
            'Passwords do not match.',
            'error'
        )

        return redirect('/profile')

    hashed_password = generate_password_hash(
        new_password
    )

    cursor.execute("""
        UPDATE users
        SET password = %s
        WHERE user_id = %s
    """, (
        hashed_password,
        session['user_id']
    ))

    db.commit()

    cursor.close()
    db.close()

    flash(
        'Password updated successfully!',
        'success'
    )

    return redirect('/profile')

# Checkout

@app.route(
    '/checkout',
    methods=['GET', 'POST']
)
def checkout():

    if 'user_id' not in session:
        return redirect('/login')

    cart = session.get('cart', [])

    if not cart:
        return redirect('/cart')

    total = sum(
        item['price'] * item['quantity']
        for item in cart
    )

    if request.method == 'POST':

        # =========================
        # Check Inventory First
        # =========================

        problems = check_inventory_available(cart)

        if problems:

            for problem in problems:

                flash(

                    f"{problem['item_name']} only has "
                    f"{problem['available']} {problem['unit']} "
                    f"available but requires "
                    f"{problem['needed']} {problem['unit']}.",

                    "error"

                )

            return redirect('/cart')

        # =========================
        # Create Order
        # =========================

        try:

            order_id = create_order(
                session['user_id'],
                cart,
                total
            )

        except Exception as e:

            flash(
                str(e),
                "error"
            )

            return redirect('/cart')

        # =========================
        # Notify Admin
        # =========================

        socketio.emit(
            'new_order',
            {
                'order_id': order_id
            }
        )

        # =========================
        # Clear Cart
        # =========================

        session['cart'] = []

        return redirect(
            f'/payment/{order_id}'
        )

    return render_template(
        'checkout.html',
        total=total,
        active_page='checkout'
    )


@app.route('/order-success/<int:order_id>')
def order_success(order_id):

    return render_template(
        'order_success.html',
        order_id=order_id
    )

# Admin Page
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):

        if 'user_id' not in session:

            flash(
                'Please login first.',
                'error'
            )

            return redirect('/login')

        if session.get('role') != 'admin':

            flash(
                'Access denied.',
                'error'
            )

            return redirect('/')

        return f(*args, **kwargs)

    return decorated_function

UPLOAD_FOLDER = 'static/uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
os.makedirs(
    app.config['UPLOAD_FOLDER'],
    exist_ok=True
)

@app.route('/test-session')
def test_session():
    return str(dict(session))

# Admin Menu Management
@app.route('/admin/menu')
@admin_required
def admin_menu():
    stats = get_dashboard_stats()
    items = get_menu_items()

    return render_template(
        'admin/menu.html',
        items=items,
        active_page='menu',
        stats=stats
    )

# Add Menu Item
@app.route("/admin/menu/add", methods=["GET", "POST"])
@admin_required
def add_menu():

    stats = get_dashboard_stats()

    inventory_items = get_all_inventory_items()

    if request.method == "POST":

        name = request.form["name"]

        description = request.form["description"]

        price = request.form["price"]

        category = request.form["category"]

        image = request.files["image"]

        filename = image.filename

        image.save(
            os.path.join(
                app.config["UPLOAD_FOLDER"],
                filename
            )
        )

        image_path = f"/static/uploads/{filename}"

        # -----------------------
        # Save Menu Item
        # -----------------------

        item_id = add_menu_item(

            name,

            description,

            price,

            category,

            image_path

        )
        # -----------------------
        # Save Recipe
        # -----------------------

        inventory_ids = request.form.getlist("inventory_id[]")

        quantities = request.form.getlist("quantity_needed[]")

        save_menu_recipe(
            item_id,
            inventory_ids,
            quantities
        )

        flash(

            "Menu item created successfully!",

            "success"

        )

        return redirect("/admin/menu")

    return render_template(

        "admin/add_menu.html",

        stats=stats,

        inventory_items=inventory_items

    )

# Edit Menu Item
@app.route(
    '/admin/menu/edit/<int:item_id>',
    methods=['GET', 'POST']
)
@admin_required
def edit_menu(item_id):

    stats = get_dashboard_stats()

    item = get_menu_item(item_id)

    inventory_items = get_all_inventory(
        page=1,
        per_page=9999
    )

    recipe = get_menu_recipe(item_id)

    if request.method == 'POST':

        name = request.form['name']
        description = request.form['description']
        price = request.form['price']
        category = request.form['category']

        image_path = item['image']

        if 'image' in request.files:

            image = request.files['image']

            if image.filename != '':

                filename = image.filename

                image.save(
                    os.path.join(
                        app.config['UPLOAD_FOLDER'],
                        filename
                    )
                )

                image_path = f"/static/uploads/{filename}"

        # Update menu item
        update_menu_item(
            item_id,
            name,
            description,
            price,
            category,
            image_path
        )

        # ==========================
        # Save Recipe
        # ==========================

        inventory_ids = request.form.getlist(
            "inventory_id[]"
        )

        quantities = request.form.getlist(
            "quantity_needed[]"
        )

        save_menu_recipe(
            item_id,
            inventory_ids,
            quantities
        )

        return redirect('/admin/menu')

    return render_template(
        'admin/edit_menu.html',
        item=item,
        recipe=recipe,
        inventory_items=inventory_items,
        stats=stats
    )

# Delete Menu Item
@app.route(
    '/admin/menu/delete/<int:item_id>'
)
@admin_required
def remove_menu(item_id):
    delete_menu_item(item_id)
    return redirect('/admin/menu')

# ADMIN DASHBOARD
@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():

    stats = get_dashboard_stats()
    monthly_orders = get_monthly_orders()
    monthly_revenue = get_monthly_revenue()
    order_status = get_order_status_chart()
    low_stock_alerts = get_low_stock_alerts()
    recent_orders = get_recent_orders()
    recent_reservations = get_recent_reservations()
    dashboard_notifications = get_dashboard_notifications()
    expiring_items = get_expiring_items()
    notifications = get_notifications()

    return render_template(
        "admin/dashboard.html",
        stats=stats,
        monthly_orders=monthly_orders,
        monthly_revenue=monthly_revenue,
        order_status=order_status,
        low_stock_alerts=low_stock_alerts,
        recent_orders=recent_orders,
        recent_reservations=recent_reservations,
        dashboard_notifications=dashboard_notifications,
        notifications=notifications,
        expiring_items=expiring_items,
        active_page="dashboard"
    )

# Admin Orders Management
@app.route('/admin/orders')
@admin_required
def admin_orders():
    stats = get_dashboard_stats()
    orders = get_all_orders()

    return render_template(
        'admin/orders.html',
        orders=orders,
        stats=stats,
        active_page='orders'
    )

# Inventory Management
@app.route('/admin/inventory')
@admin_required
def admin_inventory():
    search = request.args.get("search", "")
    category = request.args.get("category", "")
    sort = request.args.get("sort", "name")
    page = request.args.get("page", 1, type=int)
    per_page = 10

    inventory = get_all_inventory(
        search,
        category,
        sort,
        page,
        per_page
    )

    categories = get_inventory_categories()

    stats = get_inventory_stats()

    total_items = get_inventory_count(
        search,
        category
    )

    total_pages = (
        total_items + per_page - 1
    ) // per_page

    # Progress bar calculation
    for item in inventory:

        max_stock = item["low_stock_threshold"] * 3

        if max_stock > 0:

            item["stock_percent"] = min(
                (item["quantity"] / max_stock) * 100,
                100
            )

        else:

            item["stock_percent"] = 0

    return render_template(
        "admin/inventory.html",
        inventory=inventory,
        categories=categories,
        stats=stats,
        page=page,
        total_pages=total_pages,
        search=search,
        category=category,
        sort=sort,
        active_page="inventory"
    )

@app.route(
    '/admin/inventory/add',
    methods=['GET', 'POST']
)
@admin_required
def add_inventory():

    if request.method == 'POST':

        add_inventory_item(
            request.form['item_name'],
            request.form['category'],
            int(request.form['quantity']),
            request.form['unit'],
            int(request.form['threshold']),
            request.form["expiration_date"],
            request.form["received_date"],
            session["user_id"]
        )

        flash(
            'Inventory item added successfully!',
            'success'
        )

        return redirect('/admin/inventory')

    return render_template(
        'admin/add_inventory.html',
        active_page='inventory'
    )

@app.route(
    '/admin/inventory/edit/<int:inventory_id>',
    methods=['GET', 'POST']
)
@admin_required
def edit_inventory(inventory_id):

    item = get_inventory_item(
        inventory_id
    )

    if not item:

        flash(
            "Inventory item not found.",
            "error"
        )

        return redirect(
            '/admin/inventory'
        )

    if request.method == 'POST':

        update_inventory_item(
            inventory_id,
            request.form['item_name'],
            request.form['category'],
            int(request.form['quantity']),
            request.form['unit'],
            int(request.form['threshold']),
            request.form["expiration_date"],
            request.form["received_date"],
            session["user_id"]
        )

        flash(
            "Inventory updated successfully!",
            "success"
        )

        return redirect(
            '/admin/inventory'
        )

    return render_template(
        'admin/edit_inventory.html',
        item=item,
        active_page='inventory'
    )

@app.route(
    '/admin/inventory/restock/<int:inventory_id>',
    methods=['GET', 'POST']
)
@admin_required
def restock_inventory_page(inventory_id):

    item = get_inventory_item(
        inventory_id
    )

    if not item:

        flash(
            "Inventory item not found.",
            "error"
        )

        return redirect(
            '/admin/inventory'
        )

    if request.method == 'POST':

        quantity = int(
            request.form['quantity']
        )

        restock_inventory(

            inventory_id,

            quantity,

            session["user_id"]

        )

        flash(
            "Inventory restocked successfully!",
            "success"
        )

        return redirect(
            '/admin/inventory'
        )

    return render_template(

        'admin/restock_inventory.html',

        item=item,

        active_page='inventory'

    )

@app.route(
    '/admin/inventory/delete/<int:inventory_id>',
    methods=['POST']
)
@admin_required
def delete_inventory(inventory_id):

    delete_inventory_item(

        inventory_id,

        session["user_id"]

    )

    flash(
        "Inventory item deleted successfully!",
        "success"
    )

    return redirect(
        '/admin/inventory'
    )

#Notifications
@app.route("/admin/notifications")
@admin_required
def admin_notifications():

    notifications = get_notifications()

    # --------------------------
    # Live Low Stock Alerts
    # --------------------------

    low_stock = get_low_stock_alerts()

    for item in low_stock:

        notifications.append({

            "title": "Low Stock",

            "message":
                f"{item['item_name']} only has "
                f"{item['quantity']} {item['unit']} remaining.",

            "type": "low_stock",

            "created_at": "Live Status"

        })

    # --------------------------
    # Live Out of Stock Alerts
    # --------------------------

    out_stock = get_out_of_stock_alerts()

    for item in out_stock:

        notifications.append({

            "title": "Out of Stock",

            "message":
                f"{item['item_name']} is OUT OF STOCK.",

            "type": "out_of_stock",

            "created_at": "Live Status"

        })

    # --------------------------
    # Live Expiration Alerts
    # --------------------------

    expiring = get_expiring_inventory()

    for item in expiring:

        notifications.append({

            "title": "Expiring Soon",

            "message":
                f"{item['item_name']} expires in "
                f"{item['days_left']} day(s).",

            "type": "expiration",

            "created_at": item["expiration_date"]

        })

    return render_template(

        "admin/notifications.html",

        notifications=notifications,

        active_page="notifications"

    )

#Inventory logs
@app.route('/admin/inventory/history')
@admin_required
def inventory_history():

    logs = get_inventory_logs()

    stats = get_inventory_log_stats()

    return render_template(

        'admin/inventory_history.html',

        logs=logs,

        stats=stats,

        active_page='inventory_history'

    )

# Update Order Status
@app.route(
    '/admin/orders/update/<int:order_id>',
    methods=['POST']
)
@admin_required
def admin_update_order(order_id):

    status = request.form['status']

    update_order_status(
        order_id,
        status
    )

    return redirect('/admin/orders')

# Admin Reservations Management
@app.route('/admin/reservations')
@admin_required
def admin_reservations():
    stats = get_dashboard_stats()
    reservations = get_all_reservations()

    return render_template(
        'admin/reservations.html',
        reservations=reservations,
        stats=stats,
        active_page='reservations'
    )


@app.route(
    '/admin/reservations/update/<int:reservation_id>',
    methods=['POST']
)
@admin_required
def update_reservation(reservation_id):

    status = request.form['status']

    update_reservation_status(
        reservation_id,
        status
    )

    return redirect('/admin/reservations')

# Admin Users Management
@app.route('/admin/users')
@admin_required
def admin_users():
    stats = get_dashboard_stats()
    users = get_all_users()

    return render_template(
        'admin/users.html',
        users=users,
        stats=stats,
        active_page='users'
    )


@app.route(
    '/admin/users/update/<int:user_id>',
    methods=['POST']
)
@admin_required
def admin_update_user(user_id):

    role = request.form['role']

    update_user_role(
        user_id,
        role
    )

    return redirect('/admin/users')


@app.route(
    '/admin/users/delete/<int:user_id>'
)
@admin_required
def admin_delete_user(user_id):

    delete_user(user_id)

    return redirect('/admin/users')

# Admin Payments Management
@app.route('/admin/payments')
@admin_required
def admin_payments():

    stats = get_dashboard_stats()
    payments = get_all_payments()
    payment_stats = get_payment_stats()

    return render_template(
        'admin/payments.html',
        payments=payments,
        stats=stats,
        payment_stats=payment_stats,
        active_page='payments'
    )

# Admin Invoice 
@app.route(
    '/admin/invoice/<int:order_id>'
)
@admin_required
def generate_invoice(order_id):

    order, items = get_receipt_data(
        order_id
    )

    buffer = io.BytesIO()

    pdf = canvas.Canvas(
        buffer
    )

    pdf.setTitle(
        f"Invoice_{order_id}"
    )

    logo_path = os.path.join(
        app.root_path,
        'static',
        'images',
        'logo.png'
    )

    pdf.drawImage(
        logo_path,
        50,
        700,
        width=80,
        height=80
    )

    pdf.setFont(
        "Helvetica-Bold",
        22
    )

    pdf.drawString(
        150,
        740,
        "INVOICE"
    )

    pdf.setFont(
        "Helvetica",
        10
    )

    pdf.drawString(
        150,
        720,
        f"Invoice No: INV-{order_id:06d}"
    )

    pdf.drawString(
        150,
        705,
        f"Order No: {order_id}"
    )

    pdf.drawString(
        50,
        660,
        f"Customer: {order['name']}"
    )

    pdf.drawString(
        50,
        640,
        f"Date: {order['order_date']}"
    )

    pdf.drawString(
        50,
        620,
        f"Order Status: {order['status'].upper()}"
    )

    pdf.drawString(
        50,
        600,
        f"Payment Status: {order['payment_status'].upper()}"
    )

    pdf.line(
        50,
        580,
        550,
        580
    )

    pdf.setFont(
        "Helvetica-Bold",
        11
    )

    pdf.drawString(
        50,
        570,
        "Description"
    )

    pdf.drawString(
        320,
        570,
        "Qty"
    )

    pdf.drawRightString(
        530,
        570,
        "Amount"
    )

    y = 545

    for item in items:

        pdf.drawString(
            50,
            y,
            item['name']
        )

        pdf.drawString(
            330,
            y,
            str(item['quantity'])
        )

        pdf.drawRightString(
            530,
            y,
            f"PHP {float(item['subtotal']):.2f}"
        )

        y -= 25
    
    total = float(
        order['total_amount']
    )

    vat_amount = (
        total * 0.12
    ) / 1.12

    subtotal = (
        total - vat_amount
    )

    pdf.line(
        300,
        y,
        550,
        y
    )

    y -= 30

    pdf.drawString(
        350,
        y,
        "Subtotal"
    )

    pdf.drawRightString(
        530,
        y,
        f"PHP {subtotal:.2f}"
    )

    y -= 20

    pdf.drawString(
        350,
        y,
        "VAT (12%)"
    )

    pdf.drawRightString(
        530,
        y,
        f"PHP {vat_amount:.2f}"
    )

    y -= 25

    pdf.setFont(
        "Helvetica-Bold",
        13
    )

    pdf.drawString(
        350,
        y,
        "TOTAL"
    )

    pdf.drawRightString(
        530,
        y,
        f"PHP {total:.2f}"
    )

    y -= 50

    pdf.setFont(
        "Helvetica-Bold",
        12
    )

    pdf.drawString(
        50,
        y,
        f"Status: {order['payment_status'].upper()}"
    )

    pdf.drawCentredString(
        300,
        60,
        "TastePoint Restaurant"
    )

    pdf.drawCentredString(
        300,
        45,
        "Official Sales Invoice"
    )

    pdf.save()

    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name=
            f"invoice_{order_id}.pdf",
        mimetype='application/pdf'
    )

# Download Previous Receipts

@app.route('/my-receipts')
@login_required
def my_receipts():

    db = get_connection()

    cursor = db.cursor(
        dictionary=True
    )

    cursor.execute("""
        SELECT
            order_id,
            total_amount,
            order_date,
            status,
            payment_status
        FROM orders
        WHERE user_id = %s
        ORDER BY order_date DESC
    """, (
        session['user_id'],
    ))

    orders = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        'my_receipts.html',
        orders=orders
    )


# Home Page
@app.route('/')
def home():
    return render_template('index.html', active_page='home')

# Login Page
@app.route(
'/login',
methods=['GET', 'POST']
)
def login():

    if request.method == 'POST':

        email = request.form['email']
        password = request.form['password']

        user = login_user(
            email,
            password
        )

        if user:

            session['user_id'] = user['user_id']
            session['name'] = user['name']
            session['role'] = user['role']

            if user['role'] == 'admin':

                return redirect(
                    '/admin/dashboard'
                )
            
            elif user['role'] == 'staff':

                return redirect(
                    '/kitchen'
                )

            return redirect('/')

        return render_template(
            'login.html',
            error='Invalid credentials'
        )

    return render_template(
        'login.html',
        active_page='login'
    )

# Logout Page
@app.route('/logout')
def logout():

    session.clear()

    return redirect('/login')

# Register Page
@app.route(
    '/register',
    methods=['GET', 'POST']
)
def register():

    if request.method == 'POST':

        name = request.form['name']
        email = request.form['email']
        password = request.form['password']

        success = register_user(
            name,
            email,
            password
        )

        if not success:

            return render_template(
                'register.html',
                error='Email already exists'
            )

        return redirect('/login')

    return render_template(
        'register.html'
    )

# Menu Page
@app.route('/home')
def home_page():
    return render_template("index.html")

@app.route('/menu')
def menu():

    items = get_menu_items()

    return render_template(
        "menu.html",
        items=items,
        active_page="menu"
    )


# Reservation Page
@app.route(
    '/reservation',
    methods=['GET', 'POST']
)
def reservation():

    if 'user_id' not in session:
        return redirect('/login')

    if request.method == 'POST':

        create_reservation(
            session['user_id'],
            request.form['table_number'],
            request.form['reservation_date'],
            request.form['guests']
        )

        return redirect(
            '/reservation-success'
        )

    return render_template(
        'reservation.html',
        active_page='reservation'
    )

@app.route('/reservation-success')
def reservation_success():

    return render_template(
        'reservation_success.html'
    )

@app.route('/my-reservations')
def my_reservations():

    if 'user_id' not in session:
        return redirect('/login')

    reservations = get_user_reservations(
        session['user_id']
    )

    if not reservations:
        return redirect('/reservation')

    return render_template(
        'my_reservations.html',
        reservations=reservations,
        active_page='my_reservations'
    )

@app.context_processor
def reservation_count():

    if 'user_id' not in session:
        return dict(has_reservations=False)

    db = get_connection()
    cursor = db.cursor()

    cursor.execute("""
        SELECT COUNT(*)
        FROM reservations
        WHERE user_id = %s
    """, (session['user_id'],))

    count = cursor.fetchone()[0]

    cursor.close()
    db.close()

    return dict(
        has_reservations=count > 0
    )

# Orders Page
@app.route('/orders')
def orders():

    if 'user_id' not in session:

        return redirect('/login')

    orders = get_user_orders(
        session['user_id']
    )

    return render_template(
        'orders.html',
        orders=orders,
        active_page='orders'
    )

# Dashboard
@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')

# Kitchen Dashboard
@app.route('/kitchen')
@staff_required
def kitchen_dashboard():

    db = get_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            orders.order_id,
            users.name,
            orders.total_amount,
            orders.order_date,
            orders.status
        FROM orders
        JOIN users
        ON orders.user_id = users.user_id
        WHERE orders.status != 'completed'
        ORDER BY orders.order_date ASC
    """)

    orders = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        'kitchen/dashboard.html',
        orders=orders,
        active_page='kitchen'
    )

@app.route(
    '/kitchen/update/<int:order_id>',
    methods=['POST']
)
@staff_required
def kitchen_update(order_id):

    status = request.form["status"]

    update_order_status(
        order_id,
        status
    )

    return redirect("/kitchen")

#Waiter
@app.route('/waiter')
@staff_required
def waiter_dashboard():

    db = get_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            orders.order_id,
            users.name,
            orders.total_amount,
            orders.order_date,
            orders.status
        FROM orders
        JOIN users
        ON orders.user_id = users.user_id
        WHERE orders.status = 'ready'
        ORDER BY orders.order_date ASC
    """)

    orders = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        'waiter/dashboard.html',
        orders=orders,
        active_page='waiter'
    )

@app.route(
    '/waiter/complete/<int:order_id>',
    methods=['POST']
)
@staff_required
def waiter_complete(order_id):

    update_order_status(
        order_id,
        "completed"
    )

    flash(
        "Order served successfully.",
        "success"
    )

    return redirect("/waiter")

#Reciept
@app.route('/receipt/<int:order_id>')
def generate_receipt(order_id):

    order, items = get_receipt_data(
        order_id
    )

    buffer = io.BytesIO()

    pdf = canvas.Canvas(buffer)

    pdf.setTitle(
        f"Receipt_{order_id}"
    )

    logo_path = os.path.join(
        app.root_path,
        'static',
        'images',
        'logo.png'
    )

    pdf.drawImage(
        logo_path,
        240,
        720,
        width=120,
        height=120,
        preserveAspectRatio=True,
        mask='auto'
    )

    pdf.setFont(
        "Helvetica-Bold",
        20
    )

    pdf.drawCentredString(
        300,
        690,
        "TastePoint Restaurant"
    )

    pdf.setFont(
        "Helvetica",
        10
    )

    pdf.drawCentredString(
        300,
        675,
        "Good Food, Great Moments"
    )

    pdf.line(
        50,
        650,
        550,
        650
    )

    pdf.setFont(
        "Helvetica-Bold",
        14
    )

    pdf.drawString(
        50,
        620,
        f"Receipt #{order['order_id']}"
    )

    pdf.setFont(
        "Helvetica",
        11
    )

    pdf.drawString(
        50,
        600,
        f"Customer: {order['name']}"
    )

    pdf.drawString(
        50,
        580,
        f"Payment: {order['payment_method']}"
    )

    pdf.drawString(
        50,
        560,
        f"Date: {order['order_date']}"
    )

    pdf.line(
        50,
        535,
        550,
        535
    )

    pdf.setFont(
        "Helvetica-Bold",
        12
    )

    pdf.drawString(
        50,
        510,
        "Item"
    )

    pdf.drawString(
        300,
        510,
        "Qty"
    )

    pdf.drawRightString(
        530,
        510,
        "Amount"
    )

    y = 485

    pdf.setFont(
        "Helvetica",
        11
    )

    for item in items:

        subtotal = float(
            item['subtotal']
        )

        pdf.drawString(
            50,
            y,
            item['name']
        )

        pdf.drawString(
            310,
            y,
            str(item['quantity'])
        )

        pdf.drawRightString(
            530,
            y,
            f"PHP {subtotal:.2f}"
        )

        y -= 25

        pdf.line(
            50,
            y,
            550,
            y
        )

        y -= 30

        total = float(
        order['total_amount']
        )

        vat_rate = 0.12

        vat_amount = (
        total * vat_rate
        ) / (1 + vat_rate)

        subtotal = total - vat_amount

        pdf.setFont(
            "Helvetica-Bold",
            14
        )

        pdf.drawString(
            50,
            y,
            "PAYMENT SUMMARY"
        )

        y -= 25

        pdf.setFont(
            "Helvetica",
            11
        )

        pdf.drawString(
            50,
            y,
            "Subtotal"
        )

        pdf.drawRightString(
            530,
            y,
            f"PHP {subtotal:.2f}"
        )

        y -= 20

        pdf.drawString(
            50,
            y,
            "VAT (12%)"
        )

        pdf.drawRightString(
            530,
            y,
            f"PHP {vat_amount:.2f}"
        )

        y -= 25

        pdf.line(
            50,
            y,
            550,
            y
        )

        y -= 25

        pdf.setFont(
            "Helvetica-Bold",
            14
        )

        pdf.drawString(
            50,
            y,
            "TOTAL"
        )

        pdf.drawRightString(
            530,
            y,
            f"PHP {total:.2f}"
        )

        y -= 35

        pdf.setFont(
            "Helvetica",
            10
        )

        pdf.drawString(
            50,
            y,
            "VAT Included in Total Amount"
        )

        y -= 50

        pdf.setFont(
            "Helvetica-Bold",
            13
        )

        pdf.drawCentredString(
            300,
            y,
            "Thank You For Dining With Us!"
        )

        y -= 20

        pdf.setFont(
            "Helvetica",
            10
        )

        pdf.drawCentredString(
            300,
            y,
            "Please keep this receipt for your records."
        )

        y -= 15

        pdf.drawCentredString(
            300,
            y,
            "This serves as your official proof of payment."
        )

        pdf.save()

        buffer.seek(0)

        return send_file(
            buffer,
            as_attachment=True,
            download_name=
                f"receipt_{order_id}.pdf",
            mimetype='application/pdf'
        )


if __name__ == '__main__':
    socketio.run(
        app,
        debug=True
    )