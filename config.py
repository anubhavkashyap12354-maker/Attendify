"""Application configuration loaded from environment variables."""

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

INSECURE_SECRET_KEYS = {
    "",
    "dev-secret-change-in-env",
    "replace-with-a-secure-random-secret-key",
}


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    return int(raw.strip())


def _env_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    return float(raw.strip())


class Config:
    """Default configuration for the Attendance Management System."""

    APP_ENV = os.getenv("APP_ENV", os.getenv("FLASK_ENV", "development")).strip().lower()
    DEMO_MODE = _env_bool("DEMO_MODE", False)
    DEBUG = _env_bool("FLASK_DEBUG", False)
    TESTING = False

    _raw_secret = os.getenv("SECRET_KEY", "").strip()
    SECRET_KEY = _raw_secret or "dev-secret-change-in-env"

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = _env_bool(
        "SESSION_COOKIE_SECURE",
        (APP_ENV == "production") or DEMO_MODE,
    )

    CSRF_ENABLED = _env_bool("CSRF_ENABLED", True)

    DB_HOST = os.getenv("DB_HOST", "localhost").strip() or "localhost"
    DB_PORT = _env_int("DB_PORT", 3306)
    DB_NAME = os.getenv("DB_NAME", "attendance_planner").strip() or "attendance_planner"
    DB_USER = os.getenv("DB_USER", "root").strip() or "root"
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")

    DB_SSL_CA = os.getenv("DB_SSL_CA", "").strip() or None
    DB_SSL_VERIFY_CERT = _env_bool("DB_SSL_VERIFY_CERT", bool(DB_SSL_CA))
    DB_SSL_DISABLED = _env_bool("DB_SSL_DISABLED", False)

    ATTENDANCE_THRESHOLD = _env_float("ATTENDANCE_THRESHOLD", 75.0)


class TestingConfig(Config):
    """Configuration used during automated unit tests."""

    APP_ENV = "testing"
    TESTING = True
    DEMO_MODE = False
    DEBUG = False
    SECRET_KEY = "test-secret-key"
    SESSION_COOKIE_SECURE = False
    DB_PASSWORD = ""
    DB_SSL_CA = None
    DB_SSL_VERIFY_CERT = False
    DB_SSL_DISABLED = False
