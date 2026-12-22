"""Appointment model with race-safe slot locking."""

from models import db, utcnow

APPOINTMENT_STATUSES = ("Pending", "Confirmed", "Completed", "Cancelled", "Rejected")
ACTIVE_LOCK_STATUSES = ("Pending", "Confirmed", "Completed")


def make_slot_key(doctor_id: int, appointment_date_iso: str, appointment_time: str) -> str:
    """Build unique slot lock key for active appointments."""
    return f"{doctor_id}:{appointment_date_iso}:{appointment_time}"


class Appointment(db.Model):
    """Patient-doctor appointment with database-level double-booking prevention.

    active_slot_key is populated for Pending/Confirmed/Completed appointments and
    set to NULL when Cancelled/Rejected so freed slots can be rebooked safely.
    """

    __tablename__ = "appointments"

    id = db.Column(db.Integer, primary_key=True)
    appointment_code = db.Column(db.String(30), unique=True, nullable=False, index=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id", ondelete="RESTRICT"), nullable=False, index=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id", ondelete="RESTRICT"), nullable=False, index=True)
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False, index=True)
    appointment_date = db.Column(db.Date, nullable=False, index=True)
    appointment_time = db.Column(db.String(5), nullable=False)  # HH:MM (24h)
    active_slot_key = db.Column(db.String(64), unique=True, nullable=True)
    status = db.Column(db.String(20), nullable=False, default="Pending", index=True)
    reason = db.Column(db.Text, nullable=True)
    staff_notes = db.Column(db.Text, nullable=True)
    booked_by_user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    patient = db.relationship("Patient", back_populates="appointments")
    doctor = db.relationship("Doctor", back_populates="appointments")
    department = db.relationship("Department")
    medical_records = db.relationship("MedicalRecord", back_populates="appointment", lazy="dynamic")
    prescriptions = db.relationship("Prescription", back_populates="appointment", lazy="dynamic")
    bills = db.relationship("Bill", back_populates="appointment", lazy="dynamic")

    __table_args__ = (
        db.CheckConstraint(
            "status IN ('Pending', 'Confirmed', 'Completed', 'Cancelled', 'Rejected')",
            name="ck_appointments_status",
        ),
        db.Index("ix_appointments_doctor_date", "doctor_id", "appointment_date"),
        db.Index("ix_appointments_patient_date", "patient_id", "appointment_date"),
    )

    def sync_slot_lock(self) -> None:
        """Keep active_slot_key synchronized with appointment status."""
        if self.status in ACTIVE_LOCK_STATUSES and self.doctor_id and self.appointment_date and self.appointment_time:
            self.active_slot_key = make_slot_key(
                self.doctor_id, self.appointment_date.isoformat(), self.appointment_time
            )
        else:
            self.active_slot_key = None

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "appointment_code": self.appointment_code,
            "patient_id": self.patient_id,
            "patient_code": self.patient.patient_code if self.patient else "",
            "patient_name": self.patient.user.full_name if self.patient and self.patient.user else "",
            "patient_phone": self.patient.user.phone if self.patient and self.patient.user else "",
            "doctor_id": self.doctor_id,
            "doctor_name": self.doctor.user.full_name if self.doctor and self.doctor.user else "",
            "doctor_specialization": self.doctor.specialization if self.doctor else "",
            "consultation_fee": float(self.doctor.consultation_fee) if self.doctor and self.doctor.consultation_fee is not None else 0.0,
            "department_id": self.department_id,
            "department_name": self.department.name if self.department else "",
            "appointment_date": self.appointment_date.isoformat() if self.appointment_date else None,
            "appointment_time": self.appointment_time,
            "status": self.status,
            "reason": self.reason or "",
            "staff_notes": self.staff_notes or "",
            "has_bill": self.bills.count() > 0,
            "has_record": self.medical_records.count() > 0,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
