"""Receptionist front-desk pages and operational REST APIs."""

from datetime import date

from flask import Blueprint, jsonify, render_template, request
from sqlalchemy import func, or_

from models import Appointment, Bill, Doctor, Patient, Payment, User, db
from services.auth_service import parse_iso_date, register_patient_account, role_required

receptionist_bp = Blueprint("receptionist", __name__)


# ---- Receptionist HTML Pages ----
@receptionist_bp.route("/receptionist")
@receptionist_bp.route("/receptionist/dashboard")
@role_required("receptionist")
def dashboard_page():
    return render_template("receptionist/dashboard.html", active_page="dashboard")


@receptionist_bp.route("/receptionist/patients")
@role_required("receptionist")
def patients_page():
    return render_template("receptionist/patients.html", active_page="patients")


@receptionist_bp.route("/receptionist/appointments")
@role_required("receptionist")
def appointments_page():
    return render_template("receptionist/appointments.html", active_page="appointments")


@receptionist_bp.route("/receptionist/billing")
@role_required("receptionist")
def billing_page():
    return render_template("receptionist/billing.html", active_page="billing")


@receptionist_bp.route("/receptionist/doctors")
@role_required("receptionist")
def doctors_page():
    return render_template("receptionist/doctors.html", active_page="doctors")


# ---- Receptionist APIs (scoped: no unrestricted admin permissions) ----
@receptionist_bp.route("/api/receptionist/dashboard", methods=["GET"])
@role_required("receptionist", "admin")
def api_receptionist_dashboard():
    today = date.today()
    today_appts = (
        Appointment.query.filter_by(appointment_date=today)
        .order_by(Appointment.appointment_time.asc())
        .all()
    )
    pending_appts = Appointment.query.filter_by(status="Pending").count()
    unpaid_bills = Bill.query.filter(Bill.status.in_(("Unpaid", "Partially Paid"))).count()
    total_patients = Patient.query.count()
    active_doctors = Doctor.query.filter_by(is_active=True).count()
    today_collected = (
        db.session.query(func.coalesce(func.sum(Payment.amount), 0))
        .filter(func.date(Payment.payment_date) == today)
        .scalar()
        or 0
    )

    return jsonify({
        "success": True,
        "stats": {
            "today_appointments": len(today_appts),
            "pending_requests": pending_appts,
            "total_patients": total_patients,
            "active_doctors": active_doctors,
            "unpaid_bills": unpaid_bills,
            "today_collected": float(today_collected),
        },
        "today_appointments": [a.to_dict() for a in today_appts],
    })


@receptionist_bp.route("/api/receptionist/patients", methods=["GET"])
@role_required("receptionist", "admin")
def api_rec_list_patients():
    search = (request.args.get("search") or "").strip()
    page = max(1, request.args.get("page", 1, type=int))
    per_page = min(100, max(1, request.args.get("per_page", 15, type=int)))

    query = Patient.query.join(User, Patient.user_id == User.id)
    if search:
        like = f"%{search}%"
        query = query.filter(
            or_(
                User.full_name.ilike(like),
                User.phone.ilike(like),
                User.email.ilike(like),
                Patient.patient_code.ilike(like),
            )
        )
    pagination = query.order_by(Patient.id.desc()).paginate(page=page, per_page=per_page, error_out=False)
    return jsonify({
        "success": True,
        "items": [p.to_dict() for p in pagination.items],
        "total": pagination.total,
        "page": pagination.page,
        "pages": pagination.pages,
    })


@receptionist_bp.route("/api/receptionist/patients", methods=["POST"])
@role_required("receptionist", "admin")
def api_rec_register_patient():
    payload = request.get_json(silent=True) or {}
    if not payload.get("password"):
        payload["password"] = "Patient@123"
    patient, err = register_patient_account(payload)
    if err:
        return jsonify({"success": False, "error": err}), 400
    return jsonify({
        "success": True,
        "message": f"Patient {patient.patient_code} registered successfully.",
        "patient": patient.to_dict(),
    }), 201


@receptionist_bp.route("/api/receptionist/patients/<int:patient_id>", methods=["PUT", "PATCH"])
@role_required("receptionist", "admin")
def api_rec_update_patient(patient_id: int):
    patient = db.session.get(Patient, patient_id)
    if not patient:
        return jsonify({"success": False, "error": "Patient not found."}), 404
    payload = request.get_json(silent=True) or {}
    if "full_name" in payload and (payload["full_name"] or "").strip():
        patient.user.full_name = payload["full_name"].strip()
    if "phone" in payload:
        patient.user.phone = (payload["phone"] or "").strip() or None
    if "gender" in payload:
        patient.gender = (payload["gender"] or "").strip() or None
    if "blood_group" in payload:
        patient.blood_group = (payload["blood_group"] or "").strip() or None
    if "address" in payload:
        patient.address = (payload["address"] or "").strip() or None
    if "emergency_contact_name" in payload:
        patient.emergency_contact_name = (payload["emergency_contact_name"] or "").strip() or None
    if "emergency_contact_phone" in payload:
        patient.emergency_contact_phone = (payload["emergency_contact_phone"] or "").strip() or None
    if "allergies" in payload:
        patient.allergies = (payload["allergies"] or "").strip() or None
    if "date_of_birth" in payload:
        patient.date_of_birth = parse_iso_date(payload["date_of_birth"])
    db.session.commit()
    return jsonify({"success": True, "message": "Patient details updated.", "patient": patient.to_dict()})
