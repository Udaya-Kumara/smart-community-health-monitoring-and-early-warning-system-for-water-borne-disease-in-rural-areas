# Government Health Monitoring Portal

A village and district level disease surveillance system built with Flask and MySQL, developed as an MCA final year project. Health workers record disease cases, district officers verify them, and administrators see reports, trends and an audit trail.

**Live demo:** https://smart-community-health-monitoring-and-vxsh.onrender.com

The demo runs on a free hosting plan, so the first visit after a quiet period can take about a minute to load.

## Features

- **Disease records:** add, edit and delete cases, with search by patient, disease or village, filters for disease, village, status and date range, and 10 records per page.
- **Verification workflow:** district officers and admins mark a case as verified. The verifier and the time are recorded.
- **Role-based scoping:** health workers see and add only their own village's cases. District officers see their district. Admins and viewers see everything.
- **Dashboard:** KPI cards, line, doughnut and bar charts (Chart.js), a district-wise summary and recent cases, all from live database queries.
- **Reports:**
  - village-wise statistics with a cases-per-1000 rate normalized by population
  - district report with block-level drill-down
  - disease trend analysis (monthly case counts per disease, plus severity breakdown)
- **Export and print:** PDF (ReportLab) and Excel (openpyxl) export for records and reports, respecting the active filters, and a print-friendly stylesheet.
- **User management (admin):** create and edit users, assign role and area, reset passwords, activate or deactivate accounts.
- **Audit log:** every create, update, delete, verify, export and failed login is recorded and can be filtered by user, action and date.
- **Security:** bcrypt password hashing, CSRF protection on all forms, form validation, login lockout after 5 failed attempts for a username within 15 minutes, a request size limit, and a `SECRET_KEY` that the app requires at startup.
- **Interface:** responsive layout, and custom 400, 403, 404 and 500 pages.

## Tech stack

- **Backend:** Python, Flask 3, Flask-WTF, bcrypt
- **Database:** MySQL 8, queried with raw SQL through `mysql-connector-python` and a connection pool (no ORM)
- **Frontend:** Jinja templates, Chart.js, Font Awesome, a custom CSS theme
- **Deployment:** Render, with a TiDB Cloud (MySQL-compatible) database

## Roles

| Role | What they can do |
|---|---|
| Admin | Everything: all records and reports, user management, audit log |
| District Officer | Records in their district, and verifying cases |
| Health Worker | Add and manage cases for their own village |
| Viewer | Can view data across all areas |

## Demo access

Sign in to the live demo with any of these accounts. The data is sample data only, so please do not enter real personal or health information.

| Role | Username | Password |
|---|---|---|
| Admin | `admin` | `Admin@123` |
| District Officer | `officer1` | `Officer@123` |
| Health Worker | `worker1` | `Worker@123` |
| Viewer | `viewer1` | `Viewer@123` |

After 5 failed sign-ins for a username, that account is locked for 15 minutes. If you see a lockout message, wait and try again.

## Run it locally

You need Python 3 and MySQL 8.

1. **Create a virtual environment and install dependencies**

   ```
   python -m venv venv
   venv\Scripts\activate          # macOS/Linux: source venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Create the database**

   ```
   mysql -u root -p < database/schema.sql
   mysql -u root -p < database/seed_data.sql
   ```

   Create your own user accounts after setup. Do not reuse sample passwords.

3. **Set environment variables**

   PowerShell:

   ```
   $env:MYSQL_HOST="localhost"
   $env:MYSQL_USER="root"
   $env:MYSQL_PASSWORD="your_mysql_password"
   $env:MYSQL_DB="health_monitoring_portal"
   $env:SECRET_KEY="a-long-random-string"
   ```

   macOS/Linux: use `export NAME=value` for the same variables.

   The app will not start without `SECRET_KEY`. When serving over HTTPS, also set `SESSION_COOKIE_SECURE=true`.

4. **Run**

   ```
   python app.py
   ```

   Open http://localhost:5000

## Project structure

```
health_portal/
  app.py              application factory and blueprint registration
  config.py           settings read from environment variables
  forms.py            Flask-WTF forms (CSRF and validation)
  database/           connection pool, schema.sql, seed_data.sql
  models/             raw-SQL data access, one file per entity
  routes/             blueprints: auth, dashboard, records, reports, users, audit
  services/           PDF and Excel export builders
  utils/              password hashing, decorators, validators
  static/             CSS and JavaScript
  templates/          Jinja templates
```

## Database design

- The geography is normalized as districts, blocks and villages.
- `disease_records` is the core table. It links to diseases, villages, and users (both the reporter and the verifying officer).
- `roles` is a lookup table, so roles stay data-driven instead of hardcoded.
- `audit_logs` records who did what, for accountability.
- Indexes are on foreign keys and on frequently filtered columns such as `case_date` and `case_status`.

## Known limitations

- The login lockout is a per-username counter based on the audit log. A production system would add IP-based rate limiting too, for example with Flask-Limiter or a reverse proxy.
- The built-in Flask server is for development. A production deployment should run behind a WSGI server such as gunicorn.