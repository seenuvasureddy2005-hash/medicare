# MediCare – Smart Hospital Management System

A complete, modern, full-stack hospital management web application built with **Python, Flask, MySQL, Flask-SQLAlchemy, Flask-Migrate, HTML5, CSS3, and Vanilla JavaScript**.

> **Phase 1 (Local Delivery):** Designed to run locally on Windows 11 at `http://127.0.0.1:5000` with fictional hospital data. Public cloud deployment is Phase 2.

---

## Key Features
- **Public Hospital Website** (not a login wall): Hero section, About Us, Featured Departments, Live searchable/filterable Doctors directory, Services, Why Choose Us, persistent Contact Us form, responsive navigation & footer.
- **4 Role-Based Portals:**
  - **Admin:** KPIs, revenue summary, CRUD for Doctors, Patients, Departments, Receptionists, Appointments, Billing/Payments, Analytics Reports, Contact Inquiries, User account activation.
  - **Doctor:** Today's & upcoming appointments, authorized assigned patients & medical histories, consultation notes/diagnosis, multi-item e-prescriptions, availability profile.
  - **Patient:** Self-registration, profile editing, doctor search, interactive live slot booking, eligible cancellations, private records, prescriptions, bills & payment history.
  - **Receptionist:** Walk-in patient registration, search/editing, doctor availability checker, appointment scheduling/confirming, billing & payment collection.
- **Double-Booking Prevention:** Database-level unique constraint on `active_slot_key` (cleared when Cancelled/Rejected so freed slots can be rebooked safely).
- **Security:** `pbkdf2:sha256` password hashing (Werkzeug), CSRF protection (`Flask-WTF`), `HttpOnly`/`SameSite=Lax` sessions, strict role & ownership checks, SQLAlchemy parameterized queries.

---

## Demo Login Credentials (Fictional Simulation)

> **Security Note:** Change these initial passwords immediately before any shared or production use.

| Role | Email | Password |
|------|-------|----------|
| **Admin** | `admin@medicare.local` | `Admin@123` |
| **Doctor** (Cardiology) | `dr.ananya@medicare.local` | `Doctor@123` |
| **Doctor** (Neurology) | `dr.vikram@medicare.local` | `Doctor@123` |
| **Doctor** (Pediatrics) | `dr.meera@medicare.local` | `Doctor@123` |
| **Doctor** (Orthopedics) | `dr.rohan@medicare.local` | `Doctor@123` |
| **Receptionist** | `reception@medicare.local` | `Staff@123` |
| **Patient** | `aarav.patel@medicare.local` | `Patient@123` |
| **Patient** | `sneha.reddy@medicare.local` | `Patient@123` |

---

## Windows 11 Local Setup (PowerShell)

### 1. Python Compatibility Check
- Tested & configured for **Python 3.13+** (also verified on Python 3.15).
- Uses **PyMySQL + cryptography** instead of `mysqlclient` because `mysqlclient` requires native MSVC C build tools on Windows and often fails on Python 3.13+.

### 2. Install & Configure MySQL 8.0+
If MySQL Server is not yet installed on Windows 11:
1. Install using **winget** (or download **MySQL Installer for Windows** from https://dev.mysql.com/downloads/installer/):
   ```powershell
   winget install Oracle.MySQL
   ```
2. During setup, set a `root` password and ensure the **MySQL80** service is running (`Services` app or `Start-Service MySQL80` in an elevated PowerShell).
3. Create the database and dedicated user using MySQL CLI (replace `StrongPass123!` with your own password):
   ```powershell
   mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS medicare_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci; CREATE USER IF NOT EXISTS 'medicare_user'@'localhost' IDENTIFIED BY 'StrongPass123!'; GRANT ALL PRIVILEGES ON medicare_db.* TO 'medicare_user'@'localhost'; FLUSH PRIVILEGES;"
   ```
4. Import the schema (optional — `flask init-db` / `flask db upgrade` also creates all tables):
   ```powershell
   Get-Content database\schema.sql | mysql -u medicare_user -p medicare_db
   ```

### 3. Set Up Virtual Environment & Install Dependencies
Open PowerShell inside the `MediCare` project folder:
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure `.env`
```powershell
Copy-Item .env.example .env
```
Generate a secure `SECRET_KEY`:
```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```
Edit `.env` and fill in `SECRET_KEY`, `MYSQL_USER`, `MYSQL_PASSWORD`, and `MYSQL_DATABASE=medicare_db`.

### 5. Initialize Database, Verify Connection & Seed Demo Data
```powershell
flask --app app check-db
flask --app app init-db
flask --app app seed-demo
```
*(Optional Flask-Migrate workflow if you modify models later:)*
```powershell
flask --app app db init
flask --app app db migrate -m "Initial MediCare schema"
flask --app app db upgrade
```

### 6. Run the Application Locally
```powershell
python app.py
```
Open your browser at: **http://127.0.0.1:5000**

---

## Running Automated Tests (`pytest`)
Tests always run against an **isolated** database (in-memory SQLite by default, or `TEST_DATABASE_URL` when pointing at a dedicated MySQL test database) so real data is never touched:
```powershell
pytest -v
```
To run tests against a real MySQL test database:
```powershell
$env:TEST_DATABASE_URL="mysql+pymysql://medicare_user:YOUR_PASSWORD@127.0.0.1:3306/medicare_test_db?charset=utf8mb4"
pytest -v
```

---

## Project Structure
- `app.py` — Flask app factory, error handlers, CLI commands (`check-db`, `init-db`, `seed-demo`)
- `config.py` — Environment configs (`DevelopmentConfig` targets MySQL)
- `models/` — 13 SQLAlchemy models matching `database/schema.sql`
- `services/` — Authentication/RBAC, slot locking/appointment workflow, billing, demo seeder
- `routes/` — Modular Flask blueprints for public pages, auth, APIs, and all 4 roles
- `templates/` — Jinja2 responsive HTML templates
- `static/` — CSS design system, Vanilla JS API clients, generated hospital imagery
- `database/schema.sql` — MySQL 8+ DDL script
- `tests/` — Unit, integration, functional, and end-to-end pytest suites
- `documentation/` — 8 Mermaid UML/system diagrams, project report, API docs, screenshots


## Cloud Deployment (Free Hosting Comparison — 2026)

This project supports **PostgreSQL** (`psycopg 3`), **MySQL** (`PyMySQL`), and **SQLite** via `DATABASE_URL` (auto-normalizing `postgres://`, `postgresql://`, and `mysql://` schemes).

### Honest Free-Tier Comparison (Sleep Mode & Database Limits)

| Hosting Option | Free? | Sleep Mode? | Database | Main Limitation |
|---|---|---|---|---|
| **Render + Neon** | Yes (no card) | Spins down after **15 min** idle (~30–60s cold start) | **Neon** free PostgreSQL (1 GB, no expiry) | Render's own free Postgres **expires in 30 days** — use Neon instead |
| **PythonAnywhere** | Yes (no card) | **No idle sleep** | SQLite on disk (no MySQL for new free accounts since Jan 2026) | Free app expires every **1 month** (manual click to renew); 1 web worker; outbound whitelist |
| **Koyeb** | Yes (card hold) | Scales to zero after **1 hr** idle (~1–5s wake) | External Neon / Supabase | Requires credit card pre-auth check |
| **Oracle Cloud Always Free** | Yes (card check) | **Truly 24/7, NO sleep mode** | Self-hosted PostgreSQL / MySQL or Neon | Strict card signup checks; requires manual Linux server setup (Nginx + Gunicorn + systemd + Certbot) |

### Recommended Setup: Render (Web) + Neon (Permanent Free PostgreSQL)
1. Push the contents of this `MediCare` folder to GitHub (never commit `.env`).
2. Create a free PostgreSQL database at **https://neon.tech** and copy its connection string (`postgresql://...`).
3. In **https://render.com**, click **New → Web Service** (or **New → Blueprint** using `render.yaml`) and connect your GitHub repository.
4. Set:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn wsgi:app --bind 0.0.0.0:$PORT --workers 2 --threads 2 --timeout 120`
   - **Health Check Path:** `/api/health`
5. Add environment variables:
   - `FLASK_ENV=production`
   - `SECRET_KEY` = generated random string (`python -c "import secrets; print(secrets.token_hex(32))"`)
   - `DATABASE_URL` = your Neon PostgreSQL connection string
   - `AUTO_SEED_DEMO=true` (seeds demo accounts once on an empty database; set to `false` for real deployments)
   - `SESSION_COOKIE_SECURE=true`
6. Deploy. Health endpoints: `/api/health` (liveness) and `/api/health/db` (live database connectivity).

> **Security Reminder:** Change all default demo passwords (`Admin@123`, `Doctor@123`, `Staff@123`, `Patient@123`) before using this site with real users or real data.
