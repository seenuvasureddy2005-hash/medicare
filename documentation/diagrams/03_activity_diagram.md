# 3. Activity Diagram — Appointment Booking & Clinical Workflow

```mermaid
flowchart TD
    Start([Patient Opens MediCare]) --> Auth{Logged In?}
    Auth -- No --> Login["Register / Login as Patient"]
    Login --> Dept
    Auth -- Yes --> Dept["Select Department"]
    Dept --> Doc["Select Doctor & Date"]
    Doc --> Slots["Fetch Available Slots from Backend"]
    Slots --> DayCheck{Doctor Available on Day?}
    DayCheck -- No --> Doc
    DayCheck -- Yes --> Pick["Pick Open Time Slot & Enter Reason"]
    Pick --> Submit["Submit Appointment Request"]
    Submit --> LockCheck{"active_slot_key Free?"}
    LockCheck -- No --> Conflict["Return HTTP 409 Slot Already Booked"]
    Conflict --> Slots
    LockCheck -- Yes --> SavePending["Insert Appointment (Status: Pending)"]
    SavePending --> StaffReview{"Doctor / Staff Reviews"}
    StaffReview -- Reject --> Rejected["Status: Rejected (Release Slot Lock)"]
    StaffReview -- Confirm --> Confirmed["Status: Confirmed"]
    Confirmed --> CancelCheck{Patient Cancels?}
    CancelCheck -- Yes --> Cancelled["Status: Cancelled (Release Slot Lock)"]
    CancelCheck -- No --> Consult["Doctor Conducts Consultation"]
    Consult --> Notes["Save Medical Record & Diagnosis"]
    Notes --> Rx["Issue E-Prescription (Optional)"]
    Rx --> Complete["Status: Completed"]
    Complete --> Billing["Receptionist/Admin Generates Bill"]
    Billing --> Pay["Record Payment & Receipt"]
    Pay --> End([Workflow Complete])
    Rejected --> End
    Cancelled --> End
```
