import os
import sys
from datetime import timedelta
from pathlib import Path

from django.utils.csp import CSP

import environ
import sentry_sdk
from botocore.client import Config as BotoConfig
from sentry_sdk.integrations.django import DjangoIntegration

BACKEND_DIR = Path(__file__).resolve().parent.parent
BASE_DIR = BACKEND_DIR.parent

# Environment
env = environ.Env()
environ.Env.read_env(os.path.join(BASE_DIR, ".env"), overwrite=True)


AUTH_USER_MODEL = "users.User"

SECRET_KEY = env("SECRET")
SECURE_SSL_REDIRECT = env("FORCE_HTTPS", cast=bool)
SECURE = env("SECURE", cast=bool)
PROTOCOL = "https" if SECURE else "http"
DEBUG = env("DEBUG", cast=bool)

ALLOWED_HOSTS = [x.strip() for x in env("ALLOWED_HOSTS", cast=list)]

ENVIRONMENT = env("ENVIRONMENT")


# Application definition

INSTALLED_APPS = [
    "corsheaders",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.gis",
    "django.contrib.postgres",
    "simple_history",
    "rest_framework",
    "users",
    "common",
    "organisations",
    "responses",
    "surveys",
    "organisation_specific.dsf",
    "stats",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.middleware.csp.ContentSecurityPolicyMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "simple_history.middleware.HistoryRequestMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "sylvasan.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [os.path.join(BACKEND_DIR, "common/admin/templates")],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "django.template.context_processors.csp",
            ],
        },
    },
]

WSGI_APPLICATION = "sylvasan.wsgi.application"

ADMIN_URL = os.environ.get("ADMIN_URL", "admin")

DATABASES = {
    "default": {
        "ENGINE": "django.contrib.gis.db.backends.postgis",
        "USER": env("DB_USER"),
        "NAME": env("DB_NAME"),
        "PASSWORD": env("DB_PASSWORD"),
        "HOST": env("DB_HOST"),
        "PORT": env("DB_PORT"),
        "CONN_MAX_AGE": 60,
        "TEST": {
            # template_postgis must exist with PostGIS already enabled before running tests.
            # This avoids needing CREATE EXTENSION superuser privileges at test time.
            # Local setup: psql -U <superuser> -c "CREATE DATABASE template_postgis;"
            #              psql -U <superuser> -d template_postgis -c "CREATE EXTENSION postgis;"
            "TEMPLATE": "template_postgis",
        },
    },
}

DSF_REF_DB_HOST = env("DSF_REF_DB_HOST", default=None)
if DSF_REF_DB_HOST:
    DATABASES["dsf_ref"] = {
        "ENGINE": "django.db.backends.postgresql",
        "USER": env("DSF_REF_DB_USER"),
        "NAME": env("DSF_REF_DB_NAME"),
        "PASSWORD": env("DSF_REF_DB_PASSWORD"),
        "HOST": env("DSF_REF_DB_HOST"),
        "PORT": env("DSF_REF_DB_PORT"),
        "CONN_MAX_AGE": 60,
    }


# Password validation
# https://docs.djangoproject.com/en/6.0/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]


# Internationalization
# https://docs.djangoproject.com/en/6.0/topics/i18n/

LANGUAGE_CODE = "fr-fr"
LANGUAGES = (("fr", "Français"),)
LOCALE_PATHS = [
    os.path.join(BACKEND_DIR, "templates", "locale"),
]

TIME_ZONE = "Europe/Paris"
USE_I18N = True
USE_L10N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/6.0/howto/static-files/

STATIC_URL = "/platform/static/"
STATIC_ROOT = os.path.join(BACKEND_DIR, "static/")


default_file_storage = env("DEFAULT_FILE_STORAGE")
STORAGES = {
    "default": {
        "BACKEND": default_file_storage,
    },
    "staticfiles": {
        "BACKEND": env("STATICFILES_STORAGE"),
    },
}
if default_file_storage == "storages.backends.s3.S3Storage":
    AWS_ACCESS_KEY_ID = env("CELLAR_KEY")
    AWS_SECRET_ACCESS_KEY = env("CELLAR_SECRET")
    AWS_S3_ENDPOINT_URL = env("CELLAR_HOST")
    AWS_STORAGE_BUCKET_NAME = env("CELLAR_BUCKET_NAME")
    AWS_LOCATION = "media"
    AWS_QUERYSTRING_AUTH = False
    # AWS_QUERYSTRING_EXPIRE = 3600  # 1 heure
    AWS_S3_CLIENT_CONFIG = BotoConfig(
        # signature_version="s3v4",
        request_checksum_calculation="when_required",
        response_checksum_validation="when_required",
    )

MEDIA_ROOT = env("MEDIA_ROOT", default=os.path.join(BACKEND_DIR, "media"))
MEDIA_URL = "/media/"

# Default is 2.5 MB. Raise via DATA_UPLOAD_MAX_MEMORY_SIZE_MB env var when large
# image payloads (pre-compression fix) need to go through. Reset after.
DATA_UPLOAD_MAX_MEMORY_SIZE = env("DATA_UPLOAD_MAX_MEMORY_SIZE_MB", cast=int, default=3) * 1024 * 1024

LOGIN_REDIRECT_URL = "/"
LOGOUT_REDIRECT_URL = "/"
LOGIN_URL = "/s-identifier"

HOSTNAME = env("HOSTNAME")

# Email
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL")
CONTACT_EMAIL = env("CONTACT_EMAIL")
EMAIL_BACKEND = env("EMAIL_BACKEND")

if DEBUG and EMAIL_BACKEND == "django.core.mail.backends.smtp.EmailBackend":
    EMAIL_HOST = "localhost"
    EMAIL_PORT = 1025

ANYMAIL = {
    "SENDINBLUE_API_KEY": env("BREVO_API_KEY", default=None),
}

# Rest framework

REST_FRAMEWORK = {
    "COERCE_DECIMAL_TO_STRING": False,
    "UPLOADED_FILES_USE_URL": True,
    "DEFAULT_RENDERER_CLASSES": (
        "djangorestframework_camel_case.render.CamelCaseJSONRenderer",
        "djangorestframework_camel_case.render.CamelCaseBrowsableAPIRenderer",
    ),
    "DEFAULT_PARSER_CLASSES": (
        "djangorestframework_camel_case.parser.CamelCaseFormParser",
        "djangorestframework_camel_case.parser.CamelCaseMultiPartParser",
        "djangorestframework_camel_case.parser.CamelCaseJSONParser",
    ),
    "JSON_UNDERSCOREIZE": {
        "no_underscore_before_number": True,
        "ignore_fields": ("data", "characteristics"),
    },
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ),
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}


# logging

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "%(asctime)s %(name)-12s %(levelname)-8s %(message)s",
        },
    },
    "handlers": {
        "console": {
            "level": "INFO",
            "class": "logging.StreamHandler",
            "stream": sys.stdout,
            "formatter": "verbose",
        },
    },
    "loggers": {
        "": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": True,
        },
    },
}

# Analytics
MATOMO_ID = env("MATOMO_ID", default=None)

# Sentry
SENTRY_DSN = env("SENTRY_DSN", default=None)
if SENTRY_DSN:
    sentry_sdk.init(
        dsn=SENTRY_DSN,
        integrations=[
            DjangoIntegration(),
        ],
        traces_sample_rate=1.0,
        data_collection={
            "user_info": False,
        },
        send_client_reports=False,
    )

# Cookies and auth

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(days=7),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=365),
    "ROTATE_REFRESH_TOKENS": True,
    "UPDATE_LAST_LOGIN": True,
}

SESSION_COOKIE_AGE = 31536000
SESSION_COOKIE_SECURE = env("SECURE", cast=bool)
SESSION_COOKIE_HTTPONLY = True

CSRF_COOKIE_NAME = "csrftoken"
CSRF_COOKIE_SECURE = env("SECURE", cast=bool)

# Pour le développement on autorise Vue à accéder au backend
DEV_CORS_ORIGINS = [f"http://{x}" for x in env("DEV_FRONTEND_ORIGINS", default="").split(",") if x]
ANDROID_CORS_ORIGINS = ["http://localhost", "https://localhost"]
IOS_CORS_ORIGINS = ["capacitor://localhost"]

CORS_ALLOWED_ORIGINS = DEV_CORS_ORIGINS + ANDROID_CORS_ORIGINS + IOS_CORS_ORIGINS

# le schéma capacitor:// n'est pas supporté par ici
CSRF_TRUSTED_ORIGINS = DEV_CORS_ORIGINS + ANDROID_CORS_ORIGINS

CORS_ALLOW_CREDENTIALS = True
SESSION_COOKIE_SAMESITE = "Lax"

# Authentication
AUTHENTICATION_BACKENDS = [
    "django.contrib.auth.backends.ModelBackend",
]

# Configuration CSP avec nonces
SECURE_CSP = {
    "default-src": [
        CSP.SELF,
        "*.gouv.fr",
        "*.services.clever-cloud.com",
    ],
    "font-src": [
        CSP.SELF,
        "https://data.geopf.fr",
    ],
    "script-src": [
        CSP.SELF,
        CSP.NONCE,
        "*.gouv.fr",
        "https://cdn.jsdelivr.net/",
    ],
    "style-src": [
        CSP.SELF,
        CSP.NONCE,
        "https://cdn.jsdelivr.net/",
    ],
    "img-src": [
        CSP.SELF,
        "*.services.clever-cloud.com",
        "data:",
        "*.nasa.gov",
    ],
    "connect-src": [
        CSP.SELF,
        "*.gouv.fr",
        "https://api.iconify.design",
        "https://api.unisvg.com",
        "https://api.simplesvg.com",
    ]
    + (["ws:"] if DEBUG else []),
}

DSF_OAUTH2_CLIENT_ID = env("DSF_OAUTH2_CLIENT_ID", default=None)
DSF_OAUTH2_PORTAIL_URL = env("DSF_OAUTH2_PORTAIL_URL", default=None)
DSF_OAUTH2_REDIRECT_APP_URI = env("DSF_OAUTH2_REDIRECT_APP_URI", default=None)
DSF_OAUTH2_REDIRECT_WEB_URI = env("DSF_OAUTH2_REDIRECT_WEB_URI", default=None)
DSF_OAUTH2_CLIENT_SECRET = env("DSF_OAUTH2_CLIENT_SECRET", default=None)
DSF_OAUTH2_WEB_SUCCESS_REDIRECT_ROOT = env("DSF_OAUTH2_WEB_SUCCESS_REDIRECT_ROOT", default=None)
