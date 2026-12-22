"""Billing and payment REST APIs."""

from flask import Blueprint, jsonify, request
from flask_login import current_user, login_required
from sqlalchemy import or_

from models import Bill, Patient, Payment, User, db
from services.auth_service import role_required
from services.billing_service import create_bill, record_payment

billing_bp = Blueprint("billing", __name__)


@billing_bp.route("/api/bills", methods=["GET"])
@login_required
def api_list_bills():
    status = (request.args.get("status") or "").strip()
    search = (request.args.get("search") or "").strip()
    page = max(1, request.args.get("page", 1, type=int))
    per_page = min(100, max(1, request.args.get("per_page", 15, type=int)))

    query = Bill.query
    if current_user.role == "patient":
        if not current_user.patient_profile:
            return jsonify({"success": True, "items": [], "total": 0, "page": page, "pages": 0})
        query = query.filter(Bill.patient_id == current_user.patient_profile.id)
    elif current_user.role not in ("admin", "receptionist"):
        return jsonify({"success": False, "error": "Forbidden."}), 403

    if status:
        query = query.filter(Bill.status == status)
    if search:
        like = f"%{search}%"
        query = (
            query.join(Patient, Bill.patient_id == Patient.id)
            .join(User, Patient.user_id == User.id)
            .filter(or_(Bill.bill_number.ilike(like), User.full_name.ilike(like), Patient.patient_code.ilike(like)))
        )

    pagination = query.order_by(Bill.issued_date.desc(), Bill.id.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    return jsonify({
        "success": True,
        "items": [b.to_dict() for b in pagination.items],
        "total": pagination.total,
        "page": pagination.page,
        "per_page": pagination.per_page,
        "pages": pagination.pages,
    })


@billing_bp.route("/api/bills/<int:bill_id>", methods=["GET"])
@login_required
def api_get_bill(bill_id: int):
    bill = db.session.get(Bill, bill_id)
    if not bill:
        return jsonify({"success": False, "error": "Bill not found."}), 404

    if current_user.role == "patient":
        if not current_user.patient_profile or bill.patient_id != current_user.patient_profile.id:
            return jsonify({"success": False, "error": "Forbidden."}), 403
    elif current_user.role not in ("admin", "receptionist"):
        return jsonify({"success": False, "error": "Forbidden."}), 403

    return jsonify({"success": True, "bill": bill.to_dict()})


@billing_bp.route("/api/bills", methods=["POST"])
@role_required("admin", "receptionist")
def api_create_bill():
    payload = request.get_json(silent=True) or {}
    bill, err, code = create_bill(payload, generated_by_user_id=current_user.id)
    if err:
        return jsonify({"success": False, "error": err}), code
    return jsonify({
        "success": True,
        "message": f"Bill {bill.bill_number} generated successfully.",
        "bill": bill.to_dict(),
    }), 201


@billing_bp.route("/api/bills/<int:bill_id>/cancel", methods=["PATCH"])
@role_required("admin")
def api_cancel_bill(bill_id: int):
    bill = db.session.get(Bill, bill_id)
    if not bill:
        return jsonify({"success": False, "error": "Bill not found."}), 404
    if float(bill.paid_amount or 0) > 0:
        return jsonify({"success": False, "error": "Cannot cancel a bill that already has payments."}), 400
    bill.status = "Cancelled"
    db.session.commit()
    return jsonify({"success": True, "message": f"Bill {bill.bill_number} cancelled.", "bill": bill.to_dict()})


@billing_bp.route("/api/bills/<int:bill_id>/payments", methods=["POST"])
@role_required("admin", "receptionist")
def api_record_payment(bill_id: int):
    bill = db.session.get(Bill, bill_id)
    if not bill:
        return jsonify({"success": False, "error": "Bill not found."}), 404
    payload = request.get_json(silent=True) or {}
    payment, err, code = record_payment(bill, payload, recorded_by_user_id=current_user.id)
    if err:
        return jsonify({"success": False, "error": err}), code
    return jsonify({
        "success": True,
        "message": f"Payment {payment.receipt_number} recorded successfully.",
        "payment": payment.to_dict(),
        "bill": bill.to_dict(),
    }), 201


@billing_bp.route("/api/payments", methods=["GET"])
@login_required
def api_list_payments():
    query = Payment.query.join(Bill, Payment.bill_id == Bill.id)
    if current_user.role == "patient":
        if not current_user.patient_profile:
            return jsonify({"success": True, "items": []})
        query = query.filter(Bill.patient_id == current_user.patient_profile.id)
    elif current_user.role not in ("admin", "receptionist"):
        return jsonify({"success": False, "error": "Forbidden."}), 403

    payments = query.order_by(Payment.payment_date.desc(), Payment.id.desc()).limit(100).all()
    return jsonify({"success": True, "items": [p.to_dict() for p in payments]})
