
import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_NAME = os.path.join(BASE_DIR, "pricepulse.db")


def get_db_connection():
    conn = sqlite3.connect(DATABASE_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def initialize_database():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS businesses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            business_name TEXT NOT NULL,
            category TEXT,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            business_id INTEGER NOT NULL,
            sku TEXT,
            product_name TEXT NOT NULL,
            category TEXT,
            pack_size REAL,
            unit TEXT,
            cost_price REAL NOT NULL,
            selling_price REAL NOT NULL,
            stock_units INTEGER DEFAULT 0,
            FOREIGN KEY (business_id)
                REFERENCES businesses(id) ON DELETE CASCADE,
            UNIQUE(business_id, sku)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS competitors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            business_id INTEGER NOT NULL,
            product_id INTEGER,
            competitor_name TEXT,
            product_name TEXT,
            pack_size REAL,
            unit TEXT,
            price REAL NOT NULL,
            observed_date TEXT,
            FOREIGN KEY (business_id)
                REFERENCES businesses(id) ON DELETE CASCADE,
            FOREIGN KEY (product_id)
                REFERENCES products(id) ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            business_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            month TEXT NOT NULL,
            units_sold INTEGER NOT NULL,
            selling_price REAL NOT NULL,
            FOREIGN KEY (business_id)
                REFERENCES businesses(id) ON DELETE CASCADE,
            FOREIGN KEY (product_id)
                REFERENCES products(id) ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS business_settings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            business_id INTEGER NOT NULL UNIQUE,
            minimum_margin REAL DEFAULT 20,
            currency TEXT DEFAULT 'INR',
            FOREIGN KEY (business_id)
                REFERENCES businesses(id) ON DELETE CASCADE
        )
    """)

    conn.commit()
    conn.close()

    print("PRICE PULSE AI DATABASE READY")
    print("Database:", DATABASE_NAME)
    print("All 5 tables initialized successfully.")


if __name__ == "__main__":
    initialize_database()
