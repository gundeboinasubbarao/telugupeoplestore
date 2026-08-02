from flask import Flask, render_template, redirect, request, url_for, session, jsonify, g
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import sqlite3
import os

import traceback

from db_helper import get_db, init_db, get_db_status

app = Flask(__name__)

@app.errorhandler(500)
def handle_500_error(e):
    original_error = getattr(e, 'original_exception', e)
    tb_str = "".join(traceback.format_exception(type(original_error), original_error, original_error.__traceback__))
    print(f"[INTERNAL SERVER ERROR 500]\n{tb_str}")
    return f"""
    <html>
        <head><title>500 Internal Server Error Diagnostic</title></head>
        <body style="font-family: monospace; padding: 20px; background: #1e1e1e; color: #ff6b6b;">
            <h2>⚠️ Internal Server Error (Diagnostic Traceback)</h2>
            <pre style="background: #2d2d2d; color: #f8f8f2; padding: 15px; border-radius: 5px; overflow-x: auto;">{tb_str}</pre>
            <p><a href="/check-db" style="color: #4ec9b0;">Check Database Connection (/check-db)</a></p>
        </body>
    </html>
    """, 500

# Lazy database initialization helper

_db_initialized = False

def ensure_db_initialized():
    global _db_initialized
    if not _db_initialized:
        try:
            init_db()
            _db_initialized = True
        except Exception as e:
            print(f"Lazy database initialization error: {e}")


@app.route("/check-db")
@app.route("/check_db")
def check_db():
    status = get_db_status()
    return jsonify(status)

@app.route("/init-db")
@app.route("/init_db")
def trigger_init_db():
    try:
        init_db()
        return jsonify({"status": "success", "message": "Database init_db triggered successfully!"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})



@app.teardown_appcontext
def close_db_connection(exception=None):
    db_conn = getattr(g, 'db_conn', None)
    if db_conn is not None:
        try:
            db_conn.close()
        except Exception:
            pass
        g.db_conn = None


# NOTE: move this to an environment variable before deploying anywhere public

# e.g. app.secret_key = os.environ.get("SECRET_KEY", "dev-only-fallback")
app.secret_key = "telugupeoplestore123"
app.config["UPLOAD_FOLDER"] = "static/images"
app.config["BANNER_FOLDER"] = "static/banners"
app.config["VIDEO_FOLDER"] = "static/videos"

ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}
ALLOWED_VIDEO_EXTENSIONS = {"mp4", "webm", "ogg"}

# Same credentials as before, just pulled out so they're easy to change/move to env vars later
ADMIN_USERNAME = "just_6655"
ADMIN_PASSWORD = "subbarao970"


def allowed_image(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_IMAGE_EXTENSIONS


def allowed_video(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_VIDEO_EXTENSIONS



def login_required(f):
    """Require a logged-in customer."""
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper


def admin_required(f):
    """Require admin authentication for administrative endpoints."""
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get("is_admin"):
            return redirect(url_for("admin"))
        return f(*args, **kwargs)
    return wrapper



def get_settings():
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT key, value FROM settings")
        rows = cursor.fetchall()
        conn.close()
        return {row["key"]: row["value"] for row in rows}
    except Exception as e:
        print(f"[SETTINGS ERROR] {e}")
        return {}



@app.context_processor
def inject_global_settings():
    settings = get_settings()

    unseen_orders_count = 0
    unseen_returns_count = 0
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM orders WHERE is_seen = 0")
        unseen_orders_count = cursor.fetchone()[0] or 0

        cursor.execute("SELECT COUNT(*) FROM returns WHERE is_seen = 0")
        unseen_returns_count = cursor.fetchone()[0] or 0
        conn.close()
    except Exception:
        pass

    return dict(
        cc_phone=settings.get("customercare_phone", "+91 98765 43210"),
        cc_whatsapp=settings.get("customercare_whatsapp", "+91 98765 43210"),
        cc_email=settings.get("customercare_email", "support@telugupeoplestore.com"),
        cc_timing=settings.get("customercare_timing", "9:00 AM - 9:00 PM (Mon-Sat)"),
        cc_address=settings.get("customercare_address", "Vijayawada, Andhra Pradesh - 520001"),
        upi_id=settings.get("upi_id", "telugupeoplestore@upi"),
        upi_name=settings.get("upi_name", "Telugu People Store"),
        upi_qr_image=settings.get("upi_qr_image", "upi_qr_default.png"),
        unseen_orders_count=unseen_orders_count,
        unseen_returns_count=unseen_returns_count
    )


@app.route("/")
def home():

    conn = get_db()
    cursor = conn.cursor()

    search = request.args.get("search")
    category = request.args.get("category")

    # Search / Category Filter Products
    if search:
        cursor.execute(
            "SELECT * FROM products WHERE name LIKE ?",
            ('%' + search + '%',)
        )
    elif category:
        cursor.execute(
            "SELECT * FROM products WHERE category = ?",
            (category,)
        )
    else:
        cursor.execute("SELECT * FROM products")

    products = cursor.fetchall()

    # Load banners
    cursor.execute("SELECT * FROM banners")
    banners = cursor.fetchall()

    # Load categories
    cursor.execute("SELECT * FROM categories")
    categories = cursor.fetchall()

    # Load home video setting
    cursor.execute("SELECT value FROM settings WHERE key='home_video'")
    video_row = cursor.fetchone()
    home_video = video_row["value"] if video_row else "video.mp4"

    # Load deals
    cursor.execute("SELECT * FROM deals")
    deals = cursor.fetchall()

    # Cart Count (scoped to the logged-in user)
    cart_count = 0

    if "user_id" in session:
        cursor.execute(
            "SELECT SUM(quantity) FROM cart WHERE user_id=?",
            (session["user_id"],)
        )
        result = cursor.fetchone()
        if result and result[0]:
            cart_count = result[0]

    conn.close()

    return render_template(
        "index.html",
        products=products,
        banners=banners,
        categories=categories,
        home_video=home_video,
        deals=deals,
        selected_category=category,
        cart_count=cart_count,
        username=session.get("user_name")
    )



@app.route("/product/<int:id>")
def product(id):

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM products WHERE id=?", (id,))
    product = cursor.fetchone()

    if not product:
        conn.close()
        return redirect("/")

    # Fetch reviews
    cursor.execute("SELECT * FROM product_reviews WHERE product_id=? ORDER BY id DESC", (id,))
    reviews = cursor.fetchall()

    if reviews:
        avg_rating = round(sum(r["rating"] for r in reviews) / len(reviews), 1)
    else:
        avg_rating = 5.0

    # Fetch related products
    cursor.execute(
        "SELECT * FROM products WHERE category=? AND id != ? LIMIT 4",
        (product["category"], id)
    )
    related_products = cursor.fetchall()

    cart_count = 0
    if "user_id" in session:
        cursor.execute("SELECT SUM(quantity) FROM cart WHERE user_id=?", (session["user_id"],))
        res = cursor.fetchone()
        if res and res[0]:
            cart_count = res[0]

    return_success = request.args.get("return_success")
    review_success = request.args.get("review_success")

    conn.close()

    return render_template(
        "product.html",
        product=product,
        reviews=reviews,
        avg_rating=avg_rating,
        review_count=len(reviews),
        related_products=related_products,
        cart_count=cart_count,
        return_success=return_success,
        review_success=review_success,
        username=session.get("user_name")
    )


@app.route("/add_review/<int:product_id>", methods=["POST"])
def add_review(product_id):
    user_name = request.form.get("user_name", "").strip() or session.get("user_name", "Customer")
    rating = int(request.form.get("rating", 5))
    comment = request.form.get("comment", "").strip()

    if comment:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO product_reviews (product_id, user_name, rating, comment) VALUES (?, ?, ?, ?)",
            (product_id, user_name, rating, comment)
        )
        conn.commit()
        conn.close()

    return redirect(url_for("product", id=product_id, review_success=1))


@app.route("/request_return/<int:product_id>", methods=["POST"])
@login_required
def request_return(product_id):
    customer_name = session.get("user_name", "Customer")
    user_id = session.get("user_id")
    order_id = request.form.get("order_id")
    phone = request.form.get("phone", "").strip()
    reason = request.form.get("reason", "").strip()

    if reason:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO returns (product_id, order_id, user_id, customer_name, phone, reason, status) VALUES (?, ?, ?, ?, ?, ?, 'Pending')",
            (product_id, order_id, user_id, customer_name, phone, reason)
        )
        conn.commit()
        conn.close()

    referrer = request.referrer or ""
    if "my_orders" in referrer or order_id:
        return redirect(url_for("my_orders", return_success=1))
    return redirect(url_for("product", id=product_id, return_success=1))



@app.route("/add_to_cart/<int:product_id>")
@login_required
def add_to_cart(product_id):

    user_id = session["user_id"]

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT quantity
    FROM cart
    WHERE product_id=? AND user_id=?
    """, (product_id, user_id))

    item = cursor.fetchone()

    if item:
        cursor.execute("""
        UPDATE cart
        SET quantity = quantity + 1
        WHERE product_id=? AND user_id=?
        """, (product_id, user_id))
    else:
        cursor.execute("""
        INSERT INTO cart(product_id, quantity, user_id)
        VALUES(?, ?, ?)
        """, (product_id, 1, user_id))

    conn.commit()
    conn.close()

    return redirect(request.referrer or url_for("home"))


@app.route("/buy_now/<int:product_id>")
@login_required
def buy_now(product_id):
    # Previously this ignored login/user_id entirely and wrote to a
    # shared, unscoped cart row. Now it behaves like add_to_cart, scoped
    # to the current user, then sends them straight to checkout.
    user_id = session["user_id"]

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT quantity FROM cart WHERE product_id=? AND user_id=?",
        (product_id, user_id)
    )
    item = cursor.fetchone()

    if item:
        cursor.execute(
            "UPDATE cart SET quantity = quantity + 1 WHERE product_id=? AND user_id=?",
            (product_id, user_id)
        )
    else:
        cursor.execute(
            "INSERT INTO cart(product_id, quantity, user_id) VALUES(?, 1, ?)",
            (product_id, user_id)
        )

    conn.commit()
    conn.close()

    return redirect("/checkout")


@app.route("/cart")
@login_required
def cart():
    user_id = session["user_id"]

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT
        products.id,
        products.name,
        products.price,
        products.delivery_charge,
        products.image,
        products.category,
        cart.quantity
    FROM cart
    JOIN products ON cart.product_id = products.id
    WHERE cart.user_id = ?
    """, (user_id,))

    cart_items = cursor.fetchall()

    category_totals = {}
    subtotal = 0
    del_charges = []

    for item in cart_items:
        item_subtotal = item["price"] * item["quantity"]
        subtotal += item_subtotal
        cat = item["category"] or "General"
        category_totals[cat] = category_totals.get(cat, 0) + item_subtotal
        if item["delivery_charge"]:
            del_charges.append(item["delivery_charge"])

    cursor.execute("SELECT name, min_order_amount FROM categories")
    cat_rows = cursor.fetchall()
    cat_min_map = {row["name"]: (row["min_order_amount"] or 0) for row in cat_rows}

    warnings = []
    can_checkout = True

    for cat_name, cat_subtotal in category_totals.items():
        min_amt = cat_min_map.get(cat_name, 0)
        if min_amt > 0 and cat_subtotal < min_amt:
            can_checkout = False
            needed = min_amt - cat_subtotal
            warnings.append({
                "category": cat_name,
                "min_amount": min_amt,
                "current_subtotal": cat_subtotal,
                "needed": needed,
                "message": f"'{cat_name}' category items subtotal is ₹{cat_subtotal}. Minimum required for '{cat_name}' is ₹{min_amt}. Please add ₹{needed} more worth of '{cat_name}' items to checkout."
            })

    if del_charges:
        delivery = max(del_charges)
    else:
        delivery = 0 if subtotal >= 500 or subtotal == 0 else 40

    grand_total = subtotal + delivery

    conn.close()

    return render_template(
        "cart.html",
        cart_items=cart_items,
        category_totals=category_totals,
        subtotal=subtotal,
        delivery=delivery,
        grand_total=grand_total,
        warnings=warnings,
        can_checkout=can_checkout
    )


@app.route("/products")
def products():
    return redirect(url_for("categories_page"))


@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        conn = get_db()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM users WHERE email=?", (email,))
        user = cursor.fetchone()

        # Passwords check (hashed or plaintext fallback for existing users)
        password_correct = False
        if user:
            try:
                if check_password_hash(user["password"], password):
                    password_correct = True
            except Exception:
                pass
            
            if not password_correct and user["password"] == password:
                password_correct = True
                cursor.execute(
                    "UPDATE users SET password=? WHERE id=?",
                    (generate_password_hash(password), user["id"])
                )
                conn.commit()

        if user and password_correct:
            # Ensure user is marked approved so anyone can log in seamlessly
            if not user["is_approved"]:
                cursor.execute("UPDATE users SET is_approved=1 WHERE id=?", (user["id"],))
                conn.commit()

            conn.close()

            session["user_id"] = user["id"]
            session["user_name"] = user["fullname"]
            session["user_email"] = user["email"]

            return redirect("/")

        else:
            conn.close()
            return render_template(
                "customer_login.html",
                error="Invalid Email or Password!"
            )

    return render_template("customer_login.html", registered=request.args.get("registered"))


@app.route("/admin", methods=["GET", "POST"])
def admin():
    if session.get("is_admin"):
        return redirect("/dashboard")

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session["is_admin"] = True
            return redirect("/dashboard")
        else:
            return render_template(
                "admin_login.html",
                error="Invalid Admin Username or Password!"
            )

    return render_template("admin_login.html")


@app.route("/admin_logout")
def admin_logout():
    session.pop("is_admin", None)
    return redirect("/admin")


@app.route("/dashboard")
@admin_required
def dashboard():

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM products")
    total_products = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM orders")
    total_orders = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM users")
    total_users = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM returns")
    total_returns = cursor.fetchone()[0]

    conn.close()

    return render_template(
        "dashboard.html",
        total_products=total_products,
        total_orders=total_orders,
        total_users=total_users,
        total_returns=total_returns
    )


@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        fullname = request.form.get("fullname", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")

        if not fullname or not email or not password:
            return render_template(
                "register.html",
                error="Please fill in all required fields (Name, Email, Password)."
            )

        conn = get_db()
        cursor = conn.cursor()

        try:
            # Passwords are hashed before storage.
            hashed = generate_password_hash(password)

            # set is_approved = 1 so every user can log in without needing admin permission
            cursor.execute("""
            INSERT INTO users(fullname, email, phone, password, is_approved)
            VALUES (?, ?, ?, ?, 1)
            """, (fullname, email, phone, hashed))

            conn.commit()
            
            # Retrieve newly created user to log in automatically
            user_id = cursor.lastrowid
            session["user_id"] = user_id
            session["user_name"] = fullname
            session["user_email"] = email

            return redirect("/")

        except sqlite3.IntegrityError:
            return render_template(
                "register.html",
                error="Email address is already registered! Please log in instead."
            )
        except Exception as e:
            return render_template(
                "register.html",
                error=f"Registration error: {str(e)}"
            )

        finally:
            conn.close()

    return render_template("register.html")


@app.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    user_id = session["user_id"]
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT cart.product_id, cart.quantity, products.price, products.delivery_charge, products.category, products.name, products.image
    FROM cart
    JOIN products ON cart.product_id = products.id
    WHERE cart.user_id = ?
    """, (user_id,))

    cart_items = cursor.fetchall()

    if not cart_items:
        conn.close()
        return redirect("/cart")

    category_totals = {}
    subtotal = 0
    del_charges = []
    for item in cart_items:
        item_total = item["price"] * item["quantity"]
        subtotal += item_total
        cat = item["category"] or "General"
        category_totals[cat] = category_totals.get(cat, 0) + item_total
        if item["delivery_charge"]:
            del_charges.append(item["delivery_charge"])

    cursor.execute("SELECT name, min_order_amount FROM categories")
    cat_rows = cursor.fetchall()
    cat_min_map = {row["name"]: (row["min_order_amount"] or 0) for row in cat_rows}

    for cat_name, cat_subtotal in category_totals.items():
        min_amt = cat_min_map.get(cat_name, 0)
        if min_amt > 0 and cat_subtotal < min_amt:
            conn.close()
            return redirect("/cart")

    if del_charges:
        delivery = max(del_charges)
    else:
        delivery = 0 if subtotal >= 500 or subtotal == 0 else 40

    grand_total = subtotal + delivery

    if request.method == "POST":
        name = request.form["name"].strip()
        phone = request.form["phone"].strip()
        address = request.form["address"].strip()
        transaction_id = request.form.get("transaction_id", "").strip()

        payment_proof_filename = None
        if "payment_proof" not in request.files or request.files["payment_proof"].filename == "":
            conn.close()
            return render_template(
                "checkout.html",
                cart_items=cart_items,
                subtotal=subtotal,
                delivery=delivery,
                grand_total=grand_total,
                error="📷 UPI Payment Screenshot proof is required! Please upload your payment screenshot before submitting your order."
            )

        proof_file = request.files["payment_proof"]
        if proof_file and allowed_image(proof_file.filename):
            filename = secure_filename(proof_file.filename)
            proof_file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
            payment_proof_filename = filename
        else:
            conn.close()
            return render_template(
                "checkout.html",
                cart_items=cart_items,
                subtotal=subtotal,
                delivery=delivery,
                grand_total=grand_total,
                error="Invalid image format for payment screenshot! Please upload a valid image file."
            )

        cursor.execute("""
        INSERT INTO orders(customer_name, phone, address, user_id, payment_status, payment_method, transaction_id, payment_proof)
        VALUES (?, ?, ?, ?, 'Pending Verification', 'UPI', ?, ?)
        """, (name, phone, address, user_id, transaction_id, payment_proof_filename))

        order_id = cursor.lastrowid

        for row in cart_items:
            cursor.execute("""
            INSERT INTO order_items(order_id, product_id, quantity, price)
            VALUES (?, ?, ?, ?)
            """, (order_id, row["product_id"], row["quantity"], row["price"]))

        cursor.execute("DELETE FROM cart WHERE user_id=?", (user_id,))

        conn.commit()
        conn.close()

        return render_template(
            "order_success.html",
            order_id=order_id,
            grand_total=grand_total,
            customer_name=name,
            transaction_id=transaction_id
        )

    settings = get_settings()
    conn.close()

    return render_template(
        "checkout.html",
        cart_items=cart_items,
        subtotal=subtotal,
        delivery=delivery,
        grand_total=grand_total,
        upi_id=settings.get("upi_id", "telugupeoplestore@upi"),
        upi_name=settings.get("upi_name", "Telugu People Store"),
        upi_qr_image=settings.get("upi_qr_image", "upi_qr_default.png")
    )


@app.route("/increase/<int:id>")
@login_required
def increase(id):

    conn = get_db()
    cursor = conn.cursor()

    # Scoped to the current user now -- previously any visitor could bump
    # any other customer's cart quantities.
    cursor.execute("""
    UPDATE cart
    SET quantity = quantity + 1
    WHERE product_id=? AND user_id=?
    """, (id, session["user_id"]))

    conn.commit()
    conn.close()

    return redirect("/cart")


@app.route("/decrease/<int:id>")
@login_required
def decrease(id):

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
    UPDATE cart
    SET quantity = quantity - 1
    WHERE product_id=? AND user_id=? AND quantity > 1
    """, (id, session["user_id"]))

    conn.commit()
    conn.close()

    return redirect("/cart")


@app.route("/remove/<int:id>")
@login_required
def remove(id):

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
    DELETE FROM cart
    WHERE product_id=? AND user_id=?
    """, (id, session["user_id"]))

    conn.commit()
    conn.close()

    return redirect("/cart")


@app.route("/account")
@login_required
def account():
    conn = get_db()
    cursor = conn.cursor()

    user_id = session["user_id"]
    cursor.execute("SELECT * FROM users WHERE id=?", (user_id,))
    user = cursor.fetchone()

    cursor.execute("SELECT COUNT(*) FROM orders WHERE user_id=?", (user_id,))
    orders_count = cursor.fetchone()[0]

    cart_count = 0
    cursor.execute("SELECT SUM(quantity) FROM cart WHERE user_id=?", (user_id,))
    res = cursor.fetchone()
    if res and res[0]:
        cart_count = res[0]

    msg_sent = request.args.get("msg_sent")

    conn.close()

    return render_template(
        "account.html",
        user=user,
        username=session["user_name"],
        orders_count=orders_count,
        cart_count=cart_count,
        msg_sent=msg_sent
    )


@app.route("/send_message", methods=["POST"])
def send_message():
    name = request.form.get("name", "").strip() or session.get("user_name", "Customer")
    email = request.form.get("email", "").strip() or session.get("user_email", "")
    phone = request.form.get("phone", "").strip()
    message = request.form.get("message", "").strip()
    user_id = session.get("user_id")

    if message:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO messages (user_id, name, email, phone, message) VALUES (?, ?, ?, ?, ?)",
            (user_id, name, email, phone, message)
        )
        conn.commit()
        conn.close()

    referrer = request.referrer or "/"
    if "account" in referrer:
        return redirect(url_for("account", msg_sent=1))
    return redirect(url_for("home", msg_sent=1))



@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


@app.route("/add_product", methods=["GET", "POST"])
@admin_required
def add_product():
    conn = get_db()
    cursor = conn.cursor()

    if request.method == "POST":
        name = request.form["name"].strip()
        price = int(request.form["price"].strip())
        orig_price_input = request.form.get("original_price", "").strip()
        original_price = int(orig_price_input) if orig_price_input else (price + 50)
        is_offer = 1 if request.form.get("is_offer") else 0
        category = request.form.get("category", "")
        description = request.form.get("description", "").strip()

        images = {}
        for img_key in ["image", "image2", "image3", "image4"]:
            img_file = request.files.get(img_key)
            if img_file and img_file.filename != "" and allowed_image(img_file.filename):
                filename = secure_filename(img_file.filename)
                img_file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
                images[img_key] = filename
            else:
                images[img_key] = None

        if not images["image"]:
            cursor.execute("SELECT * FROM categories")
            categories = cursor.fetchall()
            conn.close()
            return render_template(
                "add_product.html",
                error="Please upload a valid primary product image file (png, jpg, jpeg, gif, webp).",
                categories=categories,
                selected_category=category
            )

        delivery_charge = int(request.form.get("delivery_charge", 0) or 0)

        cursor.execute("""
        INSERT INTO products(name, price, original_price, is_offer, delivery_charge, image, image2, image3, image4, description, category)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (name, price, original_price, is_offer, delivery_charge, images["image"], images["image2"], images["image3"], images["image4"], description, category))

        conn.commit()
        conn.close()

        return redirect("/manage_products")

    selected_category = request.args.get("category", "")
    cursor.execute("SELECT * FROM categories")
    categories = cursor.fetchall()
    conn.close()

    return render_template("add_product.html", categories=categories, selected_category=selected_category)


# ================= Category Management =================
@app.route("/manage_categories", methods=["GET", "POST"])
@admin_required
def manage_categories():
    conn = get_db()
    cursor = conn.cursor()

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        icon = request.form.get("icon", "🛍️").strip() or "🛍️"
        min_order_amount = int(request.form.get("min_order_amount", 0) or 0)

        if name:
            try:
                cursor.execute(
                    "INSERT INTO categories (name, icon, min_order_amount) VALUES (?, ?, ?)",
                    (name, icon, min_order_amount)
                )
                conn.commit()
            except sqlite3.IntegrityError:
                cursor.execute("""
                SELECT categories.id, categories.name, categories.icon, categories.min_order_amount, COUNT(products.id) as product_count
                FROM categories
                LEFT JOIN products ON categories.name = products.category
                GROUP BY categories.id
                """)
                categories = cursor.fetchall()
                conn.close()
                return render_template("manage_categories.html", error="Category already exists!", categories=categories)

        conn.close()
        return redirect(url_for("manage_categories"))

    cursor.execute("""
    SELECT categories.id, categories.name, categories.icon, categories.min_order_amount, COUNT(products.id) as product_count
    FROM categories
    LEFT JOIN products ON categories.name = products.category
    GROUP BY categories.id
    """)
    categories = cursor.fetchall()
    conn.close()
    return render_template("manage_categories.html", categories=categories)


@app.route("/update_category_min_order/<int:id>", methods=["POST"])
@admin_required
def update_category_min_order(id):
    min_order_amount = int(request.form.get("min_order_amount", 0) or 0)
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE categories SET min_order_amount=? WHERE id=?", (min_order_amount, id))
    conn.commit()
    conn.close()
    return redirect(url_for("manage_categories"))


@app.route("/delete_category/<int:id>")
@admin_required
def delete_category(id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM categories WHERE id=?", (id,))
    conn.commit()
    conn.close()
    return redirect(url_for("manage_categories"))


# ================= Customer Care Management =================
@app.route("/manage_customercare", methods=["GET", "POST"])
@admin_required
def manage_customercare():
    conn = get_db()
    cursor = conn.cursor()

    if request.method == "POST":
        fields = [
            "customercare_phone",
            "customercare_whatsapp",
            "customercare_email",
            "customercare_timing",
            "customercare_address"
        ]
        for field in fields:
            val = request.form.get(field, "").strip()
            cursor.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (field, val))
        conn.commit()
        conn.close()
        return redirect(url_for("manage_customercare", success=1))

    settings = get_settings()
    conn.close()
    return render_template("manage_customercare.html", settings=settings, success=request.args.get("success"))


# ================= Payment Settings Management =================
@app.route("/manage_payment_settings", methods=["GET", "POST"])
@admin_required
def manage_payment_settings():
    conn = get_db()
    cursor = conn.cursor()

    if request.method == "POST":
        upi_id = request.form.get("upi_id", "").strip()
        upi_name = request.form.get("upi_name", "").strip()

        if upi_id:
            cursor.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", ("upi_id", upi_id))
        if upi_name:
            cursor.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", ("upi_name", upi_name))

        if "upi_qr_image" in request.files:
            qr_image = request.files["upi_qr_image"]
            if qr_image and qr_image.filename != "" and allowed_image(qr_image.filename):
                filename = secure_filename(qr_image.filename)
                qr_image.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
                cursor.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", ("upi_qr_image", filename))

        conn.commit()
        conn.close()
        return redirect(url_for("manage_payment_settings", success=1))

    settings = get_settings()
    conn.close()
    return render_template("manage_payment_settings.html", settings=settings, success=request.args.get("success"))


# ================= View Orders & Payment Approvals =================
@app.route("/view_orders")
@admin_required
def view_orders():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("UPDATE orders SET is_seen = 1 WHERE is_seen = 0")
    conn.commit()

    cursor.execute("SELECT * FROM orders ORDER BY id DESC")
    orders_rows = cursor.fetchall()
    orders = []

    for order in orders_rows:
        order_dict = dict(order)
        cursor.execute("""
        SELECT order_items.quantity, order_items.price, products.name as product_name, products.image as product_image
        FROM order_items
        JOIN products ON order_items.product_id = products.id
        WHERE order_items.order_id = ?
        """, (order["id"],))
        items = cursor.fetchall()

        total = sum(i["price"] * i["quantity"] for i in items)
        delivery = 0 if total >= 500 or total == 0 else 40

        order_dict["items"] = items
        order_dict["subtotal"] = total
        order_dict["delivery"] = delivery
        order_dict["grand_total"] = total + delivery
        orders.append(order_dict)

    conn.close()
    return render_template("view_orders.html", orders=orders)


@app.route("/verify_payment/<int:order_id>", methods=["POST"])
@admin_required
def verify_payment(order_id):
    payment_status = request.form.get("payment_status", "Approved")
    order_status = request.form.get("order_status")

    conn = get_db()
    cursor = conn.cursor()

    if order_status:
        cursor.execute("UPDATE orders SET payment_status=?, status=? WHERE id=?", (payment_status, order_status, order_id))
    else:
        cursor.execute("UPDATE orders SET payment_status=? WHERE id=?", (payment_status, order_id))

    conn.commit()
    conn.close()

    return redirect(url_for("view_orders"))


@app.route("/update_order_status/<int:order_id>", methods=["POST"])
@admin_required
def update_order_status(order_id):
    status = request.form["status"]

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
    UPDATE orders
    SET status=?
    WHERE id=?
    """, (status, order_id))

    conn.commit()
    conn.close()

    return redirect("/view_orders")


@app.route("/my_orders")
@login_required
def my_orders():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT id, customer_name, phone, address, status, payment_status, payment_method, transaction_id, payment_proof
    FROM orders
    WHERE user_id = ?
    ORDER BY id DESC
    """, (session["user_id"],))

    orders_rows = cursor.fetchall()
    orders = []

    for order in orders_rows:
        order_dict = dict(order)
        cursor.execute("""
        SELECT order_items.id, order_items.product_id, order_items.quantity, order_items.price,
               products.name as product_name, products.image as product_image, products.category
        FROM order_items
        JOIN products ON order_items.product_id = products.id
        WHERE order_items.order_id = ?
        """, (order["id"],))
        items = cursor.fetchall()

        items_with_returns = []
        for item in items:
            item_dict = dict(item)
            cursor.execute("""
            SELECT id, status, reason, created_at
            FROM returns
            WHERE user_id = ? AND product_id = ? AND (order_id = ? OR order_id IS NULL)
            ORDER BY id DESC LIMIT 1
            """, (session["user_id"], item["product_id"], order["id"]))
            ret_row = cursor.fetchone()
            if ret_row:
                item_dict["return_info"] = dict(ret_row)
            else:
                item_dict["return_info"] = None
            items_with_returns.append(item_dict)

        total = sum(i["price"] * i["quantity"] for i in items)
        delivery = 0 if total >= 500 or total == 0 else 40

        order_dict["items"] = items_with_returns
        order_dict["subtotal"] = total
        order_dict["delivery"] = delivery
        order_dict["grand_total"] = total + delivery
        orders.append(order_dict)

    cart_count = 0
    if "user_id" in session:
        cursor.execute("SELECT SUM(quantity) FROM cart WHERE user_id=?", (session["user_id"],))
        res = cursor.fetchone()
        if res and res[0]:
            cart_count = res[0]

    conn.close()

    return render_template(
        "my_orders.html",
        orders=orders,
        cart_count=cart_count,
        username=session.get("user_name")
    )


@app.route("/order_details/<int:order_id>")
@login_required
def order_details(order_id):
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT id, customer_name, phone, address, status, payment_status, payment_method, transaction_id
    FROM orders
    WHERE id = ? AND user_id = ?
    """, (order_id, session["user_id"]))
    order = cursor.fetchone()

    if not order:
        conn.close()
        return redirect(url_for("my_orders"))

    cursor.execute("""
    SELECT order_items.id, order_items.product_id, order_items.quantity, order_items.price,
           products.name as product_name, products.image as product_image, products.category
    FROM order_items
    JOIN products ON order_items.product_id = products.id
    WHERE order_items.order_id = ?
    """, (order_id,))
    items = cursor.fetchall()

    conn.close()
    return render_template("order_details.html", order=order, items=items)



@app.route("/manage_products")
@admin_required
def manage_products():

    conn = get_db()
    cursor = conn.cursor()

    search = request.args.get("search")
    category = request.args.get("category")

    if search:
        cursor.execute("SELECT * FROM products WHERE name LIKE ?", ('%' + search + '%',))
    elif category:
        cursor.execute("SELECT * FROM products WHERE category = ?", (category,))
    else:
        cursor.execute("SELECT * FROM products")

    products = cursor.fetchall()

    cursor.execute("SELECT * FROM categories")
    categories = cursor.fetchall()

    conn.close()

    return render_template(
        "manage_products.html",
        products=products,
        categories=categories,
        selected_category=category
    )


@app.route("/edit_product/<int:id>", methods=["GET", "POST"])
@admin_required
def edit_product(id):
    conn = get_db()
    cursor = conn.cursor()

    if request.method == "POST":
        name = request.form["name"].strip()
        price = int(request.form["price"].strip())
        orig_price_input = request.form.get("original_price", "").strip()
        original_price = int(orig_price_input) if orig_price_input else (price + 50)
        is_offer = 1 if request.form.get("is_offer") else 0
        delivery_charge = int(request.form.get("delivery_charge", 0) or 0)
        category = request.form.get("category", "")
        description = request.form.get("description", "").strip()

        cursor.execute(
            "UPDATE products SET name=?, price=?, original_price=?, is_offer=?, delivery_charge=?, category=?, description=? WHERE id=?",
            (name, price, original_price, is_offer, delivery_charge, category, description, id)
        )

        for img_key in ["image", "image2", "image3", "image4"]:
            img_file = request.files.get(img_key)
            if img_file and img_file.filename != "" and allowed_image(img_file.filename):
                filename = secure_filename(img_file.filename)
                img_file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
                cursor.execute(f"UPDATE products SET {img_key}=? WHERE id=?", (filename, id))

        conn.commit()
        conn.close()
        return redirect(url_for("manage_products"))

    cursor.execute("SELECT * FROM products WHERE id=?", (id,))
    product = cursor.fetchone()

    cursor.execute("SELECT * FROM categories")
    categories = cursor.fetchall()

    conn.close()

    if not product:
        return redirect(url_for("manage_products"))

    return render_template("edit_product.html", product=product, categories=categories)


# ================= Offers Page Route =================
@app.route("/offers")
def offers():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT * FROM products
    WHERE is_offer = 1 OR (original_price IS NOT NULL AND original_price > price)
    ORDER BY id DESC
    """)
    offer_products = cursor.fetchall()

    cart_count = 0
    if "user_id" in session:
        cursor.execute("SELECT SUM(quantity) FROM cart WHERE user_id=?", (session["user_id"],))
        res = cursor.fetchone()
        if res and res[0]:
            cart_count = res[0]

    conn.close()
    return render_template(
        "offers.html",
        products=offer_products,
        cart_count=cart_count,
        username=session.get("user_name")
    )


@app.route("/categories")
def categories_page():
    conn = get_db()
    cursor = conn.cursor()

    selected_category = request.args.get("category")

    cursor.execute("""
    SELECT categories.*, COUNT(products.id) as product_count
    FROM categories
    LEFT JOIN products ON categories.name = products.category
    GROUP BY categories.id
    ORDER BY categories.id ASC
    """)
    categories = cursor.fetchall()

    products = []
    selected_cat_info = None

    if selected_category:
        cursor.execute("SELECT * FROM products WHERE category=?", (selected_category,))
        products = cursor.fetchall()
        for c in categories:
            if c["name"] == selected_category:
                selected_cat_info = dict(c)
                break

    cart_count = 0
    if "user_id" in session:
        cursor.execute("SELECT SUM(quantity) FROM cart WHERE user_id=?", (session["user_id"],))
        res = cursor.fetchone()
        if res and res[0]:
            cart_count = res[0]

    conn.close()
    return render_template(
        "categories.html",
        categories=categories,
        products=products,
        selected_category=selected_category,
        selected_cat_info=selected_cat_info,
        cart_count=cart_count,
        username=session.get("user_name")
    )


@app.route("/delete_product/<int:id>")
@admin_required
def delete_product(id):

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM products WHERE id=?", (id,))

    conn.commit()
    conn.close()

    return redirect("/manage_products")


# ================= Banner Management =================
@app.route("/manage_banners", methods=["GET", "POST"])
@admin_required
def manage_banners():
    conn = get_db()
    cursor = conn.cursor()

    if request.method == "POST":
        banner_file = request.files.get("banner")
        if banner_file and banner_file.filename != "" and allowed_image(banner_file.filename):
            filename = secure_filename(banner_file.filename)
            os.makedirs(app.config["BANNER_FOLDER"], exist_ok=True)
            banner_file.save(os.path.join(app.config["BANNER_FOLDER"], filename))

            cursor.execute("INSERT INTO banners (image) VALUES (?)", (filename,))
            conn.commit()
            conn.close()
            return redirect(url_for("manage_banners"))
        else:
            cursor.execute("SELECT * FROM banners ORDER BY id DESC")
            banners = cursor.fetchall()
            conn.close()
            return render_template("manage_banners.html", banners=banners, error="Please select a valid banner image file (png, jpg, jpeg, gif, webp).")

    cursor.execute("SELECT * FROM banners ORDER BY id DESC")
    banners = cursor.fetchall()
    conn.close()
    return render_template("manage_banners.html", banners=banners)


@app.route("/delete_banner/<int:id>")
@admin_required
def delete_banner(id):
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT image FROM banners WHERE id=?", (id,))
    row = cursor.fetchone()
    if row and row["image"]:
        filepath = os.path.join(app.config["BANNER_FOLDER"], row["image"])
        if os.path.exists(filepath):
            try:
                os.remove(filepath)
            except Exception:
                pass

    cursor.execute("DELETE FROM banners WHERE id=?", (id,))
    conn.commit()
    conn.close()
    return redirect(url_for("manage_banners"))


# ================= Video Banner Management =================
@app.route("/manage_video", methods=["GET", "POST"])
@admin_required
def manage_video():
    conn = get_db()
    cursor = conn.cursor()

    if request.method == "POST":
        video_file = request.files.get("video")
        if video_file and video_file.filename != "" and allowed_video(video_file.filename):
            filename = secure_filename(video_file.filename)
            os.makedirs(app.config["VIDEO_FOLDER"], exist_ok=True)
            video_file.save(os.path.join(app.config["VIDEO_FOLDER"], filename))

            cursor.execute("SELECT value FROM settings WHERE key='home_video'")
            row = cursor.fetchone()
            if row:
                cursor.execute("UPDATE settings SET value=? WHERE key='home_video'", (filename,))
            else:
                cursor.execute("INSERT INTO settings (key, value) VALUES ('home_video', ?)", (filename,))

            conn.commit()
            conn.close()
            return redirect(url_for("manage_video"))
        else:
            cursor.execute("SELECT value FROM settings WHERE key='home_video'")
            row = cursor.fetchone()
            current_video = row["value"] if row else "video.mp4"
            conn.close()
            return render_template("manage_video.html", current_video=current_video, error="Please upload a valid video file (mp4, webm, ogg).")

    cursor.execute("SELECT value FROM settings WHERE key='home_video'")
    row = cursor.fetchone()
    current_video = row["value"] if row else "video.mp4"
    conn.close()
    return render_template("manage_video.html", current_video=current_video)



# ================= Deals Management =================
@app.route("/manage_deals", methods=["GET", "POST"])
@admin_required
def manage_deals():
    conn = get_db()
    cursor = conn.cursor()

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        discount = request.form.get("discount", "").strip()
        icon = request.form.get("icon", "⚡").strip() or "⚡"

        if title and discount:
            cursor.execute("INSERT INTO deals (title, discount, icon) VALUES (?, ?, ?)", (title, discount, icon))
            conn.commit()
            conn.close()
            return redirect(url_for("manage_deals"))

    cursor.execute("SELECT * FROM deals")
    deals = cursor.fetchall()
    conn.close()
    return render_template("manage_deals.html", deals=deals)


@app.route("/delete_deal/<int:id>")
@admin_required
def delete_deal(id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM deals WHERE id=?", (id,))
    conn.commit()
    conn.close()
    return redirect(url_for("manage_deals"))


# ================= Admin View Returns =================
@app.route("/view_returns")
@admin_required
def view_returns():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("UPDATE returns SET is_seen = 1 WHERE is_seen = 0")
    conn.commit()

    cursor.execute("""
    SELECT returns.*, products.name as product_name, products.image as product_image
    FROM returns
    JOIN products ON returns.product_id = products.id
    ORDER BY returns.id DESC
    """)
    returns_list = cursor.fetchall()
    conn.close()

    return render_template("view_returns.html", returns_list=returns_list)


# ================= Admin Registered Users Management =================
@app.route("/view_users")
@admin_required
def view_users():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT users.id, users.fullname, users.email, users.phone, users.is_approved,
           (SELECT COUNT(*) FROM orders WHERE orders.user_id = users.id) as order_count
    FROM users
    ORDER BY users.id DESC
    """)
    users_list = cursor.fetchall()
    conn.close()

    return render_template("view_users.html", users_list=users_list)


@app.route("/approve_user/<int:id>")
@admin_required
def approve_user(id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET is_approved=1 WHERE id=?", (id,))
    conn.commit()
    conn.close()
    return redirect(url_for("view_users"))


@app.route("/delete_user/<int:id>")
@admin_required
def delete_user(id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM users WHERE id=?", (id,))
    conn.commit()
    conn.close()
    return redirect(url_for("view_users"))


@app.route("/update_return_status/<int:return_id>", methods=["POST"])
@admin_required
def update_return_status(return_id):
    status = request.form.get("status", "Pending")

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE returns SET status=? WHERE id=?", (status, return_id))
    conn.commit()
    conn.close()

    return redirect(url_for("view_returns"))


# ================= Admin View Messages =================
@app.route("/view_messages")
@admin_required
def view_messages():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM messages ORDER BY id DESC")
    messages_list = cursor.fetchall()
    conn.close()

    return render_template("view_messages.html", messages_list=messages_list)


@app.route("/delete_message/<int:id>")
@admin_required
def delete_message(id):
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM messages WHERE id=?", (id,))
    conn.commit()
    conn.close()

    return redirect(url_for("view_messages"))


if __name__ == "__main__":
    app.run(debug=True)




