import os
from dotenv import load_dotenv

load_dotenv()


def _normalize_database_url(url: str) -> str:
    """Normalize Neon postgres:// / postgresql:// URLs to use installed psycopg2 driver."""
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://") :]
    if url.startswith("postgresql://"):
        # SQLAlchemy 2.1+ defaults bare postgresql:// to psycopg (v3), while we install psycopg2-binary.
        url = "postgresql+psycopg2://" + url[len("postgresql://") :]
    return url


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY") or "dev-only-change-me-in-env"

    _raw_db_url = (os.getenv("DATABASE_URL") or "").strip().strip('"').strip("'")
    if not _raw_db_url:
        raise RuntimeError(
            "DATABASE_URL is missing! Make sure your local file is named '.env' "
            "(not '.env.example') and contains DATABASE_URL=postgresql://..."
        )

    SQLALCHEMY_DATABASE_URI = _normalize_database_url(_raw_db_url)
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    if SQLALCHEMY_DATABASE_URI.startswith("postgresql"):
        SQLALCHEMY_ENGINE_OPTIONS = {
            "pool_pre_ping": True,
            "pool_recycle": 300,
        }
    else:
        SQLALCHEMY_ENGINE_OPTIONS = {}

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    AUTO_CREATE_TABLES = True
