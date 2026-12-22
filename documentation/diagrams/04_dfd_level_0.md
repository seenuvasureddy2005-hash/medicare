# 4. Data Flow Diagram — Level 0 (Context Diagram)

```mermaid
flowchart LR
    Patient["Patient"] -- "Registration, Booking, Profile, Contact" --> Sys(("0.0 MediCare Hospital Management System"))
    Sys -- "Slot Availability, Status, Records, Rx, Bills" --> Patient

    Doctor["Doctor"] -- "Schedule Updates, Diagnosis, Prescriptions" --> Sys
    Sys -- "Assigned Patients, Appointments, History" --> Doctor

    Receptionist["Receptionist"] -- "Walk-in Registration, Scheduling, Payments" --> Sys
    Sys -- "Queue, Doctor Slots, Invoices, Receipts" --> Receptionist

    Admin["Admin"] -- "Doctor/Dept/Staff CRUD, Account Controls" --> Sys
    Sys -- "KPIs, Revenue Reports, Inquiries" --> Admin

    Sys <--> DB[("MySQL Database\n(medicare_db)")]
```
