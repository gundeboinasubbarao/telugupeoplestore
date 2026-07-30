import sqlite3

# Connect to your SQLite database
conn = sqlite3.connect("store.db")
cursor = conn.cursor()

# Update the 'image' field for each product to match the correct image file in static/images/
cursor.execute("UPDATE products SET image = 'coconut_mix.jpg' WHERE name = 'Coconut Mix'")
cursor.execute("UPDATE products SET image = 'coconut_special.jpg' WHERE name = 'Coconut Special'")
cursor.execute("UPDATE products SET image = 'coconut_combo.jpg' WHERE name = 'Coconut Combo'")
cursor.execute("UPDATE products SET image = 'coconut_water.jpg' WHERE name = 'Coconut Water'")

conn.commit()
conn.close()

print("Database images updated successfully!")