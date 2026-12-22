"""Billing and payment models."""

from decimal import Decimal
from models import db, utcnow

BILL_STATUSES = ("Unpaid", "Partially Paid", "Paid", "Cancelled")
PAYMENT_METHODS = ("Cash", "Card", "UPI", "Bank Transfer", "Insurance")


class Bill(db.Model):
    """Patient invoice / bill for consultation, lab, and medicine charges."""

    __tablename__ = "bills"

    id = db.Column(db.Integer, primary_key=True)
    bill_number = db.Column(db.String(30), unique=True, nullable=False, index=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id", ondelete="RESTRICT"), nullable=False, index=True)
    appointment_id = db.Column(db.Integer, db.ForeignKey("appointments.id", ondelete="SET NULL"), nullable=True, index=True)
    consultation_fee = db.Column(db.Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    medicine_charges = db.Column(db.Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    lab_charges = db.Column(db.Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    other_charges = db.Column(db.Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    discount = db.Column(db.Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    tax_amount = db.Column(db.Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    total_amount = db.Column(db.Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    paid_amount = db.Column(db.Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    status = db.Column(db.String(20), nullable=False, default="Unpaid", index=True)
    notes = db.Column(db.Text, nullable=True)
    generated_by_user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    issued_date = db.Column(db.Date, nullable=False, index=True)
    due_date = db.Column(db.Date, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    patient = db.relationship("Patient", back_populates="bills")
    appointment = db.relationship("Appointment", back_populates="bills")
    payments = db.relationship("Payment", back_populates="bill", cascade="all, delete-orphan")

    __table_args__ = (
        db.CheckConstraint(
            "status IN ('Unpaid', 'Partially Paid', 'Paid', 'Cancelled')",
            name="ck_bills_status",
        ),
    )

    @property
    def balance_due(self) -> Decimal:
        bal = Decimal(self.total_amount or 0) - Decimal(self.paid_amount or 0)
        return bal if bal > Decimal("0.00") else Decimal("0.00")

    def to_dict(self, include_payments: bool = True) -> dict:
        data = {
            "id": self.id,
            "bill_number": self.bill_number,
            "patient_id": self.patient_id,
            "patient_code": self.patient.patient_code if self.patient else "",
            "patient_name": self.patient.user.full_name if self.patient and self.patient.user else "",
            "appointment_id": self.appointment_id,
            "appointment_code": self.appointment.appointment_code if self.appointment else "",
            "consultation_fee": float(self.consultation_fee or 0),
            "medicine_charges": float(self.medicine_charges or 0),
            "lab_charges": float(self.lab_charges or 0),
            "other_charges": float(self.other_charges or 0),
            "discount": float(self.discount or 0),
            "tax_amount": float(self.tax_amount or 0),
            "total_amount": float(self.total_amount or 0),
            "paid_amount": float(self.paid_amount or 0),
            "balance_due": float(self.balance_due),
            "status": self.status,
            "notes": self.notes or "",
            "issued_date": self.issued_date.isoformat() if self.issued_date else None,
            "due_date": self.due_date.isoformat() if self.due_date else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_payments:
            data["payments"] = [p.to_dict() for p in self.payments]
        return data


class Payment(db.Model):
    """Payment transaction recorded against a Bill."""

    __tablename__ = "payments"

    id = db.Column(db.Integer, primary_key=True)
    receipt_number = db.Column(db.String(30), unique=True, nullable=False, index=True)
    bill_id = db.Column(db.Integer, db.ForeignKey("bills.id", ondelete="RESTRICT"), nullable=False, index=True)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    payment_method = db.Column(db.String(30), nullable=False)
    transaction_reference = db.Column(db.String(100), nullable=True)
    payment_status = db.Column(db.String(20), nullable=False, default="Completed")
    notes = db.Column(db.Text, nullable=True)
    recorded_by_user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    payment_date = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    bill = db.relationship("Bill", back_populates="payments")

    __table_args__ = (
        db.CheckConstraint("amount > 0", name="ck_payments_positive_amount"),
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "receipt_number": self.receipt_number,
            "bill_id": self.bill_id,
            "bill_number": self.bill.bill_number if self.bill else "",
            "patient_name": (
                self.bill.patient.user.full_name
                if self.bill and self.bill.patient and self.bill.patient.user
                else ""
            ),
            "amount": float(self.amount or 0),
            "payment_method": self.payment_method,
            "transaction_reference": self.transaction_reference or "",
            "payment_status": self.payment_status,
            "notes": self.notes or "",
            "payment_date": self.payment_date.isoformat() if self.payment_date else None,
        }
