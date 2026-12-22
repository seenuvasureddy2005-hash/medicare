# 7. Sequence Diagram — Conflict-Free Appointment Booking

```mermaid
sequenceDiagram
    actor Patient
    participant UI as Browser (patient.js)
    participant API as Flask API (/api/appointments)
    participant Svc as AppointmentService
    participant DB as MySQL (medicare_db)

    Patient->>UI: Select Department, Doctor & Date
    UI->>API: GET /api/appointments/slots?doctor_id=1&date=2026-12-23
    API->>Svc: get_doctor_slots_for_date()
    Svc->>DB: SELECT booked times (Pending/Confirmed/Completed)
    DB-->>Svc: Booked slot set
    Svc-->>API: Available & booked slot list
    API-->>UI: 200 OK JSON slots

    Patient->>UI: Choose slot "10:30" & Submit
    UI->>API: POST /api/appointments (with X-CSRFToken)
    API->>Svc: create_appointment(patient_id, doctor_id, date, time)
    Svc->>DB: INSERT Appointment with active_slot_key="1:2026-12-23:10:30"
    alt Slot Available
        DB-->>Svc: COMMIT OK
        Svc-->>API: Appointment created
        API-->>UI: 201 Created
        UI-->>Patient: Toast confirmation & redirect
    else Concurrent Double Booking
        DB-->>Svc: IntegrityError (UNIQUE active_slot_key)
        Svc->>DB: ROLLBACK
        Svc-->>API: Conflict error
        API-->>UI: 409 Conflict
        UI-->>Patient: Show error & refresh slots
    end
```
