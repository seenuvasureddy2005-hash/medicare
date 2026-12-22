"""Public landing page and read-only catalog APIs."""

from flask import Blueprint, jsonify, render_template, request
from sqlalchemy import or_

from models import ContactMessage, Department, Doctor, User, db
from services.auth_service import is_valid_email

public_bp = Blueprint("public", __name__)


@public_bp.route("/")
def index():
    """Render the public MediCare hospital landing page."""
    departments = Department.query.filter_by(is_active=True).order_by(Department.name.asc()).all()
    doctors = (
        Doctor.query.join(User, Doctor.user_id == User.id)
        .filter(Doctor.is_active.is_(True), User.is_active.is_(True))
        .order_by(Doctor.experience_years.desc())
        .all()
    )
    return render_template("index.html", departments=departments, doctors=doctors)


@public_bp.route("/api/public/departments", methods=["GET"])
def api_public_departments():
    """Return active hospital departments with doctor counts."""
    depts = Department.query.filter_by(is_active=True).order_by(Department.name.asc()).all()
    return jsonify({
        "success": True,
        "departments": [d.to_dict(include_counts=True) for d in depts],
    })


@public_bp.route("/api/public/doctors", methods=["GET"])
def api_public_doctors():
    """Search and filter active doctors publicly (no private fields exposed)."""
    search = (request.args.get("search") or "").strip()
    dept_id = request.args.get("department_id", type=int)
    specialization = (request.args.get("specialization") or "").strip()

    query = (
        Doctor.query.join(User, Doctor.user_id == User.id)
        .join(Department, Doctor.department_id == Department.id)
        .filter(Doctor.is_active.is_(True), User.is_active.is_(True))
    )
    if dept_id:
        query = query.filter(Doctor.department_id == dept_id)
    if specialization:
        query = query.filter(Doctor.specialization.ilike(f"%{specialization}%"))
    if search:
        like = f"%{search}%"
        query = query.filter(
            or_(User.full_name.ilike(like), Doctor.specialization.ilike(like), Department.name.ilike(like))
        )

    doctors = query.order_by(Doctor.experience_years.desc()).all()
    return jsonify({
        "success": True,
        "doctors": [d.to_dict(include_private=False) for d in doctors],
    })


@public_bp.route("/api/public/contact", methods=["POST"])
def api_public_contact():
    """Persist Contact Us inquiry into database."""
    payload = request.get_json(silent=True) or {}
    full_name = (payload.get("full_name") or "").strip()
    email = (payload.get("email") or "").strip().lower()
    phone = (payload.get("phone") or "").strip()
    subject = (payload.get("subject") or "").strip()
    message = (payload.get("message") or "").strip()

    if len(full_name) < 2:
        return jsonify({"success": False, "error": "Please enter your full name."}), 400
    if not is_valid_email(email):
        return jsonify({"success": False, "error": "Please enter a valid email address."}), 400
    if len(subject) < 3:
        return jsonify({"success": False, "error": "Please enter a subject."}), 400
    if len(message) < 10:
        return jsonify({"success": False, "error": "Message must be at least 10 characters."}), 400

    entry = ContactMessage(
        full_name=full_name,
        email=email,
        phone=phone or None,
        subject=subject,
        message=message,
    )
    db.session.add(entry)
    db.session.commit()
    return jsonify({
        "success": True,
        "message": "Thank you for contacting MediCare. Our care team will reach out shortly.",
        "inquiry_id": entry.id,
    }), 201
