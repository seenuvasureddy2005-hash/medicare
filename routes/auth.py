"""Authentication routes (login, register, logout, session info)."""

from flask import Blueprint, jsonify, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, login_user, logout_user

from services.auth_service import (
    authenticate_user,
    get_role_dashboard_url,
    register_patient_account,
    safe_redirect_target,
)

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET"])
def login_page():
    if current_user.is_authenticated:
        return redirect(get_role_dashboard_url(current_user.role))
    return render_template("login.html", next_url=request.args.get("next", ""))


@auth_bp.route("/register", methods=["GET"])
def register_page():
    if current_user.is_authenticated:
        return redirect(get_role_dashboard_url(current_user.role))
    return render_template("register.html")


@auth_bp.route("/logout", methods=["GET", "POST"])
def logout_route():
    logout_user()
    session.clear()
    if request.path.startswith("/api/") or request.is_json:
        return jsonify({"success": True, "message": "Logged out successfully."})
    return redirect(url_for("public.index"))


@auth_bp.route("/api/auth/login", methods=["POST"])
def api_login():
    payload = request.get_json(silent=True) or request.form.to_dict()
    email = payload.get("email", "")
    password = payload.get("password", "")
    raw_remember = payload.get("remember", False)
    remember = (
        raw_remember.strip().lower() in ("true", "1", "on", "yes")
        if isinstance(raw_remember, str)
        else bool(raw_remember)
    )
    next_url = safe_redirect_target(payload.get("next"))

    user, err = authenticate_user(email, password)
    if err:
        return jsonify({"success": False, "error": err}), 401

    login_user(user, remember=remember)
    session.permanent = True

    redirect_url = get_role_dashboard_url(user.role)
    if next_url and next_url.startswith(f"/{user.role}"):
        redirect_url = next_url

    return jsonify({
        "success": True,
        "message": f"Welcome back, {user.full_name}!",
        "user": user.to_dict(include_profile_ids=True),
        "redirect_url": redirect_url,
    })


@auth_bp.route("/api/auth/register", methods=["POST"])
def api_register():
    payload = request.get_json(silent=True) or request.form.to_dict()
    patient, err = register_patient_account(payload)
    if err:
        return jsonify({"success": False, "error": err}), 400

    login_user(patient.user)
    session.permanent = True
    return jsonify({
        "success": True,
        "message": "Registration successful! Welcome to MediCare.",
        "user": patient.user.to_dict(include_profile_ids=True),
        "patient": patient.to_dict(),
        "redirect_url": get_role_dashboard_url("patient"),
    }), 201


@auth_bp.route("/api/auth/logout", methods=["POST"])
@login_required
def api_logout():
    logout_user()
    session.clear()
    return jsonify({"success": True, "message": "Signed out successfully.", "redirect_url": url_for("public.index")})


@auth_bp.route("/api/auth/me", methods=["GET"])
@login_required
def api_me():
    return jsonify({"success": True, "user": current_user.to_dict(include_profile_ids=True)})
