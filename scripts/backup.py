"""Back up the inventory SQLite database using the SQLite backup API.

Safe to run while the app is running. Backups are written outside the
repository. Run from anywhere:
    .\.venv\Scripts\python.exe scripts\backup.py
"""
import datetime
import os
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from database import DB_PATH  # noqa: E402

BACKUP_DIR = Path(os.environ.get("INVENTORY_BACKUP_DIR", r"C:\inventory_backups"))
KEEP = 14


def main():
    src_path = Path(DB_PATH)
    if not src_path.is_file():
        raise SystemExit(f"Database not found: {src_path}")
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    dst_path = BACKUP_DIR / f"inventory_{stamp}.db"
    src = sqlite3.connect(src_path)
    dst = sqlite3.connect(dst_path)
    try:
        with dst:
            src.backup(dst)
    finally:
        dst.close()
        src.close()
    for old in sorted(BACKUP_DIR.glob("inventory_*.db"))[:-KEEP]:
        old.unlink()
    print(f"Backup created: {dst_path}")


if __name__ == "__main__":
    main()
