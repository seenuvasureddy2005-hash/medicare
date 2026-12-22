"""Prescription and Medicine catalog REST APIs."""

from datetime import date
from flask import Blueprint, jsonify, request
from flask_login import current_user, login_required

from models import Appointment, Medicine, Patient, Prescription, PrescriptionItem, db, utcnow
from services.auth_service import doctor_can_access_patient, role_required

prescriptions_bp = Blueprint("prescriptions", __name__)


def _generate_rx_code() -> str:
    year = utcnow().year
    last = Prescription.query.order_by(Prescription.id.desc()).first()
    next_num = (last.id + 1) if last else 1
    code = f"RX-{year}-{next_num:04d}"
    while Prescription.query.filter_by(prescription_code=code).first():
        next_num += 1
        code = f"RX-{year}-{next_num:04d}"
    return code


@prescriptions_bp.route("/api/medicines", methods=["GET"])
@login_required
def api_list_medicines():
    search = (request.args.get("search") or "").strip()
    query = Medicine.query.filter_by(is_active=True)
    if search:
        query = query.filter(Medicine.name.ilike(f"%{search}%"))
    meds = query.order_by(Medicine.name.asc()).all()
    return jsonify({"success": True, "medicines": [m.to_dict() for m in meds]})


@prescriptions_bp.route("/api/prescriptions", methods=["GET"])
@login_required
def api_list_prescriptions():
    query = Prescription.query
    if current_user.role == "patient":
        if not current_user.patient_profile:
            return jsonify({"success": True, "items": []})
        query = query.filter_by(patient_id=current_user.patient_profile.id)
    elif current_user.role == "doctor":
        if not current_user.doctor_profile:
            return jsonify({"success": True, "items": []})
        query = query.filter_by(doctor_id=current_user.doctor_profile.id)
    elif current_user.role == "admin":
        pat_id = request.args.get("patient_id", type=int)
        if pat_id:
            query = query.filter_by(patient_id=pat_id)
    else:
        return jsonify({"success": False, "error": "Forbidden."}), 403

    items = query.order_by(Prescription.issued_date.desc(), Prescription.id.desc()).all()
    return jsonify({"success": True, "items": [rx.to_dict() for rx in items]})


@prescriptions_bp.route("/api/prescriptions/<int:rx_id>", methods=["GET"])
@login_required
def api_get_prescription(rx_id: int):
    rx = db.session.get(Prescription, rx_id)
    if not rx:
        return jsonify({"success": False, "error": "Prescription not found."}), 404

    if current_user.role == "patient":
        if not current_user.patient_profile or rx.patient_id != current_user.patient_profile.id:
            return jsonify({"success": False, "error": "Forbidden."}), 403
    elif current_user.role == "doctor":
        if not current_user.doctor_profile or not doctor_can_access_patient(current_user.doctor_profile.id, rx.patient_id):
            return jsonify({"success": False, "error": "Forbidden."}), 403
    elif current_user.role != "admin":
        return jsonify({"success": False, "error": "Forbidden."}), 403

    return jsonify({"success": True, "prescription": rx.to_dict()})


@prescriptions_bp.route("/api/prescriptions", methods=["POST"])
@role_required("doctor")
def api_create_prescription():
    doctor = current_user.doctor_profile
    if not doctor:
        return jsonify({"success": False, "error": "Doctor profile not found."}), 404

    payload = request.get_json(silent=True) or {}
    patient_id = payload.get("patient_id")
    appointment_id = payload.get("appointment_id") or None
    medical_record_id = payload.get("medical_record_id") or None
    instructions = (payload.get("instructions") or "").strip()
    items_payload = payload.get("items") or []

    if appointment_id:
        try:
            appointment_id = int(appointment_id)
        except (TypeError, ValueError):
            return jsonify({"success": False, "error": "Invalid appointment ID."}), 400
        appt = db.session.get(Appointment, appointment_id)
        if not appt or appt.doctor_id != doctor.id:
            return jsonify({"success": False, "error": "Authorized appointment not found."}), 404
        patient_id = appt.patient_id

    if not patient_id:
        return jsonify({"success": False, "error": "Patient is required."}), 400
    try:
        patient_id = int(patient_id)
    except (TypeError, ValueError):
        return jsonify({"success": False, "error": "Invalid patient ID."}), 400
    patient = db.session.get(Patient, patient_id)
    if not patient:
        return jsonify({"success": False, "error": "Patient not found."}), 404
    if not doctor_can_access_patient(doctor.id, patient.id):
        return jsonify({"success": False, "error": "You are not authorized to prescribe for this patient."}), 403

    if medical_record_id:
        try:
            medical_record_id = int(medical_record_id)
        except (TypeError, ValueError):
            return jsonify({"success": False, "error": "Invalid medical record ID."}), 400

    if not isinstance(items_payload, list) or len(items_payload) == 0:
        return jsonify({"success": False, "error": "Please add at least one prescribed medicine."}), 400

    rx = Prescription(
        prescription_code=_generate_rx_code(),
        patient_id=patient.id,
        doctor_id=doctor.id,
        appointment_id=appointment_id if appointment_id else None,
        medical_record_id=medical_record_id if medical_record_id else None,
        issued_date=date.today(),
        instructions=instructions or None,
    )
    for row in items_payload:
        med_name = (row.get("medicine_name") or "").strip()
        dosage = (row.get("dosage") or "").strip()
        frequency = (row.get("frequency") or "").strip()
        duration = (row.get("duration") or "").strip()
        if not med_name or not dosage or not duration:
            return jsonify({"success": False, "error": "Each medicine requires name, dosage, and duration."}), 400
        med_id = row.get("medicine_id") or None
        if med_id is not None:
            try:
                med_id = int(med_id)
            except (TypeError, ValueError):
                return jsonify({"success": False, "error": "Invalid medicine ID."}), 400
        rx.items.append(
            PrescriptionItem(
                medicine_id=med_id,
                medicine_name=med_name,
                dosage=dosage,
                frequency=frequency or "As directed",
                duration=duration,
                notes=(row.get("notes") or "").strip() or None,
            )
        )

    db.session.add(rx)
    db.session.commit()
    return jsonify({
        "success": True,
        "message": f"Prescription {rx.prescription_code} created successfully.",
        "prescription": rx.to_dict(),
    }), 201
