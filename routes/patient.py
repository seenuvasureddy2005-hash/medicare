"""Patient portal pages and self-service REST APIs."""

from datetime import date

from flask import Blueprint, jsonify, render_template, request
from flask_login import current_user

from models import Appointment, Bill, MedicalRecord, Payment, Prescription, db
from services.auth_service import is_valid_phone, parse_iso_date, role_required

patient_bp = Blueprint("patient", __name__)


# ---- Patient HTML Pages ----
@patient_bp.route("/patient")
@patient_bp.route("/patient/dashboard")
@role_required("patient")
def dashboard_page():
    return render_template("patient/dashboard.html", active_page="dashboard")


@patient_bp.route("/patient/doctors")
@role_required("patient")
def doctors_page():
    return render_template("patient/doctors.html", active_page="doctors")


@patient_bp.route("/patient/book")
@role_required("patient")
def book_page():
    return render_template("patient/book.html", active_page="book")


@patient_bp.route("/patient/appointments")
@role_required("patient")
def appointments_page():
    return render_template("patient/appointments.html", active_page="appointments")


@patient_bp.route("/patient/records")
@role_required("patient")
def records_page():
    return render_template("patient/records.html", active_page="records")


@patient_bp.route("/patient/bills")
@role_required("patient")
def bills_page():
    return render_template("patient/bills.html", active_page="bills")


@patient_bp.route("/patient/profile")
@role_required("patient")
def profile_page():
    return render_template("patient/profile.html", active_page="profile")


# ---- Patient APIs ----
@patient_bp.route("/api/patient/dashboard", methods=["GET"])
@role_required("patient")
def api_patient_dashboard():
    pat = current_user.patient_profile
    if not pat:
        return jsonify({"success": False, "error": "Patient profile not found."}), 404

    today = date.today()
    upcoming = (
        Appointment.query.filter(
            Appointment.patient_id == pat.id,
            Appointment.appointment_date >= today,
            Appointment.status.in_(("Pending", "Confirmed")),
        )
        .order_by(Appointment.appointment_date.asc(), Appointment.appointment_time.asc())
        .all()
    )
    total_appts = Appointment.query.filter_by(patient_id=pat.id).count()
    total_records = MedicalRecord.query.filter_by(patient_id=pat.id).count()
    total_rx = Prescription.query.filter_by(patient_id=pat.id).count()

    bills = Bill.query.filter_by(patient_id=pat.id).all()
    due_amount = sum(float(b.balance_due) for b in bills if b.status != "Cancelled")

    recent_rx = Prescription.query.filter_by(patient_id=pat.id).order_by(Prescription.issued_date.desc()).limit(3).all()

    return jsonify({
        "success": True,
        "patient": pat.to_dict(),
        "stats": {
            "upcoming_count": len(upcoming),
            "total_appointments": total_appts,
            "medical_records": total_records,
            "prescriptions": total_rx,
            "balance_due": round(due_amount, 2),
        },
        "upcoming_appointments": [a.to_dict() for a in upcoming[:5]],
        "recent_prescriptions": [r.to_dict() for r in recent_rx],
    })


@patient_bp.route("/api/patient/profile", methods=["GET", "PUT", "PATCH"])
@role_required("patient")
def api_patient_profile():
    pat = current_user.patient_profile
    if not pat:
        return jsonify({"success": False, "error": "Patient profile not found."}), 404

    if request.method == "GET":
        return jsonify({"success": True, "patient": pat.to_dict()})

    payload = request.get_json(silent=True) or {}
    if "full_name" in payload:
        name = (payload["full_name"] or "").strip()
        if len(name) < 2:
            return jsonify({"success": False, "error": "Full name must be at least 2 characters."}), 400
        pat.user.full_name = name
    if "phone" in payload:
        phone = (payload["phone"] or "").strip()
        if not is_valid_phone(phone):
            return jsonify({"success": False, "error": "Invalid phone number."}), 400
        pat.user.phone = phone or None
    if "date_of_birth" in payload:
        dob = parse_iso_date(payload["date_of_birth"]) if payload["date_of_birth"] else None
        if dob and dob > date.today():
            return jsonify({"success": False, "error": "Date of birth cannot be in the future."}), 400
        pat.date_of_birth = dob
    if "gender" in payload:
        pat.gender = (payload["gender"] or "").strip() or None
    if "blood_group" in payload:
        pat.blood_group = (payload["blood_group"] or "").strip() or None
    if "address" in payload:
        pat.address = (payload["address"] or "").strip() or None
    if "emergency_contact_name" in payload:
        pat.emergency_contact_name = (payload["emergency_contact_name"] or "").strip() or None
    if "emergency_contact_phone" in payload:
        pat.emergency_contact_phone = (payload["emergency_contact_phone"] or "").strip() or None
    if "allergies" in payload:
        pat.allergies = (payload["allergies"] or "").strip() or None
    if "chronic_conditions" in payload:
        pat.chronic_conditions = (payload["chronic_conditions"] or "").strip() or None

    db.session.commit()
    return jsonify({"success": True, "message": "Profile updated successfully.", "patient": pat.to_dict()})


@patient_bp.route("/api/patient/records", methods=["GET"])
@role_required("patient")
def api_patient_records():
    pat = current_user.patient_profile
    if not pat:
        return jsonify({"success": True, "records": [], "prescriptions": []})

    records = (
        MedicalRecord.query.filter_by(patient_id=pat.id)
        .order_by(MedicalRecord.visit_date.desc(), MedicalRecord.id.desc())
        .all()
    )
    prescriptions = (
        Prescription.query.filter_by(patient_id=pat.id)
        .order_by(Prescription.issued_date.desc(), Prescription.id.desc())
        .all()
    )
    return jsonify({
        "success": True,
        "records": [r.to_dict() for r in records],
        "prescriptions": [rx.to_dict() for rx in prescriptions],
    })


@patient_bp.route("/api/patient/payments", methods=["GET"])
@role_required("patient")
def api_patient_payments():
    pat = current_user.patient_profile
    if not pat:
        return jsonify({"success": True, "items": []})
    payments = (
        Payment.query.join(Bill, Payment.bill_id == Bill.id)
        .filter(Bill.patient_id == pat.id)
        .order_by(Payment.payment_date.desc())
        .all()
    )
    return jsonify({"success": True, "items": [p.to_dict() for p in payments]})
