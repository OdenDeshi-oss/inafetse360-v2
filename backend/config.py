"""
Configuración central del backend v2.
PostgreSQL + Supabase Storage + RENIEC API.
"""
import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()


def _normalize_database_url(database_url: str) -> str:
    """Normaliza URLs heredadas de postgres:// a postgresql:// para SQLAlchemy."""
    if database_url.startswith("postgres://"):
        return f"postgresql://{database_url[len('postgres://'):]}"
    return database_url


def _split_csv_env(name: str, default: str) -> list[str]:
    return [item.strip() for item in os.getenv(name, default).split(",") if item.strip()]


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "clave-secreta-cambiar")
    DEBUG = os.getenv("FLASK_DEBUG", "False").lower() == "true"

    # PostgreSQL
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = os.getenv("DB_PORT", "5432")
    DB_NAME = os.getenv("DB_NAME", "rrhh_postulantes")
    DB_USER = os.getenv("DB_USER", "postgres")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "postgres")
    DATABASE_URL = _normalize_database_url(os.getenv("DATABASE_URL", "").strip())

    SQLALCHEMY_DATABASE_URI = DATABASE_URL or (
        f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # RENIEC API (leder-data)
    RENIEC_API_URL = os.getenv("RENIEC_API_URL", "https://leder-data-api.ngrok.dev/v1.7/persona/reniec")
    RENIEC_TOKEN = os.getenv("RENIEC_TOKEN", "")

    # Supabase Storage
    SUPABASE_URL = os.getenv("SUPABASE_URL", "")
    SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")
    SUPABASE_BUCKET = os.getenv("SUPABASE_BUCKET", "fotos-postulantes")

    # JWT
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "jwt-secreto-cambiar")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=int(os.getenv("JWT_HOURS", "8")))

    # Seguridad formulario publico
    BOT_HONEYPOT_FIELD = os.getenv("BOT_HONEYPOT_FIELD", "website")
    PUBLIC_FORM_MIN_SECONDS = int(os.getenv("PUBLIC_FORM_MIN_SECONDS", "4"))
    PUBLIC_EDIT_TOKEN_MAX_AGE_MINUTES = int(os.getenv("PUBLIC_EDIT_TOKEN_MAX_AGE_MINUTES", "60"))
    PUBLIC_CONSTANCIA_TOKEN_MAX_AGE_MINUTES = int(os.getenv("PUBLIC_CONSTANCIA_TOKEN_MAX_AGE_MINUTES", "30"))
    PUBLIC_ACCESS_TOKEN_MAX_AGE_MINUTES = int(os.getenv("PUBLIC_ACCESS_TOKEN_MAX_AGE_MINUTES", "120"))

    # reCAPTCHA v3 (opcional)
    RECAPTCHA_V3_SITE_KEY = os.getenv("RECAPTCHA_V3_SITE_KEY", "")
    RECAPTCHA_V3_SECRET_KEY = os.getenv("RECAPTCHA_V3_SECRET_KEY", "")
    RECAPTCHA_V3_THRESHOLD = float(os.getenv("RECAPTCHA_V3_THRESHOLD", "0.5"))

    # CORS
    CORS_ORIGINS = _split_csv_env("CORS_ORIGINS", "http://localhost:5173,http://localhost:4173")
    PUBLIC_API_BASE_URL = os.getenv("PUBLIC_API_BASE_URL", "").rstrip("/")

    # Paginación
    ITEMS_PER_PAGE = int(os.getenv("ITEMS_PER_PAGE", "20"))

    # Uploads temporales
    UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "temp_uploads")
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10MB
