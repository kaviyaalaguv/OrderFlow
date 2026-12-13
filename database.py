
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "orderflow.db"


def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db_connection()

    try:
        schema = (BASE_DIR / "schema.sql").read_text(
            encoding="utf-8"
        )
        conn.executescript(schema)
        conn.commit()
        print("Database initialized successfully!")
    finally:
        conn.close()


if __name__ == "__main__":
    init_db()
