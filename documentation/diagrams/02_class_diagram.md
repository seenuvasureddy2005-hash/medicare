# 2. Class Diagram — MediCare SQLAlchemy Domain Model

```mermaid
classDiagram
    class User {
        +int id
        +string email
        +string password_hash
        +string role
        +string full_name
        +string phone
        +bool is_active
        +datetime last_login_at
        +set_password(raw)
        +check_password(raw) bool
    }

    class Department {
        +int id
        +string name
        +string code
        +string description
        +string floor_location
        +bool is_active
    }

    class Doctor {
        +int id
        +int user_id
        +int department_id
        +string license_number
        +string specialization
        +string qualification
        +int experience_years
        +decimal consultation_fee
        +string available_days
        +string start_time
        +string end_time
        +int slot_duration_minutes
        +bool is_active
    }

    class Patient {
        +int id
        +int user_id
        +string patient_code
        +date date_of_birth
        +string gender
        +string blood_group
        +string allergies
        +string chronic_conditions
    }

    class Receptionist {
        +int id
        +int user_id
        +string employee_code
        +string shift
        +string desk_location
        +bool is_active
    }

    class Appointment {
        +int id
        +string appointment_code
        +int patient_id
        +int doctor_id
        +int department_id
        +date appointment_date
        +string appointment_time
        +string active_slot_key
        +string status
        +sync_slot_lock()
    }

    class MedicalRecord {
        +int id
        +int patient_id
        +int doctor_id
        +int appointment_id
        +date visit_date
        +string symptoms
        +string diagnosis
        +string consultation_notes
        +string vitals
    }

    class Medicine {
        +int id
        +string name
        +string generic_name
        +string form
        +string strength
        +decimal unit_price
        +int stock_quantity
    }

    class Prescription {
        +int id
        +string prescription_code
        +int patient_id
        +int doctor_id
        +int appointment_id
        +int medical_record_id
        +date issued_date
        +string instructions
    }

    class PrescriptionItem {
        +int id
        +int prescription_id
        +int medicine_id
        +string medicine_name
        +string dosage
        +string frequency
        +string duration
    }

    class Bill {
        +int id
        +string bill_number
        +int patient_id
        +int appointment_id
        +decimal consultation_fee
        +decimal medicine_charges
        +decimal lab_charges
        +decimal total_amount
        +decimal paid_amount
        +string status
        +balance_due() decimal
    }

    class Payment {
        +int id
        +string receipt_number
        +int bill_id
        +decimal amount
        +string payment_method
        +string transaction_reference
        +datetime payment_date
    }

    User "1" --> "0..1" Patient : has
    User "1" --> "0..1" Doctor : has
    User "1" --> "0..1" Receptionist : has
    Department "1" --> "*" Doctor : employs
    Patient "1" --> "*" Appointment : books
    Doctor "1" --> "*" Appointment : handles
    Appointment "0..1" --> "*" MedicalRecord : produces
    Appointment "0..1" --> "*" Prescription : generates
    Prescription "1" --> "*" PrescriptionItem : contains
    Medicine "0..1" --> "*" PrescriptionItem : referenced by
    Patient "1" --> "*" Bill : billed
    Appointment "0..1" --> "*" Bill : linked
    Bill "1" --> "*" Payment : receives
```
