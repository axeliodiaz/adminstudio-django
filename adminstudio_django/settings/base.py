import logging
import os
import sys
from pathlib import Path

import sentry_sdk
from sentry_sdk.integrations.logging import LoggingIntegration

# Base directories
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Load .env file if it exists (for local development)
# This allows using .env file without requiring python-dotenv
_env_file = BASE_DIR / ".env"
if _env_file.exists():
    with open(_env_file) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                # Only set if not already in environment (env vars take precedence)
                if key and key not in os.environ:
                    os.environ[key] = value

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "django-insecure-o!)ui_&!)=$2@f&_vlusf8!=5373r+sfamtim^6u0(x+elq06+",
)

# Default: production-safe unless overridden in local.py
DEBUG = os.environ.get("DJANGO_DEBUG", "False").lower() in {"1", "true", "yes", "on"}

SENTRY_DSN = os.environ.get("SENTRY_DSN", "")
SENTRY_SEND_DEFAULT_PII = os.environ.get("SENTRY_SEND_DEFAULT_PII", "True").lower() in {
    "1",
    "true",
    "yes",
    "on",
}


def _is_running_tests() -> bool:
    argv0 = Path(sys.argv[0]).name if sys.argv else ""
    return (
        bool(os.environ.get("PYTEST_VERSION"))
        or "pytest" in sys.modules
        or argv0 in {"pytest", "py.test"}
        or any(arg == "pytest" or arg.endswith("/pytest") for arg in sys.argv)
    )


def _sentry_data_collection() -> dict:
    # sentry-sdk 3 removed send_default_pii. Its defaults collect user info, bodies and
    # headers (the old send_default_pii=True); False maps to the restrictive config
    # from the SDK 3 migration guide.
    if SENTRY_SEND_DEFAULT_PII:
        return {}
    terms = ["forwarded", "-ip", "remote-", "via", "-user"]
    return {
        "data_collection": {
            "user_info": False,
            "http_bodies": [],
            "graphql": {"document": False, "variables": False},
            "gen_ai": {"inputs": False, "outputs": False},
            "mcp": {"inputs": False, "outputs": False},
            "database_query_data": False,
            "queues": False,
            "http_headers": {"request": {"mode": "denylist", "terms": terms}},
            "cookies": {"mode": "denylist", "terms": terms},
            "url_query_params": {"mode": "denylist", "terms": terms},
        }
    }


if SENTRY_DSN and not _is_running_tests():
    sentry_sdk.init(
        dsn=SENTRY_DSN,
        **_sentry_data_collection(),
        environment=os.environ.get("SENTRY_ENVIRONMENT") or os.environ.get("DJANGO_ENV", "local"),
        integrations=[
            LoggingIntegration(
                breadcrumb_level=logging.INFO,
                event_level=logging.ERROR,
                level=logging.INFO,
            )
        ],
    )

ALLOWED_HOSTS = os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")

# Application definition
CORE_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]
THIRD_PARTY_APPS = [
    "rest_framework",
    "drf_expiring_token",
    "django_extensions",
    "django_ckeditor_5",
]
OWN_APPS = [
    "apps.healthcheck",
    "apps.users",
    "apps.members",
    "apps.profiles",
    "apps.verifications",
    "apps.notifications",
    "apps.instructors",
    "apps.studios",
    "apps.schedules",
    "apps.plans",
    "apps.wallets",
    "apps.referrals",
    "apps.faqs",
    "apps.legal",
    "apps.analytics",
    "apps.coach",
    "apps.docs",
    "apps.communications",
    "apps.people",
    "apps.inventory",
    "apps.reports",
]
INSTALLED_APPS = CORE_APPS + THIRD_PARTY_APPS + OWN_APPS

# Use custom user model
AUTH_USER_MODEL = "users.User"

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "apps.common.middleware.SentryRequestUrlMiddleware",
]

ROOT_URLCONF = "adminstudio_django.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "adminstudio_django.wsgi.application"

# Database - keep sqlite by default
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
        # Wait for the lock instead of 500-ing when parallel admin requests
        # authenticate at the same time (token sliding expiry used to write
        # on every request).
        "OPTIONS": {"timeout": 20},
    }
}

# Shared cache for expensive staff payloads (admin dashboard modules).
# Database-backed so it is consistent across the gunicorn workers and a
# cache invalidation from the dashboard reload button reaches all of them.
# `python manage.py createcachetable` runs at deploy (scripts/render_start.sh).
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.db.DatabaseCache",
        "LOCATION": "django_cache",
    }
}

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Internationalization
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# Static files
STATIC_URL = "/static/"

# Media files (for user uploads like profile images)
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# DRF defaults – JSON only by default; local.py will extend to add browsable renderer
REST_FRAMEWORK = {
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
    ],
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "apps.users.authentication.ExpiringTokenAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
}

# Default primary key field type
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

DEFAULT_PASSWORD_LENGTH = 13

# Email configuration
# For Mailtrap (recommended for development/testing):
#   EMAIL_HOST=sandbox.smtp.mailtrap.io
#   EMAIL_HOST_USER=your_mailtrap_username (from Mailtrap inbox settings)
#   EMAIL_HOST_PASSWORD=your_mailtrap_password (from Mailtrap inbox settings)
#   EMAIL_PORT=2525
#   EMAIL_USE_TLS=True
# Get credentials from: https://mailtrap.io/ -> Your Inbox -> Integration -> SMTP
EMAIL_HOST = os.getenv("EMAIL_HOST", "sandbox.smtp.mailtrap.io")
EMAIL_API_KEY = os.getenv("EMAIL_API_KEY")
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER")  # Mailtrap SMTP username when using SMTP
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", 2525))
# For Mailtrap: set EMAIL_USE_TLS=True (default port 2525 uses STARTTLS)
EMAIL_USE_TLS = os.environ.get("EMAIL_USE_TLS", "True").lower() in {"1", "true", "yes", "on"}
# Product domain for demo identities, ICS UIDs, and similar branding.
# Override per env (local/prod) or with EMAIL_DOMAIN. Distinct from DEFAULT_FROM_EMAIL.
EMAIL_DOMAIN = os.getenv("EMAIL_DOMAIN", "pulsefit.com")
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL") or f"noreply@{EMAIL_DOMAIN}"
RESEND_API_KEY = os.getenv("RESEND_API_KEY")
MAILTRAP_API_KEY = os.getenv("MAILTRAP_API_KEY")
MAILTRAP_INBOX_ID = os.getenv("MAILTRAP_INBOX_ID")
MAILTRAP_USE_SANDBOX = os.environ.get("MAILTRAP_USE_SANDBOX", "False").lower() in {
    "1",
    "true",
    "yes",
    "on",
}

VERIFICATION_CODE_EXPIRATION_MINUTES = 5
EMAIL_VERIFICATION_EXPIRATION_HOURS = int(
    os.environ.get("EMAIL_VERIFICATION_EXPIRATION_HOURS", "24")
)
FRONTEND_URL = os.environ.get("FRONTEND_URL", "http://localhost:5173")

# CYC-6: days before membership/pack expiry to email the renewal reminder.
MEMBERSHIP_EXPIRY_REMINDER_DAYS = int(os.environ.get("MEMBERSHIP_EXPIRY_REMINDER_DAYS", "7"))

# Token expiration settings for drf-expiring-token
# Tokens will expire after this time period (default: 24 hours)
from datetime import timedelta

EXPIRING_TOKEN_LIFESPAN = timedelta(hours=int(os.environ.get("TOKEN_EXPIRATION_HOURS", "24")))

EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"

# Logging configuration
# Shows INFO and above in local by default, WARNING in production unless overridden.
DJANGO_LOG_LEVEL = os.getenv("DJANGO_LOG_LEVEL", "INFO" if DEBUG else "WARNING")
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "simple": {
            "format": "%(levelname)s %(name)s: %(message)s",
        },
        "verbose": {
            "format": "%(asctime)s %(levelname)s [%(name)s] %(message)s",
            "datefmt": "%Y-%m-%d %H:%M:%S",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stdout",
            "formatter": "verbose",
        }
    },
    "root": {
        "handlers": ["console"],
        "level": DJANGO_LOG_LEVEL,
    },
    "loggers": {
        # Make Django's internal logs visible at INFO in development
        "django": {
            "handlers": ["console"],
            "level": os.getenv("DJANGO_DJANGO_LOG_LEVEL", "INFO" if DEBUG else "WARNING"),
            "propagate": False,
        },
        # Project apps (e.g., apps.notifications.mailing will match and propagate to root).
        # No own handler here: with one plus propagate=True every line was emitted
        # twice (own console handler + root console handler). CYC-109.
        "apps": {
            "level": os.getenv("DJANGO_APPS_LOG_LEVEL", "DEBUG" if DEBUG else "INFO"),
            "propagate": True,
        },
    },
}

# Payment Service Provider (PSP) feature flag
# Set to True to enable monetary transactions with PSP (e.g., Stripe, PayPal)
# Set to False to disable PSP integration (for testing/development)
ENABLE_PSP_PAYMENTS = os.environ.get("ENABLE_PSP_PAYMENTS", "False").lower() in {
    "1",
    "true",
    "yes",
    "on",
}

CKEDITOR_5_CONFIGS = {
    "default": {
        "toolbar": [
            "heading",
            "|",
            "bold",
            "italic",
            "underline",
            "link",
            "bulletedList",
            "numberedList",
            "blockQuote",
            "|",
            "insertTable",
            "codeBlock",
            "|",
            "undo",
            "redo",
        ],
        "heading": {
            "options": [
                {
                    "model": "paragraph",
                    "title": "Paragraph",
                    "class": "ck-heading_paragraph",
                },
                {
                    "model": "heading2",
                    "view": "h2",
                    "title": "Heading 2",
                    "class": "ck-heading_heading2",
                },
                {
                    "model": "heading3",
                    "view": "h3",
                    "title": "Heading 3",
                    "class": "ck-heading_heading3",
                },
                {
                    "model": "heading4",
                    "view": "h4",
                    "title": "Heading 4",
                    "class": "ck-heading_heading4",
                },
            ]
        },
        "language": "es",
    }
}

# Cloudflare Free only accepts individually verified destinations. Other
# recipients keep their existing provider; never rewrite recipient addresses.
CLOUDFLARE_ACCOUNT_ID = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "")
CLOUDFLARE_EMAIL_API_TOKEN = os.environ.get("CLOUDFLARE_EMAIL_API_TOKEN", "")
CLOUDFLARE_EMAIL_FROM = os.environ.get("CLOUDFLARE_EMAIL_FROM", "")
CLOUDFLARE_EMAIL_RECIPIENTS = [
    value.strip()
    for value in os.environ.get("CLOUDFLARE_EMAIL_RECIPIENTS", "").split(",")
    if value.strip()
]
