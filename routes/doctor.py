"""Doctor portal pages and clinical REST APIs."""

from datetime import date

from flask import Blueprint, jsonify, render_template, request
from flask_login import current_user
from sqlalchemy import or_

from models import Appointment, MedicalRecord, Patient, Prescription, User, db
from services.auth_service import doctor_can_access_patient, parse_iso_date, role_required

doctor_bp = Blueprint("doctor", __name__)


# ---- Doctor HTML Pages ----
@doctor_bp.route("/doctor")
@doctor_bp.route("/doctor/dashboard")
@role_required("doctor")
def dashboard_page():
    return render_template("doctor/dashboard.html", active_page="dashboard")


@doctor_bp.route("/doctor/appointments")
@role_required("doctor")
def appointments_page():
    return render_template("doctor/appointments.html", active_page="appointments")


@doctor_bp.route("/doctor/patients")
@role_required("doctor")
def patients_page():
    return render_template("doctor/patients.html", active_page="patients")


@doctor_bp.route("/doctor/prescriptions")
@role_required("doctor")
def prescriptions_page():
    return render_template("doctor/prescriptions.html", active_page="prescriptions")


@doctor_bp.route("/doctor/profile")
@role_required("doctor")
def profile_page():
    return render_template("doctor/profile.html", active_page="profile")


# ---- Doctor APIs ----
@doctor_bp.route("/api/doctor/dashboard", methods=["GET"])
@role_required("doctor")
def api_doctor_dashboard():
    doc = current_user.doctor_profile
    if not doc:
        return jsonify({"success": False, "error": "Doctor profile not found."}), 404

    today = date.today()
    today_appts = (
        Appointment.query.filter_by(doctor_id=doc.id, appointment_date=today)
        .order_by(Appointment.appointment_time.asc())
        .all()
    )
    upcoming_appts = (
        Appointment.query.filter(
            Appointment.doctor_id == doc.id,
            Appointment.appointment_date > today,
            Appointment.status.in_(("Pending", "Confirmed")),
        )
        .order_by(Appointment.appointment_date.asc(), Appointment.appointment_time.asc())
        .limit(10)
        .all()
    )
    patient_ids = {
        row[0]
        for row in Appointment.query.filter_by(doctor_id=doc.id)
        .with_entities(Appointment.patient_id)
        .distinct()
        .all()
    }
    completed_count = Appointment.query.filter_by(doctor_id=doc.id, status="Completed").count()
    pending_count = Appointment.query.filter_by(doctor_id=doc.id, status="Pending").count()
    rx_count = Prescription.query.filter_by(doctor_id=doc.id).count()

    return jsonify({
        "success": True,
        "doctor": doc.to_dict(include_private=True),
        "stats": {
            "today_count": len(today_appts),
            "upcoming_count": len(upcoming_appts),
            "total_patients": len(patient_ids),
            "completed_count": completed_count,
            "pending_count": pending_count,
            "prescription_count": rx_count,
        },
        "today_appointments": [a.to_dict() for a in today_appts],
        "upcoming_appointments": [a.to_dict() for a in upcoming_appts],
    })


@doctor_bp.route("/api/doctor/profile", methods=["GET", "PUT", "PATCH"])
@role_required("doctor")
def api_doctor_profile():
    doc = current_user.doctor_profile
    if not doc:
        return jsonify({"success": False, "error": "Doctor profile not found."}), 404

    if request.method == "GET":
        return jsonify({"success": True, "doctor": doc.to_dict(include_private=True)})

    payload = request.get_json(silent=True) or {}
    if "phone" in payload:
        doc.user.phone = (payload["phone"] or "").strip() or None
    if "bio" in payload:
        doc.bio = (payload["bio"] or "").strip() or None
    if "room_number" in payload:
        doc.room_number = (payload["room_number"] or "").strip() or None
    if "available_days" in payload:
        doc.available_days = (payload["available_days"] or "Mon,Tue,Wed,Thu,Fri").strip()
    if "start_time" in payload:
        doc.start_time = (payload["start_time"] or "09:00").strip()
    if "end_time" in payload:
        doc.end_time = (payload["end_time"] or "17:00").strip()
    db.session.commit()
    return jsonify({"success": True, "message": "Profile updated successfully.", "doctor": doc.to_dict(include_private=True)})


@doctor_bp.route("/api/doctor/patients", methods=["GET"])
@role_required("doctor")
def api_doctor_patients():
    """Return ONLY patients assigned to this doctor via appointments/records/prescriptions."""
    doc = current_user.doctor_profile
    if not doc:
        return jsonify({"success": False, "error": "Doctor profile not found."}), 404

    search = (request.args.get("search") or "").strip()
    appt_pids = {r[0] for r in Appointment.query.filter_by(doctor_id=doc.id).with_entities(Appointment.patient_id).all()}
    rec_pids = {r[0] for r in MedicalRecord.query.filter_by(doctor_id=doc.id).with_entities(MedicalRecord.patient_id).all()}
    rx_pids = {r[0] for r in Prescription.query.filter_by(doctor_id=doc.id).with_entities(Prescription.patient_id).all()}
    authorized_ids = appt_pids | rec_pids | rx_pids

    if not authorized_ids:
        return jsonify({"success": True, "items": []})

    query = Patient.query.join(User, Patient.user_id == User.id).filter(Patient.id.in_(authorized_ids))
    if search:
        like = f"%{search}%"
        query = query.filter(or_(User.full_name.ilike(like), Patient.patient_code.ilike(like), User.phone.ilike(like)))

    patients = query.order_by(User.full_name.asc()).all()
    return jsonify({"success": True, "items": [p.to_dict() for p in patients]})


@doctor_bp.route("/api/doctor/patients/<int:patient_id>", methods=["GET"])
@role_required("doctor")
def api_doctor_patient_detail(patient_id: int):
    doc = current_user.doctor_profile
    if not doc or not doctor_can_access_patient(doc.id, patient_id):
        return jsonify({"success": False, "error": "You are not authorized to view this patient's details."}), 403

    patient = db.session.get(Patient, patient_id)
    if not patient:
        return jsonify({"success": False, "error": "Patient not found."}), 404

    records = MedicalRecord.query.filter_by(patient_id=patient.id).order_by(MedicalRecord.visit_date.desc(), MedicalRecord.id.desc()).all()
    prescriptions = Prescription.query.filter_by(patient_id=patient.id).order_by(Prescription.issued_date.desc(), Prescription.id.desc()).all()
    appointments = (
        Appointment.query.filter_by(patient_id=patient.id, doctor_id=doc.id)
        .order_by(Appointment.appointment_date.desc())
        .all()
    )
    return jsonify({
        "success": True,
        "patient": patient.to_dict(),
        "medical_records": [r.to_dict() for r in records],
        "prescriptions": [rx.to_dict() for rx in prescriptions],
        "appointments": [a.to_dict() for a in appointments],
    })


@doctor_bp.route("/api/doctor/records", methods=["POST"])
@role_required("doctor")
def api_doctor_create_record():
    doc = current_user.doctor_profile
    if not doc:
        return jsonify({"success": False, "error": "Doctor profile not found."}), 404

    payload = request.get_json(silent=True) or {}
    patient_id = payload.get("patient_id")
    appointment_id = payload.get("appointment_id") or None
    diagnosis = (payload.get("diagnosis") or "").strip()

    if not diagnosis:
        return jsonify({"success": False, "error": "Diagnosis is required."}), 400

    appt = None
    if appointment_id:
        try:
            appointment_id_int = int(appointment_id)
        except (TypeError, ValueError):
            return jsonify({"success": False, "error": "Invalid appointment ID."}), 400
        appt = db.session.get(Appointment, appointment_id_int)
        if not appt or appt.doctor_id != doc.id:
            return jsonify({"success": False, "error": "Authorized appointment not found."}), 404
        patient_id = appt.patient_id

    try:
        patient_id_int = int(patient_id) if patient_id else 0
    except (TypeError, ValueError):
        return jsonify({"success": False, "error": "Invalid patient ID."}), 400

    if not patient_id_int or not doctor_can_access_patient(doc.id, patient_id_int):
        return jsonify({"success": False, "error": "You are not authorized to add records for this patient."}), 403

    record = MedicalRecord(
        patient_id=patient_id_int,
        doctor_id=doc.id,
        appointment_id=appt.id if appt else None,
        visit_date=parse_iso_date(payload.get("visit_date")) or date.today(),
        symptoms=(payload.get("symptoms") or "").strip() or None,
        diagnosis=diagnosis,
        consultation_notes=(payload.get("consultation_notes") or "").strip() or None,
        vitals=(payload.get("vitals") or "").strip() or None,
        follow_up_date=parse_iso_date(payload.get("follow_up_date")),
    )
    db.session.add(record)

    if appt and payload.get("mark_completed") and appt.status in ("Pending", "Confirmed"):
        appt.status = "Completed"
        appt.sync_slot_lock()

    db.session.commit()
    return jsonify({
        "success": True,
        "message": "Medical record saved successfully.",
        "record": record.to_dict(),
    }), 201
