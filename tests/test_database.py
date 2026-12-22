"""Database model integrity, constraints, and schema tests."""

from datetime import date, timedelta
from decimal import Decimal
import pytest
from sqlalchemy.exc import IntegrityError

from models import (
    Appointment,
    Bill,
    Department,
    Doctor,
    Medicine,
    Patient,
    Payment,
    Prescription,
    Receptionist,
    User,
    db,
)
from models.appointment import make_slot_key


def test_all_core_tables_seeded(app):
    with app.app_context():
        assert User.query.count() >= 10
        assert Department.query.count() >= 4
        assert Doctor.query.count() >= 3
        assert Receptionist.query.count() >= 1
        assert Patient.query.count() >= 5
        assert Appointment.query.count() >= 5
        assert Prescription.query.count() >= 2
        assert Medicine.query.count() >= 5
        assert Bill.query.count() >= 3
        assert Payment.query.count() >= 2


def test_unique_active_slot_key_constraint(app):
    with app.app_context():
        patient = Patient.query.first()
        doctor = Doctor.query.first()
        target_date = date.today() + timedelta(days=10)
        slot_key = make_slot_key(doctor.id, target_date.isoformat(), "10:00")

        a1 = Appointment(
            appointment_code="APT-TEST-1",
            patient_id=patient.id,
            doctor_id=doctor.id,
            department_id=doctor.department_id,
            appointment_date=target_date,
            appointment_time="10:00",
            active_slot_key=slot_key,
            status="Pending",
        )
        a2 = Appointment(
            appointment_code="APT-TEST-2",
            patient_id=patient.id,
            doctor_id=doctor.id,
            department_id=doctor.department_id,
            appointment_date=target_date,
            appointment_time="10:00",
            active_slot_key=slot_key,
            status="Confirmed",
        )
        db.session.add(a1)
        db.session.commit()

        db.session.add(a2)
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_bill_balance_due_calculation(app):
    with app.app_context():
        bill = Bill.query.filter_by(status="Partially Paid").first()
        assert bill is not None
        assert bill.balance_due == Decimal(bill.total_amount) - Decimal(bill.paid_amount)
        assert bill.balance_due > Decimal("0.00")
