import sqlite3

conn = sqlite3.connect("store.db")
cursor = conn.cursor()

# Assign categories to products that currently have NULL or empty category
cursor.execute("SELECT id, name FROM products WHERE category IS NULL OR category = ''")
products = cursor.fetchall()

categories_cycle = ["Grocery", "Electronics", "Fashion", "Home", "Beauty", "Accessories"]
for idx, (p_id, p_name) in enumerate(products):
    assigned_cat = categories_cycle[idx % len(categories_cycle)]
    cursor.execute("UPDATE products SET category=? WHERE id=?", (assigned_cat, p_id))

conn.commit()
conn.close()
print(f"Updated {len(products)} products with initial categories.")
