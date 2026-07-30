import sqlite3

conn = sqlite3.connect("store.db")
cursor = conn.cursor()

try:
    cursor.execute("""
    ALTER TABLE orders
    ADD COLUMN status TEXT DEFAULT 'Pending'
    """)

    print("✅ Status column added successfully!")

except Exception as e:
    print(e)

conn.commit()
conn.close()