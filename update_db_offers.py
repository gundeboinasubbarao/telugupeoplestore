import sqlite3

def update_offers_schema():
    conn = sqlite3.connect("store.db")
    cursor = conn.cursor()

    cursor.execute("PRAGMA table_info(products)")
    prod_columns = [col[1] for col in cursor.fetchall()]

    if "original_price" not in prod_columns:
        print("Adding original_price to products table...")
        cursor.execute("ALTER TABLE products ADD COLUMN original_price INTEGER")

    if "is_offer" not in prod_columns:
        print("Adding is_offer to products table...")
        cursor.execute("ALTER TABLE products ADD COLUMN is_offer INTEGER DEFAULT 0")

    # Set default original_price = price + 50 for existing products
    cursor.execute("UPDATE products SET original_price = price + 50 WHERE original_price IS NULL")
    
    conn.commit()
    conn.close()
    print("Products table schema updated for Admin Offers management!")

if __name__ == "__main__":
    update_offers_schema()
