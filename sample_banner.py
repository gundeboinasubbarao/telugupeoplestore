import sqlite3

conn = sqlite3.connect("store.db")
cursor = conn.cursor()

cursor.execute("DELETE FROM banners")

cursor.execute("INSERT INTO banners(image) VALUES(?)", ("banner1.jpg",))
cursor.execute("INSERT INTO banners(image) VALUES(?)", ("banner2.jpg",))
cursor.execute("INSERT INTO banners(image) VALUES(?)", ("banner3.jpg",))

conn.commit()
conn.close()

print("Banners added!")