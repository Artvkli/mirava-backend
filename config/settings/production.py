import os
import re
from ipaddress import IPv4Address

from django.core.exceptions import ImproperlyConfigured

from .base import *
from .postgres import DATABASES as DATABASES

DEBUG = False
SECRET_KEY = os.environ["SECRET_KEY"]
DOMAIN = os.environ["DOMAIN"]
if len(SECRET_KEY) < 50 or len(set(SECRET_KEY)) < 10 or SECRET_KEY.startswith("django-insecure-"):
    raise ImproperlyConfigured("Supply a random SECRET_KEY")
if os.getenv("DJANGO_SETTINGS_MODULE") == "config.settings.staging":
    IPv4Address(DOMAIN)
elif not re.fullmatch(r"[a-z0-9][a-z0-9.-]*\.[a-z]{2,}", DOMAIN):
    raise ImproperlyConfigured("Supply one DNS hostname")
ALLOWED_HOSTS = [DOMAIN, "backend"]
CSRF_TRUSTED_ORIGINS = [f"https://{DOMAIN}"]
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 31536000
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = True
SESSION_COOKIE_AGE = 28800
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
if os.getenv("NOTIFY_TO"):
    DEFAULT_FROM_EMAIL = os.environ["DEFAULT_FROM_EMAIL"]
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_HOST = os.environ["EMAIL_HOST"]
    EMAIL_PORT = int(os.getenv("EMAIL_PORT", "587"))
    EMAIL_HOST_USER = os.environ["EMAIL_HOST_USER"]
    EMAIL_HOST_PASSWORD = os.environ["EMAIL_HOST_PASSWORD"]
    EMAIL_USE_TLS = True
    EMAIL_TIMEOUT = 5
    if not all((DEFAULT_FROM_EMAIL, EMAIL_HOST, EMAIL_HOST_USER, EMAIL_HOST_PASSWORD)):
        raise ImproperlyConfigured("Incomplete SMTP settings")
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"safe": {"format": "{levelname} {name} {message}", "style": "{"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "safe"}},
    "root": {"handlers": ["console"], "level": "INFO"},
    "loggers": {"django": {"handlers": ["console"], "level": "WARNING", "propagate": False}},
}
