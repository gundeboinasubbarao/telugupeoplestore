import sqlite3

def update_delivery_charge_schema():
    conn = sqlite3.connect("store.db")
    cursor = conn.cursor()

    cursor.execute("PRAGMA table_info(products)")
    prod_columns = [col[1] for col in cursor.fetchall()]

    if "delivery_charge" not in prod_columns:
        print("Adding delivery_charge to products table...")
        cursor.execute("ALTER TABLE products ADD COLUMN delivery_charge INTEGER DEFAULT 0")

    conn.commit()
    conn.close()
    print("Products table updated with delivery_charge column!")

if __name__ == "__main__":
    update_delivery_charge_schema()
