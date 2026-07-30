import sqlite3

conn = sqlite3.connect("store.db")
cursor = conn.cursor()

try:
    cursor.execute("""
    ALTER TABLE products
    ADD COLUMN category TEXT
    """)
    print("✅ Category column added!")

except Exception as e:
    print(e)

conn.commit()
conn.close()