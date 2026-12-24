import os
from pathlib import Path
import dj_database_url

BASE_DIR = Path(__file__).resolve().parent.parent
MANAGED_HOST = bool(os.getenv('VERCEL') or os.getenv('RENDER'))
DEBUG = os.getenv('DEBUG', '0' if MANAGED_HOST else '1') == '1'
SECRET_KEY = os.getenv('SECRET_KEY', 'tabletap-local-development-key-change-in-production')
if not DEBUG and (SECRET_KEY == 'tabletap-local-development-key-change-in-production' or len(SECRET_KEY) < 50):
    raise RuntimeError('Set SECRET_KEY to a private random value of at least 50 characters when DEBUG=0.')
VERCEL_URL = os.getenv('VERCEL_URL', '')
PLATFORM_ADMIN_USERNAME = os.getenv('PLATFORM_ADMIN_USERNAME','').strip()
HOST_VALUES = os.getenv('ALLOWED_HOSTS', 'localhost,127.0.0.1,testserver' if DEBUG else '').split(',')
ALLOWED_HOSTS = [host.strip().lower() for host in HOST_VALUES if host.strip()]
for host in (VERCEL_URL, os.getenv('VERCEL_PROJECT_PRODUCTION_URL', ''), os.getenv('RENDER_EXTERNAL_HOSTNAME', '')):
    if host and host.strip().lower() not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append(host.strip().lower())
if not DEBUG and not ALLOWED_HOSTS:
    raise RuntimeError('Set ALLOWED_HOSTS to the exact public hostnames served by this deployment.')
CSRF_TRUSTED_ORIGINS = [origin.strip() for origin in os.getenv('CSRF_TRUSTED_ORIGINS', '').split(',') if origin.strip()]
for host in ALLOWED_HOSTS:
    if host not in {'localhost', '127.0.0.1', 'testserver'} and not host.startswith('.'):
        origin=f'https://{host}'
        if origin not in CSRF_TRUSTED_ORIGINS:
            CSRF_TRUSTED_ORIGINS.append(origin)
SITE_BASE_URL = os.getenv('SITE_BASE_URL') or (f'https://{VERCEL_URL}' if VERCEL_URL else 'http://127.0.0.1:8000')
REDIS_URL = os.getenv('REDIS_URL', '').strip()
if not DEBUG and not REDIS_URL:
    raise RuntimeError('Set REDIS_URL to a shared Redis/Valkey cache before running production. Shared rate limits require it.')
CACHES = {'default': {
    'BACKEND': 'django.core.cache.backends.redis.RedisCache' if REDIS_URL else 'django.core.cache.backends.locmem.LocMemCache',
    'LOCATION': REDIS_URL or 'tabletap-local-cache',
    'KEY_PREFIX': 'tabletap',
    'TIMEOUT': 300,
}}
RATE_LIMIT_TRUST_PROXY_HEADERS = os.getenv('RATE_LIMIT_TRUST_PROXY_HEADERS', '1' if os.getenv('VERCEL') else '0') == '1'
INSTALLED_APPS = ['django.contrib.admin','django.contrib.auth','django.contrib.contenttypes','django.contrib.sessions','django.contrib.messages','django.contrib.staticfiles','accounts','menu','tables','orders','analytics','core']
MIDDLEWARE = ['django.middleware.security.SecurityMiddleware','whitenoise.middleware.WhiteNoiseMiddleware','django.contrib.sessions.middleware.SessionMiddleware','django.middleware.common.CommonMiddleware','django.middleware.csrf.CsrfViewMiddleware','django.contrib.auth.middleware.AuthenticationMiddleware','core.rate_limit.RequestRateLimitMiddleware','accounts.middleware.TenantSubscriptionMiddleware','django.contrib.messages.middleware.MessageMiddleware','django.middleware.clickjacking.XFrameOptionsMiddleware']
ROOT_URLCONF = 'config.urls'
TEMPLATES = [{'BACKEND':'django.template.backends.django.DjangoTemplates','DIRS':[BASE_DIR/'templates'],'APP_DIRS':True,'OPTIONS':{'context_processors':['django.template.context_processors.request','django.contrib.auth.context_processors.auth','django.contrib.messages.context_processors.messages']}}]
WSGI_APPLICATION = 'config.wsgi.application'
DATABASES = {'default': dj_database_url.config(default=f'sqlite:///{BASE_DIR / "db.sqlite3"}', conn_max_age=int(os.getenv('DB_CONN_MAX_AGE', '0' if os.getenv('VERCEL') else '60')), conn_health_checks=True)}
AUTH_PASSWORD_VALIDATORS = [
    {'NAME':'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME':'django.contrib.auth.password_validation.MinimumLengthValidator','OPTIONS':{'min_length':10}},
    {'NAME':'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME':'django.contrib.auth.password_validation.NumericPasswordValidator'},
]
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Africa/Nairobi'
USE_I18N = True
USE_TZ = True
STATIC_URL = '/static/'
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR/'media'
STATICFILES_DIRS = [BASE_DIR/'static']
STATIC_ROOT = BASE_DIR/'staticfiles'
STORAGES = {'default': {'BACKEND':'django.core.files.storage.FileSystemStorage'}, 'staticfiles': {'BACKEND':'whitenoise.storage.CompressedStaticFilesStorage'}}
# Vercel can collect static assets directly from Django's configured finders.
WHITENOISE_USE_FINDERS = True
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
LOGIN_URL = 'accounts:login'
LOGIN_REDIRECT_URL = 'accounts:redirect'
SECURE_PROXY_SSL_HEADER=('HTTP_X_FORWARDED_PROTO','https')
SESSION_COOKIE_SECURE=not DEBUG
SESSION_COOKIE_HTTPONLY=True
SESSION_COOKIE_SAMESITE='Lax'
SESSION_COOKIE_AGE=43200
CSRF_COOKIE_SECURE=not DEBUG
CSRF_COOKIE_SAMESITE='Lax'
SECURE_SSL_REDIRECT=(os.getenv('SECURE_SSL_REDIRECT','1' if not DEBUG else '0')=='1')
SECURE_HSTS_SECONDS=int(os.getenv('SECURE_HSTS_SECONDS','31536000' if not DEBUG else '0'))
SECURE_HSTS_INCLUDE_SUBDOMAINS=False
SECURE_HSTS_PRELOAD=False
SECURE_REFERRER_POLICY='strict-origin-when-cross-origin'
SECURE_CROSS_ORIGIN_OPENER_POLICY='same-origin'
SECURE_CONTENT_TYPE_NOSNIFF=True
X_FRAME_OPTIONS='DENY'
DATA_UPLOAD_MAX_MEMORY_SIZE=6*1024*1024
DATA_UPLOAD_MAX_NUMBER_FIELDS=1000
LOGGING={'version':1,'disable_existing_loggers':False,'handlers':{'console':{'class':'logging.StreamHandler'}},'root':{'handlers':['console'],'level':os.getenv('LOG_LEVEL','INFO')}}
