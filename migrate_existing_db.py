"""
One-time migration for your EXISTING store.db.
Run this once. It's safe to run multiple times (it checks before changing anything).

What it does:
1. Creates order_items table (orders previously had no record of what was bought)
2. Hashes any plaintext passwords still sitting in the users table
"""
import sqlite3
from werkzeug.security import generate_password_hash

conn = sqlite3.connect("store.db")
cursor = conn.cursor()

# 1. order_items table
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
print("order_items table ready")

# 2. Hash any plaintext passwords (werkzeug hashes always contain a ':'/'$'
# separator and are much longer than a typical raw password, so this is a
# reasonable one-time heuristic to detect "not yet hashed" rows)
cursor.execute("SELECT id, password FROM users")
users = cursor.fetchall()

updated = 0
for user_id, password in users:
    looks_hashed = password.startswith(("pbkdf2:", "scrypt:")) 
    if not looks_hashed:
        cursor.execute(
            "UPDATE users SET password=? WHERE id=?",
            (generate_password_hash(password), user_id)
        )
        updated += 1

print(f"Hashed {updated} plaintext password(s)")

conn.commit()
conn.close()

print("Migration complete!")
