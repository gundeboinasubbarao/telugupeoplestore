import sqlite3

def update_product_schema():
    conn = sqlite3.connect("store.db")
    cursor = conn.cursor()

    cursor.execute("PRAGMA table_info(products)")
    columns = [col[1] for col in cursor.fetchall()]

    new_columns = {
        "image2": "TEXT",
        "image3": "TEXT",
        "image4": "TEXT",
        "description": "TEXT"
    }

    for col_name, col_type in new_columns.items():
        if col_name not in columns:
            print(f"Adding column '{col_name}' ({col_type}) to products table...")
            cursor.execute(f"ALTER TABLE products ADD COLUMN {col_name} {col_type}")

    # Set default description for existing products if blank
    default_desc = "Premium quality authentic product directly sourced for freshness and best taste. Guaranteed 100% genuine quality."
    cursor.execute("UPDATE products SET description=? WHERE description IS NULL OR description=''", (default_desc,))

    conn.commit()
    conn.close()
    print("Products table updated with multi-image support and description fields!")

if __name__ == "__main__":
    update_product_schema()
