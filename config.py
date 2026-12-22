"""Application configuration for MediCare – Smart Hospital Management System."""

from datetime import timedelta
import os
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

DEFAULT_SECRET_KEY = "dev-only-change-this-secret-key-before-production"


def normalize_database_url(url: str) -> str:
    """Normalize provider database URLs to SQLAlchemy 2.x driver schemes."""
    clean = (url or "").strip()
    if clean.startswith("postgres://"):
        return clean.replace("postgres://", "postgresql+psycopg://", 1)
    if clean.startswith("postgresql://"):
        return clean.replace("postgresql://", "postgresql+psycopg://", 1)
    if clean.startswith("mysql://"):
        return clean.replace("mysql://", "mysql+pymysql://", 1)
    return clean


def _build_mysql_uri() -> str:
    """Build a MySQL PyMySQL connection URI from individual environment variables."""
    user = os.getenv("MYSQL_USER", "medicare_user")
    password = os.getenv("MYSQL_PASSWORD", "")
    host = os.getenv("MYSQL_HOST", "127.0.0.1")
    port = os.getenv("MYSQL_PORT", "3306")
    db_name = os.getenv("MYSQL_DATABASE", "medicare_db")
    if password:
        return f"mysql+pymysql://{user}:{password}@{host}:{port}/{db_name}?charset=utf8mb4"
    return f"mysql+pymysql://{user}@{host}:{port}/{db_name}?charset=utf8mb4"


def resolve_database_uri(env: str) -> str:
    """Resolve the active SQLAlchemy database URI dynamically from env vars."""
    if env == "testing":
        test_url = os.getenv("TEST_DATABASE_URL", "").strip()
        return normalize_database_url(test_url) if test_url else "sqlite:///:memory:"

    raw_url = os.getenv("DATABASE_URL", "").strip()
    if raw_url:
        return normalize_database_url(raw_url)
    return _build_mysql_uri()


def get_engine_options(database_uri: str) -> dict:
    """Return safe SQLAlchemy engine options tailored to the database backend."""
    if database_uri.startswith("sqlite"):
        if ":memory:" in database_uri:
            return {}
        return {"connect_args": {"check_same_thread": False}}
    return {
        "pool_pre_ping": True,
        "pool_recycle": 280,
    }


class BaseConfig:
    """Shared base configuration."""

    SECRET_KEY = os.getenv("SECRET_KEY") or DEFAULT_SECRET_KEY
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_recycle": 280,
    }

    # Session & Cookie Security
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true"
    PERMANENT_SESSION_LIFETIME = timedelta(hours=int(os.getenv("SESSION_LIFETIME_HOURS", "8")))
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true"

    # CSRF Protection
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600 * 8

    # Hospital metadata (fictional)
    HOSPITAL_NAME = "MediCare"
    HOSPITAL_FULL_NAME = "MediCare Multispecialty Hospital"
    HOSPITAL_TAGLINE = "Smart Hospital Management System"
    HOSPITAL_PHONE = "+91 80 4123 7800"
    HOSPITAL_EMERGENCY = "+91 80 4123 9911"
    HOSPITAL_EMAIL = "care@medicare-hospital.local"
    HOSPITAL_ADDRESS = "240 Wellness Avenue, Indiranagar, Bengaluru 560038"

    # Pagination defaults
    DEFAULT_PAGE_SIZE = 10
    MAX_PAGE_SIZE = 100


class DevelopmentConfig(BaseConfig):
    """Local development configuration (supports DATABASE_URL or MYSQL_*)."""

    DEBUG = True


class TestingConfig(BaseConfig):
    """Isolated test configuration.

    Uses TEST_DATABASE_URL (for testing against a dedicated MySQL/PostgreSQL test
    database) or falls back to an isolated in-memory SQLite database so tests never
    touch real application data.
    """

    TESTING = True
    DEBUG = False
    WTF_CSRF_ENABLED = False
    SECRET_KEY = "test-secret-key-isolated"
    SQLALCHEMY_ENGINE_OPTIONS = {}


class ProductionConfig(BaseConfig):
    """Production configuration for hosted deployments."""

    DEBUG = False
    SESSION_COOKIE_SECURE = True
    REMEMBER_COOKIE_SECURE = True


CONFIG_MAP = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
