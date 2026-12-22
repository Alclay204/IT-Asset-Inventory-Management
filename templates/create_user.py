from getpass import getpass
import sqlite3
from werkzeug.security import generate_password_hash
from database import init_db, get_connection

init_db()

username = input("Enter username: ").strip()
password = getpass("Enter password: ")
role = input("Enter role (admin/it_staff/management): ").strip()

if not username:
    raise SystemExit("Username is required.")

if role not in ("admin", "it_staff", "management"):
    raise SystemExit("Invalid role.")

if len(password) < 12:
    raise SystemExit("Password must be at least 12 characters.")

password_hash = generate_password_hash(password)

conn = get_connection()

try:
    with conn:
        conn.execute(
            "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
            (username, password_hash, role)
        )
    print("User created successfully.")

except sqlite3.IntegrityError:
    print("Username already exists.")

finally:
    conn.close()
