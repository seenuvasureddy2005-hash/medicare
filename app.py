"""MediCare – Smart Hospital Management System Flask application entry point."""

import os
from flask import Flask, jsonify, render_template, request
from flask_wtf.csrf import CSRFError
from werkzeug.middleware.proxy_fix import ProxyFix

from config import CONFIG_MAP, DEFAULT_SECRET_KEY, get_engine_options, resolve_database_uri
from models import User, csrf, db, login_manager, migrate


def create_app(config_name: str | None = None) -> Flask:
    """Application factory creating a configured Flask instance."""
    env = (config_name or os.getenv("FLASK_ENV") or "development").lower()
    if env not in CONFIG_MAP:
        env = "development"
    app = Flask(__name__)
    app.config.from_object(CONFIG_MAP[env])

    # Resolve dynamic environment-dependent settings at app creation time
    if env != "testing":
        app.config["SECRET_KEY"] = os.getenv("SECRET_KEY") or DEFAULT_SECRET_KEY
    db_uri = resolve_database_uri(env)
    app.config["SQLALCHEMY_DATABASE_URI"] = db_uri
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = get_engine_options(db_uri)

    if env == "production":
        secure_cookie_env = os.getenv("SESSION_COOKIE_SECURE")
        if secure_cookie_env is not None:
            is_secure = secure_cookie_env.strip().lower() == "true"
            app.config["SESSION_COOKIE_SECURE"] = is_secure
            app.config["REMEMBER_COOKIE_SECURE"] = is_secure
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)
        if app.config["SECRET_KEY"] == DEFAULT_SECRET_KEY:
            app.logger.warning(
                "SECRET_KEY is using the development fallback. Set a strong random SECRET_KEY environment variable."
            )

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)

    login_manager.login_view = "auth.login_page"
    login_manager.login_message_category = "warning"

    @login_manager.user_loader
    def load_user(user_id: str):
        try:
            return db.session.get(User, int(user_id))
        except (TypeError, ValueError):
            return None

    @login_manager.unauthorized_handler
    def handle_unauthorized():
        if request.path.startswith("/api/"):
            return jsonify({"success": False, "error": "Session expired or authentication required. Please log in."}), 401
        from flask import redirect, url_for
        return redirect(url_for("auth.login_page", next=request.path))

    # Register Blueprints
    from routes.public import public_bp
    from routes.auth import auth_bp
    from routes.admin import admin_bp
    from routes.doctor import doctor_bp
    from routes.patient import patient_bp
    from routes.receptionist import receptionist_bp
    from routes.appointments import appointments_bp
    from routes.prescriptions import prescriptions_bp
    from routes.billing import billing_bp

    for bp in (
        public_bp,
        auth_bp,
        admin_bp,
        doctor_bp,
        patient_bp,
        receptionist_bp,
        appointments_bp,
        prescriptions_bp,
        billing_bp,
    ):
        app.register_blueprint(bp)

    # Error handlers
    @app.errorhandler(CSRFError)
    def handle_csrf_error(err):
        if request.path.startswith("/api/"):
            return jsonify({"success": False, "error": "Security token expired. Please refresh and try again."}), 400
        return render_template("errors/403.html", message="Security token (CSRF) expired. Please go back and retry."), 400

    @app.errorhandler(403)
    def forbidden(err):
        if request.path.startswith("/api/"):
            return jsonify({"success": False, "error": "Access denied."}), 403
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(err):
        if request.path.startswith("/api/"):
            return jsonify({"success": False, "error": "Requested resource was not found."}), 404
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def internal_error(err):
        db.session.rollback()
        if request.path.startswith("/api/"):
            return jsonify({"success": False, "error": "An unexpected server error occurred."}), 500
        return render_template("errors/500.html"), 500

    # Security headers
    @app.after_request
    def apply_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        if env == "production" and request.is_secure:
            response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
        return response

    # Health check endpoints
    @app.route("/api/health", methods=["GET"])
    def health():
        return jsonify({"success": True, "status": "ok", "app": "MediCare"})

    @app.route("/api/health/db", methods=["GET"])
    def health_db():
        from sqlalchemy import text
        try:
            db.session.execute(text("SELECT 1"))
            return jsonify({"success": True, "status": "ok", "database": "connected"})
        except Exception:
            app.logger.exception("Database health check failed")
            return jsonify({"success": False, "status": "error", "database": "disconnected"}), 503

    # CLI commands
    @app.cli.command("init-db")
    def cli_init_db():
        """Create database tables from SQLAlchemy models."""
        with app.app_context():
            db.create_all()
        print("Database tables initialized successfully.")

    @app.cli.command("seed-demo")
    def cli_seed_demo():
        """Seed fictional demo hospital data (idempotent)."""
        from services.seed_service import seed_demo_data
        with app.app_context():
            db.create_all()
            result = seed_demo_data()
        print(result["message"])

    @app.cli.command("check-db")
    def cli_check_db():
        """Verify live database connectivity."""
        from sqlalchemy import text
        with app.app_context():
            db.session.execute(text("SELECT 1"))
            print(f"Database connection OK: {app.config['SQLALCHEMY_DATABASE_URI'].split('@')[-1]}")

    return app


app = create_app()


if __name__ == "__main__":
    host = os.getenv("FLASK_HOST", "0.0.0.0")
    port = int(os.getenv("PORT", os.getenv("FLASK_PORT", "5000")))
    app.run(host=host, port=port, debug=app.config.get("DEBUG", False))
