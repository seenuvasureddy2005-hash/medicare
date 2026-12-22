# 1. Use Case Diagram — MediCare Hospital Management System

```mermaid
flowchart LR
    subgraph Actors
        P[Patient]
        D[Doctor]
        R[Receptionist]
        A[Admin]
    end

    subgraph MediCare["MediCare – Smart Hospital Management System"]
        UC1(["Register / Login / Logout"])
        UC2(["Browse Departments & Doctors"])
        UC3(["Book Appointment & Pick Slot"])
        UC4(["Cancel Eligible Appointment"])
        UC5(["View Medical Records & Prescriptions"])
        UC6(["View Bills & Payment History"])
        UC7(["View Assigned Patients & History"])
        UC8(["Add Consultation Notes & Diagnosis"])
        UC9(["Create E-Prescription"])
        UC10(["Update Appointment Status"])
        UC11(["Register Walk-in Patients"])
        UC12(["Schedule Appointments & Check Slots"])
        UC13(["Generate Bills & Record Payments"])
        UC14(["Manage Doctors, Depts & Staff"])
        UC15(["Manage Users & Accounts"])
        UC16(["View Analytics, Reports & Inquiries"])
    end

    P --> UC1
    P --> UC2
    P --> UC3
    P --> UC4
    P --> UC5
    P --> UC6

    D --> UC1
    D --> UC7
    D --> UC8
    D --> UC9
    D --> UC10

    R --> UC1
    R --> UC11
    R --> UC12
    R --> UC10
    R --> UC13

    A --> UC1
    A --> UC14
    A --> UC15
    A --> UC16
    A --> UC10
    A --> UC13
```
