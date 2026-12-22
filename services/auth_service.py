"""Authentication, validation, and role-based access control helpers."""

from datetime import date
from functools import wraps
import re
from typing import Iterable, Optional
from urllib.parse import urlparse

from flask import jsonify, redirect, request, url_for
from flask_login import current_user

from models import Patient, User, db, utcnow

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_REGEX = re.compile(r"^[+]?[\d\s\-()]{7,20}$")

ROLE_DASHBOARD_ENDPOINTS = {
    "admin": "admin.dashboard_page",
    "doctor": "doctor.dashboard_page",
    "patient": "patient.dashboard_page",
    "receptionist": "receptionist.dashboard_page",
}


def is_valid_email(email: str) -> bool:
    return bool(email and EMAIL_REGEX.match(email.strip().lower()))


def is_valid_phone(phone: str) -> bool:
    if not phone:
        return True
    return bool(PHONE_REGEX.match(phone.strip()))


def validate_password_strength(password: str) -> Optional[str]:
    if not password or len(password) < 6:
        return "Password must be at least 6 characters long."
    if len(password) > 128:
        return "Password is too long."
    return None


def safe_redirect_target(target: Optional[str]) -> Optional[str]:
    """Allow only relative same-origin redirect URLs."""
    if not target:
        return None
    parsed = urlparse(target)
    if parsed.scheme or parsed.netloc:
        return None
    if not target.startswith("/"):
        return None
    return target


def get_role_dashboard_url(role: str) -> str:
    endpoint = ROLE_DASHBOARD_ENDPOINTS.get(role, "public.index")
    return url_for(endpoint)


def generate_patient_code() -> str:
    """Generate sequential fictional hospital patient ID (e.g., PAT-2026-0001)."""
    year = utcnow().year
    last = Patient.query.order_by(Patient.id.desc()).first()
    next_num = (last.id + 1) if last else 1
    code = f"PAT-{year}-{next_num:04d}"
    while Patient.query.filter_by(patient_code=code).first():
        next_num += 1
        code = f"PAT-{year}-{next_num:04d}"
    return code


def parse_iso_date(value: Optional[str]) -> Optional[date]:
    if not value:
        return None
    try:
        return date.fromisoformat(str(value).strip())
    except ValueError:
        return None


def register_patient_account(payload: dict, auto_commit: bool = True):
    """Validate and create a User (role='patient') + linked Patient profile.

    Returns (patient, error_message).
    """
    full_name = (payload.get("full_name") or "").strip()
    email = (payload.get("email") or "").strip().lower()
    password = payload.get("password") or ""
    phone = (payload.get("phone") or "").strip()

    if len(full_name) < 2:
        return None, "Full name must be at least 2 characters."
    if not is_valid_email(email):
        return None, "Please enter a valid email address."
    pw_err = validate_password_strength(password)
    if pw_err:
        return None, pw_err
    if not is_valid_phone(phone):
        return None, "Please enter a valid phone number."
    if User.query.filter_by(email=email).first():
        return None, "An account with this email already exists."

    dob_raw = payload.get("date_of_birth")
    dob = None
    if dob_raw:
        dob = parse_iso_date(dob_raw)
        if not dob:
            return None, "Date of birth must be in YYYY-MM-DD format."
        if dob > date.today():
            return None, "Date of birth cannot be in the future."

    user = User(
        email=email,
        role="patient",
        full_name=full_name,
        phone=phone or None,
        is_active=True,
    )
    user.set_password(password)
    db.session.add(user)
    db.session.flush()

    patient = Patient(
        user_id=user.id,
        patient_code=generate_patient_code(),
        date_of_birth=dob,
        gender=(payload.get("gender") or "").strip() or None,
        blood_group=(payload.get("blood_group") or "").strip() or None,
        address=(payload.get("address") or "").strip() or None,
        emergency_contact_name=(payload.get("emergency_contact_name") or "").strip() or None,
        emergency_contact_phone=(payload.get("emergency_contact_phone") or "").strip() or None,
        allergies=(payload.get("allergies") or "").strip() or None,
        chronic_conditions=(payload.get("chronic_conditions") or "").strip() or None,
    )
    db.session.add(patient)

    if auto_commit:
        db.session.commit()
    else:
        db.session.flush()
    return patient, None


def authenticate_user(email: str, password: str):
    """Verify credentials and return (user, error_message)."""
    clean_email = (email or "").strip().lower()
    if not clean_email or not password:
        return None, "Email and password are required."
    user = User.query.filter_by(email=clean_email).first()
    if not user or not user.check_password(password):
        return None, "Invalid email or password."
    if not user.is_active:
        return None, "This account has been deactivated. Please contact the administrator."
    if user.role == "doctor" and user.doctor_profile and not user.doctor_profile.is_active:
        return None, "This doctor account is currently inactive. Please contact the administrator."
    if user.role == "receptionist" and user.receptionist_profile and not user.receptionist_profile.is_active:
        return None, "This staff account is currently inactive. Please contact the administrator."

    user.last_login_at = utcnow()
    db.session.commit()
    return user, None


def _is_api_request() -> bool:
    return request.path.startswith("/api/") or request.headers.get("Accept", "").startswith("application/json")


def role_required(*roles: Iterable[str]):
    """Protect routes so only authenticated users with one of `roles` can access."""
    allowed = set(roles)

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                if _is_api_request():
                    return jsonify({"success": False, "error": "Authentication required. Please log in."}), 401
                return redirect(url_for("auth.login_page", next=request.path))
            if not current_user.is_active:
                if _is_api_request():
                    return jsonify({"success": False, "error": "Account is deactivated."}), 403
                return redirect(url_for("auth.login_page"))
            if current_user.role not in allowed:
                if _is_api_request():
                    return jsonify({"success": False, "error": "You do not have permission to access this resource."}), 403
                from flask import abort
                abort(403)
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def doctor_can_access_patient(doctor_id: int, patient_id: int) -> bool:
    """Doctors may access patients who have an appointment, medical record, or prescription with them."""
    from models import Appointment, MedicalRecord, Prescription

    if Appointment.query.filter_by(doctor_id=doctor_id, patient_id=patient_id).first():
        return True
    if MedicalRecord.query.filter_by(doctor_id=doctor_id, patient_id=patient_id).first():
        return True
    if Prescription.query.filter_by(doctor_id=doctor_id, patient_id=patient_id).first():
        return True
    return False
