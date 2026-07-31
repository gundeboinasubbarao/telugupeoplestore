"""
Run this once to set up a brand new store.db.
(If you already have a store.db with data in it, use migrate_existing_db.py
instead -- running this again is harmless since everything uses
CREATE TABLE IF NOT EXISTS, but it won't add columns to an existing table.)
"""
import sqlite3
from werkzeug.security import generate_password_hash

conn = sqlite3.connect("store.db")
cursor = conn.cursor()

# Products Table
cursor.execute("""
CREATE TABLE IF NOT EXISTS products(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    price INTEGER,
    original_price INTEGER,
    is_offer INTEGER DEFAULT 0,
    delivery_charge INTEGER DEFAULT 0,
    image TEXT,
    image2 TEXT,
    image3 TEXT,
    image4 TEXT,
    description TEXT,
    category TEXT
)
""")

# Cart Table -- user_id included from the start now
cursor.execute("""
CREATE TABLE IF NOT EXISTS cart(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER,
    quantity INTEGER,
    user_id INTEGER
)
""")

# Orders Table -- status + user_id + payment fields included
cursor.execute("""
CREATE TABLE IF NOT EXISTS orders(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_name TEXT,
    phone TEXT,
    address TEXT,
    status TEXT DEFAULT 'Pending',
    user_id INTEGER,
    payment_status TEXT DEFAULT 'Pending Verification',
    payment_method TEXT DEFAULT 'UPI',
    transaction_id TEXT,
    payment_proof TEXT,
    is_seen INTEGER DEFAULT 0
)
""")

# Order Items Table -- new: records what was actually bought in each order
cursor.execute("""
CREATE TABLE IF NOT EXISTS order_items(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL,
    price INTEGER NOT NULL,
    FOREIGN KEY(order_id) REFERENCES orders(id),
    FOREIGN KEY(product_id) REFERENCES products(id)
)
""")

# Users Table
cursor.execute("""
CREATE TABLE IF NOT EXISTS users(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fullname TEXT,
    email TEXT UNIQUE,
    phone TEXT,
    password TEXT,
    is_approved INTEGER DEFAULT 1
)
""")

# Banners Table
cursor.execute("""
CREATE TABLE IF NOT EXISTS banners(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    image TEXT
)
""")

# Categories Table
cursor.execute("""
CREATE TABLE IF NOT EXISTS categories(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    icon TEXT DEFAULT '🛍️',
    min_order_amount INTEGER DEFAULT 0
)
""")

# Settings Table
cursor.execute("""
CREATE TABLE IF NOT EXISTS settings(
    key TEXT PRIMARY KEY,
    value TEXT
)
""")

# Deals Table
cursor.execute("""
CREATE TABLE IF NOT EXISTS categories(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    icon TEXT DEFAULT '🛍️'
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS deals(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    discount TEXT NOT NULL,
    icon TEXT DEFAULT '⚡'
)
""")

# Product Reviews Table
cursor.execute("""
CREATE TABLE IF NOT EXISTS product_reviews(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL,
    user_name TEXT NOT NULL,
    rating INTEGER NOT NULL,
    comment TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(product_id) REFERENCES products(id)
)
""")

# Returns Table
cursor.execute("""
CREATE TABLE IF NOT EXISTS returns(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER,
    product_id INTEGER NOT NULL,
    user_id INTEGER,
    customer_name TEXT NOT NULL,
    phone TEXT,
    reason TEXT NOT NULL,
    status TEXT DEFAULT 'Pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_seen INTEGER DEFAULT 0,
    FOREIGN KEY(product_id) REFERENCES products(id)
)
""")

# Messages Table
cursor.execute("""
CREATE TABLE IF NOT EXISTS messages(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    name TEXT NOT NULL,
    email TEXT,
    phone TEXT,
    message TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")





# Check if categories exist, otherwise seed defaults
cursor.execute("SELECT COUNT(*) FROM categories")
cat_count = cursor.fetchone()[0]

if cat_count == 0:
    default_cats = [
        ("Grocery", "🛒", 0),
        ("Electronics", "📱", 0),
        ("Fashion", "👗", 0),
        ("Home", "🏠", 0),
        ("Beauty", "💄", 0),
        ("Accessories", "🎒", 0),
        ("Pickles & Foods", "🌶️", 0),
        ("Sarees & Clothing", "🥻", 0)
    ]
    cursor.executemany("INSERT INTO categories (name, icon, min_order_amount) VALUES (?, ?, ?)", default_cats)


# Check if products already exist
cursor.execute("SELECT COUNT(*) FROM products")
count = cursor.fetchone()[0]

if count == 0:
    sample_products = [
        ("Coconut Mix", 200, "coconut1.jpeg"),
        ("Coconut Special", 250, "coconut2.jpeg"),
        ("Coconut Combo", 300, "coconut3.jpeg"),
        ("Coconut Water", 40, "coconut4.jpeg"),
    ]
    cursor.executemany(
        "INSERT INTO products(name, price, image) VALUES (?, ?, ?)",
        sample_products
    )

conn.commit()
conn.close()

print("Database created successfully with the full up-to-date schema!")
