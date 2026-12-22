"""CYB350 Group C inventory application."""
import os
from pathlib import Path
import secrets
import sqlite3
from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for
from database import DB_PATH, get_connection, init_db
from werkzeug.security import generate_password_hash, check_password_hash

STATUSES = ("Available", "Assigned", "Maintenance", "Damaged", "Retired")
NON_ASSIGNED = tuple(s for s in STATUSES if s != "Assigned")

def create_app(config=None):
    app = Flask(__name__)
    app.config.update(
        DATABASE=DB_PATH,
        SECRET_KEY=os.environ.get("INVENTORY_SECRET_KEY") or secrets.token_hex(32),
        INVENTORY_DEV_MODE=os.environ.get("INVENTORY_DEV_MODE") == "1",
        INVENTORY_AUTHORIZER=None,
        BOOTSTRAP_AVAILABLE=(Path(__file__).parent / "static" / "bootstrap.min.css").is_file(),
        MAX_CONTENT_LENGTH=32768,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("INVENTORY_HTTPS") == "1",
    )
    if config:
        app.config.update(config)
    if app.config["INVENTORY_DEV_MODE"]:
        app.config["TRUSTED_HOSTS"] = ["localhost", "127.0.0.1", "[::1]"]
    init_db(app.config["DATABASE"])

    def db():
        if "inventory_db" not in g:
            g.inventory_db = get_connection(app.config["DATABASE"])
        return g.inventory_db

    @app.teardown_appcontext
    def close_db(error=None):
        conn = g.pop("inventory_db", None)
        if conn is not None:
            conn.close()

    def current_user():
        user_id = session.get("user_id")

        if user_id is None:
            return None

        return db().execute(
            "SELECT user_id, username, role FROM users WHERE user_id = ?",
            (user_id,)
        ).fetchone()
        
    def log_action(action, asset_id, details=""):
        user = current_user()

        if user is None:
            abort(403)

        db().execute(
            """INSERT INTO audit_logs
               (username, action, asset_id, details)
               VALUES (?, ?, ?, ?)""",
            (user["username"], action, asset_id, details)
        )
        
    def authorize(action):
        user = current_user()

        if user is None:
            return False

        permissions = {
            "admin": {"view", "edit", "report", "delete"},
            "it_staff": {"view", "edit"},
            "management": {"view", "report"}
        }

        return action in permissions.get(user["role"], set())

    if app.config["INVENTORY_AUTHORIZER"] is None:
        app.config["INVENTORY_AUTHORIZER"] = authorize
    
    def permitted(action):
        # Security engineer supplies an authorizer based on authenticated identity/role.
        authorize = app.config["INVENTORY_AUTHORIZER"]
        if callable(authorize):
            return bool(authorize(action))
        return app.config["INVENTORY_DEV_MODE"] and request.remote_addr in ("127.0.0.1", "::1")

    def csrf_token():
        if "inventory_csrf" not in session:
            session["inventory_csrf"] = secrets.token_hex(32)
        return session["inventory_csrf"]

    @app.context_processor
    def ui_helpers():
        return dict(csrf_token=csrf_token, permitted=permitted)

    @app.before_request
    def protect_inventory():
        if request.endpoint in (None, "static"):
            return

        if request.method == "POST":
            expected = session.get("inventory_csrf", "")
            submitted = request.form.get("csrf_token", "")

            if not expected or not secrets.compare_digest(
                expected.encode(), submitted.encode()
            ):
                abort(400, description="Invalid form token.")

        if request.endpoint == "login":
            return

        if current_user() is None:
            return redirect(url_for("login"))

        if request.endpoint == "logout":
            return

        action = {
            "home": "view",
            "reports": "report",
            "delete_asset": "delete"
        }.get(request.endpoint, "edit")

        if not permitted(action):
            abort(403)

    def counts():
        result = {status: 0 for status in STATUSES}
        for row in db().execute("SELECT status, COUNT(*) AS total FROM assets GROUP BY status"):
            result[row["status"]] = row["total"]
        return result

    def asset_or_404(asset_id):
        row = db().execute("SELECT * FROM assets WHERE asset_id = ?", (asset_id,)).fetchone()
        if row is None:
            abort(404)
        return row

    def invalid_response(message, status=400):
        return render_template("error.html", message=message), status

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")

            user = db().execute(
                "SELECT * FROM users WHERE username = ?",
                (username,)
            ).fetchone()

            if user and check_password_hash(
                user["password_hash"], password
            ):
                session.clear()
                session["user_id"] = user["user_id"]
                flash("Login successful.")
                return redirect(url_for("home"))

            flash("Invalid username or password.")

        return render_template("login.html")

    @app.route("/logout", methods=["POST"])
    def logout():
        session.clear()
        flash("You have been logged out.")
        return redirect(url_for("login"))
        
    @app.route("/")
    def home():
        q = request.args.get("q", "").strip()[:120]
        rows = db().execute("""
            SELECT * FROM assets
            WHERE ? = '' OR instr(lower(asset_id), lower(?)) > 0
            OR instr(lower(device_type), lower(?)) > 0
            OR instr(lower(serial_number), lower(?)) > 0
            OR instr(lower(coalesce(employee, '')), lower(?)) > 0
            OR instr(lower(status), lower(?)) > 0
            ORDER BY asset_id
        """, (q,) * 6).fetchall()
        summary = counts()
        return render_template("index.html", assets=rows, q=q, counts=summary,
                               total=sum(summary.values()))

    def fields():
        asset_id = request.form.get("asset_id", "").strip()
        device = request.form.get("device_type", "").strip()
        serial = request.form.get("serial_number", "").strip()
        status = request.form.get("status", "").strip()
        notes = request.form.get("maintenance_notes", "").strip()
        replace = 1 if request.form.get("replacement_needed") == "1" else 0
        if not device or not serial or len(device) > 100 or len(serial) > 100:
            raise ValueError("Enter a device type and serial number (maximum 100 characters each).")
        if len(notes) > 500:
            raise ValueError("Maintenance notes must be 500 characters or fewer.")
        return asset_id, device, serial, status, notes, replace

    @app.route("/assets/new", methods=["GET", "POST"])
    def create_asset():
        if request.method == "GET":
            return render_template("asset_form.html", asset=None, statuses=NON_ASSIGNED)
        try:
            import re
            asset_id, device, serial, status, notes, replace = fields()
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", asset_id):
                raise ValueError("Use an asset ID of 1-64 letters, numbers, periods, dashes or underscores.")
            if status not in NON_ASSIGNED:
                raise ValueError("Choose a valid status. Use Assign to assign equipment.")
        except ValueError as error:
            return invalid_response(str(error))
        try:
            with db():
                db().execute("""INSERT INTO assets
                    (asset_id, device_type, serial_number, status, maintenance_notes, replacement_needed)
                    VALUES (?, ?, ?, ?, ?, ?)""", (asset_id, device, serial, status, notes, replace))

                log_action(
                    "CREATE",
                    asset_id,
                    f"Created asset: {device}, Serial: {serial}, Status: {status}, Maintenance notes: {notes}, Replacement needed: {replace}"
                )

        except sqlite3.IntegrityError:
            return invalid_response("An asset with that ID already exists.", 409)
        flash("Asset created.")
        return redirect(url_for("home"))

    @app.route("/assets/<asset_id>/edit", methods=["GET", "POST"])
    def edit_asset(asset_id):
        asset = asset_or_404(asset_id)
        if request.method == "GET":
            statuses = ("Assigned",) if asset["status"] == "Assigned" else NON_ASSIGNED
            return render_template("asset_form.html", asset=asset, statuses=statuses)
        try:
            _, device, serial, status, notes, replace = fields()
            if asset["status"] == "Assigned" and status != "Assigned":
                raise ValueError("Return the assigned asset before changing its status.")
            if asset["status"] != "Assigned" and status not in NON_ASSIGNED:
                raise ValueError("Use Assign to assign equipment.")
        except ValueError as error:
            return invalid_response(str(error))
        with db():
            result = db().execute("""UPDATE assets SET device_type=?, serial_number=?, status=?,
                maintenance_notes=?, replacement_needed=? WHERE asset_id=? AND status=?""",
                (device, serial, status, notes, replace, asset_id, asset["status"]))

            if result.rowcount != 1:
                return invalid_response("The asset changed. Refresh the dashboard.", 409)

            log_action(
                "UPDATE",
                asset_id,
                f"Device: {asset['device_type']} -> {device}; "
                f"Serial: {asset['serial_number']} -> {serial}; "
                f"Status: {asset['status']} -> {status}; "
                f"Notes: {asset['maintenance_notes']} -> {notes}; "
                f"Replacement: {asset['replacement_needed']} -> {replace}"
            )
        flash("Asset updated.")
        return redirect(url_for("home"))

    @app.route("/assets/<asset_id>/assign", methods=["POST"])
    def assign_asset(asset_id):
        asset_or_404(asset_id)
        employee = request.form.get("employee", "").strip()
        if not employee or len(employee) > 120:
            return invalid_response("Enter a fictional employee name (maximum 120 characters).")
        with db():
            result = db().execute("""UPDATE assets SET employee=?, status='Assigned'
                WHERE asset_id=? AND status='Available'""", (employee, asset_id))

            if result.rowcount != 1:
                return invalid_response("Only available assets can be assigned.", 409)

            log_action(
                "ASSIGN",
                asset_id,
                f"Assigned to {employee}; Status: Available -> Assigned"
            )
        flash("Equipment assigned.")
        return redirect(url_for("home"))

    @app.route("/assets/<asset_id>/return", methods=["POST"])
    def return_asset(asset_id):
        asset_or_404(asset_id)
        status = request.form.get("status", "Available")
        if status not in NON_ASSIGNED:
            return invalid_response("Choose a valid return status.")
        with db():
            result = db().execute("""UPDATE assets SET employee=NULL, status=?
                WHERE asset_id=? AND status='Assigned'""", (status, asset_id))

            if result.rowcount != 1:
                return invalid_response("Only assigned equipment can be returned.", 409)

            log_action(
                "RETURN",
                asset_id,
                f"Equipment returned; Status: Assigned -> {status}; Employee cleared"
            )
        flash("Equipment returned.")
        return redirect(url_for("home"))

    @app.route("/assets/<asset_id>/delete", methods=["POST"])
    def delete_asset(asset_id):
        if not permitted("delete"):
            abort(403)

        with db():
            db().execute("BEGIN IMMEDIATE")
            asset = asset_or_404(asset_id)

            db().execute(
                "DELETE FROM assets WHERE asset_id = ?",
                (asset_id,)
            )

            log_action(
                "DELETE",
                asset_id,
                f"Deleted asset: {asset['device_type']}; "
                f"Serial: {asset['serial_number']}; "
                f"Status: {asset['status']}; "
                f"Employee: {asset['employee']}"
            )

        flash("Asset deleted successfully.")
        return redirect(url_for("home"))
        
    @app.route("/reports")
    def reports():
        summary = counts()
        attention = db().execute("""SELECT * FROM assets WHERE status IN
            ('Damaged', 'Retired', 'Maintenance') OR replacement_needed=1
            OR length(trim(maintenance_notes)) > 0 ORDER BY status, asset_id""").fetchall()
        return render_template("reports.html", counts=summary, total=sum(summary.values()),
                               assets=attention)

    return app

app = create_app()

if __name__ == "__main__":
    if not app.config["INVENTORY_DEV_MODE"]:
        raise SystemExit("Set INVENTORY_DEV_MODE=1 for local development only.")
    app.run(host="127.0.0.1", port=5000, debug=False)
