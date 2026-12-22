"""Billing and payment business logic."""

from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from typing import Optional

from models import Appointment, Bill, Patient, Payment, db, utcnow
from models.billing import PAYMENT_METHODS


def _to_decimal(val, default: str = "0.00") -> Optional[Decimal]:
    if val is None or val == "":
        return Decimal(default)
    try:
        d = Decimal(str(val)).quantize(Decimal("0.01"))
        return d
    except (InvalidOperation, ValueError):
        return None


def generate_bill_number() -> str:
    year = utcnow().year
    last = Bill.query.order_by(Bill.id.desc()).first()
    next_num = (last.id + 1) if last else 1
    num = f"INV-{year}-{next_num:05d}"
    while Bill.query.filter_by(bill_number=num).first():
        next_num += 1
        num = f"INV-{year}-{next_num:05d}"
    return num


def generate_receipt_number() -> str:
    year = utcnow().year
    last = Payment.query.order_by(Payment.id.desc()).first()
    next_num = (last.id + 1) if last else 1
    num = f"RCP-{year}-{next_num:05d}"
    while Payment.query.filter_by(receipt_number=num).first():
        next_num += 1
        num = f"RCP-{year}-{next_num:05d}"
    return num


def create_bill(payload: dict, generated_by_user_id: Optional[int] = None):
    """Create an itemized patient invoice."""
    patient_id = payload.get("patient_id")
    appointment_id = payload.get("appointment_id") or None

    appointment = None
    if appointment_id:
        try:
            appointment_id = int(appointment_id)
        except (TypeError, ValueError):
            return None, "Invalid appointment ID.", 400
        appointment = db.session.get(Appointment, appointment_id)
        if not appointment:
            return None, "Linked appointment not found.", 404
        if not patient_id:
            patient_id = appointment.patient_id

    if not patient_id:
        return None, "Patient is required to generate a bill.", 400

    try:
        patient_id = int(patient_id)
    except (TypeError, ValueError):
        return None, "Invalid patient ID.", 400

    patient = db.session.get(Patient, patient_id)
    if not patient:
        return None, "Patient not found.", 404

    default_consult = (
        str(appointment.doctor.consultation_fee)
        if appointment and appointment.doctor and appointment.doctor.consultation_fee is not None
        else "0.00"
    )
    consultation_fee = _to_decimal(payload.get("consultation_fee"), default_consult)
    medicine_charges = _to_decimal(payload.get("medicine_charges"), "0.00")
    lab_charges = _to_decimal(payload.get("lab_charges"), "0.00")
    other_charges = _to_decimal(payload.get("other_charges"), "0.00")
    discount = _to_decimal(payload.get("discount"), "0.00")
    tax_amount = _to_decimal(payload.get("tax_amount"), "0.00")

    for name, val in [
        ("Consultation fee", consultation_fee),
        ("Medicine charges", medicine_charges),
        ("Lab charges", lab_charges),
        ("Other charges", other_charges),
        ("Discount", discount),
        ("Tax amount", tax_amount),
    ]:
        if val is None or val < Decimal("0.00"):
            return None, f"{name} must be a non-negative number.", 400

    subtotal = consultation_fee + medicine_charges + lab_charges + other_charges
    if discount > subtotal:
        return None, "Discount cannot exceed the subtotal.", 400

    total = (subtotal - discount + tax_amount).quantize(Decimal("0.01"))
    if total <= Decimal("0.00"):
        return None, "Total bill amount must be greater than zero.", 400

    issued_date = date.today()
    due_date = issued_date + timedelta(days=15)

    bill = Bill(
        bill_number=generate_bill_number(),
        patient_id=patient.id,
        appointment_id=appointment.id if appointment else None,
        consultation_fee=consultation_fee,
        medicine_charges=medicine_charges,
        lab_charges=lab_charges,
        other_charges=other_charges,
        discount=discount,
        tax_amount=tax_amount,
        total_amount=total,
        paid_amount=Decimal("0.00"),
        status="Unpaid",
        notes=(payload.get("notes") or "").strip() or None,
        generated_by_user_id=generated_by_user_id,
        issued_date=issued_date,
        due_date=due_date,
    )
    db.session.add(bill)
    db.session.commit()
    return bill, None, 201


def record_payment(bill: Bill, payload: dict, recorded_by_user_id: Optional[int] = None):
    """Record a full or partial payment and update the bill status atomically."""
    if bill.status == "Cancelled":
        return None, "Cannot record payment for a cancelled bill.", 400
    if bill.status == "Paid" or bill.balance_due <= Decimal("0.00"):
        return None, "This bill is already fully paid.", 400

    amount = _to_decimal(payload.get("amount"))
    if amount is None or amount <= Decimal("0.00"):
        return None, "Payment amount must be greater than zero.", 400

    if amount > bill.balance_due:
        return None, f"Payment amount exceeds remaining balance of ₹{bill.balance_due:.2f}.", 400

    method = (payload.get("payment_method") or "").strip()
    if method not in PAYMENT_METHODS:
        return None, f"Invalid payment method. Choose from: {', '.join(PAYMENT_METHODS)}.", 400

    payment = Payment(
        receipt_number=generate_receipt_number(),
        bill_id=bill.id,
        amount=amount,
        payment_method=method,
        transaction_reference=(payload.get("transaction_reference") or "").strip() or None,
        payment_status="Completed",
        notes=(payload.get("notes") or "").strip() or None,
        recorded_by_user_id=recorded_by_user_id,
        payment_date=utcnow(),
    )
    db.session.add(payment)

    bill.paid_amount = (Decimal(bill.paid_amount or 0) + amount).quantize(Decimal("0.01"))
    if bill.paid_amount >= Decimal(bill.total_amount):
        bill.status = "Paid"
    elif bill.paid_amount > Decimal("0.00"):
        bill.status = "Partially Paid"

    db.session.commit()
    return payment, None, 201
