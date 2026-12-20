import secrets

from .base import *

SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_urlsafe(64)
DEBUG = True
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "mirava.sqlite3",
    }
}
