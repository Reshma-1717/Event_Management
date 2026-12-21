import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "backend" / "data"
UPLOAD_DIR = BASE_DIR / "backend" / "uploads"


# Read explicit MongoDB connection string from supported environment variables.
def _configured_mongo_uri() -> str:
    for key in ("MONGO_URI", "MONGODB_URI", "MONGO_URL", "MONGODB_URL"):
        val = (os.getenv(key) or "").strip()
        if val:
            return val
    return ""


# Return configured MongoDB URI or fall back to local MongoDB development instance.
def _default_mongo_uri() -> str:
    return _configured_mongo_uri() or "mongodb://localhost:27017/vvitu_eventhub"


# Read Google Apps Script or generic HTTPS email webhook URL from environment variables.
def _configured_webhook_url() -> str:
    for key in ("GOOGLE_SCRIPT_WEBHOOK_URL", "GOOGLE_APPS_SCRIPT_URL", "EMAIL_WEBHOOK_URL"):
        val = (os.getenv(key) or "").strip()
        if val:
            return val
    return ""


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-vvitu-flask-secret-change-in-production")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-vvitu-jwt-secret-change-in-production")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=24)
    MONGO_URI_EXPLICIT = bool(_configured_mongo_uri())
    MONGO_URI = _default_mongo_uri()
    MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "vvitu_eventhub").strip() or "vvitu_eventhub"
    GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "").strip()
    GOOGLE_SCRIPT_WEBHOOK_URL = _configured_webhook_url()
    FRONTEND_URL = os.getenv("FRONTEND_URL", "").strip()
    UPLOAD_FOLDER = str(UPLOAD_DIR)
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024
    CORS_ORIGINS = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173,http://127.0.0.1:5000",
        ).split(",")
        if origin.strip()
    ]
