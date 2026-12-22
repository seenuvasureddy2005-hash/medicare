"""Database and extension instances plus model exports."""

from datetime import datetime, timezone
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect

db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
csrf = CSRFProtect()


def utcnow() -> datetime:
    """Return timezone-naive UTC timestamp for MySQL DATETIME and SQLite compatibility."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


# Import models so SQLAlchemy and Flask-Migrate register all tables.
from models.user import User  # noqa: E402, F401
from models.department import Department  # noqa: E402, F401
from models.doctor import Doctor  # noqa: E402, F401
from models.patient import Patient  # noqa: E402, F401
from models.receptionist import Receptionist  # noqa: E402, F401
from models.appointment import Appointment  # noqa: E402, F401
from models.medical_record import MedicalRecord  # noqa: E402, F401
from models.prescription import Medicine, Prescription, PrescriptionItem  # noqa: E402, F401
from models.billing import Bill, Payment  # noqa: E402, F401
from models.contact_message import ContactMessage  # noqa: E402, F401

__all__ = [
    "db",
    "migrate",
    "login_manager",
    "csrf",
    "utcnow",
    "User",
    "Department",
    "Doctor",
    "Patient",
    "Receptionist",
    "Appointment",
    "MedicalRecord",
    "Medicine",
    "Prescription",
    "PrescriptionItem",
    "Bill",
    "Payment",
    "ContactMessage",
]
