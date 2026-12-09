"""Production-like settings. Override via environment variables."""
from .base import *  # noqa: F401, F403

DEBUG = False
SECRET_KEY = env_var("DJANGO_SECRET_KEY", "override-in-prod")
ALLOWED_HOSTS = env_var("DJANGO_ALLOWED_HOSTS", "").split(",")
