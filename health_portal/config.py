"""
Application configuration.
Reads sensitive values from environment variables where possible,
with sane local-dev defaults.
"""
import os
from datetime import timedelta


class Config:
    # --- Flask core ---
    # SECRET_KEY = os.environ.get("SECRET_KEY", "change-this-secret-key-in-production")
    SECRET_KEY = os.environ.get("SECRET_KEY")

    if not SECRET_KEY:
        raise RuntimeError("SECRET_KEY environment variable is required")

    # --- MySQL connection ---
    MYSQL_HOST = os.environ.get("MYSQL_HOST", "localhost")
    MYSQL_PORT = int(os.environ.get("MYSQL_PORT", 3306))
    MYSQL_USER = os.environ.get("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "")
    MYSQL_DB = os.environ.get("MYSQL_DB", "health_monitoring_portal")

    # --- Session / security ---
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    # Set SESSION_COOKIE_SECURE=true in production once served over HTTPS
    # (kept False by default so local HTTP development still works).
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "false").lower() == "true"
    WTF_CSRF_ENABLED = True

    # Reject request bodies over 2MB (defense against oversized-payload abuse;
    # this app has no file uploads, so legitimate requests are tiny).
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024

    # --- Pagination ---
    RECORDS_PER_PAGE = 10
