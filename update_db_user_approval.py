import sqlite3

def update_user_approval_schema():
    conn = sqlite3.connect("store.db")
    cursor = conn.cursor()

    cursor.execute("PRAGMA table_info(users)")
    user_columns = [col[1] for col in cursor.fetchall()]

    if "is_approved" not in user_columns:
        print("Adding is_approved column to users table...")
        cursor.execute("ALTER TABLE users ADD COLUMN is_approved INTEGER DEFAULT 0")

        # Mark existing users as approved so existing accounts work seamlessly
        cursor.execute("UPDATE users SET is_approved = 1")
        print("Existing users marked as approved.")

    conn.commit()
    conn.close()
    print("Users table schema updated for Admin account approval requirement!")

if __name__ == "__main__":
    update_user_approval_schema()
