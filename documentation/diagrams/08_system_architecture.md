# 8. System Architecture Diagram — MediCare

```mermaid
flowchart TB
    subgraph Client["Presentation Tier (Browser)"]
        PUB["Public Landing Page\n(HTML5 / CSS3 / Vanilla JS)"]
        DASH["Role Dashboards\n(Admin / Doctor / Patient / Receptionist)"]
    end

    subgraph Server["Application Tier (Python 3.13+ / Flask)"]
        MW["Middleware & Security\n(Flask-Login Sessions, CSRFProtect, RBAC Decorators)"]
        BP["REST API Blueprints\n(public, auth, admin, doctor, patient,\nreceptionist, appointments, prescriptions, billing)"]
        SVC["Service Layer\n(auth_service, appointment_service, billing_service)"]
        ORM["Data Access Layer\n(Flask-SQLAlchemy + Flask-Migrate)"]
    end

    subgraph Data["Data Tier"]
        MYSQL[("MySQL 8.0+ (InnoDB, utf8mb4)\nPrimary Local Database\n(13 Normalized Tables)")]
        TESTDB[("Isolated Test DB\n(pytest SQLite / TEST_DATABASE_URL)")]
    end

    PUB <-->|"HTTP / JSON fetch()"| MW
    DASH <-->|"HTTP / JSON fetch() + X-CSRFToken"| MW
    MW --> BP
    BP --> SVC
    SVC --> ORM
    ORM <-->|"PyMySQL Driver"| MYSQL
    ORM -.->|"TestingConfig Only"| TESTDB
```
