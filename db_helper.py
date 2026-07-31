import os
import sqlite3
import sys
from urllib.parse import quote

DATABASE_URL = os.environ.get("DATABASE_URL")
IS_POSTGRES = bool(DATABASE_URL and DATABASE_URL.strip())

def sanitize_db_url(raw_url):
    if not raw_url:
        return raw_url
    url = raw_url.strip()
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)

    # Fix unencoded '@' inside password if present
    # e.g. postgresql://user:pass@123@host:port/db
    if url.count("@") > 1 and "://" in url:
        proto, rest = url.split("://", 1)
        userpass, host_db = rest.rsplit("@", 1)
        if ":" in userpass:
            username, password = userpass.split(":", 1)
            encoded_password = quote(password, safe="")
            return f"{proto}://{username}:{encoded_password}@{host_db}"
    return url

if IS_POSTGRES:
    import psycopg2
    import psycopg2.extras
    DATABASE_URL = sanitize_db_url(DATABASE_URL)



class PostgresRowDict(dict):
    """
    Dict wrapper supporting:
    1. Integer index access: row[0], row[1]
    2. Case-insensitive key access: row['name'], row['NAME'], row['Name']
    3. Attribute access: row.name, row.price
    """
    def __init__(self, cursor, row):
        super().__init__()
        self._keys = [col[0] for col in cursor.description]
        self._values = row
        self._lower_map = {}
        for k, v in zip(self._keys, row):
            self[k] = v
            lower_k = k.lower()
            self[lower_k] = v
            self._lower_map[lower_k] = v

    def __getitem__(self, item):
        if isinstance(item, int):
            return self._values[item]
        if isinstance(item, str):
            if super().__contains__(item):
                return super().__getitem__(item)
            lower_item = item.lower()
            if lower_item in self._lower_map:
                return self._lower_map[lower_item]
        return super().__getitem__(item)

    def __getattr__(self, item):
        if item in self:
            return self[item]
        lower_item = item.lower()
        if lower_item in self._lower_map:
            return self._lower_map[lower_item]
        raise AttributeError(f"'PostgresRowDict' object has no attribute '{item}'")


class PostgresCursorWrapper:
    def __init__(self, pg_cursor, pg_conn):
        self._cursor = pg_cursor
        self._conn = pg_conn
        self.lastrowid = None

    def execute(self, query, params=None):
        formatted_query = query.replace("?", "%s")
        
        # If INSERT query without RETURNING, append RETURNING id to get lastrowid
        trimmed_query = formatted_query.strip()
        if trimmed_query.upper().startswith("INSERT") and "RETURNING" not in trimmed_query.upper():
            formatted_query_returning = formatted_query + " RETURNING id"
            try:
                if params:
                    self._cursor.execute(formatted_query_returning, params)
                else:
                    self._cursor.execute(formatted_query_returning)
                res = self._cursor.fetchone()
                if res:
                    self.lastrowid = res[0]
                return self
            except Exception:
                try:
                    self._conn.rollback()
                except Exception:
                    pass

        try:
            if params:
                self._cursor.execute(formatted_query, params)
            else:
                self._cursor.execute(formatted_query)
        except Exception as e:
            try:
                self._conn.rollback()
            except Exception:
                pass
            raise e
        return self

    def executemany(self, query, params_list):
        formatted_query = query.replace("?", "%s")
        try:
            self._cursor.executemany(formatted_query, params_list)
        except Exception as e:
            try:
                self._conn.rollback()
            except Exception:
                pass
            raise e
        return self

    def fetchone(self):
        try:
            row = self._cursor.fetchone()
            if row is None:
                return None
            return PostgresRowDict(self._cursor, row)
        except Exception as e:
            try:
                self._conn.rollback()
            except Exception:
                pass
            return None

    def fetchall(self):
        try:
            rows = self._cursor.fetchall()
            if not rows:
                return []
            return [PostgresRowDict(self._cursor, row) for row in rows]
        except Exception as e:
            try:
                self._conn.rollback()
            except Exception:
                pass
            return []

    def close(self):
        try:
            self._cursor.close()
        except Exception:
            pass


class PostgresConnWrapper:
    def __init__(self, pg_conn):
        self._conn = pg_conn

    def cursor(self):
        return PostgresCursorWrapper(self._conn.cursor(), self._conn)

    def commit(self):
        self._conn.commit()

    def rollback(self):
        self._conn.rollback()

    def close(self):
        self._conn.close()

    def row_factory(self, *args, **kwargs):
        pass



def get_db_status():
    """Return diagnostic information about current database connection."""
    raw_url = os.environ.get("DATABASE_URL")
    if not raw_url:
        return {"postgres_env_set": False, "connected_type": "SQLite", "error": "DATABASE_URL environment variable is not set"}
    
    url_to_use = sanitize_db_url(raw_url)
    masked_url = url_to_use
    if "@" in masked_url:
        proto_user, host_part = masked_url.rsplit("@", 1)
        masked_url = f"{proto_user.split(':')[0]}:****@{host_part}"

    try:
        conn = psycopg2.connect(url_to_use)
        conn.close()
        return {"postgres_env_set": True, "connected_type": "PostgreSQL", "error": None, "url": masked_url}
    except Exception as e1:
        # Try with sslmode=require
        try:
            ssl_url = url_to_use + ("&sslmode=require" if "?" in url_to_use else "?sslmode=require")
            conn = psycopg2.connect(ssl_url)
            conn.close()
            return {"postgres_env_set": True, "connected_type": "PostgreSQL (with sslmode=require)", "error": None, "url": masked_url}
        except Exception as e2:
            return {"postgres_env_set": True, "connected_type": "SQLite (Fallback)", "error": f"Initial error: {e1} | SSL retry error: {e2}", "url": masked_url}



try:
    from flask import g, has_request_context
except ImportError:
    g = None
    def has_request_context():
        return False


def _create_db_connection():
    if IS_POSTGRES:
        try:
            url_to_use = DATABASE_URL
            if url_to_use.startswith("postgres://"):
                url_to_use = url_to_use.replace("postgres://", "postgresql://", 1)
            conn = psycopg2.connect(url_to_use, connect_timeout=5)
            return PostgresConnWrapper(conn)
        except Exception as e:
            print(f"[DB ERROR] Could not connect to PostgreSQL via DATABASE_URL: {e}", file=sys.stderr)
            if "sslmode" not in DATABASE_URL:
                try:
                    ssl_url = url_to_use + ("&sslmode=require" if "?" in url_to_use else "?sslmode=require")
                    conn = psycopg2.connect(ssl_url, connect_timeout=5)
                    return PostgresConnWrapper(conn)
                except Exception as e2:
                    print(f"[DB ERROR] SSL retry also failed: {e2}", file=sys.stderr)
            
            print("[DB FALLBACK] Falling back to local store.db SQLite connection", file=sys.stderr)
            conn = sqlite3.connect("store.db")
            conn.row_factory = sqlite3.Row
            return conn
    else:
        conn = sqlite3.connect("store.db")
        conn.row_factory = sqlite3.Row
        return conn


def get_db():
    if has_request_context():
        if not hasattr(g, 'db_conn') or g.db_conn is None:
            g.db_conn = _create_db_connection()
        return g.db_conn
    return _create_db_connection()




def init_db():
    """Create all required tables automatically if they do not exist yet."""
    try:
        conn = get_db()
        cursor = conn.cursor()

        # Determine PK type based on connection type
        is_pg = hasattr(conn, "_conn")
        pk_type = "SERIAL PRIMARY KEY" if is_pg else "INTEGER PRIMARY KEY AUTOINCREMENT"
        timestamp_type = "TIMESTAMP DEFAULT CURRENT_TIMESTAMP"

        tables = [
            f"""
            CREATE TABLE IF NOT EXISTS products(
                id {pk_type},
                name TEXT,
                price INTEGER,
                original_price INTEGER,
                is_offer INTEGER DEFAULT 0,
                delivery_charge INTEGER DEFAULT 0,
                image TEXT,
                image2 TEXT,
                image3 TEXT,
                image4 TEXT,
                description TEXT,
                category TEXT
            )
            """,
            f"""
            CREATE TABLE IF NOT EXISTS cart(
                id {pk_type},
                product_id INTEGER,
                quantity INTEGER,
                user_id INTEGER
            )
            """,
            f"""
            CREATE TABLE IF NOT EXISTS orders(
                id {pk_type},
                customer_name TEXT,
                phone TEXT,
                address TEXT,
                status TEXT DEFAULT 'Pending',
                user_id INTEGER,
                payment_status TEXT DEFAULT 'Pending Verification',
                payment_method TEXT DEFAULT 'UPI',
                transaction_id TEXT,
                payment_proof TEXT,
                is_seen INTEGER DEFAULT 0
            )
            """,
            f"""
            CREATE TABLE IF NOT EXISTS order_items(
                id {pk_type},
                order_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL,
                price INTEGER NOT NULL
            )
            """,
            f"""
            CREATE TABLE IF NOT EXISTS users(
                id {pk_type},
                fullname TEXT,
                email TEXT UNIQUE,
                phone TEXT,
                password TEXT,
                is_approved INTEGER DEFAULT 0
            )
            """,
            f"""
            CREATE TABLE IF NOT EXISTS banners(
                id {pk_type},
                image TEXT
            )
            """,
            f"""
            CREATE TABLE IF NOT EXISTS categories(
                id {pk_type},
                name TEXT UNIQUE NOT NULL,
                icon TEXT DEFAULT '🛍️',
                min_order_amount INTEGER DEFAULT 0
            )
            """,
            f"""
            CREATE TABLE IF NOT EXISTS settings(
                key TEXT PRIMARY KEY,
                value TEXT
            )
            """,
            f"""
            CREATE TABLE IF NOT EXISTS deals(
                id {pk_type},
                title TEXT NOT NULL,
                discount TEXT NOT NULL,
                icon TEXT DEFAULT '⚡'
            )
            """,
            f"""
            CREATE TABLE IF NOT EXISTS product_reviews(
                id {pk_type},
                product_id INTEGER NOT NULL,
                user_name TEXT NOT NULL,
                rating INTEGER NOT NULL,
                comment TEXT NOT NULL,
                created_at {timestamp_type}
            )
            """,
            f"""
            CREATE TABLE IF NOT EXISTS returns(
                id {pk_type},
                order_id INTEGER,
                product_id INTEGER NOT NULL,
                user_id INTEGER,
                customer_name TEXT NOT NULL,
                phone TEXT,
                reason TEXT NOT NULL,
                status TEXT DEFAULT 'Pending',
                created_at {timestamp_type},
                is_seen INTEGER DEFAULT 0
            )
            """,
            f"""
            CREATE TABLE IF NOT EXISTS messages(
                id {pk_type},
                user_id INTEGER,
                name TEXT NOT NULL,
                email TEXT,
                phone TEXT,
                message TEXT NOT NULL,
                created_at {timestamp_type}
            )
            """
        ]

        for stmt in tables:
            cursor.execute(stmt)

        # Insert default sample products if products table is empty
        try:
            cursor.execute("SELECT COUNT(*) FROM products")
            count_row = cursor.fetchone()
            count = count_row[0] if count_row else 0
            if count == 0:
                sample_products = [
                    ("Coconut Mix", 200, "coconut1.jpeg"),
                    ("Coconut Special", 250, "coconut2.jpeg"),
                    ("Coconut Combo", 300, "coconut3.jpeg"),
                    ("Coconut Water", 40, "coconut4.jpeg"),
                ]
                cursor.executemany(
                    "INSERT INTO products(name, price, image) VALUES (?, ?, ?)",
                    sample_products
                )
        except Exception as e:
            print(f"Sample product insertion skipped or failed: {e}")

        conn.commit()
        conn.close()
    except Exception as e:
        print(f"[DB INIT ERROR] Failed to initialize database: {e}", file=sys.stderr)
