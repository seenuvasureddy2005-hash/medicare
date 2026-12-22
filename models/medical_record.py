"""Medical record model for diagnoses and consultation notes."""

from models import db, utcnow


class MedicalRecord(db.Model):
    """Clinical consultation record created by a doctor for a patient."""

    __tablename__ = "medical_records"

    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id", ondelete="RESTRICT"), nullable=False, index=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id", ondelete="RESTRICT"), nullable=False, index=True)
    appointment_id = db.Column(db.Integer, db.ForeignKey("appointments.id", ondelete="SET NULL"), nullable=True, index=True)
    visit_date = db.Column(db.Date, nullable=False, index=True)
    symptoms = db.Column(db.Text, nullable=True)
    diagnosis = db.Column(db.Text, nullable=False)
    consultation_notes = db.Column(db.Text, nullable=True)
    vitals = db.Column(db.String(255), nullable=True)  # e.g., BP: 120/80, HR: 72, Temp: 98.4F
    follow_up_date = db.Column(db.Date, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    patient = db.relationship("Patient", back_populates="medical_records")
    doctor = db.relationship("Doctor", back_populates="medical_records")
    appointment = db.relationship("Appointment", back_populates="medical_records")
    prescriptions = db.relationship("Prescription", back_populates="medical_record", lazy="dynamic")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "patient_id": self.patient_id,
            "patient_code": self.patient.patient_code if self.patient else "",
            "patient_name": self.patient.user.full_name if self.patient and self.patient.user else "",
            "doctor_id": self.doctor_id,
            "doctor_name": self.doctor.user.full_name if self.doctor and self.doctor.user else "",
            "department_name": self.doctor.department.name if self.doctor and self.doctor.department else "",
            "appointment_id": self.appointment_id,
            "visit_date": self.visit_date.isoformat() if self.visit_date else None,
            "symptoms": self.symptoms or "",
            "diagnosis": self.diagnosis,
            "consultation_notes": self.consultation_notes or "",
            "vitals": self.vitals or "",
            "follow_up_date": self.follow_up_date.isoformat() if self.follow_up_date else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
