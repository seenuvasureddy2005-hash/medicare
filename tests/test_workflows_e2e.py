"""End-to-end hospital workflows: booking -> consult -> prescription -> bill -> payment."""

from models import Doctor, Patient
from tests.conftest import login_as


def test_complete_clinical_and_billing_workflow(app, client, next_weekday):
    with app.app_context():
        doc = Doctor.query.join(Doctor.user).filter_by(email="dr.meera@medicare.local").first()
        pat = Patient.query.join(Patient.user).filter_by(email="divya.joshi@medicare.local").first()
        doc_id, pat_id = doc.id, pat.id

    # 1. Patient books appointment
    login_as(client, "divya.joshi@medicare.local", "Patient@123")
    appt_res = client.post("/api/appointments", json={
        "doctor_id": doc_id,
        "appointment_date": next_weekday.isoformat(),
        "appointment_time": "11:00",
        "reason": "Routine pediatric asthma review",
    })
    assert appt_res.status_code == 201
    appt_id = appt_res.get_json()["appointment"]["id"]

    # 2. Receptionist confirms appointment
    client.post("/api/auth/logout")
    login_as(client, "reception@medicare.local", "Staff@123")
    conf = client.patch(f"/api/appointments/{appt_id}/status", json={"status": "Confirmed"})
    assert conf.status_code == 200

    # 3. Doctor adds consultation note & marks Completed, then issues Prescription
    client.post("/api/auth/logout")
    login_as(client, "dr.meera@medicare.local", "Doctor@123")
    rec = client.post("/api/doctor/records", json={
        "patient_id": pat_id,
        "appointment_id": appt_id,
        "vitals": "HR: 88, SpO2: 99%",
        "diagnosis": "Mild well-controlled asthma",
        "consultation_notes": "Continue preventive inhaler routine.",
        "mark_completed": True,
    })
    assert rec.status_code == 201
    rec_id = rec.get_json()["record"]["id"]

    rx = client.post("/api/prescriptions", json={
        "patient_id": pat_id,
        "appointment_id": appt_id,
        "medical_record_id": rec_id,
        "instructions": "Use spacer as instructed.",
        "items": [{"medicine_name": "Salbutamol Syrup", "dosage": "5ml", "frequency": "SOS", "duration": "7 days"}],
    })
    assert rx.status_code == 201

    # 4. Receptionist generates itemized bill and records partial then full payment
    client.post("/api/auth/logout")
    login_as(client, "reception@medicare.local", "Staff@123")
    bill_res = client.post("/api/bills", json={
        "patient_id": pat_id,
        "appointment_id": appt_id,
        "consultation_fee": 650,
        "medicine_charges": 150,
        "discount": 50,
    })
    assert bill_res.status_code == 201
    bill = bill_res.get_json()["bill"]
    assert bill["total_amount"] == 750.0
    assert bill["status"] == "Unpaid"

    p1 = client.post(f"/api/bills/{bill['id']}/payments", json={"amount": 300, "payment_method": "UPI"})
    assert p1.status_code == 201
    assert p1.get_json()["bill"]["status"] == "Partially Paid"

    p2 = client.post(f"/api/bills/{bill['id']}/payments", json={"amount": 450, "payment_method": "Card"})
    assert p2.status_code == 201
    assert p2.get_json()["bill"]["status"] == "Paid"
    assert p2.get_json()["bill"]["balance_due"] == 0.0

    # Overpayment rejected
    over = client.post(f"/api/bills/{bill['id']}/payments", json={"amount": 100, "payment_method": "Cash"})
    assert over.status_code == 400


def test_public_landing_and_contact_form(client):
    home = client.get("/")
    assert home.status_code == 200
    assert b"MediCare" in home.data
    assert b"Book Appointment" in home.data

    msg = client.post("/api/public/contact", json={
        "full_name": "Sunita Rao",
        "email": "sunita@example.local",
        "subject": "MRI Timing Inquiry",
        "message": "Please let me know weekend MRI scan timings.",
    })
    assert msg.status_code == 201

    # Admin sees inquiry in reports
    login_as(client, "admin@medicare.local", "Admin@123")
    rep = client.get("/api/admin/reports")
    assert rep.status_code == 200
    assert any(m["subject"] == "MRI Timing Inquiry" for m in rep.get_json()["contact_messages"])
