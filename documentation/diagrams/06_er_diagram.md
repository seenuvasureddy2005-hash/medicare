# 6. Entity-Relationship (ER) Diagram — MediCare MySQL Schema

```mermaid
erDiagram
    USERS ||--o| PATIENTS : "profile"
    USERS ||--o| DOCTORS : "profile"
    USERS ||--o| RECEPTIONISTS : "profile"
    DEPARTMENTS ||--o{ DOCTORS : "contains"
    PATIENTS ||--o{ APPOINTMENTS : "requests"
    DOCTORS ||--o{ APPOINTMENTS : "assigned"
    DEPARTMENTS ||--o{ APPOINTMENTS : "categorizes"
    PATIENTS ||--o{ MEDICAL_RECORDS : "owns"
    DOCTORS ||--o{ MEDICAL_RECORDS : "authors"
    APPOINTMENTS ||--o{ MEDICAL_RECORDS : "context"
    PATIENTS ||--o{ PRESCRIPTIONS : "receives"
    DOCTORS ||--o{ PRESCRIPTIONS : "issues"
    APPOINTMENTS ||--o{ PRESCRIPTIONS : "context"
    MEDICAL_RECORDS ||--o{ PRESCRIPTIONS : "references"
    PRESCRIPTIONS ||--o{ PRESCRIPTION_ITEMS : "lists"
    MEDICINES ||--o{ PRESCRIPTION_ITEMS : "catalog"
    PATIENTS ||--o{ BILLS : "billed"
    APPOINTMENTS ||--o{ BILLS : "charged"
    BILLS ||--o{ PAYMENTS : "settled_by"

    USERS {
        int id PK
        varchar email UK
        varchar password_hash
        varchar role
        varchar full_name
        boolean is_active
    }
    DEPARTMENTS {
        int id PK
        varchar name UK
        varchar code UK
        varchar floor_location
    }
    DOCTORS {
        int id PK
        int user_id FK
        int department_id FK
        varchar license_number UK
        decimal consultation_fee
    }
    PATIENTS {
        int id PK
        int user_id FK
        varchar patient_code UK
        date date_of_birth
        varchar blood_group
    }
    RECEPTIONISTS {
        int id PK
        int user_id FK
        varchar employee_code UK
        varchar shift
    }
    APPOINTMENTS {
        int id PK
        varchar appointment_code UK
        int patient_id FK
        int doctor_id FK
        int department_id FK
        date appointment_date
        varchar appointment_time
        varchar active_slot_key UK
        varchar status
    }
    MEDICAL_RECORDS {
        int id PK
        int patient_id FK
        int doctor_id FK
        int appointment_id FK
        date visit_date
        text diagnosis
    }
    PRESCRIPTIONS {
        int id PK
        varchar prescription_code UK
        int patient_id FK
        int doctor_id FK
        date issued_date
    }
    PRESCRIPTION_ITEMS {
        int id PK
        int prescription_id FK
        int medicine_id FK
        varchar medicine_name
        varchar dosage
        varchar duration
    }
    MEDICINES {
        int id PK
        varchar name UK
        decimal unit_price
        int stock_quantity
    }
    BILLS {
        int id PK
        varchar bill_number UK
        int patient_id FK
        decimal total_amount
        decimal paid_amount
        varchar status
    }
    PAYMENTS {
        int id PK
        varchar receipt_number UK
        int bill_id FK
        decimal amount
        varchar payment_method
    }
```
