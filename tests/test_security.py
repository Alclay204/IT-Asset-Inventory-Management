import os
import tempfile
import unittest

from werkzeug.security import generate_password_hash
from app import create_app
from database import get_connection


class SecurityTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(
            self.temp_dir.name, "test_inventory.db"
        )

        self.app = create_app({
            "TESTING": True,
            "DATABASE": self.db_path,
            "SECRET_KEY": "testing-secret-key",
            "INVENTORY_DEV_MODE": False,
            "SESSION_COOKIE_SECURE": False
        })

        self.client = self.app.test_client()

        conn = get_connection(self.db_path)

        users = [
            ("testadmin", "admin"),
            ("teststaff", "it_staff"),
            ("testmanager", "management")
        ]

        for username, role in users:
            conn.execute(
                """INSERT INTO users
                   (username, password_hash, role)
                   VALUES (?, ?, ?)""",
                (
                    username,
                    generate_password_hash("TestPassword123!"),
                    role
                )
            )

        conn.commit()
        conn.close()

    def tearDown(self):
        self.temp_dir.cleanup()

    def csrf_token(self):
        self.client.get("/login")

        with self.client.session_transaction() as session:
            return session["inventory_csrf"]

    def login(self, username, password="TestPassword123!"):
        return self.client.post("/login", data={
            "username": username,
            "password": password,
            "csrf_token": self.csrf_token()
        })

    def test_unauthenticated_access(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.location)

    def test_valid_login(self):
        response = self.login("testadmin")
        self.assertEqual(response.status_code, 302)

        with self.client.session_transaction() as session:
            self.assertIn("user_id", session)

    def test_invalid_login(self):
        self.login("testadmin", "WrongPassword")

        with self.client.session_transaction() as session:
            self.assertNotIn("user_id", session)

    def test_password_hashing(self):
        conn = get_connection(self.db_path)

        user = conn.execute(
            "SELECT password_hash FROM users WHERE username=?",
            ("testadmin",)
        ).fetchone()

        conn.close()
    def test_admin_permissions(self):
        self.login("testadmin")

        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/assets/new").status_code, 200)
        self.assertEqual(self.client.get("/reports").status_code, 200)

    def test_it_staff_permissions(self):
        self.login("teststaff")

        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/assets/new").status_code, 200)

        response = self.client.post(
            "/assets/TEST001/delete",
            data={"csrf_token": self.csrf_token()}
        )

        self.assertEqual(response.status_code, 403)

    def test_management_permissions(self):
        self.login("testmanager")

        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/reports").status_code, 200)
        self.assertEqual(self.client.get("/assets/new").status_code, 403)
        self.assertEqual(
            self.client.get("/assets/TEST001/edit").status_code,
            403
        )

        response = self.client.post(
            "/assets/TEST001/delete",
            data={"csrf_token": self.csrf_token()}
        )

        self.assertEqual(response.status_code, 403)

        self.assertNotEqual(
            user["password_hash"], "TestPassword123!"
        )
    def test_missing_csrf_token(self):
        self.login("testadmin")

        response = self.client.post(
            "/assets/new",
            data={"asset_id": "TEST001"}
        )

        self.assertEqual(response.status_code, 400)

    def test_invalid_csrf_token(self):
        self.login("testadmin")

        response = self.client.post(
            "/assets/new",
            data={"csrf_token": "invalid-token"}
        )

        self.assertEqual(response.status_code, 400)

    def test_logout(self):
        self.login("testadmin")

        response = self.client.post(
            "/logout",
            data={"csrf_token": self.csrf_token()}
        )

        self.assertEqual(response.status_code, 302)

        with self.client.session_transaction() as session:
            self.assertNotIn("user_id", session)

        response = self.client.get("/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.location)
      
    def test_audit_logging(self):
        self.login("testadmin")

        response = self.client.post(
            "/assets/new",
            data={
                "csrf_token": self.csrf_token(),
                "asset_id": "TEST001",
                "device_type": "Laptop",
                "serial_number": "SN123456",
                "status": "Available",
                "maintenance_notes": ""
            }
        )

        self.assertEqual(response.status_code, 302)

        conn = get_connection(self.db_path)

        log = conn.execute(
            """SELECT * FROM audit_logs
               WHERE asset_id=? AND action=?""",
            ("TEST001", "CREATE")
        ).fetchone()

        conn.close()

        self.assertIsNotNone(log)
        self.assertEqual(log["username"], "testadmin")
        self.assertEqual(log["action"], "CREATE")
        self.assertIsNotNone(log["timestamp"])

    def test_delete_audit_logging(self):
        self.login("testadmin")

        conn = get_connection(self.db_path)

        conn.execute(
            """INSERT INTO assets
               (asset_id, device_type, serial_number, status)
               VALUES (?, ?, ?, ?)""",
            ("TEST002", "Laptop", "SN654321", "Available")
        )

        conn.commit()
        conn.close()

        response = self.client.post(
            "/assets/TEST002/delete",
            data={"csrf_token": self.csrf_token()}
        )

        self.assertEqual(response.status_code, 302)

        conn = get_connection(self.db_path)

        log = conn.execute(
            """SELECT * FROM audit_logs
               WHERE asset_id=? AND action=?""",
            ("TEST002", "DELETE")
        ).fetchone()

        asset = conn.execute(
            "SELECT * FROM assets WHERE asset_id=?",
            ("TEST002",)
        ).fetchone()

        conn.close()

        self.assertIsNotNone(log)
        self.assertEqual(log["username"], "testadmin")
        self.assertIsNone(asset)


if __name__ == "__main__":
    unittest.main()
