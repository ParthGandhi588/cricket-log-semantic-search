import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR.parent / ".env")

SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "dev-insecure-secret-key-change-in-prod")
DEBUG = os.getenv("DJANGO_DEBUG", "true").lower() == "true"
ALLOWED_HOSTS = os.getenv("DJANGO_ALLOWED_HOSTS", "*").split(",")

INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.staticfiles",
    "rest_framework",
    "search",
]

MIDDLEWARE = [
    "search.middleware.TelemetryMiddleware",
    "django.middleware.common.CommonMiddleware",
]

ROOT_URLCONF = "cricket_api.urls"
WSGI_APPLICATION = "cricket_api.wsgi.application"

# No relational DB needed for this stateless search/RAG API (MongoDB + Qdrant are our datastores).
DATABASES = {}

REST_FRAMEWORK = {
    "UNAUTHENTICATED_USER": None,
}

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = False
USE_TZ = True
STATIC_URL = "static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "plain": {"format": "%(message)s"},
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "plain",
        },
    },
    "loggers": {
        "telemetry": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
    },
}
