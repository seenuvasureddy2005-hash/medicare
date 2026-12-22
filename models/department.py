"""Hospital department model."""

from models import db, utcnow


class Department(db.Model):
    """Medical department (e.g., Cardiology, Neurology, Pediatrics)."""

    __tablename__ = "departments"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False, index=True)
    code = db.Column(db.String(20), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=True)
    floor_location = db.Column(db.String(80), nullable=True)
    icon_name = db.Column(db.String(40), nullable=False, default="stethoscope")
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    doctors = db.relationship("Doctor", back_populates="department", lazy="dynamic")

    def to_dict(self, include_counts: bool = False) -> dict:
        data = {
            "id": self.id,
            "name": self.name,
            "code": self.code,
            "description": self.description or "",
            "floor_location": self.floor_location or "",
            "icon_name": self.icon_name,
            "is_active": bool(self.is_active),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_counts:
            data["doctor_count"] = self.doctors.filter_by(is_active=True).count()
        return data
