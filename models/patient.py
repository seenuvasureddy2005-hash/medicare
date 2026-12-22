"""Patient profile model."""

from models import db, utcnow


class Patient(db.Model):
    """Patient medical profile linked 1:1 to a User account."""

    __tablename__ = "patients"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    patient_code = db.Column(db.String(30), unique=True, nullable=False, index=True)
    date_of_birth = db.Column(db.Date, nullable=True)
    gender = db.Column(db.String(20), nullable=True)
    blood_group = db.Column(db.String(10), nullable=True)
    address = db.Column(db.Text, nullable=True)
    emergency_contact_name = db.Column(db.String(120), nullable=True)
    emergency_contact_phone = db.Column(db.String(25), nullable=True)
    allergies = db.Column(db.Text, nullable=True)
    chronic_conditions = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    user = db.relationship("User", back_populates="patient_profile")
    appointments = db.relationship("Appointment", back_populates="patient", lazy="dynamic")
    medical_records = db.relationship("MedicalRecord", back_populates="patient", lazy="dynamic")
    prescriptions = db.relationship("Prescription", back_populates="patient", lazy="dynamic")
    bills = db.relationship("Bill", back_populates="patient", lazy="dynamic")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "patient_code": self.patient_code,
            "full_name": self.user.full_name if self.user else "",
            "email": self.user.email if self.user else "",
            "phone": self.user.phone if self.user else "",
            "is_active": bool(self.user.is_active) if self.user else False,
            "date_of_birth": self.date_of_birth.isoformat() if self.date_of_birth else None,
            "gender": self.gender or "",
            "blood_group": self.blood_group or "",
            "address": self.address or "",
            "emergency_contact_name": self.emergency_contact_name or "",
            "emergency_contact_phone": self.emergency_contact_phone or "",
            "allergies": self.allergies or "",
            "chronic_conditions": self.chronic_conditions or "",
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
