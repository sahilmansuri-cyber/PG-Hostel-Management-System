# PG / Hostel Management System

A beginner-friendly full stack Flask application for managing PGs, rooms, tenants, bookings, rent payments, complaints, notices, and reports.

## Features

- Admin and tenant authentication with Flask-Login
- Password hashing with Werkzeug
- MySQL database using SQLAlchemy ORM
- Admin dashboard with Chart.js
- CRUD for PGs, rooms, tenants, staff, and notices
- Booking workflow with capacity checks
- Monthly rent generation, dummy payment, and PDF receipts
- Complaint workflow with status and resolution
- Search by tenant name, room, mobile, and Aadhaar
- PDF and Excel report exports
- Bootstrap 5 responsive UI with SweetAlert notifications

## Setup

1. Create the database in MySQL:

```sql
CREATE DATABASE pg_hostel_management;
```

2. Create and activate a virtual environment:

```bash
python -m venv venv
venv\Scripts\activate
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Set your database URL if your MySQL password is not `password`:

```bash
set DATABASE_URL=mysql+pymysql://root:your_password@localhost/pg_hostel_management
```

5. Run the app:

```bash
python app.py
```

The app auto-creates tables and inserts sample data on first run.

## Demo Logins

- Admin: `admin@pg.com` / `admin123`
- Tenant: `tenant@pg.com` / `tenant123`

## Project Structure

```text
project/
├── app.py
├── config.py
├── extensions.py
├── models.py
├── routes/
├── templates/
├── static/
│   ├── css/
│   ├── js/
│   └── images/
├── uploads/
├── database/
├── requirements.txt
├── README.md
└── schema.sql
```

## Notes

- `schema.sql` contains the complete MySQL table structure.
- Runtime exports use `reportlab` for PDF and `openpyxl` for Excel.
- For production, set a strong `SECRET_KEY`, disable debug mode, and restrict upload file types further.
