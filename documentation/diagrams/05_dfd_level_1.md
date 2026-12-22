# 5. Data Flow Diagram — Level 1

```mermaid
flowchart TB
    P[Patient]
    D[Doctor]
    R[Receptionist]
    A[Admin]

    P1(("1.0 Authentication & RBAC"))
    P2(("2.0 Directory & Scheduling"))
    P3(("3.0 Clinical Records & Rx"))
    P4(("4.0 Billing & Payments"))
    P5(("5.0 Administration & Reports"))

    D1[("D1: users")]
    D2[("D2: departments / doctors")]
    D3[("D3: patients / receptionists")]
    D4[("D4: appointments")]
    D5[("D5: medical_records / prescriptions")]
    D6[("D6: bills / payments")]

    P & D & R & A --> P1
    P1 <--> D1

    P & R --> P2
    P2 <--> D2
    P2 <--> D4
    P2 --> D

    D --> P3
    P3 <--> D5
    P3 --> P

    R & A --> P4
    P4 <--> D6
    P4 --> P

    A --> P5
    P5 <--> D1 & D2 & D3 & D4 & D6
```
