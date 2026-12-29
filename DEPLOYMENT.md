# Deployment Guide – IT Asset and Inventory Management System

CYB350 Group C | Deployment Engineer: Ankush Vinayak

## Status
The app is NOT approved for deployment. Deploy only after security integration
(authentication, role-based access, audit logging) and testing are complete.
Use fictional data only. Never publish credentials, secret keys, personal
information, or live database files in this public repository.

## 1. Environment
- Host: Windows machine or virtual machine on the internal network
- Python with a virtual environment (.venv)
- Dependencies pinned in requirements.txt
- Database: SQLite, stored in the instance/ folder (ignored by Git)
- Production server: Waitress (Windows-compatible WSGI server)
- Service account: dedicated non-admin Windows user

## 2. Setup (Windows PowerShell, from the repository folder)
1. python -m venv .venv
2. .\.venv\Scripts\python.exe -m pip install -r requirements.txt
3. .\.venv\Scripts\python.exe -m pip install waitress
4. Run tests: .\.venv\Scripts\python.exe test_inventory.py

## 3. Production hosting
- Start command: .\.venv\Scripts\waitress-serve.exe --host 0.0.0.0 --port 8080 app:app
- Run as a Windows service with NSSM: automatic startup, startup directory set
  to the repository folder, logs written to logs/ with rotation
- Access is limited to the internal network. The firewall allows only TCP 8080
  on Private and Domain profiles.
- INVENTORY_DEV_MODE must NOT be set in production.
- The Flask development server (python app.py) must never be exposed.
- If no authorizer is configured and dev mode is off, the app rejects all
  requests (fails closed). This is expected until security integration is done.

## 4. Environment configuration
Values are set on the host only, never in the repository.
- Strong persistent secret key (name to be confirmed by Security Engineer)
- Production cookie settings (to be confirmed by Security Engineer)
- Database path
- app.config["INVENTORY_AUTHORIZER"] supplied by the Security Engineer
  (receives view, edit or report and validates the user's role)
- CSRF token check on mutation routes is preserved or replaced with approved
  protection
- Placeholder names are listed in .env.example

## 5. Static files
- Bootstrap CSS must be served locally from the static/ folder if the
  download was unavailable, so the app does not depend on internet access.

## 6. Backup and restore
Backup
- scripts/backup.py uses the SQLite backup API, which is safe while the app runs.
- Runs daily through Windows Task Scheduler.
- Backups are saved outside the repository (C:\inventory_backups) with the date
  in the filename. Keep several recent copies.
Restore
1. Stop the InventoryApp service.
2. Copy the chosen backup over the database file in instance/.
3. Start the service.
4. Verify records, assignments and maintenance fields.
- Test the restore with fictional data and record how long it takes.

## 7. Rollback
- Take a backup before every deployment.
- Keep the previous release so it can be restored if the new one fails.

## 8. Pre-deployment checklist
- [ ] Security integration complete (authentication, role enforcement, audit logs)
- [ ] Automated tests pass
- [ ] Browser workflows and end-to-end security verified in team review
- [ ] INVENTORY_DEV_MODE not set
- [ ] Secrets and cookie settings configured on the host
- [ ] Bootstrap CSS served locally
- [ ] Firewall limited to the internal network
- [ ] Backup and restore tested
- [ ] Pull request reviewed and merged

## 9. Team workflow
- Pull the latest changes, work in a separate branch, and open a pull request
  for review.
- Update the assigned GitHub Issues as each task is completed.
