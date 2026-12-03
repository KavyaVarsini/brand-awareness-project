import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def normalize_database_url(raw_url: str | None) -> str:
    """Normalize PostgreSQL URLs for SQLAlchemy and Render compatibility."""
    if not raw_url:
        if os.getenv("FLASK_ENV", "development") == "production":
            raise RuntimeError("DATABASE_URL environment variable must be set in production.")
        instance_dir = BASE_DIR / "instance"
        instance_dir.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{(instance_dir / 'brand_awareness_dev.db').as_posix()}"

    url = raw_url.strip()
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]

    # Prefer psycopg (v3) driver when postgresql:// scheme has no explicit driver
    if url.startswith("postgresql://"):
        try:
            import psycopg  # noqa: F401
            url = "postgresql+psycopg://" + url[len("postgresql://"):]
        except ImportError:
            pass
    return url


class Config:
    """Base Flask application configuration."""

    FLASK_ENV = os.getenv("FLASK_ENV", "development")
    IS_PRODUCTION = FLASK_ENV == "production"

    SECRET_KEY = os.getenv("SECRET_KEY") or (
        "dev-insecure-secret-key-change-me" if not IS_PRODUCTION else None
    )
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY") or (
        "dev-insecure-jwt-secret-change-me" if not IS_PRODUCTION else None
    )

    if IS_PRODUCTION and (not SECRET_KEY or not JWT_SECRET_KEY):
        raise RuntimeError("SECRET_KEY and JWT_SECRET_KEY must be set in production.")

    SQLALCHEMY_DATABASE_URI = normalize_database_url(os.getenv("DATABASE_URL"))
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
    }

    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=int(os.getenv("JWT_EXPIRES_HOURS", "8")))
    JWT_TOKEN_LOCATION = ["headers"]
    JWT_HEADER_NAME = "Authorization"
    JWT_HEADER_TYPE = "Bearer"

    # CORS origins (comma-separated in FRONTEND_URL) + project Vercel deployment domains
    FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5500")
    CORS_ORIGINS = [
        origin.strip().rstrip("/")
        for origin in FRONTEND_URL.split(",")
        if origin.strip()
    ]
    CORS_ORIGINS.append(r"^https://brand-awareness-project.*\.vercel\.app$")
    if not IS_PRODUCTION:
        for local_origin in [
            "http://localhost:5500",
            "http://127.0.0.1:5500",
            "http://localhost:3000",
            "http://127.0.0.1:3000",
            "http://localhost:8000",
            "http://127.0.0.1:8000",
        ]:
            if local_origin not in CORS_ORIGINS:
                CORS_ORIGINS.append(local_origin)

    UPLOAD_FOLDER = str(BASE_DIR / "uploads")
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024  # 2 MB max upload
    ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "svg", "webp"}

    JSON_SORT_KEYS = False
