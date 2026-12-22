# MediCare REST API Documentation

All mutating API requests (`POST`, `PUT`, `PATCH`, `DELETE`) from browsers include `X-CSRFToken` automatically via `static/js/api.js`. Responses follow JSON format: `{ "success": true|false, ... }`.

## Public Endpoints
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | Service health check |
| GET | `/api/public/departments` | Active departments with doctor counts |
| GET | `/api/public/doctors?search=&department_id=` | Search/filter active doctors (public fields only) |
| POST | `/api/public/contact` | Submit Contact Us inquiry |

## Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/register` | Register a new patient account |
| POST | `/api/auth/login` | Authenticate user and start session |
| POST | `/api/auth/logout` | Terminate active session |
| GET | `/api/auth/me` | Return authenticated user profile & role IDs |

## Appointments (Role-Scoped)
| Method | Endpoint | Roles | Description |
|--------|----------|-------|-------------|
| GET | `/api/appointments/slots?doctor_id=&date=` | Public/Auth | Available and booked slots for a doctor/date |
| GET | `/api/appointments` | All Auth | Paginated, filtered appointments scoped to caller role |
| GET | `/api/appointments/<id>` | Owner/Staff | View single appointment details |
| POST | `/api/appointments` | Patient, Receptionist, Admin | Create appointment (atomic slot lock; `409` on double booking) |
| PATCH/PUT | `/api/appointments/<id>/status` | Owner/Staff | Role-validated status transition |
| DELETE | `/api/appointments/<id>` | Owner/Staff | Cancel appointment and release slot lock |

## Prescriptions & Medicines
| Method | Endpoint | Roles | Description |
|--------|----------|-------|-------------|
| GET | `/api/medicines?search=` | Auth | Medicine catalog lookup |
| GET | `/api/prescriptions` | Patient (own), Doctor (own), Admin | List prescriptions |
| GET | `/api/prescriptions/<id>` | Authorized | View single prescription |
| POST | `/api/prescriptions` | Doctor | Create multi-item prescription for assigned patient |

## Billing & Payments
| Method | Endpoint | Roles | Description |
|--------|----------|-------|-------------|
| GET | `/api/bills` | Patient (own), Receptionist, Admin | List itemized invoices |
| GET | `/api/bills/<id>` | Owner, Receptionist, Admin | Get single invoice with payments |
| POST | `/api/bills` | Receptionist, Admin | Generate itemized patient bill |
| PATCH | `/api/bills/<id>/cancel` | Admin | Cancel unpaid invoice |
| POST | `/api/bills/<id>/payments` | Receptionist, Admin | Record full/partial payment & update bill status |
| GET | `/api/payments` | Patient (own), Receptionist, Admin | List payment receipts |

## Admin Endpoints (`/api/admin/*` — Admin only)
- `GET /api/admin/stats` — KPI dashboard statistics & recent appointments
- `GET /api/admin/reports` — Analytics by department, payment method, bill status, 7-day volume, contact inquiries
- `PATCH /api/admin/messages/<id>/read` — Mark contact inquiry as read
- `GET/POST /api/admin/departments`, `PUT/PATCH /api/admin/departments/<id>`
- `GET/POST /api/admin/doctors`, `PUT/PATCH/DELETE /api/admin/doctors/<id>`
- `GET/POST /api/admin/patients`, `PUT/PATCH /api/admin/patients/<id>`
- `GET/POST /api/admin/receptionists`, `PUT/PATCH /api/admin/receptionists/<id>`
- `GET /api/admin/users`, `PATCH /api/admin/users/<id>/toggle-active`

## Doctor Endpoints (`/api/doctor/*` — Doctor only)
- `GET /api/doctor/dashboard` — Today's queue, upcoming appointments & counts
- `GET/PUT/PATCH /api/doctor/profile` — View/update availability & profile
- `GET /api/doctor/patients` — List ONLY assigned patients
- `GET /api/doctor/patients/<id>` — Authorized patient history (records, prescriptions, appointments)
- `POST /api/doctor/records` — Add consultation note, vitals, diagnosis (optionally mark appointment Completed)

## Patient Endpoints (`/api/patient/*` — Patient only)
- `GET /api/patient/dashboard` — Upcoming visits, stats & recent prescriptions
- `GET/PUT/PATCH /api/patient/profile` — Manage own profile
- `GET /api/patient/records` — View own medical records and prescriptions
- `GET /api/patient/payments` — View own payment receipt history

## Receptionist Endpoints (`/api/receptionist/*` — Receptionist/Admin)
- `GET /api/receptionist/dashboard` — Front-desk daily queue & KPIs
- `GET/POST /api/receptionist/patients`, `PUT/PATCH /api/receptionist/patients/<id>`
