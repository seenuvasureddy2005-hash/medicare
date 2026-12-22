"""Admin panel pages and full management REST APIs."""

from datetime import date, timedelta
from decimal import Decimal, InvalidOperation

from flask import Blueprint, jsonify, render_template, request
from flask_login import current_user
from sqlalchemy import func, or_

from models import (
    Appointment,
    Bill,
    ContactMessage,
    Department,
    Doctor,
    Patient,
    Payment,
    Receptionist,
    User,
    db,
    utcnow,
)
from services.auth_service import (
    is_valid_email,
    parse_iso_date,
    register_patient_account,
    role_required,
    validate_password_strength,
)

admin_bp = Blueprint("admin", __name__)


# ---- Admin HTML Pages ----
@admin_bp.route("/admin")
@admin_bp.route("/admin/dashboard")
@role_required("admin")
def dashboard_page():
    return render_template("admin/dashboard.html", active_page="dashboard")


@admin_bp.route("/admin/doctors")
@role_required("admin")
def doctors_page():
    return render_template("admin/doctors.html", active_page="doctors")


@admin_bp.route("/admin/patients")
@role_required("admin")
def patients_page():
    return render_template("admin/patients.html", active_page="patients")


@admin_bp.route("/admin/departments")
@role_required("admin")
def departments_page():
    return render_template("admin/departments.html", active_page="departments")


@admin_bp.route("/admin/receptionists")
@role_required("admin")
def receptionists_page():
    return render_template("admin/receptionists.html", active_page="receptionists")


@admin_bp.route("/admin/appointments")
@role_required("admin")
def appointments_page():
    return render_template("admin/appointments.html", active_page="appointments")


@admin_bp.route("/admin/billing")
@role_required("admin")
def billing_page():
    return render_template("admin/billing.html", active_page="billing")


@admin_bp.route("/admin/reports")
@role_required("admin")
def reports_page():
    return render_template("admin/reports.html", active_page="reports")


@admin_bp.route("/admin/users")
@role_required("admin")
def users_page():
    return render_template("admin/users.html", active_page="users")


# ---- Dashboard Statistics & Reports ----
@admin_bp.route("/api/admin/stats", methods=["GET"])
@role_required("admin")
def api_admin_stats():
    today = date.today()
    total_patients = Patient.query.count()
    total_doctors = Doctor.query.filter_by(is_active=True).count()
    total_departments = Department.query.filter_by(is_active=True).count()
    total_receptionists = Receptionist.query.filter_by(is_active=True).count()
    total_appointments = Appointment.query.count()
    today_appointments = Appointment.query.filter_by(appointment_date=today).count()
    pending_appointments = Appointment.query.filter_by(status="Pending").count()

    total_billed = db.session.query(func.coalesce(func.sum(Bill.total_amount), 0)).filter(Bill.status != "Cancelled").scalar() or 0
    total_collected = db.session.query(func.coalesce(func.sum(Payment.amount), 0)).filter(Payment.payment_status == "Completed").scalar() or 0
    pending_revenue = max(0.0, float(total_billed) - float(total_collected))

    status_rows = db.session.query(Appointment.status, func.count(Appointment.id)).group_by(Appointment.status).all()
    status_counts = {s: c for s, c in status_rows}

    recent_appointments = Appointment.query.order_by(Appointment.created_at.desc()).limit(6).all()
    unread_messages = ContactMessage.query.filter_by(is_read=False).count()

    return jsonify({
        "success": True,
        "stats": {
            "total_patients": total_patients,
            "total_doctors": total_doctors,
            "total_departments": total_departments,
            "total_receptionists": total_receptionists,
            "total_appointments": total_appointments,
            "today_appointments": today_appointments,
            "pending_appointments": pending_appointments,
            "total_billed": float(total_billed),
            "total_collected": float(total_collected),
            "pending_revenue": float(pending_revenue),
            "unread_messages": unread_messages,
            "status_counts": status_counts,
        },
        "recent_appointments": [a.to_dict() for a in recent_appointments],
    })


@admin_bp.route("/api/admin/reports", methods=["GET"])
@role_required("admin")
def api_admin_reports():
    dept_stats = (
        db.session.query(
            Department.name,
            func.count(Appointment.id).label("appointment_count"),
        )
        .outerjoin(Appointment, Appointment.department_id == Department.id)
        .group_by(Department.id, Department.name)
        .order_by(func.count(Appointment.id).desc())
        .all()
    )
    payment_stats = (
        db.session.query(
            Payment.payment_method,
            func.count(Payment.id).label("tx_count"),
            func.coalesce(func.sum(Payment.amount), 0).label("total"),
        )
        .filter(Payment.payment_status == "Completed")
        .group_by(Payment.payment_method)
        .all()
    )
    bill_status_stats = (
        db.session.query(
            Bill.status,
            func.count(Bill.id).label("count"),
            func.coalesce(func.sum(Bill.total_amount), 0).label("total"),
        )
        .group_by(Bill.status)
        .all()
    )
    # Last 7 days appointment volume
    today = date.today()
    daily_volume = []
    for delta in range(6, -1, -1):
        d = today - timedelta(days=delta)
        count = Appointment.query.filter_by(appointment_date=d).count()
        daily_volume.append({"date": d.isoformat(), "label": d.strftime("%d %b"), "count": count})

    messages = ContactMessage.query.order_by(ContactMessage.created_at.desc()).limit(20).all()

    return jsonify({
        "success": True,
        "by_department": [{"department": n, "appointments": c} for n, c in dept_stats],
        "by_payment_method": [{"method": m, "count": c, "total": float(t)} for m, c, t in payment_stats],
        "by_bill_status": [{"status": s, "count": c, "total": float(t)} for s, c, t in bill_status_stats],
        "daily_appointments": daily_volume,
        "contact_messages": [m.to_dict() for m in messages],
    })


@admin_bp.route("/api/admin/messages/<int:msg_id>/read", methods=["PATCH"])
@role_required("admin")
def api_mark_message_read(msg_id: int):
    msg = db.session.get(ContactMessage, msg_id)
    if not msg:
        return jsonify({"success": False, "error": "Message not found."}), 404
    msg.is_read = True
    db.session.commit()
    return jsonify({"success": True, "message": "Marked as read."})


# ---- Department Management ----
@admin_bp.route("/api/admin/departments", methods=["GET"])
@role_required("admin")
def api_admin_list_departments():
    search = (request.args.get("search") or "").strip()
    query = Department.query
    if search:
        like = f"%{search}%"
        query = query.filter(or_(Department.name.ilike(like), Department.code.ilike(like)))
    depts = query.order_by(Department.name.asc()).all()
    return jsonify({"success": True, "items": [d.to_dict(include_counts=True) for d in depts]})


@admin_bp.route("/api/admin/departments", methods=["POST"])
@role_required("admin")
def api_admin_create_department():
    payload = request.get_json(silent=True) or {}
    name = (payload.get("name") or "").strip()
    code = (payload.get("code") or "").strip().upper()
    if len(name) < 2 or len(code) < 2:
        return jsonify({"success": False, "error": "Department name and code are required."}), 400
    if Department.query.filter(or_(Department.name == name, Department.code == code)).first():
        return jsonify({"success": False, "error": "A department with this name or code already exists."}), 409

    dept = Department(
        name=name,
        code=code,
        description=(payload.get("description") or "").strip() or None,
        floor_location=(payload.get("floor_location") or "").strip() or None,
        icon_name=(payload.get("icon_name") or "stethoscope").strip(),
        is_active=True,
    )
    db.session.add(dept)
    db.session.commit()
    return jsonify({"success": True, "message": "Department created.", "department": dept.to_dict(include_counts=True)}), 201


@admin_bp.route("/api/admin/departments/<int:dept_id>", methods=["PUT", "PATCH"])
@role_required("admin")
def api_admin_update_department(dept_id: int):
    dept = db.session.get(Department, dept_id)
    if not dept:
        return jsonify({"success": False, "error": "Department not found."}), 404
    payload = request.get_json(silent=True) or {}

    if "name" in payload:
        name = (payload["name"] or "").strip()
        if not name:
            return jsonify({"success": False, "error": "Department name cannot be empty."}), 400
        exists = Department.query.filter(Department.name == name, Department.id != dept.id).first()
        if exists:
            return jsonify({"success": False, "error": "Another department already uses this name."}), 409
        dept.name = name
    if "code" in payload:
        code = (payload["code"] or "").strip().upper()
        if not code:
            return jsonify({"success": False, "error": "Department code cannot be empty."}), 400
        exists = Department.query.filter(Department.code == code, Department.id != dept.id).first()
        if exists:
            return jsonify({"success": False, "error": "Another department already uses this code."}), 409
        dept.code = code
    if "description" in payload:
        dept.description = (payload["description"] or "").strip() or None
    if "floor_location" in payload:
        dept.floor_location = (payload["floor_location"] or "").strip() or None
    if "icon_name" in payload:
        dept.icon_name = (payload["icon_name"] or "stethoscope").strip()
    if "is_active" in payload:
        dept.is_active = bool(payload["is_active"])

    db.session.commit()
    return jsonify({"success": True, "message": "Department updated.", "department": dept.to_dict(include_counts=True)})


# ---- Doctor Management ----
@admin_bp.route("/api/admin/doctors", methods=["GET"])
@role_required("admin")
def api_admin_list_doctors():
    search = (request.args.get("search") or "").strip()
    dept_id = request.args.get("department_id", type=int)
    page = max(1, request.args.get("page", 1, type=int))
    per_page = min(100, max(1, request.args.get("per_page", 12, type=int)))

    query = Doctor.query.join(User, Doctor.user_id == User.id).join(Department, Doctor.department_id == Department.id)
    if dept_id:
        query = query.filter(Doctor.department_id == dept_id)
    if search:
        like = f"%{search}%"
        query = query.filter(
            or_(
                User.full_name.ilike(like),
                User.email.ilike(like),
                Doctor.specialization.ilike(like),
                Doctor.license_number.ilike(like),
                Department.name.ilike(like),
            )
        )
    pagination = query.order_by(Doctor.id.desc()).paginate(page=page, per_page=per_page, error_out=False)
    return jsonify({
        "success": True,
        "items": [d.to_dict(include_private=True) for d in pagination.items],
        "total": pagination.total,
        "page": pagination.page,
        "pages": pagination.pages,
    })


def _parse_int(value, default=None):
    if value is None or value == "":
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


@admin_bp.route("/api/admin/doctors", methods=["POST"])
@role_required("admin")
def api_admin_create_doctor():
    payload = request.get_json(silent=True) or {}
    full_name = (payload.get("full_name") or "").strip()
    email = (payload.get("email") or "").strip().lower()
    password = payload.get("password") or "Doctor@123"
    phone = (payload.get("phone") or "").strip()
    dept_id = _parse_int(payload.get("department_id"))
    license_number = (payload.get("license_number") or "").strip().upper()
    specialization = (payload.get("specialization") or "").strip()
    qualification = (payload.get("qualification") or "").strip()

    if len(full_name) < 2 or not is_valid_email(email):
        return jsonify({"success": False, "error": "Valid full name and email are required."}), 400
    pw_err = validate_password_strength(password)
    if pw_err:
        return jsonify({"success": False, "error": pw_err}), 400
    if not dept_id or not db.session.get(Department, dept_id):
        return jsonify({"success": False, "error": "Valid department is required."}), 400
    if not license_number or not specialization or not qualification:
        return jsonify({"success": False, "error": "License number, specialization, and qualification are required."}), 400
    if User.query.filter_by(email=email).first():
        return jsonify({"success": False, "error": "An account with this email already exists."}), 409
    if Doctor.query.filter_by(license_number=license_number).first():
        return jsonify({"success": False, "error": "A doctor with this license number already exists."}), 409

    try:
        fee = Decimal(str(payload.get("consultation_fee", "500.00"))).quantize(Decimal("0.01"))
        if fee < 0:
            raise InvalidOperation
    except (InvalidOperation, ValueError):
        return jsonify({"success": False, "error": "Consultation fee must be a valid non-negative number."}), 400

    exp_years = _parse_int(payload.get("experience_years"), 0)
    slot_duration = _parse_int(payload.get("slot_duration_minutes"), 30)
    if exp_years is None or slot_duration is None:
        return jsonify({"success": False, "error": "Experience years and slot duration must be valid integers."}), 400

    user = User(email=email, role="doctor", full_name=full_name, phone=phone or None, is_active=True)
    user.set_password(password)
    db.session.add(user)
    db.session.flush()

    doc = Doctor(
        user_id=user.id,
        department_id=dept_id,
        license_number=license_number,
        specialization=specialization,
        qualification=qualification,
        experience_years=max(0, exp_years),
        consultation_fee=fee,
        available_days=(payload.get("available_days") or "Mon,Tue,Wed,Thu,Fri").strip(),
        start_time=(payload.get("start_time") or "09:00").strip(),
        end_time=(payload.get("end_time") or "17:00").strip(),
        slot_duration_minutes=max(10, slot_duration),
        room_number=(payload.get("room_number") or "").strip() or None,
        bio=(payload.get("bio") or "").strip() or None,
        is_active=True,
    )
    db.session.add(doc)
    db.session.commit()
    return jsonify({"success": True, "message": "Doctor added successfully.", "doctor": doc.to_dict(include_private=True)}), 201


@admin_bp.route("/api/admin/doctors/<int:doctor_id>", methods=["PUT", "PATCH"])
@role_required("admin")
def api_admin_update_doctor(doctor_id: int):
    doc = db.session.get(Doctor, doctor_id)
    if not doc:
        return jsonify({"success": False, "error": "Doctor not found."}), 404
    payload = request.get_json(silent=True) or {}

    if "full_name" in payload and (payload["full_name"] or "").strip():
        doc.user.full_name = payload["full_name"].strip()
    if "phone" in payload:
        doc.user.phone = (payload["phone"] or "").strip() or None
    if "department_id" in payload and payload["department_id"]:
        parsed_dept = _parse_int(payload["department_id"])
        dept = db.session.get(Department, parsed_dept) if parsed_dept else None
        if not dept:
            return jsonify({"success": False, "error": "Department not found."}), 404
        doc.department_id = dept.id
    if "specialization" in payload:
        doc.specialization = (payload["specialization"] or "").strip()
    if "qualification" in payload:
        doc.qualification = (payload["qualification"] or "").strip()
    if "experience_years" in payload:
        exp_val = _parse_int(payload["experience_years"], 0)
        if exp_val is None:
            return jsonify({"success": False, "error": "Invalid experience years."}), 400
        doc.experience_years = max(0, exp_val)
    if "consultation_fee" in payload:
        try:
            fee_val = Decimal(str(payload["consultation_fee"])).quantize(Decimal("0.01"))
            if fee_val < 0:
                raise InvalidOperation
            doc.consultation_fee = fee_val
        except (InvalidOperation, ValueError):
            return jsonify({"success": False, "error": "Consultation fee must be a valid non-negative number."}), 400
    if "available_days" in payload:
        doc.available_days = (payload["available_days"] or "Mon,Tue,Wed,Thu,Fri").strip()
    if "start_time" in payload:
        doc.start_time = (payload["start_time"] or "09:00").strip()
    if "end_time" in payload:
        doc.end_time = (payload["end_time"] or "17:00").strip()
    if "slot_duration_minutes" in payload:
        dur_val = _parse_int(payload["slot_duration_minutes"], 30)
        if dur_val is None:
            return jsonify({"success": False, "error": "Invalid slot duration."}), 400
        doc.slot_duration_minutes = max(10, dur_val)
    if "room_number" in payload:
        doc.room_number = (payload["room_number"] or "").strip() or None
    if "bio" in payload:
        doc.bio = (payload["bio"] or "").strip() or None
    if "is_active" in payload:
        active = bool(payload["is_active"])
        doc.is_active = active
        doc.user.is_active = active

    db.session.commit()
    return jsonify({"success": True, "message": "Doctor updated successfully.", "doctor": doc.to_dict(include_private=True)})


@admin_bp.route("/api/admin/doctors/<int:doctor_id>", methods=["DELETE"])
@role_required("admin")
def api_admin_deactivate_doctor(doctor_id: int):
    doc = db.session.get(Doctor, doctor_id)
    if not doc:
        return jsonify({"success": False, "error": "Doctor not found."}), 404
    doc.is_active = False
    doc.user.is_active = False
    db.session.commit()
    return jsonify({"success": True, "message": "Doctor deactivated successfully."})


# ---- Patient Management ----
@admin_bp.route("/api/admin/patients", methods=["GET"])
@role_required("admin")
def api_admin_list_patients():
    search = (request.args.get("search") or "").strip()
    page = max(1, request.args.get("page", 1, type=int))
    per_page = min(100, max(1, request.args.get("per_page", 12, type=int)))

    query = Patient.query.join(User, Patient.user_id == User.id)
    if search:
        like = f"%{search}%"
        query = query.filter(
            or_(
                User.full_name.ilike(like),
                User.email.ilike(like),
                User.phone.ilike(like),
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


@admin_bp.route("/api/admin/patients", methods=["POST"])
@role_required("admin")
def api_admin_create_patient():
    payload = request.get_json(silent=True) or {}
    if not payload.get("password"):
        payload["password"] = "Patient@123"
    patient, err = register_patient_account(payload)
    if err:
        return jsonify({"success": False, "error": err}), 400
    return jsonify({"success": True, "message": "Patient registered successfully.", "patient": patient.to_dict()}), 201


@admin_bp.route("/api/admin/patients/<int:patient_id>", methods=["PUT", "PATCH"])
@role_required("admin")
def api_admin_update_patient(patient_id: int):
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
    if "allergies" in payload:
        patient.allergies = (payload["allergies"] or "").strip() or None
    if "chronic_conditions" in payload:
        patient.chronic_conditions = (payload["chronic_conditions"] or "").strip() or None
    if "emergency_contact_name" in payload:
        patient.emergency_contact_name = (payload["emergency_contact_name"] or "").strip() or None
    if "emergency_contact_phone" in payload:
        patient.emergency_contact_phone = (payload["emergency_contact_phone"] or "").strip() or None
    if "date_of_birth" in payload:
        patient.date_of_birth = parse_iso_date(payload["date_of_birth"])
    if "is_active" in payload:
        patient.user.is_active = bool(payload["is_active"])
    db.session.commit()
    return jsonify({"success": True, "message": "Patient updated successfully.", "patient": patient.to_dict()})


# ---- Receptionist Management ----
@admin_bp.route("/api/admin/receptionists", methods=["GET"])
@role_required("admin")
def api_admin_list_receptionists():
    items = Receptionist.query.join(User, Receptionist.user_id == User.id).order_by(Receptionist.id.desc()).all()
    return jsonify({"success": True, "items": [r.to_dict() for r in items]})


@admin_bp.route("/api/admin/receptionists", methods=["POST"])
@role_required("admin")
def api_admin_create_receptionist():
    payload = request.get_json(silent=True) or {}
    full_name = (payload.get("full_name") or "").strip()
    email = (payload.get("email") or "").strip().lower()
    password = payload.get("password") or "Staff@123"
    if len(full_name) < 2 or not is_valid_email(email):
        return jsonify({"success": False, "error": "Valid name and email are required."}), 400
    pw_err = validate_password_strength(password)
    if pw_err:
        return jsonify({"success": False, "error": pw_err}), 400
    if User.query.filter_by(email=email).first():
        return jsonify({"success": False, "error": "Email already exists."}), 409

    raw_emp_code = (payload.get("employee_code") or "").strip().upper()
    if raw_emp_code:
        if Receptionist.query.filter_by(employee_code=raw_emp_code).first():
            return jsonify({"success": False, "error": "Employee code already exists."}), 409
        emp_code = raw_emp_code
    else:
        last = Receptionist.query.order_by(Receptionist.id.desc()).first()
        next_num = (last.id + 1) if last else 1
        emp_code = f"EMP-REC-{next_num:03d}"
        while Receptionist.query.filter_by(employee_code=emp_code).first():
            next_num += 1
            emp_code = f"EMP-REC-{next_num:03d}"

    user = User(email=email, role="receptionist", full_name=full_name, phone=(payload.get("phone") or "").strip() or None, is_active=True)
    user.set_password(password)
    db.session.add(user)
    db.session.flush()

    rec = Receptionist(
        user_id=user.id,
        employee_code=emp_code,
        shift=(payload.get("shift") or "Morning (8 AM – 4 PM)").strip(),
        desk_location=(payload.get("desk_location") or "Main Reception").strip(),
        hire_date=parse_iso_date(payload.get("hire_date")) or date.today(),
        is_active=True,
    )
    db.session.add(rec)
    db.session.commit()
    return jsonify({"success": True, "message": "Receptionist added.", "receptionist": rec.to_dict()}), 201


@admin_bp.route("/api/admin/receptionists/<int:rec_id>", methods=["PUT", "PATCH"])
@role_required("admin")
def api_admin_update_receptionist(rec_id: int):
    rec = db.session.get(Receptionist, rec_id)
    if not rec:
        return jsonify({"success": False, "error": "Receptionist not found."}), 404
    payload = request.get_json(silent=True) or {}
    if "full_name" in payload and (payload["full_name"] or "").strip():
        rec.user.full_name = payload["full_name"].strip()
    if "phone" in payload:
        rec.user.phone = (payload["phone"] or "").strip() or None
    if "shift" in payload:
        rec.shift = (payload["shift"] or "Morning").strip()
    if "desk_location" in payload:
        rec.desk_location = (payload["desk_location"] or "").strip() or None
    if "is_active" in payload:
        active = bool(payload["is_active"])
        rec.is_active = active
        rec.user.is_active = active
    db.session.commit()
    return jsonify({"success": True, "message": "Receptionist updated.", "receptionist": rec.to_dict()})


# ---- User Account Management ----
@admin_bp.route("/api/admin/users", methods=["GET"])
@role_required("admin")
def api_admin_list_users():
    role = (request.args.get("role") or "").strip()
    search = (request.args.get("search") or "").strip()
    page = max(1, request.args.get("page", 1, type=int))
    per_page = min(100, max(1, request.args.get("per_page", 15, type=int)))

    query = User.query
    if role:
        query = query.filter_by(role=role)
    if search:
        like = f"%{search}%"
        query = query.filter(or_(User.full_name.ilike(like), User.email.ilike(like), User.phone.ilike(like)))
    pagination = query.order_by(User.id.desc()).paginate(page=page, per_page=per_page, error_out=False)
    return jsonify({
        "success": True,
        "items": [u.to_dict() for u in pagination.items],
        "total": pagination.total,
        "page": pagination.page,
        "pages": pagination.pages,
    })


@admin_bp.route("/api/admin/users/<int:user_id>/toggle-active", methods=["PATCH"])
@role_required("admin")
def api_admin_toggle_user(user_id: int):
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({"success": False, "error": "User not found."}), 404
    if user.id == current_user.id:
        return jsonify({"success": False, "error": "You cannot deactivate your own admin account."}), 400
    user.is_active = not user.is_active
    if user.doctor_profile:
        user.doctor_profile.is_active = user.is_active
    if user.receptionist_profile:
        user.receptionist_profile.is_active = user.is_active
    db.session.commit()
    return jsonify({
        "success": True,
        "message": f"User {'activated' if user.is_active else 'deactivated'}.",
        "user": user.to_dict(),
    })
