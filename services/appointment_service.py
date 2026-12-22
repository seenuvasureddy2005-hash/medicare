"""Appointment scheduling, slot availability, and status workflow logic."""

from datetime import date, datetime, time, timedelta
from typing import Optional

from sqlalchemy.exc import IntegrityError

from models import Appointment, Doctor, Patient, db, utcnow
from models.appointment import ACTIVE_LOCK_STATUSES, APPOINTMENT_STATUSES, make_slot_key

DAY_ABBR = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

# Valid status transitions per role
ALLOWED_TRANSITIONS = {
    "patient": {
        "Pending": {"Cancelled"},
        "Confirmed": {"Cancelled"},
    },
    "doctor": {
        "Pending": {"Confirmed", "Rejected", "Completed", "Cancelled"},
        "Confirmed": {"Completed", "Cancelled"},
    },
    "receptionist": {
        "Pending": {"Confirmed", "Rejected", "Cancelled"},
        "Confirmed": {"Completed", "Cancelled"},
    },
    "admin": {
        "Pending": {"Confirmed", "Rejected", "Completed", "Cancelled"},
        "Confirmed": {"Completed", "Cancelled", "Rejected"},
        "Completed": set(),
        "Cancelled": {"Pending"},
        "Rejected": {"Pending"},
    },
}


def generate_appointment_code() -> str:
    year = utcnow().year
    last = Appointment.query.order_by(Appointment.id.desc()).first()
    next_num = (last.id + 1) if last else 1
    code = f"APT-{year}-{next_num:05d}"
    while Appointment.query.filter_by(appointment_code=code).first():
        next_num += 1
        code = f"APT-{year}-{next_num:05d}"
    return code


def _parse_hhmm(value: str) -> Optional[time]:
    try:
        parts = value.strip().split(":")
        return time(hour=int(parts[0]), minute=int(parts[1]))
    except (ValueError, IndexError, AttributeError):
        return None


def get_doctor_slots_for_date(doctor: Doctor, target_date: date) -> dict:
    """Compute available and booked appointment time slots for a doctor on target_date."""
    if not doctor or not doctor.is_active or (doctor.user and not doctor.user.is_active):
        return {"available_day": False, "reason": "Doctor is currently unavailable.", "slots": []}

    today = date.today()
    if target_date < today:
        return {"available_day": False, "reason": "Cannot book appointments in the past.", "slots": []}

    day_name = DAY_ABBR[target_date.weekday()]
    working_days = [d.strip() for d in (doctor.available_days or "").split(",") if d.strip()]
    if day_name not in working_days:
        return {
            "available_day": False,
            "reason": f"Doctor does not consult on {day_name}. Available days: {', '.join(working_days)}.",
            "slots": [],
        }

    start_t = _parse_hhmm(doctor.start_time)
    end_t = _parse_hhmm(doctor.end_time)
    duration = int(doctor.slot_duration_minutes or 30)
    if not start_t or not end_t or duration <= 0:
        return {"available_day": False, "reason": "Doctor schedule is not properly configured.", "slots": []}

    booked_rows = (
        Appointment.query.filter(
            Appointment.doctor_id == doctor.id,
            Appointment.appointment_date == target_date,
            Appointment.status.in_(ACTIVE_LOCK_STATUSES),
        )
        .with_entities(Appointment.appointment_time)
        .all()
    )
    booked_times = {row[0] for row in booked_rows}

    now_time = datetime.now().time()
    slots = []
    cursor = datetime.combine(target_date, start_t)
    end_dt = datetime.combine(target_date, end_t)

    while cursor + timedelta(minutes=duration) <= end_dt:
        slot_str = cursor.strftime("%H:%M")
        is_past_today = target_date == today and cursor.time() <= now_time
        is_booked = slot_str in booked_times
        slots.append({
            "time": slot_str,
            "label": cursor.strftime("%I:%M %p").lstrip("0"),
            "available": (not is_booked) and (not is_past_today),
            "status": "booked" if is_booked else ("past" if is_past_today else "available"),
        })
        cursor += timedelta(minutes=duration)

    return {"available_day": True, "day": day_name, "date": target_date.isoformat(), "slots": slots}


def create_appointment(
    patient_id: int,
    doctor_id: int,
    appointment_date: date,
    appointment_time: str,
    reason: str = "",
    booked_by_user_id: Optional[int] = None,
    initial_status: str = "Pending",
    staff_notes: str = "",
):
    """Validate and atomically book an appointment while preventing double booking.

    Returns (appointment, error_message, status_code).
    """
    if initial_status not in ("Pending", "Confirmed"):
        return None, "Invalid initial appointment status.", 400

    patient = db.session.get(Patient, patient_id)
    if not patient or (patient.user and not patient.user.is_active):
        return None, "Selected patient was not found or is inactive.", 404

    doctor = db.session.get(Doctor, doctor_id)
    if not doctor or not doctor.is_active or (doctor.user and not doctor.user.is_active):
        return None, "Selected doctor was not found or is unavailable.", 404

    if appointment_date < date.today():
        return None, "Appointment date cannot be in the past.", 400

    if appointment_date > date.today() + timedelta(days=90):
        return None, "Appointments can only be booked up to 90 days in advance.", 400

    clean_time = (appointment_time or "").strip()
    slot_info = get_doctor_slots_for_date(doctor, appointment_date)
    if not slot_info.get("available_day"):
        return None, slot_info.get("reason", "Doctor is not available on this date."), 400

    matching_slot = next((s for s in slot_info["slots"] if s["time"] == clean_time), None)
    if not matching_slot:
        return None, f"Time slot {clean_time} is outside the doctor's consultation hours.", 400
    if matching_slot["status"] == "past":
        return None, "Cannot book a time slot that has already passed today.", 400
    if matching_slot["status"] == "booked":
        return None, "This time slot has already been booked. Please select another slot.", 409

    # Additional transactional guard
    slot_key = make_slot_key(doctor.id, appointment_date.isoformat(), clean_time)
    existing = Appointment.query.filter_by(active_slot_key=slot_key).first()
    if existing:
        return None, "This time slot has already been booked. Please select another slot.", 409

    appointment = Appointment(
        appointment_code=generate_appointment_code(),
        patient_id=patient.id,
        doctor_id=doctor.id,
        department_id=doctor.department_id,
        appointment_date=appointment_date,
        appointment_time=clean_time,
        status=initial_status,
        active_slot_key=slot_key,
        reason=(reason or "").strip() or None,
        staff_notes=(staff_notes or "").strip() or None,
        booked_by_user_id=booked_by_user_id,
    )

    try:
        db.session.add(appointment)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return None, "This time slot was just booked by someone else. Please pick another time.", 409

    return appointment, None, 201


def transition_appointment_status(
    appointment: Appointment,
    new_status: str,
    actor_role: str,
    staff_notes: Optional[str] = None,
):
    """Apply a role-validated status change and synchronize slot lock.

    Returns (appointment, error_message, status_code).
    """
    if new_status not in APPOINTMENT_STATUSES:
        return None, f"Invalid status '{new_status}'.", 400

    if appointment.status == new_status:
        if staff_notes is not None:
            appointment.staff_notes = staff_notes.strip() or None
            db.session.commit()
        return appointment, None, 200

    role_rules = ALLOWED_TRANSITIONS.get(actor_role, {})
    allowed_next = role_rules.get(appointment.status, set())
    if new_status not in allowed_next:
        return (
            None,
            f"Cannot change appointment status from '{appointment.status}' to '{new_status}'.",
            400,
        )

    # If re-activating a cancelled/rejected appointment (admin only), verify slot is still free
    if new_status in ACTIVE_LOCK_STATUSES and appointment.status not in ACTIVE_LOCK_STATUSES:
        slot_key = make_slot_key(
            appointment.doctor_id, appointment.appointment_date.isoformat(), appointment.appointment_time
        )
        conflict = Appointment.query.filter(
            Appointment.active_slot_key == slot_key, Appointment.id != appointment.id
        ).first()
        if conflict:
            return None, "Cannot restore appointment because this time slot is now booked.", 409

    appointment.status = new_status
    appointment.sync_slot_lock()
    if staff_notes is not None:
        appointment.staff_notes = staff_notes.strip() or None

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return None, "Slot conflict occurred while updating appointment.", 409

    return appointment, None, 200
