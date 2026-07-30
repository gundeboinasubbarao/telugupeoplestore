import sqlite3

conn = sqlite3.connect("store.db")
cursor = conn.cursor()

cursor.execute("PRAGMA table_info(cart)")

for row in cursor.fetchall():
    print(row)

conn.close()