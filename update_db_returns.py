import sqlite3

def update_returns_schema():
    conn = sqlite3.connect("store.db")
    cursor = conn.cursor()

    cursor.execute("PRAGMA table_info(returns)")
    columns = [col[1] for col in cursor.fetchall()]

    if "order_id" not in columns:
        print("Adding column 'order_id' to returns table...")
        cursor.execute("ALTER TABLE returns ADD COLUMN order_id INTEGER")

    conn.commit()
    conn.close()
    print("Returns table schema updated!")

if __name__ == "__main__":
    update_returns_schema()
