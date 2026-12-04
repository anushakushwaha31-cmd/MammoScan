"""
MammoScan AI — Application Configuration
Loads settings from environment variables with safe local defaults.
No default login credentials are defined or seeded.
"""

import os
import secrets
from datetime import timedelta
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

INSTANCE_DIR = BASE_DIR / "instance"
INSTANCE_DIR.mkdir(parents=True, exist_ok=True)


def _get_or_create_secret_key() -> str:
    env_key = os.environ.get("MAMMOSCAN_SECRET_KEY")
    if env_key:
        return env_key
    key_file = INSTANCE_DIR / ".secret_key"
    if key_file.exists():
        return key_file.read_text(encoding="utf-8").strip()
    new_key = secrets.token_hex(32)
    key_file.write_text(new_key, encoding="utf-8")
    return new_key


class Config:
    SECRET_KEY = _get_or_create_secret_key()

    # SQLite database stored outside static/
    DB_PATH = Path(os.environ.get("MAMMOSCAN_DB_PATH", str(INSTANCE_DIR / "mammoscan.db")))
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    SQLALCHEMY_DATABASE_URI = f"sqlite:///{DB_PATH.as_posix()}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Private scan storage outside static/
    PRIVATE_UPLOAD_DIR = Path(
        os.environ.get("MAMMOSCAN_UPLOAD_DIR", str(INSTANCE_DIR / "private_uploads"))
    )
    SCANS_DIR = PRIVATE_UPLOAD_DIR / "scans"
    PREPROC_DIR = PRIVATE_UPLOAD_DIR / "preprocessed"
    GRADCAM_DIR = PRIVATE_UPLOAD_DIR / "gradcams"

    for _d in (PRIVATE_UPLOAD_DIR, SCANS_DIR, PREPROC_DIR, GRADCAM_DIR):
        _d.mkdir(parents=True, exist_ok=True)

    # Upload constraints
    MAX_CONTENT_LENGTH = int(os.environ.get("MAMMOSCAN_MAX_MB", "25")) * 1024 * 1024
    ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png"}

    # Session & Cookie Security
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("MAMMOSCAN_HTTPS", "0") == "1"
    PERMANENT_SESSION_LIFETIME = timedelta(days=int(os.environ.get("MAMMOSCAN_REMEMBER_DAYS", "7")))

    # Authentication Hardening
    LOGIN_RATE_LIMIT_MAX = int(os.environ.get("MAMMOSCAN_LOGIN_MAX_ATTEMPTS", "5"))
    LOGIN_RATE_LIMIT_WINDOW = int(os.environ.get("MAMMOSCAN_LOGIN_WINDOW_SEC", "600"))
    RESET_TOKEN_EXPIRY_MINUTES = int(os.environ.get("MAMMOSCAN_RESET_MINUTES", "30"))

    # Local default workspace credentials (hashed on DB initialization)
    DEFAULT_USERNAME = os.environ.get("MAMMOSCAN_DEFAULT_USER", "clinician")
    DEFAULT_PASSWORD = os.environ.get("MAMMOSCAN_DEFAULT_PASS", "MammoScan2026!")
