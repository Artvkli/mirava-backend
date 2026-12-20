"""Private HTTP staging behind the Compose proxy."""
from .production import *

CSRF_TRUSTED_ORIGINS = [f"http://{DOMAIN}"]
SECURE_PROXY_SSL_HEADER = None
SECURE_SSL_REDIRECT = False
SECURE_HSTS_SECONDS = 0
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = False
