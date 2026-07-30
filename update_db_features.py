import sqlite3
import os

def update_database():
    conn = sqlite3.connect("store.db")
    cursor = conn.cursor()

    # 1. Add min_order_amount column to categories table if not exists
    cursor.execute("PRAGMA table_info(categories)")
    cat_columns = [col[1] for col in cursor.fetchall()]
    if "min_order_amount" not in cat_columns:
        print("Adding min_order_amount to categories table...")
        cursor.execute("ALTER TABLE categories ADD COLUMN min_order_amount INTEGER DEFAULT 0")

    # 2. Add payment columns to orders table if not exists
    cursor.execute("PRAGMA table_info(orders)")
    order_columns = [col[1] for col in cursor.fetchall()]
    
    if "payment_status" not in order_columns:
        print("Adding payment_status to orders table...")
        cursor.execute("ALTER TABLE orders ADD COLUMN payment_status TEXT DEFAULT 'Pending Verification'")
        
    if "payment_method" not in order_columns:
        print("Adding payment_method to orders table...")
        cursor.execute("ALTER TABLE orders ADD COLUMN payment_method TEXT DEFAULT 'UPI'")

    if "transaction_id" not in order_columns:
        print("Adding transaction_id to orders table...")
        cursor.execute("ALTER TABLE orders ADD COLUMN transaction_id TEXT")

    if "payment_proof" not in order_columns:
        print("Adding payment_proof to orders table...")
        cursor.execute("ALTER TABLE orders ADD COLUMN payment_proof TEXT")

    # 3. Create settings table if not exists
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS settings(
        key TEXT PRIMARY KEY,
        value TEXT
    )
    """)

    # 4. Insert default Customer Care and UPI Settings if not set
    default_settings = {
        "customercare_phone": "+91 98765 43210",
        "customercare_whatsapp": "+91 98765 43210",
        "customercare_email": "support@telugupeoplestore.com",
        "customercare_timing": "9:00 AM - 9:00 PM (Mon-Sat)",
        "customercare_address": "Vijayawada, Andhra Pradesh - 520001",
        "upi_id": "telugupeoplestore@upi",
        "upi_name": "Telugu People Store",
        "upi_qr_image": "upi_qr_default.png"
    }

    for key, value in default_settings.items():
        cursor.execute("SELECT key FROM settings WHERE key=?", (key,))
        if not cursor.fetchone():
            cursor.execute("INSERT INTO settings (key, value) VALUES (?, ?)", (key, value))
            print(f"Set default setting '{key}': {value}")

    conn.commit()
    conn.close()
    print("Database schema updated successfully!")

if __name__ == "__main__":
    update_database()
