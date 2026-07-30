import sqlite3

def update_notifications_schema():
    conn = sqlite3.connect("store.db")
    cursor = conn.cursor()

    # 1. Add is_seen to returns table
    cursor.execute("PRAGMA table_info(returns)")
    ret_columns = [col[1] for col in cursor.fetchall()]
    if "is_seen" not in ret_columns:
        print("Adding is_seen to returns table...")
        cursor.execute("ALTER TABLE returns ADD COLUMN is_seen INTEGER DEFAULT 0")

    # 2. Add is_seen to orders table
    cursor.execute("PRAGMA table_info(orders)")
    ord_columns = [col[1] for col in cursor.fetchall()]
    if "is_seen" not in ord_columns:
        print("Adding is_seen to orders table...")
        cursor.execute("ALTER TABLE orders ADD COLUMN is_seen INTEGER DEFAULT 0")

    conn.commit()
    conn.close()
    print("Database updated with is_seen columns for notifications!")

if __name__ == "__main__":
    update_notifications_schema()
