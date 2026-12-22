"""Shared secure appointment REST APIs (booking, slot availability, status updates)."""

from flask import Blueprint, jsonify, request
from flask_login import current_user, login_required
from sqlalchemy import or_

from models import Appointment, Doctor, Patient, User, db
from services.appointment_service import (
    create_appointment,
    get_doctor_slots_for_date,
    transition_appointment_status,
)
from services.auth_service import parse_iso_date

appointments_bp = Blueprint("appointments", __name__)


@appointments_bp.route("/api/appointments/slots", methods=["GET"])
def api_doctor_slots():
    """Return available and booked slots for a given doctor and date."""
    doctor_id = request.args.get("doctor_id", type=int)
    date_str = request.args.get("date", "")
    if not doctor_id:
        return jsonify({"success": False, "error": "doctor_id is required."}), 400
    target_date = parse_iso_date(date_str)
    if not target_date:
        return jsonify({"success": False, "error": "Valid date (YYYY-MM-DD) is required."}), 400

    doctor = db.session.get(Doctor, doctor_id)
    if not doctor:
        return jsonify({"success": False, "error": "Doctor not found."}), 404

    result = get_doctor_slots_for_date(doctor, target_date)
    return jsonify({"success": True, "doctor_id": doctor.id, **result})


@appointments_bp.route("/api/appointments", methods=["GET"])
@login_required
def api_list_appointments():
    """List appointments scoped strictly to the authenticated user's role."""
    status = (request.args.get("status") or "").strip()
    date_str = (request.args.get("date") or "").strip()
    search = (request.args.get("search") or "").strip()
    page = max(1, request.args.get("page", 1, type=int))
    per_page = min(100, max(1, request.args.get("per_page", 15, type=int)))

    query = Appointment.query

    if current_user.role == "patient":
        if not current_user.patient_profile:
            return jsonify({"success": True, "items": [], "total": 0, "page": page, "pages": 0})
        query = query.filter(Appointment.patient_id == current_user.patient_profile.id)
    elif current_user.role == "doctor":
        if not current_user.doctor_profile:
            return jsonify({"success": True, "items": [], "total": 0, "page": page, "pages": 0})
        query = query.filter(Appointment.doctor_id == current_user.doctor_profile.id)
    elif current_user.role in ("admin", "receptionist"):
        doc_id = request.args.get("doctor_id", type=int)
        pat_id = request.args.get("patient_id", type=int)
        if doc_id:
            query = query.filter(Appointment.doctor_id == doc_id)
        if pat_id:
            query = query.filter(Appointment.patient_id == pat_id)
    else:
        return jsonify({"success": False, "error": "Forbidden."}), 403

    if status:
        query = query.filter(Appointment.status == status)
    if date_str:
        parsed = parse_iso_date(date_str)
        if parsed:
            query = query.filter(Appointment.appointment_date == parsed)
    if search:
        like = f"%{search}%"
        pat_user = db.aliased(User)
        doc_user = db.aliased(User)
        query = (
            query.join(Patient, Appointment.patient_id == Patient.id)
            .join(pat_user, Patient.user_id == pat_user.id)
            .join(Doctor, Appointment.doctor_id == Doctor.id)
            .join(doc_user, Doctor.user_id == doc_user.id)
            .filter(
                or_(
                    Appointment.appointment_code.ilike(like),
                    pat_user.full_name.ilike(like),
                    doc_user.full_name.ilike(like),
                    Appointment.reason.ilike(like),
                )
            )
        )

    pagination = query.order_by(
        Appointment.appointment_date.desc(), Appointment.appointment_time.asc()
    ).paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        "success": True,
        "items": [a.to_dict() for a in pagination.items],
        "total": pagination.total,
        "page": pagination.page,
        "per_page": pagination.per_page,
        "pages": pagination.pages,
    })


@appointments_bp.route("/api/appointments/<int:appointment_id>", methods=["GET"])
@login_required
def api_get_appointment(appointment_id: int):
    appt = db.session.get(Appointment, appointment_id)
    if not appt:
        return jsonify({"success": False, "error": "Appointment not found."}), 404

    if current_user.role == "patient":
        if not current_user.patient_profile or appt.patient_id != current_user.patient_profile.id:
            return jsonify({"success": False, "error": "Forbidden."}), 403
    elif current_user.role == "doctor":
        if not current_user.doctor_profile or appt.doctor_id != current_user.doctor_profile.id:
            return jsonify({"success": False, "error": "Forbidden."}), 403

    return jsonify({"success": True, "appointment": appt.to_dict()})


@appointments_bp.route("/api/appointments", methods=["POST"])
@login_required
def api_create_appointment():
    if current_user.role not in ("patient", "receptionist", "admin"):
        return jsonify({"success": False, "error": "Only patients, receptionists, or admins can book appointments."}), 403

    payload = request.get_json(silent=True) or {}
    doctor_id = payload.get("doctor_id")
    appt_date = parse_iso_date(payload.get("appointment_date"))
    appt_time = (payload.get("appointment_time") or "").strip()
    reason = payload.get("reason", "")
    staff_notes = payload.get("staff_notes", "")

    if not doctor_id:
        return jsonify({"success": False, "error": "Please select a doctor."}), 400
    if not appt_date:
        return jsonify({"success": False, "error": "Please select a valid appointment date."}), 400
    if not appt_time:
        return jsonify({"success": False, "error": "Please select an available time slot."}), 400

    if current_user.role == "patient":
        if not current_user.patient_profile:
            return jsonify({"success": False, "error": "Patient profile not found."}), 404
        patient_id = current_user.patient_profile.id
        initial_status = "Pending"
    else:
        patient_id = payload.get("patient_id")
        if not patient_id:
            return jsonify({"success": False, "error": "Please select a patient."}), 400
        initial_status = payload.get("status", "Confirmed")
        if initial_status not in ("Pending", "Confirmed"):
            initial_status = "Confirmed"

    try:
        patient_id_int = int(patient_id)
        doctor_id_int = int(doctor_id)
    except (TypeError, ValueError):
        return jsonify({"success": False, "error": "Invalid patient or doctor ID."}), 400

    appt, err, code = create_appointment(
        patient_id=patient_id_int,
        doctor_id=doctor_id_int,
        appointment_date=appt_date,
        appointment_time=appt_time,
        reason=reason,
        booked_by_user_id=current_user.id,
        initial_status=initial_status,
        staff_notes=staff_notes if current_user.role != "patient" else "",
    )
    if err:
        return jsonify({"success": False, "error": err}), code

    return jsonify({
        "success": True,
        "message": f"Appointment {appt.appointment_code} booked successfully!",
        "appointment": appt.to_dict(),
    }), 201


@appointments_bp.route("/api/appointments/<int:appointment_id>/status", methods=["PATCH", "PUT"])
@login_required
def api_update_appointment_status(appointment_id: int):
    appt = db.session.get(Appointment, appointment_id)
    if not appt:
        return jsonify({"success": False, "error": "Appointment not found."}), 404

    if current_user.role == "patient":
        if not current_user.patient_profile or appt.patient_id != current_user.patient_profile.id:
            return jsonify({"success": False, "error": "You can only manage your own appointments."}), 403
    elif current_user.role == "doctor":
        if not current_user.doctor_profile or appt.doctor_id != current_user.doctor_profile.id:
            return jsonify({"success": False, "error": "You can only update your own appointments."}), 403
    elif current_user.role not in ("admin", "receptionist"):
        return jsonify({"success": False, "error": "Forbidden."}), 403

    payload = request.get_json(silent=True) or {}
    new_status = (payload.get("status") or "").strip()
    staff_notes = payload.get("staff_notes") if current_user.role != "patient" else None

    updated, err, code = transition_appointment_status(
        appt, new_status=new_status, actor_role=current_user.role, staff_notes=staff_notes
    )
    if err:
        return jsonify({"success": False, "error": err}), code

    return jsonify({
        "success": True,
        "message": f"Appointment status updated to {updated.status}.",
        "appointment": updated.to_dict(),
    })


@appointments_bp.route("/api/appointments/<int:appointment_id>", methods=["DELETE"])
@login_required
def api_cancel_appointment(appointment_id: int):
    """Cancel an appointment (soft status update preserving audit trail)."""
    appt = db.session.get(Appointment, appointment_id)
    if not appt:
        return jsonify({"success": False, "error": "Appointment not found."}), 404

    if current_user.role == "patient":
        if not current_user.patient_profile or appt.patient_id != current_user.patient_profile.id:
            return jsonify({"success": False, "error": "Forbidden."}), 403
    elif current_user.role == "doctor":
        if not current_user.doctor_profile or appt.doctor_id != current_user.doctor_profile.id:
            return jsonify({"success": False, "error": "Forbidden."}), 403
    elif current_user.role not in ("admin", "receptionist"):
        return jsonify({"success": False, "error": "Forbidden."}), 403

    updated, err, code = transition_appointment_status(appt, new_status="Cancelled", actor_role=current_user.role)
    if err:
        return jsonify({"success": False, "error": err}), code

    return jsonify({
        "success": True,
        "message": f"Appointment {updated.appointment_code} cancelled.",
        "appointment": updated.to_dict(),
    })
