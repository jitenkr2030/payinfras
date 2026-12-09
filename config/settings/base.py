"""
Base settings shared by every environment.

PayInfras — Independent Payment Infrastructure Platform.
Stack: Django 5.0 + Django REST framework + Next.js frontend.
"""
from pathlib import Path

try:
    import environ
except ImportError:  # pragma: no cover - environ is in requirements
    environ = None


BASE_DIR = Path(__file__).resolve().parent.parent.parent

if environ is not None:
    env = environ.Env()
    env.read_env(BASE_DIR / ".env", overwrite=False)
else:
    env = None


def env_var(name, default=None, cast=None):
    if env is not None:
        return env(name, default=default, cast=cast)
    return default


# ---------------------------------------------------------------------------
# Security
# ---------------------------------------------------------------------------
SECRET_KEY = env_var("DJANGO_SECRET_KEY", "insecure-dev-key-change-me-in-production")
DEBUG = False
ALLOWED_HOSTS = env_var("DJANGO_ALLOWED_HOSTS", "*").split(",")

# ---------------------------------------------------------------------------
# Applications
# ---------------------------------------------------------------------------
DJANGO_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]

THIRD_PARTY_APPS = [
    "rest_framework",
    "corsheaders",
    "django_filters",
]

LOCAL_APPS = [
    "apps.identity",
    "apps.organizations",
    "apps.merchants",
    "apps.teams",
    "apps.permissions",
    "apps.providers",
    "apps.integrations",
    "apps.payment_methods",
    "apps.payment_intents",
    "apps.transactions",
    "apps.routing",
    "apps.refunds",
    "apps.payouts",
    "apps.settlements",
    "apps.reconciliation",
    "apps.subscriptions",
    "apps.webhooks",
    "apps.risk",
    "apps.analytics",
    "apps.notifications",
    "apps.developer_portal",
    "apps.billing",
    "apps.audit_logs",
    "apps.platform_admin",
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

# ---------------------------------------------------------------------------
# Middleware
# ---------------------------------------------------------------------------
MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "apps.audit_logs.middleware.AuditLogMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------
DATABASES = {
    "default": {
        "ENGINE": env_var("DB_ENGINE", "django.db.backends.sqlite3"),
        "NAME": env_var("DB_NAME", str(BASE_DIR / "db.sqlite3")),
        "USER": env_var("DB_USER", ""),
        "PASSWORD": env_var("DB_PASSWORD", ""),
        "HOST": env_var("DB_HOST", ""),
        "PORT": env_var("DB_PORT", ""),
    }
}

# ---------------------------------------------------------------------------
# Auth / passwords
# ---------------------------------------------------------------------------
AUTH_USER_MODEL = "identity.User"
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# ---------------------------------------------------------------------------
# Internationalisation
# ---------------------------------------------------------------------------
LANGUAGE_CODE = "en-us"
TIME_ZONE = env_var("DJANGO_TIME_ZONE", "Asia/Kolkata")
USE_I18N = True
USE_TZ = True

# ---------------------------------------------------------------------------
# Static / media
# ---------------------------------------------------------------------------
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ---------------------------------------------------------------------------
# DRF
# ---------------------------------------------------------------------------
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "apps.identity.authentication.JWTAuthentication",
        "apps.identity.authentication.APIKeyAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": ("rest_framework.permissions.IsAuthenticated",),
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 25,
    "DEFAULT_RENDERER_CLASSES": (
        "rest_framework.renderers.JSONRenderer",
        "rest_framework.renderers.BrowsableAPIRenderer",
    ),
    "DEFAULT_FILTER_BACKENDS": (
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ),
    "EXCEPTION_HANDLER": "shared.exceptions.handler.payinfras_exception_handler",
}

# ---------------------------------------------------------------------------
# CORS
# ---------------------------------------------------------------------------
CORS_ALLOW_ALL_ORIGINS = env_var("DJANGO_CORS_ALLOW_ALL", "true").lower() == "true"
CORS_ALLOW_CREDENTIALS = True
CORS_ALLOWED_ORIGINS = env_var("DJANGO_CORS_ALLOWED_ORIGINS", "http://localhost:3000,http://localhost:8000").split(",")

# ---------------------------------------------------------------------------
# Cache
# ---------------------------------------------------------------------------
CACHES = {
    "default": {
        "BACKEND": env_var("DJANGO_CACHE_BACKEND", "django.core.cache.backends.locmem.LocMemCache"),
        "LOCATION": env_var("DJANGO_CACHE_LOCATION", "payinfras-local"),
    }
}

# ---------------------------------------------------------------------------
# Celery / task queue
# ---------------------------------------------------------------------------
CELERY_BROKER_URL = env_var("CELERY_BROKER_URL", "memory://")
CELERY_RESULT_BACKEND = env_var("CELERY_RESULT_BACKEND", "cache+memory://")
CELERY_TASK_ALWAYS_EAGER = env_var("CELERY_TASK_ALWAYS_EAGER", "true").lower() == "true"
CELERY_TASK_EAGER_PROPAGATES = True
CELERY_TIMEZONE = TIME_ZONE

# ---------------------------------------------------------------------------
# PayInfras domain settings
# ---------------------------------------------------------------------------
PAYINFRAS = {
    "IDEMPOTENCY_HEADER": "Idempotency-Key",
    "IDEMPOTENCY_TTL_SECONDS": 24 * 3600,
    "API_VERSION": "v1",
    "WEBHOOK_MAX_RETRIES": 5,
    "WEBHOOK_RETRY_BACKOFF_BASE": 2,
    "CREDENTIALS_FIELD_KEY": env_var("PAYINFRAS_CRED_KEY", "payinfras-encryption-key-change-me"),
    "ALLOW_MOCK_PROVIDER": env_var("PAYINFRAS_MOCK_PROVIDER", "true").lower() == "true",
}
