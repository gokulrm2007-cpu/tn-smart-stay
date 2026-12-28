import os
from urllib.parse import quote_plus
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))


def _build_mysql_uri() -> str:
    explicit_url = os.environ.get("DATABASE_URL", "").strip()
    if explicit_url:
        # Railway/cloud MySQL providers may supply mysql:// or mariadb:// URLs.
        # Force the PyMySQL driver included in requirements.txt.
        if explicit_url.startswith("mysql://"):
            explicit_url = explicit_url.replace("mysql://", "mysql+pymysql://", 1)
        elif explicit_url.startswith("mariadb://"):
            explicit_url = explicit_url.replace("mariadb://", "mysql+pymysql://", 1)
        return explicit_url

    use_sqlite = os.environ.get("USE_SQLITE_FALLBACK", "0").strip().lower() in ("1", "true", "yes")
    if use_sqlite:
        instance_dir = os.path.join(BASE_DIR, "instance")
        os.makedirs(instance_dir, exist_ok=True)
        sqlite_path = os.path.join(instance_dir, "tn_smart_stay.db")
        return f"sqlite:///{sqlite_path.replace(os.sep, '/')}"

    db_host = os.environ.get("DB_HOST", "127.0.0.1")
    db_port = os.environ.get("DB_PORT", "3306")
    db_name = os.environ.get("DB_NAME", "tn_smart_stay")
    db_user = quote_plus(os.environ.get("DB_USER", "root"))
    db_password = quote_plus(os.environ.get("DB_PASSWORD", ""))
    return f"mysql+pymysql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}?charset=utf8mb4"


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY") or "dev-only-change-in-production-tn-smart-stay-key"
    SQLALCHEMY_DATABASE_URI = _build_mysql_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_recycle": 280,
    }

    # Uploads
    UPLOAD_FOLDER = os.path.join(BASE_DIR, os.environ.get("UPLOAD_FOLDER", "uploads"))
    PG_UPLOAD_FOLDER = os.path.join(UPLOAD_FOLDER, "pg")
    DISTRICT_UPLOAD_FOLDER = os.path.join(UPLOAD_FOLDER, "districts")
    MAX_CONTENT_LENGTH = int(os.environ.get("MAX_CONTENT_LENGTH_MB", "8")) * 1024 * 1024
    ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

    # ML Artifacts
    ML_DIR = os.path.join(BASE_DIR, "ml")
    SAVED_MODELS_DIR = os.path.join(ML_DIR, "saved_models")

    # Pagination
    PG_PER_PAGE = 12

    # CSRF & Session security
    WTF_CSRF_ENABLED = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = "Lax"


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False
    SESSION_COOKIE_SECURE = True
    REMEMBER_COOKIE_SECURE = True


class TestingConfig(Config):
    TESTING = True
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_ENGINE_OPTIONS = {}


config_map = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
    "default": DevelopmentConfig,
}
