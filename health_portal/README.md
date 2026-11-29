# Smart Community Health Monitoring System

A web-based disease surveillance platform designed to support community health monitoring, disease reporting, risk identification, and early warning in rural Karnataka.

## Overview

The Smart Community Health Monitoring System helps health workers and district officers monitor reported disease cases and review disease trends through a centralized web application.

The application provides role-based access, disease record management, verification workflows, dashboards, reports, and data export functionality.

## Key Features

- **Role-Based Access Control:** Separate access for Admin, District Officer, Health Worker, and Viewer.
- **Disease Reporting:** Create, update, search, and manage disease case records.
- **Record Verification:** District Officers and Admins can review and verify submitted records.
- **Geographical Monitoring:** Organize health information by district, block, and village.
- **Dashboard:** View key statistics, recent cases, and disease summaries.
- **Disease Trend Analysis:** Monitor disease patterns through charts and reports.
- **Risk Identification:** Identify high-risk situations using configured case thresholds.
- **User Management:** Manage user accounts, roles, and account status.
- **Audit Logging:** Maintain records of important system activities.
- **Report Export:** Generate PDF and Excel reports.
- **Responsive Interface:** Access the application through desktop and mobile browsers.

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, Flask |
| Database | MySQL |
| Frontend | HTML, CSS, JavaScript |
| Templates | Jinja2 |
| Charts | Chart.js |
| Maps | Leaflet |
| Authentication | bcrypt |
| Form Security | Flask-WTF, CSRF |
| PDF Export | ReportLab |
| Excel Export | openpyxl |
| Machine Learning | scikit-learn |

## Project Structure

health_portal/
|-- app.py
|-- config.py
|-- forms.py
|-- requirements.txt
|-- database/
|   |-- db.py
|   |-- schema.sql
|-- models/
|-- routes/
|-- services/
|-- static/
|-- templates/
|-- utils/

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/Udaya-Kumara/Smart-Community-Health-Monitoring-System.git
cd Smart-Community-Health-Monitoring-System/health_portal
```

### 2. Create a virtual environment

Windows:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure MySQL

Create the database and tables using:

```bash
mysql -u root -p < database/schema.sql
```

Configure the following environment variables before starting the application:

```text
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_mysql_password
MYSQL_DB=health_monitoring_portal
SECRET_KEY=your_secure_random_secret
```

Do not commit passwords, secret keys, or private database records to GitHub.

**Note:** The database schema is included in this repository. The original local seed data is excluded because it contains test accounts and sample patient records. A sanitized seed-data file can be added separately.

### 5. Run the application

```bash
python app.py
```

Open the application at:

```text
http://127.0.0.1:5000
```

## Security Considerations

- Passwords are stored using bcrypt hashing.
- Forms use CSRF protection.
- Database operations use parameterized queries.
- Access is controlled through user roles.
- Important activities are recorded in audit logs.
- Secret keys and database credentials are configured through environment variables.

For production deployment, use a production WSGI server and HTTPS rather than Flask's development server.

## Important Note

This repository contains application source code and database schema. Any demonstration data must be clearly identified as sample data and must not be treated as real patient statistics.

## Future Enhancements

- Integration with real-time health reporting sources.
- Improved disease forecasting and outbreak prediction.
- Additional geographical visualizations.
- Deployment for wider public health monitoring.

## Repository

GitHub: https://github.com/Udaya-Kumara/Smart-Community-Health-Monitoring-System