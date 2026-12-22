"""User authentication model supporting role-based access control."""

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from models import db, utcnow

USER_ROLES = ("admin", "doctor", "patient", "receptionist")


class User(UserMixin, db.Model):
    """Core user account table shared across all roles."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, index=True)
    full_name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(25), nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    last_login_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    patient_profile = db.relationship("Patient", back_populates="user", uselist=False, cascade="all, delete-orphan")
    doctor_profile = db.relationship("Doctor", back_populates="user", uselist=False, cascade="all, delete-orphan")
    receptionist_profile = db.relationship("Receptionist", back_populates="user", uselist=False, cascade="all, delete-orphan")

    __table_args__ = (
        db.CheckConstraint("role IN ('admin', 'doctor', 'patient', 'receptionist')", name="ck_users_role"),
    )

    def set_password(self, raw_password: str) -> None:
        """Hash and store password using Werkzeug pbkdf2:sha256."""
        self.password_hash = generate_password_hash(raw_password, method="pbkdf2:sha256", salt_length=16)

    def check_password(self, raw_password: str) -> bool:
        """Verify plaintext password against stored hash."""
        return check_password_hash(self.password_hash, raw_password)

    @property
    def active(self) -> bool:
        return bool(self.is_active)

    def get_id(self) -> str:
        return str(self.id)

    def to_dict(self, include_profile_ids: bool = False) -> dict:
        data = {
            "id": self.id,
            "email": self.email,
            "role": self.role,
            "full_name": self.full_name,
            "phone": self.phone or "",
            "is_active": bool(self.is_active),
            "last_login_at": self.last_login_at.isoformat() if self.last_login_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_profile_ids:
            data["patient_id"] = self.patient_profile.id if self.patient_profile else None
            data["doctor_id"] = self.doctor_profile.id if self.doctor_profile else None
            data["receptionist_id"] = self.receptionist_profile.id if self.receptionist_profile else None
        return data
