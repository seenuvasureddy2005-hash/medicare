"""WSGI entry point for Gunicorn, Render, Koyeb, PythonAnywhere, and other hosts."""

import logging
import os

os.environ.setdefault("FLASK_ENV", "production")

from sqlalchemy.exc import IntegrityError, OperationalError, ProgrammingError

from app import app
from models import User, db
from services.seed_service import seed_demo_data

logger = logging.getLogger("medicare.wsgi")


def _bootstrap_database() -> None:
    """Create missing tables and optionally seed demo data idempotently."""
    with app.app_context():
        try:
            db.create_all()
        except (OperationalError, ProgrammingError, IntegrityError):
            db.session.rollback()
            logger.exception("Database table initialization encountered an issue")
            return

        auto_seed = os.getenv("AUTO_SEED_DEMO", "true").strip().lower() in ("true", "1", "yes")
        if auto_seed:
            try:
                if User.query.count() == 0:
                    result = seed_demo_data()
                    logger.info("Startup demo seed result: %s", result.get("message"))
            except IntegrityError:
                # Safe when multiple Gunicorn workers start simultaneously
                db.session.rollback()
                logger.info("Demo seed already completed by another worker.")
            except Exception:
                db.session.rollback()
                logger.exception("Automatic demo data seeding failed")


_bootstrap_database()
