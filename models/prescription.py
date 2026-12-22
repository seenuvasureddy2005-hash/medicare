"""Medicine catalog, Prescription, and PrescriptionItem models."""

from decimal import Decimal
from models import db, utcnow


class Medicine(db.Model):
    """Hospital pharmacy / medicine catalog."""

    __tablename__ = "medicines"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(140), unique=True, nullable=False, index=True)
    generic_name = db.Column(db.String(140), nullable=True)
    category = db.Column(db.String(80), nullable=True)
    form = db.Column(db.String(50), nullable=False, default="Tablet")  # Tablet, Syrup, Capsule, Injection
    strength = db.Column(db.String(50), nullable=True)  # e.g., 500mg
    unit_price = db.Column(db.Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    stock_quantity = db.Column(db.Integer, nullable=False, default=0)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "generic_name": self.generic_name or "",
            "category": self.category or "",
            "form": self.form,
            "strength": self.strength or "",
            "unit_price": float(self.unit_price or 0),
            "stock_quantity": self.stock_quantity,
            "is_active": bool(self.is_active),
        }


class Prescription(db.Model):
    """Prescription issued by a doctor to a patient."""

    __tablename__ = "prescriptions"

    id = db.Column(db.Integer, primary_key=True)
    prescription_code = db.Column(db.String(30), unique=True, nullable=False, index=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id", ondelete="RESTRICT"), nullable=False, index=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id", ondelete="RESTRICT"), nullable=False, index=True)
    appointment_id = db.Column(db.Integer, db.ForeignKey("appointments.id", ondelete="SET NULL"), nullable=True, index=True)
    medical_record_id = db.Column(db.Integer, db.ForeignKey("medical_records.id", ondelete="SET NULL"), nullable=True, index=True)
    issued_date = db.Column(db.Date, nullable=False, index=True)
    instructions = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    patient = db.relationship("Patient", back_populates="prescriptions")
    doctor = db.relationship("Doctor", back_populates="prescriptions")
    appointment = db.relationship("Appointment", back_populates="prescriptions")
    medical_record = db.relationship("MedicalRecord", back_populates="prescriptions")
    items = db.relationship("PrescriptionItem", back_populates="prescription", cascade="all, delete-orphan")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "prescription_code": self.prescription_code,
            "patient_id": self.patient_id,
            "patient_code": self.patient.patient_code if self.patient else "",
            "patient_name": self.patient.user.full_name if self.patient and self.patient.user else "",
            "doctor_id": self.doctor_id,
            "doctor_name": self.doctor.user.full_name if self.doctor and self.doctor.user else "",
            "department_name": self.doctor.department.name if self.doctor and self.doctor.department else "",
            "appointment_id": self.appointment_id,
            "medical_record_id": self.medical_record_id,
            "issued_date": self.issued_date.isoformat() if self.issued_date else None,
            "instructions": self.instructions or "",
            "items": [item.to_dict() for item in self.items],
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class PrescriptionItem(db.Model):
    """Individual medicine line item inside a Prescription."""

    __tablename__ = "prescription_items"

    id = db.Column(db.Integer, primary_key=True)
    prescription_id = db.Column(db.Integer, db.ForeignKey("prescriptions.id", ondelete="CASCADE"), nullable=False, index=True)
    medicine_id = db.Column(db.Integer, db.ForeignKey("medicines.id", ondelete="SET NULL"), nullable=True)
    medicine_name = db.Column(db.String(140), nullable=False)
    dosage = db.Column(db.String(80), nullable=False)       # e.g., 1 tablet
    frequency = db.Column(db.String(80), nullable=False)    # e.g., Twice daily after food
    duration = db.Column(db.String(60), nullable=False)     # e.g., 5 days
    notes = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    prescription = db.relationship("Prescription", back_populates="items")
    medicine = db.relationship("Medicine")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "prescription_id": self.prescription_id,
            "medicine_id": self.medicine_id,
            "medicine_name": self.medicine_name,
            "dosage": self.dosage,
            "frequency": self.frequency,
            "duration": self.duration,
            "notes": self.notes or "",
        }
