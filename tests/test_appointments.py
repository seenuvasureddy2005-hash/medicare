"""Appointment scheduling, slot validation, and double-booking prevention tests."""

from datetime import date, timedelta
from models import Doctor
from tests.conftest import login_as


def test_booking_double_booking_and_reopen_on_cancel(app, client, next_weekday):
    with app.app_context():
        doc = Doctor.query.join(Doctor.user).filter_by(email="dr.ananya@medicare.local").first()
        doc_id = doc.id

    target_str = next_weekday.isoformat()

    # Check slots endpoint
    slots_res = client.get(f"/api/appointments/slots?doctor_id={doc_id}&date={target_str}")
    assert slots_res.status_code == 200
    assert slots_res.get_json()["available_day"] is True

    # Patient books 10:00
    login_as(client, "aarav.patel@medicare.local", "Patient@123")
    b1 = client.post("/api/appointments", json={
        "doctor_id": doc_id,
        "appointment_date": target_str,
        "appointment_time": "10:00",
        "reason": "Annual cardiac checkup",
    })
    assert b1.status_code == 201
    appt_id = b1.get_json()["appointment"]["id"]

    # Second booking for exact same doctor/date/time MUST fail with 409 Conflict
    client.post("/api/auth/logout")
    login_as(client, "sneha.reddy@medicare.local", "Patient@123")
    b2 = client.post("/api/appointments", json={
        "doctor_id": doc_id,
        "appointment_date": target_str,
        "appointment_time": "10:00",
        "reason": "Attempted overlap",
    })
    assert b2.status_code == 409

    # Original patient cancels -> slot becomes available again
    client.post("/api/auth/logout")
    login_as(client, "aarav.patel@medicare.local", "Patient@123")
    c_res = client.patch(f"/api/appointments/{appt_id}/status", json={"status": "Cancelled"})
    assert c_res.status_code == 200
    assert c_res.get_json()["appointment"]["status"] == "Cancelled"

    # Now second patient CAN book the released 10:00 slot
    client.post("/api/auth/logout")
    login_as(client, "sneha.reddy@medicare.local", "Patient@123")
    b3 = client.post("/api/appointments", json={
        "doctor_id": doc_id,
        "appointment_date": target_str,
        "appointment_time": "10:00",
        "reason": "Rebooking freed slot",
    })
    assert b3.status_code == 201


def test_past_date_appointment_rejected(app, client):
    with app.app_context():
        doc_id = Doctor.query.first().id
    past = (date.today() - timedelta(days=2)).isoformat()
    login_as(client, "aarav.patel@medicare.local", "Patient@123")
    res = client.post("/api/appointments", json={
        "doctor_id": doc_id,
        "appointment_date": past,
        "appointment_time": "10:00",
    })
    assert res.status_code == 400
