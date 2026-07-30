import sqlite3

def update_db():
    conn = sqlite3.connect("store.db")
    cursor = conn.cursor()

    # Create Categories Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS categories(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        icon TEXT DEFAULT '🛍️'
    )
    """)

    # Create Settings Table (e.g., home_video)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS settings(
        key TEXT PRIMARY KEY,
        value TEXT
    )
    """)

    # Create Deals Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS deals(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        discount TEXT NOT NULL,
        icon TEXT DEFAULT '⚡'
    )
    """)

    # Create Product Reviews Table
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

    # Create Returns Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS returns(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id INTEGER NOT NULL,
        user_id INTEGER,
        customer_name TEXT NOT NULL,
        phone TEXT,
        reason TEXT NOT NULL,
        status TEXT DEFAULT 'Pending',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(product_id) REFERENCES products(id)
    )
    """)

    # Create Messages / Customer Care Support Table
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

    # Seed a sample message if empty
    cursor.execute("SELECT COUNT(*) FROM messages")
    if cursor.fetchone()[0] == 0:
        cursor.execute("""
        INSERT INTO messages(name, email, phone, message)
        VALUES ('Kowshik', 'kowshik@gmail.com', '9876543210', 'Hello support, when will new items arrive in Grocery?')
        """)

    conn.commit()
    conn.close()
    print("Database updated with messages table successfully.")

if __name__ == "__main__":
    update_db()
