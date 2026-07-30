import sqlite3

conn = sqlite3.connect("store.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS banners(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    image TEXT
)
""")

conn.commit()
conn.close()

print("✅ Banner table created successfully!")