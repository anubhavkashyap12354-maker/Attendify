"""Application configuration loaded from environment variables."""

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    """Default configuration for the Attendance Management System."""

    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-in-env")
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = int(os.getenv("DB_PORT", "3306"))
    DB_NAME = os.getenv("DB_NAME", "attendance_planner")
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    ATTENDANCE_THRESHOLD = float(os.getenv("ATTENDANCE_THRESHOLD", "75.0"))


class TestingConfig(Config):
    """Configuration used during automated unit tests."""

    TESTING = True
    SECRET_KEY = "test-secret-key"
    DB_PASSWORD = ""
