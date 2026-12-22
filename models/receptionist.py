"""Receptionist staff profile model."""

from models import db, utcnow


class Receptionist(db.Model):
    """Receptionist / front-desk staff profile linked 1:1 to a User account."""

    __tablename__ = "receptionists"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    employee_code = db.Column(db.String(30), unique=True, nullable=False, index=True)
    shift = db.Column(db.String(30), nullable=False, default="Morning")
    desk_location = db.Column(db.String(80), nullable=True, default="Main Reception")
    hire_date = db.Column(db.Date, nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    user = db.relationship("User", back_populates="receptionist_profile")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "employee_code": self.employee_code,
            "full_name": self.user.full_name if self.user else "",
            "email": self.user.email if self.user else "",
            "phone": self.user.phone if self.user else "",
            "shift": self.shift,
            "desk_location": self.desk_location or "",
            "hire_date": self.hire_date.isoformat() if self.hire_date else None,
            "is_active": bool(self.is_active and (self.user.is_active if self.user else True)),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
