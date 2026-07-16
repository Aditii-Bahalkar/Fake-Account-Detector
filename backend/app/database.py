import sqlite3
import os
from app.config import DATABASE_PATH


def get_connection():
    """Returns a SQLite connection with rows accessible as dicts."""
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Creates the accounts table if it doesn't already exist."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            platform TEXT NOT NULL,
            username TEXT NOT NULL,
            input_data_json TEXT NOT NULL,
            is_fake INTEGER NOT NULL,
            confidence REAL NOT NULL,
            flagged INTEGER NOT NULL,
            blocked INTEGER NOT NULL DEFAULT 0,
            report_json TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Migration for DBs created before the "blocked" column existed.
    existing_cols = [row["name"] for row in cursor.execute("PRAGMA table_info(accounts)").fetchall()]
    if "blocked" not in existing_cols:
        cursor.execute("ALTER TABLE accounts ADD COLUMN blocked INTEGER NOT NULL DEFAULT 0")

    conn.commit()
    conn.close()
