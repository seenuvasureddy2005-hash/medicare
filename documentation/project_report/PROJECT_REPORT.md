# MediCare – Smart Hospital Management System
## Project Documentation & Academic Report

### 1. Problem Identification
Traditional hospital administration relies heavily on paper registers, fragmented spreadsheets, and manual phone scheduling. This causes long reception queues, accidental double bookings of doctors, misplaced prescriptions, inconsistent billing records, and poor visibility for hospital management.

### 2. Problem Statement
Design and implement a secure, modular, locally runnable hospital management web application using Python, Flask, MySQL, HTML5, CSS3, and Vanilla JavaScript that unifies patient onboarding, conflict-free appointment scheduling, electronic medical records, prescriptions, billing, and role-based analytics.

### 3. Existing System
- Paper-based patient registration and appointment books.
- No real-time slot locking — frequent overlapping appointments.
- Handwritten prescriptions and decentralized patient files.
- Manual invoice calculation prone to arithmetic and reconciliation errors.
- No structured access control separating patient, clinical, front-desk, and admin data.

### 4. Proposed System
**MediCare** provides a modern web platform with:
- A polished public hospital landing page for discovering departments, doctors, and services.
- Four dedicated, role-protected portals (**Admin**, **Doctor**, **Patient**, **Receptionist**).
- Atomic double-booking prevention using a nullable unique slot key (`active_slot_key`).
- Structured digital medical records and multi-item e-prescriptions.
- Itemized billing, partial/full payment collection, and receipt tracking.
- Real REST APIs backed by normalized MySQL tables and automated pytest test suites.

### 5. Project Objectives
1. Deliver a responsive, healthcare-grade user interface suitable for desktop, tablet, and mobile.
2. Enforce strict authentication, password hashing, CSRF protection, and role-based access control.
3. Model core hospital workflows across 12+ normalized relational tables in MySQL.
4. Expose clean RESTful APIs consumed by Vanilla JS `fetch()` clients.
5. Verify correctness with unit, integration, functional, and end-to-end automated tests.

### 6. Project Scope
- **Phase 1 (Current):** Complete local development, MySQL schema & migrations, demo seeding, local execution on Windows 11 at `http://127.0.0.1:5000`, automated testing, and documentation.
- **Phase 2 (Future):** GitHub repository publishing, cloud hosting, managed cloud MySQL, HTTPS/domain configuration, and production hardening.

### 7. Functional Requirements
- Public site: Home, About Us, Departments, searchable Doctors directory, Services, Why Choose Us, persistent Contact Us form.
- Admin: Dashboard KPIs, Doctor/Patient/Department/Receptionist CRUD, Appointments management, Billing/Payments, Reports & Inquiries, User activation controls.
- Doctor: Profile & schedule editing, Today's/Upcoming appointments, authorized assigned patients & history, consultation notes/diagnosis, multi-medicine prescriptions.
- Patient: Self-registration, profile management, doctor search & slot booking, cancellation of eligible appointments, private records/prescriptions/bills/payment history.
- Receptionist: Walk-in patient registration, search/update, doctor availability checker, appointment scheduling/confirmation, billing & payment collection.

### 8. Non-Functional Requirements
- **Security:** Werkzeug `pbkdf2:sha256` password hashing, `HttpOnly`/`SameSite=Lax` cookies, CSRF tokens on mutating requests, ORM parameterized queries (SQL injection safe), strict server-side authorization.
- **Reliability:** Transactional commits and rollback on constraint violations (`IntegrityError`).
- **Usability:** Toast notifications, confirmation dialogs, loading indicators, empty states, clear form validation.
- **Maintainability:** Clean separation between models, services, routes, templates, and static assets.

### 9. Software & Hardware Requirements
- **OS:** Windows 11 (64-bit) or equivalent.
- **Runtime:** Python 3.13+ (compatible with Python 3.15).
- **Database:** MySQL Server 8.0+ (InnoDB, `utf8mb4`).
- **Browser:** Modern Chrome, Edge, or Firefox.
- **Hardware (Minimum):** Dual-core CPU, 4 GB RAM, 500 MB free disk space.

### 10. Technology Selection
- **Backend:** Python + Flask — lightweight, modular, ideal for REST APIs and Jinja2 SSR.
- **ORM & Migrations:** Flask-SQLAlchemy + Flask-Migrate — safe parameterized SQL and schema versioning.
- **Database Driver:** PyMySQL + Cryptography — pure-Python MySQL 8 driver supporting `caching_sha2_password` on Windows without native C build tools.
- **Frontend:** HTML5, CSS3, Vanilla JavaScript — zero framework lock-in, fast load times.
- **Testing:** pytest — concise fixtures and clear assertion reporting.

### 11. System & Database Design
All 8 UML/system diagrams are located in `documentation/diagrams/`:
1. Use Case Diagram (`01_use_case_diagram.md`)
2. Class Diagram (`02_class_diagram.md`)
3. Activity Diagram (`03_activity_diagram.md`)
4. DFD Level 0 (`04_dfd_level_0.md`)
5. DFD Level 1 (`05_dfd_level_1.md`)
6. ER Diagram (`06_er_diagram.md`)
7. Sequence Diagram (`07_sequence_diagram.md`)
8. System Architecture Diagram (`08_system_architecture.md`)

Database DDL matching all models is located in `database/schema.sql` (13 tables: `users`, `departments`, `doctors`, `patients`, `receptionists`, `appointments`, `medical_records`, `medicines`, `prescriptions`, `prescription_items`, `bills`, `payments`, `contact_messages`).

### 12. Testing & Verification
Automated test suites in `tests/` cover:
- Authentication, registration, password hashing, and RBAC (`test_auth.py`).
- Database constraints, relationships, and model methods (`test_database.py`).
- Patient profile isolation and CRUD (`test_patients.py`).
- Doctor authorization boundaries and profile management (`test_doctors.py`).
- Slot availability, booking, double-booking prevention, cancellation re-opening, and status transitions (`test_appointments.py`).
- Full end-to-end clinical & billing workflows (`test_workflows_e2e.py`).

### 13. Future Enhancements (Phase 2 & Beyond)
- Cloud deployment with Gunicorn/Waitress, managed MySQL, HTTPS, and CI/CD.
- Email/SMS appointment reminders.
- Printable PDF prescription & invoice exports.
- Lab test report file uploads and pharmacy inventory deduction on dispense.
- Audit log viewer and two-factor authentication for admin accounts.

### 14. Conclusion
MediCare – Smart Hospital Management System successfully delivers a cohesive, secure, and modern full-stack Flask application architected for real MySQL deployment and effortless local evaluation on Windows 11.
