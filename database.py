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
        # Extend the existing database without removing existing records.
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(assets)")}
        if "maintenance_notes" not in columns:
            conn.execute("ALTER TABLE assets ADD COLUMN maintenance_notes TEXT NOT NULL DEFAULT ''")
        if "replacement_needed" not in columns:
            conn.execute("ALTER TABLE assets ADD COLUMN replacement_needed INTEGER NOT NULL DEFAULT 0 CHECK (replacement_needed IN (0, 1))")

        # Create user accounts table for secure authentication.
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE COLLATE NOCASE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK (
                    role IN ('admin', 'it_staff', 'management')
                )
            )
        """)
        # Create security audit log table.
        conn.execute("""
            CREATE TABLE IF NOT EXISTS audit_logs (
                log_id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                action TEXT NOT NULL,
                asset_id TEXT NOT NULL,
                details TEXT,
                timestamp TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    init_db()
    print("Inventory database created or updated successfully.")
