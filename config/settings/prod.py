"""Production settings for the VPS deployment. Set DJANGO_SETTINGS_MODULE=config.settings.prod."""

from .base import *  # noqa: F401,F403
from .base import env

DEBUG = False
ALLOWED_HOSTS = env.list('ALLOWED_HOSTS')  # wajib diisi via env, tidak ada default

# --- Cookie & transport security (lihat RENCANA.md §9) ---
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SECURE = True
SESSION_COOKIE_SAMESITE = env('SESSION_COOKIE_SAMESITE', default='Lax')
CSRF_COOKIE_SECURE = True
CSRF_COOKIE_SAMESITE = env('SESSION_COOKIE_SAMESITE', default='Lax')
SECURE_SSL_REDIRECT = True
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SECURE_HSTS_SECONDS = 60 * 60 * 24 * 30
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

# --- Cloudflare R2 (S3-compatible) untuk file PDF & gambar, lihat RENCANA.md §3 ---
STORAGES = {
    'default': {
        'BACKEND': 'storages.backends.s3.S3Storage',
    },
    'staticfiles': {
        'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage',
    },
}
AWS_ACCESS_KEY_ID = env('R2_ACCESS_KEY_ID')
AWS_SECRET_ACCESS_KEY = env('R2_SECRET_ACCESS_KEY')
AWS_STORAGE_BUCKET_NAME = env('R2_BUCKET_NAME')
AWS_S3_ENDPOINT_URL = env('R2_ENDPOINT_URL')
AWS_S3_CUSTOM_DOMAIN = env('R2_PUBLIC_HOST', default=None)
AWS_DEFAULT_ACL = None
AWS_S3_SIGNATURE_VERSION = 's3v4'

# --- Email produksi (SMTP Gmail/Workspace pesantren, lihat RENCANA.md §7) ---
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
