import os
import dotenv


HARDCODED_SMTP = {
    "host": "smtp.gmail.com",
    "port": 587,
    "username": "",
    "password": "",
    "use_tls": True,
    "mail_from": "hms-no-reply@example.com",
}
HARDCODED_ALERT_TEST_EMAIL_TO = ""
HARDCODED_CELERY = {
    "broker_url": "redis://localhost:6379/0",
    "result_backend": "redis://localhost:6379/0",
    "timezone": "Asia/Kolkata",
}

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOTENV_PATH = os.path.join(PROJECT_ROOT, ".env")
DOTENV_EXAMPLE_PATH = os.path.join(PROJECT_ROOT, ".env.example")

if os.path.exists(DOTENV_PATH):
    dotenv.load_dotenv(DOTENV_PATH)
elif os.path.exists(DOTENV_EXAMPLE_PATH):
    dotenv.load_dotenv(DOTENV_EXAMPLE_PATH)


class BaseConfig:
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    CACHE_DEFAULT_TIMEOUT = int(os.environ.get("CACHE_DEFAULT_TIMEOUT", "120"))


class LocalDevelopmentConfig(BaseConfig):
    SQLALCHEMY_DATABASE_URI = "sqlite:///database.sqlite3"
    DEBUG = True
    SECRET_KEY = os.environ.get("SECRET_KEY")
    SECURITY_PASSWORD_SALT = os.environ.get("SECURITY_PASSWORD_SALT")
    SECURITY_PASSWORD_HASH = "argon2"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = False
    REMEMBER_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_SECURE = False
    CELERY_BROKER_URL = (
        os.environ.get("CELERY_BROKER_URL")
        or HARDCODED_CELERY["broker_url"]
    )
    CELERY_RESULT_BACKEND = (
        os.environ.get("CELERY_RESULT_BACKEND")
        or HARDCODED_CELERY["result_backend"]
    )
    CELERY_TIMEZONE = (
        os.environ.get("CELERY_TIMEZONE")
        or HARDCODED_CELERY["timezone"]
    )
    DAILY_REMINDER_HOUR = int(os.environ.get("DAILY_REMINDER_HOUR", "8"))
    DAILY_REMINDER_MINUTE = int(os.environ.get("DAILY_REMINDER_MINUTE", "0"))
    MONTHLY_REPORT_HOUR = int(os.environ.get("MONTHLY_REPORT_HOUR", "9"))
    MONTHLY_REPORT_MINUTE = int(os.environ.get("MONTHLY_REPORT_MINUTE", "0"))

    SMTP_HOST = os.environ.get("SMTP_HOST") or HARDCODED_SMTP["host"]
    SMTP_PORT = int(
        os.environ.get("SMTP_PORT") or str(HARDCODED_SMTP.get("port", 587))
    )
    SMTP_USERNAME = os.environ.get("SMTP_USERNAME") or HARDCODED_SMTP["username"]
    SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD") or HARDCODED_SMTP["password"]
    SMTP_USE_TLS = (
        os.environ.get("SMTP_USE_TLS", str(HARDCODED_SMTP.get("use_tls", True))).lower()
        == "true"
    )
    MAIL_FROM = (
        os.environ.get("MAIL_FROM")
        or HARDCODED_SMTP.get("mail_from")
        or "hms-no-reply@example.com"
    )
    ALERT_TEST_EMAIL_TO = (
        os.environ.get("ALERT_TEST_EMAIL_TO")
        or HARDCODED_ALERT_TEST_EMAIL_TO
    )

    EXPORTS_DIR = os.environ.get("EXPORTS_DIR", "exports")
    CACHE_TYPE = os.environ.get("CACHE_TYPE", "SimpleCache")
    CACHE_REDIS_URL = os.environ.get("CACHE_REDIS_URL", "redis://localhost:6379/1")


class ProductionDevelopmentConfig(BaseConfig):
    DEBUG = False
