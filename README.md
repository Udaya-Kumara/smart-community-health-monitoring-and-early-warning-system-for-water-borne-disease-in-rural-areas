# Government Health Monitoring Portal
**Live demo:** https://smart-community-health-monitoring-and-vxsh.onrender.com

A village/district-level disease surveillance system built with Flask and MySQL, for an MCA Final Year Project.

## Status: Phase 1–6 complete (all build phases done)

**Phase 1:**
- Full normalized MySQL schema (`database/schema.sql`) + seed data (`database/seed_data.sql`)
- Project skeleton with clean separation of routes / models / database / utils
- Working authentication module: login, logout, session management, bcrypt password hashing, CSRF protection, role-aware session
- Professional dashboard: KPI cards, Chart.js line/doughnut/bar charts, district-wise summary table, recent-cases table — all fed by live MySQL queries (no mock data)
- Blue/Green/White government-portal visual theme, responsive sidebar + topbar layout
- Custom 403/404/500 error pages

**Phase 2 — Disease Records module:**
- Full case-record CRUD (add / edit / delete), each wired directly to MySQL
- Search (patient/disease/village) + multi-field filters (disease, village, status, date range)
- Pagination (10 records/page)
- Verification workflow: District Officers/Admins mark cases as verified, timestamped and attributed
- Role-based scoping: Health Workers see/add only their own village's cases; District Officers see their district; Admin/Viewer see everything
- Every action (create/update/delete/verify) is written to `audit_logs`

**Phase 3 — Reports module:**
- Village-wise Statistics page: per-village case totals, status breakdown, population-normalized cases-per-1000 rate, filterable by district/disease/date range
- District-wise Report page: district summary table + bar chart, with block-level drill-down
- Disease Trend Analysis page: multi-disease line chart of monthly case counts, plus a severity-level breakdown chart

**Phase 4 — Export & Print:**
- PDF export (`reportlab`) and Excel export (`openpyxl`) for the Disease Records list, Village Report, and District Report — respects active filters
- Print-friendly stylesheet that hides sidebar/topbar/filter forms when printing
- Every export is written to `audit_logs`

**Phase 5 — User Management & Audit Log (Admin only):**
- Full user CRUD, role/scope assignment, admin password reset, activate/deactivate (with self-deactivation guard)
- Deactivated users are blocked at login with a clear message
- Audit Log viewer page: filterable by user, action type, and date range

**Phase 6 — Polish pass (edge cases, error handling, responsiveness, security):**
- **Fixed a real crash bug**: `patient_age` is a `TINYINT UNSIGNED` in MySQL (max 255); submitting an age like `999` overflowed the column and crashed with an unhandled 500. Added a form-level `NumberRange(0, 120)` validator matching the DB's `CHECK` constraint, so it now shows a clean inline error instead.
- **Future case dates** were previously accepted silently (e.g. `2099-01-01`). Now rejected with a clear message.
- **Defense-in-depth error handling**: record create/update now catch DB-level errors and show a friendly flash message instead of a raw 500, on top of the form-level validation that already catches most bad input (e.g. WTForms' `SelectField` choice validation rejects a tampered/invalid disease or village ID before it ever reaches the database).
- **Friendly error pages** added for 400 (e.g. expired/invalid form session) in addition to the existing 403/404/500.
- **Responsive layout fixed**: several filter bars and forms were hard-coded to 6–7 fixed grid columns, which would overflow badly on a phone screen. Replaced with reusable `auto-fit` CSS grid utility classes (`.filter-grid`, `.form-grid-2`, `.form-grid-3`) plus a mobile breakpoint that stacks the dashboard's side-by-side chart panels on narrow screens.
- **Security hardening**:
  - `SESSION_COOKIE_SECURE` is now environment-toggleable (set `SESSION_COOKIE_SECURE=true` once deployed behind HTTPS)
  - `MAX_CONTENT_LENGTH` caps request bodies at 2MB (this app has no file uploads, so legitimate requests are always small)
  - **Brute-force login lockout**: after 5 failed login attempts for the same username within 15 minutes, further attempts are blocked (even with the correct password) until the window passes. Failed attempts are logged as a new `LOGIN_FAILED` audit action. Verified the lockout is scoped per-username (a locked-out account doesn't affect other users' ability to log in).
- All of the above was verified against a live server with real HTTP requests and real MySQL data — not just written and assumed correct. Full regression sweep of all 9 authenticated pages plus both export endpoints confirmed no breakage from any of these changes.

## Where things live now (full module map)
```
models/        user_model, audit_model, dashboard_model, disease_model,
                geography_model, record_model, report_model
routes/        auth_routes, dashboard_routes, record_routes, report_routes,
                user_routes, audit_routes
templates/     auth/, dashboard/, records/, reports/, users/, partials/, errors/
services/      export_service.py (PDF/Excel builders, reused by records + reports)
```

## Known scope boundaries (worth mentioning to your examiner)
- Brute-force lockout is a basic per-username counter over the audit log, not a dedicated rate-limiter — sufficient for a college project's threat model, but a production deployment would typically add IP-based throttling too (e.g. via a reverse proxy or Flask-Limiter).
- The dev server (`app.run()`) is for development only; a real deployment should sit behind a WSGI server (gunicorn/uwsgi) and a reverse proxy (nginx), as noted in Flask's own startup warning.

**Coming next (documentation deliverables):** Professional Project Report, PPT Presentation, Viva Q&A. The Installation Guide is already covered above; this README doubles as it.

## Tech Stack
Flask 3 · MySQL 8 (raw SQL via `mysql-connector-python`, no ORM) · Flask-WTF (CSRF + forms) · bcrypt · Chart.js · Font Awesome

## Installation

1. **Create a virtual environment and install dependencies**
   ```bash
   python3 -m venv venv
   source venv/bin/activate      # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Set up MySQL**
   ```bash
   mysql -u root -p < database/schema.sql
   mysql -u root -p < database/seed_data.sql
   ```

3. **Configure environment variables** (create a `.env` or export directly)
   ```bash
   export MYSQL_HOST=localhost
   export MYSQL_USER=root
   export MYSQL_PASSWORD=your_mysql_password
   export MYSQL_DB=health_monitoring_portal
   export SECRET_KEY=some-long-random-string
   ```

4. **Run the app**
   ```bash
   python3 app.py
   ```
   Visit `http://localhost:5000`

## Test Accounts

| Role             | Username  | Password     |
|------------------|-----------|--------------|
| Admin            | admin     | Admin@123    |
| District Officer | officer1  | Officer@123  |
| Health Worker    | worker1   | Worker@123   |
| Viewer           | viewer1   | Viewer@123   |

## Folder Structure

```
health_portal/
├── app.py                  # Application factory + blueprint registration
├── config.py                # Config (env-driven)
├── forms.py                  # Flask-WTF forms (CSRF + validation)
├── requirements.txt
├── database/
│   ├── db.py                 # Connection pool + safe query helper
│   ├── schema.sql            # Full normalized DB schema
│   └── seed_data.sql         # Roles, geography, diseases, test users, sample cases
├── models/                   # Raw-SQL data access layer (one file per entity)
│   ├── user_model.py
│   ├── audit_model.py
│   └── dashboard_model.py
├── routes/                   # Blueprints (thin controllers, no SQL here)
│   ├── auth_routes.py
│   └── dashboard_routes.py
├── utils/
│   ├── security.py           # bcrypt hashing
│   ├── decorators.py         # login_required / role_required
│   └── validators.py         # input validation helpers
├── static/
│   ├── css/style.css         # Design system (Blue/Green/White theme)
│   └── js/
└── templates/
    ├── base.html              # Sidebar + topbar shell
    ├── auth/login.html
    ├── dashboard/index.html
    ├── partials/               # sidebar, topbar, flash messages
    └── errors/                 # 403, 404, 500
```

## Database Design Notes

- Geographic hierarchy is normalized: `districts → blocks → villages` (3NF, avoids repeating district/block names on every village row).
- `disease_records` is the core transactional table, with foreign keys to `diseases`, `villages`, and `users` (both the reporter and the verifying officer).
- `roles` is a lookup table rather than a hardcoded string, so permissions and role lists stay data-driven.
- `audit_logs` gives traceability for who did what, for accountability in a government system.
- Indexes are placed on foreign keys and frequently filtered columns (`case_date`, `case_status`) to keep report queries fast as data grows.
