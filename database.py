import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "instance" / "inventory.db"


def get_connection(db_path=DB_PATH):
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path=DB_PATH):
    conn = get_connection(db_path)

    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS assets (
                asset_id TEXT PRIMARY KEY COLLATE NOCASE NOT NULL,
                device_type TEXT NOT NULL,
                serial_number TEXT NOT NULL,
                employee TEXT,
                status TEXT NOT NULL DEFAULT 'Available'
                    CHECK (status IN (
                        'Available',
                        'Assigned',
                        'Maintenance',
                        'Damaged',
                        'Retired'
                    ))
            )
        """)
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    init_db()
    print("Inventory database created successfully.")
