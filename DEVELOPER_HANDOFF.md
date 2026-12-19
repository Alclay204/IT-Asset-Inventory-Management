# Developer handoff — CYB350 Group C

Implemented inventory functionality for issues #15–#19. Only fictional data may be used. Run the automated tests before review.

## Local setup (Windows PowerShell)
- In the repository, make a Python virtual environment with `python -m venv .venv`.
- Install the group's existing pinned dependencies with `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`.
- Run tests with `.\.venv\Scripts\python.exe test_inventory.py`.
- For local development only: `$env:INVENTORY_DEV_MODE = "1"` then `.\.venv\Scripts\python.exe app.py`. Open http://127.0.0.1:5000. Stop with Ctrl+C.

The five original SQLite fields are preserved. Two fields (maintenance notes and replacement flag) are added idempotently. Asset IDs are case-insensitive and immutable; assignments are restricted to available assets, and returns clear the current employee. No real data is seeded. The `instance/` database remains ignored.

## Security and deployment integration — not implemented by developer
The app is not deployable as a secure multi-user application yet. The local development switch is explicitly opt-in; keep it off when integrating or deploying. Requests fail closed when no authorizer is configured and local development mode is off.
- Security engineer: supply `app.config["INVENTORY_AUTHORIZER"]` as a callable receiving a capability (`view`, `edit`, `report`); it must validate the authenticated user's role. Adjust the inventory request guard to exempt newly added login/logout routes as appropriate. Configure a strong persistent secret and production cookie settings. The existing mutation routes include a CSRF token check; preserve it or replace it with your approved protection.
- Security engineer: implement audit logs for create, edit, assignment, return, and future admin-only deletion in the same database transactions as the associated mutations. Deletion is not provided by the developer routes. Test authentication and role enforcement with actual roles.
- Deployment engineer: configure a production WSGI server/internal access, backup and restore, environment configuration, and local Bootstrap CSS if the download was unavailable. Do not deploy the development mode or expose the Flask development server. 

The automated tests use temporary databases and test-client request timing, not browser/network latency. Final team review should verify browser workflows and end-to-end security.
