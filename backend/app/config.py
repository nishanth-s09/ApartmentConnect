"""Environment-driven application configuration."""
from __future__ import annotations

import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(REPO_ROOT / ".env")


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _as_int(value: str | None, default: int) -> int:
    if value is None or not value.strip():
        return default
    return int(value.strip())


def _normalize_db_url(url: str) -> str:
    """Ensure SQLAlchemy uses psycopg3 driver for PostgreSQL URIs."""
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+psycopg://", 1)
    if url.startswith("postgresql://") and "+psycopg" not in url:
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


class BaseConfig:
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    APP_TIMEZONE = os.environ.get("APP_TIMEZONE", "Asia/Kolkata")
    APP_BASE_URL = os.environ.get("APP_BASE_URL", "http://localhost:5173").rstrip("/")
    FRONTEND_DIST_DIR = str(REPO_ROOT / "frontend" / "dist")

    # Database
    SQLALCHEMY_DATABASE_URI = _normalize_db_url(
        os.environ.get(
            "DATABASE_URL",
            "postgresql+psycopg://postgres:postgres@localhost:5432/apartment_connect",
        )
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_recycle": 1800,
    }

    # Session & cookie defaults (Phase 1A approved defaults #1–#2)
    SESSION_COOKIE_NAME = os.environ.get("SESSION_COOKIE_NAME", "ac_session")
    CSRF_COOKIE_NAME = "ac_csrf_preauth"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = _as_bool(os.environ.get("SESSION_COOKIE_SECURE"), False)
    SESSION_IDLE_HOURS = _as_int(os.environ.get("SESSION_IDLE_HOURS"), 12)
    SESSION_MAX_DAYS = _as_int(os.environ.get("SESSION_MAX_DAYS"), 7)
    SECURITY_SESSION_MAX_HOURS = _as_int(os.environ.get("SECURITY_SESSION_MAX_HOURS"), 8)
    PASSWORD_RESET_TTL_MINUTES = 30

    # Background jobs (Phase 1A approved default #3)
    RUN_SCHEDULER = _as_bool(os.environ.get("RUN_SCHEDULER"), True)

    # Private file storage (Phase 1A approved defaults #4–#5)
    PRIVATE_STORAGE_DIR = os.environ.get(
        "PRIVATE_STORAGE_DIR", str(REPO_ROOT / "private_uploads")
    )
    MAX_UPLOAD_MB = _as_int(os.environ.get("MAX_UPLOAD_MB"), 5)
    MAX_CONTENT_LENGTH = MAX_UPLOAD_MB * 1024 * 1024
    ALLOWED_IMAGE_EXTENSIONS = tuple(
        ext.strip().lower().lstrip(".")
        for ext in os.environ.get("ALLOWED_IMAGE_EXTENSIONS", "jpg,jpeg,png,webp").split(",")
        if ext.strip()
    )

    # Email interface (dev default: local console capture)
    EMAIL_PROVIDER = os.environ.get("EMAIL_PROVIDER", "console").strip().lower()
    EMAIL_FROM = os.environ.get("EMAIL_FROM", "noreply@example.com")
    SMTP_HOST = os.environ.get("SMTP_HOST", "")
    SMTP_PORT = _as_int(os.environ.get("SMTP_PORT"), 587)
    SMTP_USERNAME = os.environ.get("SMTP_USERNAME", "")
    SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "")

    # Rate limiting (in-memory default for single-worker dev/starter)
    RATELIMIT_STORAGE_URI = os.environ.get("RATELIMIT_STORAGE_URI", "memory://")
    RATELIMIT_ENABLED = True
    RATELIMIT_HEADERS_ENABLED = True

    # External integration flags (honest unconfigured state by default)
    RAZORPAY_MODE = os.environ.get("RAZORPAY_MODE", "unconfigured").strip().lower()

    # Phase visibility map reported to frontend
    ENABLED_PHASE = "1B"
    TESTING = False


class DevelopmentConfig(BaseConfig):
    DEBUG = False
    SESSION_COOKIE_SECURE = _as_bool(os.environ.get("SESSION_COOKIE_SECURE"), False)


class TestingConfig(BaseConfig):
    TESTING = True
    DEBUG = False
    RUN_SCHEDULER = False
    RATELIMIT_ENABLED = False
    SESSION_COOKIE_SECURE = False
    SECRET_KEY = "test-secret-key-not-for-production"
    ARGON2_TIME_COST = 1
    ARGON2_MEMORY_COST = 1024
    ARGON2_PARALLELISM = 1
    SQLALCHEMY_DATABASE_URI = _normalize_db_url(
        os.environ.get(
            "TEST_DATABASE_URL",
            "postgresql+psycopg://postgres:postgres@localhost:5432/apartment_connect_test",
        )
    )


class ProductionConfig(BaseConfig):
    DEBUG = False
    SESSION_COOKIE_SECURE = True


CONFIG_MAP = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
