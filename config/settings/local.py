"""Local development settings."""
from .base import *  # noqa: F401, F403

DEBUG = True

# Allow inline rendering for the bundled merchant dashboard demo.
ALLOWED_HOSTS = ["*"]
