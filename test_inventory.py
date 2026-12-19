"""Run with python test_inventory.py. Uses only temporary fictional databases."""
import sqlite3
import tempfile
import time
from pathlib import Path
from app import create_app
from database import get_connection, init_db

with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "test.db"
    app = create_app({"DATABASE": path, "TESTING": True, "INVENTORY_DEV_MODE": True})
    client = app.test_client()
    assert client.get("/").status_code == 200
    assert client.get("/assets/new").status_code == 200
    with client.session_transaction() as s:
        token = s["inventory_csrf"]

    def post(url, **data):
        return client.post(url, data={"csrf_token": token, **data})

    data = dict(asset_id="TEST-001", device_type="Laptop", serial_number="FAKE-001",
                status="Available", maintenance_notes="", replacement_needed="0")
    assert post("/assets/new", **data).status_code == 302
    assert post("/assets/new", **data).status_code == 409
    assert post("/assets/new", **{**data, "asset_id": "TEST-002", "serial_number": ""}).status_code == 400
    assert post("/assets/TEST-001/edit", **{**data, "device_type":"Desktop",
                "maintenance_notes":"Check fan", "replacement_needed":"1"}).status_code == 302
    assert b"Desktop" in client.get("/?q=FAKE-001").data
    print("PASS #17: create, edit, required fields, duplicate ID, maintenance and replacement fields")

    assert post("/assets/TEST-001/assign", employee="Fictional Employee").status_code == 302
    assert post("/assets/TEST-001/assign", employee="Someone Else").status_code == 409
    assert b"Fictional Employee" in client.get("/?q=TEST-001").data
    assert post("/assets/TEST-001/return", status="Available").status_code == 302
    assert post("/assets/TEST-001/return").status_code == 409
    conn = get_connection(path)
    try:
        row = conn.execute("SELECT * FROM assets WHERE asset_id='TEST-001'").fetchone()
        assert row["status"] == "Available" and row["employee"] is None
        print("PASS #18: assign, return and update employee/status")
        with conn:
            conn.executemany("INSERT INTO assets(asset_id, device_type, serial_number, status) VALUES(?,?,?,?)",
                [(f"SEARCH-{i:04}", "Monitor", f"FAKE-{i:04}", "Available") for i in range(1000)])
            conn.executemany("INSERT INTO assets(asset_id,device_type,serial_number,status) VALUES(?,?,?,?)",
                [("DAMAGED-001","Laptop","FAKE-D","Damaged"), ("RETIRED-001","Laptop","FAKE-R","Retired"),
                 ("MAINT-001","Switch","FAKE-M","Maintenance")])
    finally:
        conn.close()
    start = time.perf_counter()
    result = client.get("/?q=SEARCH-0999")
    elapsed = time.perf_counter()-start
    assert result.status_code == 200 and b"SEARCH-0999" in result.data and b"SEARCH-0000" not in result.data
    assert elapsed < 3, f"Search took {elapsed:.3f} seconds"
    print(f"PASS #16: records displayed and filtered; 1,004-record search took {elapsed:.3f} seconds")
    response = client.get("/reports")
    assert response.status_code == 200
    assert all(value in response.data for value in (b"DAMAGED-001", b"RETIRED-001", b"MAINT-001", b"TEST-001", b"Check fan", b"1001"))
    print("PASS #19: totals, damaged, retired, maintenance and replacement report")
    assert client.post("/assets/new", data=data).status_code == 400
    app.config["INVENTORY_DEV_MODE"] = False
    assert client.get("/").status_code == 403
    app.config["INVENTORY_AUTHORIZER"] = lambda action: action == "view"
    assert client.get("/").status_code == 200
    assert client.get("/assets/new").status_code == 403
    print("PASS: local mode guard, CSRF and authorization integration hook")
    legacy = Path(folder) / "legacy.db"
    conn = sqlite3.connect(legacy)
    conn.execute("CREATE TABLE assets (asset_id TEXT PRIMARY KEY COLLATE NOCASE NOT NULL, device_type TEXT NOT NULL, serial_number TEXT NOT NULL, employee TEXT, status TEXT NOT NULL)")
    conn.execute("INSERT INTO assets VALUES ('LEGACY','Laptop','FAKE-LEGACY',NULL,'Available')")
    conn.commit()
    conn.close()
    init_db(legacy)
    conn = get_connection(legacy)
    try:
        old = conn.execute("SELECT * FROM assets WHERE asset_id='LEGACY'").fetchone()
        assert old["serial_number"] == "FAKE-LEGACY" and old["maintenance_notes"] == "" and old["replacement_needed"] == 0
    finally:
        conn.close()
    print("PASS: database migration preserves existing records")
print("ALL INVENTORY TESTS PASSED (local development; team security integration pending).")
