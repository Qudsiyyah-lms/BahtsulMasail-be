"""Local development settings. Run with DJANGO_SETTINGS_MODULE=config.settings.dev (default)."""

from .base import *  # noqa: F401,F403
from .base import env

DEBUG = env.bool('DJANGO_DEBUG', default=True)
ALLOWED_HOSTS = env.list('ALLOWED_HOSTS', default=['localhost', '127.0.0.1'])

CORS_ALLOWED_ORIGINS = env.list(
    'CORS_ALLOWED_ORIGINS',
    default=['http://localhost:3000', 'http://127.0.0.1:3000'],
)
CSRF_TRUSTED_ORIGINS = env.list(
    'CSRF_TRUSTED_ORIGINS',
    default=['http://localhost:3000', 'http://127.0.0.1:3000'],
)

# File PDF/gambar disimpan di disk lokal saat dev, bukan R2 — lebih cepat untuk iterasi.
DEFAULT_FILE_STORAGE = 'django.core.files.storage.FileSystemStorage'
