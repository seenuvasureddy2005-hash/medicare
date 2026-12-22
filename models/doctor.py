"""Doctor profile model."""

from decimal import Decimal
from models import db, utcnow


class Doctor(db.Model):
    """Doctor details linked 1:1 to a User account and N:1 to a Department."""

    __tablename__ = "doctors"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False, index=True)
    license_number = db.Column(db.String(50), unique=True, nullable=False)
    specialization = db.Column(db.String(120), nullable=False, index=True)
    qualification = db.Column(db.String(180), nullable=False)
    experience_years = db.Column(db.Integer, nullable=False, default=0)
    consultation_fee = db.Column(db.Numeric(10, 2), nullable=False, default=Decimal("500.00"))
    available_days = db.Column(db.String(120), nullable=False, default="Mon,Tue,Wed,Thu,Fri")
    start_time = db.Column(db.String(5), nullable=False, default="09:00")
    end_time = db.Column(db.String(5), nullable=False, default="17:00")
    slot_duration_minutes = db.Column(db.Integer, nullable=False, default=30)
    room_number = db.Column(db.String(30), nullable=True)
    bio = db.Column(db.Text, nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    user = db.relationship("User", back_populates="doctor_profile")
    department = db.relationship("Department", back_populates="doctors")
    appointments = db.relationship("Appointment", back_populates="doctor", lazy="dynamic")
    medical_records = db.relationship("MedicalRecord", back_populates="doctor", lazy="dynamic")
    prescriptions = db.relationship("Prescription", back_populates="doctor", lazy="dynamic")

    def to_dict(self, include_private: bool = False) -> dict:
        data = {
            "id": self.id,
            "user_id": self.user_id,
            "full_name": self.user.full_name if self.user else "",
            "department_id": self.department_id,
            "department_name": self.department.name if self.department else "",
            "specialization": self.specialization,
            "qualification": self.qualification,
            "experience_years": self.experience_years,
            "consultation_fee": float(self.consultation_fee or 0),
            "available_days": [d.strip() for d in (self.available_days or "").split(",") if d.strip()],
            "available_days_str": self.available_days or "",
            "start_time": self.start_time,
            "end_time": self.end_time,
            "slot_duration_minutes": self.slot_duration_minutes,
            "room_number": self.room_number or "",
            "bio": self.bio or "",
            "is_active": bool(self.is_active and (self.user.is_active if self.user else True)),
        }
        if include_private:
            data.update({
                "email": self.user.email if self.user else "",
                "phone": self.user.phone if self.user else "",
                "license_number": self.license_number,
                "created_at": self.created_at.isoformat() if self.created_at else None,
                "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            })
        return data
