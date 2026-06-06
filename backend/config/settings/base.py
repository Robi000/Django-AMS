from datetime import timedelta
from pathlib import Path

import environ
from django.core.exceptions import ImproperlyConfigured

from apps.core.constants import (
    ALLOWED_UPLOAD_EXTENSIONS as DEFAULT_ALLOWED_UPLOAD_EXTENSIONS,
)
from apps.core.constants import (
    DEFAULT_MAX_UPLOAD_SIZE_BYTES,
)

BASE_DIR = Path(__file__).resolve().parents[2]
APPS_DIR = BASE_DIR / "apps"
LOG_DIR = BASE_DIR / "logs"
ENV_FILE = BASE_DIR / ".env"

env = environ.Env(DEBUG=(bool, False), DATABASE_ENGINE=(str, "sqlite"))

if ENV_FILE.exists():
    environ.Env.read_env(ENV_FILE)

LOG_DIR.mkdir(parents=True, exist_ok=True)


def env_list(name, default=None):
    value = env(name, default="")
    if not value:
        return list(default or [])
    return [item.strip() for item in value.split(",") if item.strip()]


def _normalize_extensions(extensions):
    normalized = set()
    for extension in extensions:
        clean_extension = extension.strip().lower()
        if not clean_extension:
            continue
        if not clean_extension.startswith("."):
            clean_extension = f".{clean_extension}"
        normalized.add(clean_extension)
    return frozenset(normalized)


SECRET_KEY = env("SECRET_KEY")
DEBUG = env.bool("DEBUG", default=False)
ALLOWED_HOSTS = env_list("ALLOWED_HOSTS")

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
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    "django_filters",
    "drf_spectacular",
    "corsheaders",
    "simple_history",
    "axes",
    "auditlog",
    "django_celery_beat",
]

LOCAL_APPS = [
    "apps.accounts.apps.AccountsConfig",
    "apps.approvals.apps.ApprovalsConfig",
    "apps.certificates.apps.CertificatesConfig",
    "apps.documents.apps.DocumentsConfig",
    "apps.finance.apps.FinanceConfig",
    "apps.jobs.apps.JobsConfig",
    "apps.members.apps.MembersConfig",
    "apps.publications.apps.PublicationsConfig",
    "apps.reports.apps.ReportsConfig",
    "apps.core.apps.CoreConfig",
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "simple_history.middleware.HistoryRequestMiddleware",
    "auditlog.middleware.AuditlogMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "axes.middleware.AxesMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

DATABASE_ENGINE = env("DATABASE_ENGINE", default="sqlite").lower()
DATABASE_URL = env("DATABASE_URL", default="")

if DATABASE_ENGINE == "sqlite":
    if DATABASE_URL:
        DATABASES = {"default": env.db("DATABASE_URL")}
    else:
        DATABASES = {
            "default": {
                "ENGINE": "django.db.backends.sqlite3",
                "NAME": BASE_DIR / "db.sqlite3",
            }
        }
elif DATABASE_ENGINE == "mysql":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.mysql",
            "NAME": env("MYSQL_DATABASE"),
            "USER": env("MYSQL_USER"),
            "PASSWORD": env("MYSQL_PASSWORD"),
            "HOST": env("MYSQL_HOST", default="127.0.0.1"),
            "PORT": env("MYSQL_PORT", default="3306"),
            "CONN_MAX_AGE": env.int("DATABASE_CONN_MAX_AGE", default=60),
            "OPTIONS": {
                "charset": "utf8mb4",
                "init_command": "SET sql_mode='STRICT_TRANS_TABLES'",
                "connect_timeout": 10,
            },
            "TEST": {
                "CHARSET": "utf8mb4",
                "COLLATION": "utf8mb4_unicode_ci",
            },
        }
    }
else:
    raise ImproperlyConfigured(
        "DATABASE_ENGINE must be either 'sqlite' or 'mysql'."
    )

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
AUTH_USER_MODEL = "accounts.User"

LANGUAGE_CODE = "en-us"
TIME_ZONE = env("TIME_ZONE", default="Africa/Addis_Ababa")
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

configured_upload_extensions = env_list("ALLOWED_UPLOAD_EXTENSIONS")
ALLOWED_UPLOAD_EXTENSIONS = (
    _normalize_extensions(configured_upload_extensions)
    if configured_upload_extensions
    else DEFAULT_ALLOWED_UPLOAD_EXTENSIONS
)
MAX_UPLOAD_SIZE_BYTES = env.int(
    "MAX_UPLOAD_SIZE_BYTES",
    default=DEFAULT_MAX_UPLOAD_SIZE_BYTES,
)
DATA_UPLOAD_MAX_MEMORY_SIZE = MAX_UPLOAD_SIZE_BYTES
FILE_UPLOAD_MAX_MEMORY_SIZE = MAX_UPLOAD_SIZE_BYTES
FILE_UPLOAD_PERMISSIONS = 0o644
FILE_UPLOAD_DIRECTORY_PERMISSIONS = 0o755

AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesStandaloneBackend",
    "django.contrib.auth.backends.ModelBackend",
]

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "UserAttributeSimilarityValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation." "MinimumLengthValidator"
        ),
        "OPTIONS": {"min_length": 12},
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "CommonPasswordValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "NumericPasswordValidator"
        ),
    },
]

API_DEFAULT_VERSION = env("API_DEFAULT_VERSION", default="v1")
API_ALLOWED_VERSIONS = env_list(
    "API_ALLOWED_VERSIONS",
    default=["v1"],
)
API_PAGE_SIZE = env.int("API_PAGE_SIZE", default=20)
API_MAX_PAGE_SIZE = env.int("API_MAX_PAGE_SIZE", default=100)

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "apps.accounts.api.authentication.SecurityStampJWTAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_PAGINATION_CLASS": (
        "apps.core.pagination.StandardResultsSetPagination"
    ),
    "PAGE_SIZE": API_PAGE_SIZE,
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ],
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
    ],
    "DEFAULT_PARSER_CLASSES": [
        "rest_framework.parsers.JSONParser",
        "rest_framework.parsers.MultiPartParser",
        "rest_framework.parsers.FormParser",
    ],
    "DEFAULT_VERSIONING_CLASS": (
        "rest_framework.versioning.URLPathVersioning"
    ),
    "DEFAULT_VERSION": API_DEFAULT_VERSION,
    "ALLOWED_VERSIONS": API_ALLOWED_VERSIONS,
    "VERSION_PARAM": "version",
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "EXCEPTION_HANDLER": "apps.core.exceptions.custom_exception_handler",
    "DEFAULT_THROTTLE_RATES": {
        "login": env("LOGIN_THROTTLE_RATE", default="5/min"),
        "registration": env("REGISTRATION_THROTTLE_RATE", default="3/hour"),
        "password_reset": env(
            "PASSWORD_RESET_THROTTLE_RATE", default="3/hour"
        ),
    },
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(
        minutes=env.int("SIMPLE_JWT_ACCESS_MINUTES", default=15)
    ),
    "REFRESH_TOKEN_LIFETIME": timedelta(
        days=env.int("SIMPLE_JWT_REFRESH_DAYS", default=7)
    ),
    "ROTATE_REFRESH_TOKENS": env.bool(
        "SIMPLE_JWT_ROTATE_REFRESH_TOKENS",
        default=True,
    ),
    "BLACKLIST_AFTER_ROTATION": env.bool(
        "SIMPLE_JWT_BLACKLIST_AFTER_ROTATION",
        default=True,
    ),
    "UPDATE_LAST_LOGIN": env.bool(
        "SIMPLE_JWT_UPDATE_LAST_LOGIN",
        default=True,
    ),
    "ALGORITHM": env("SIMPLE_JWT_ALGORITHM", default="HS256"),
    "SIGNING_KEY": env("SIMPLE_JWT_SIGNING_KEY", default="") or SECRET_KEY,
    "VERIFYING_KEY": env("SIMPLE_JWT_VERIFYING_KEY", default=""),
    "AUDIENCE": env("SIMPLE_JWT_AUDIENCE", default="") or None,
    "ISSUER": env("SIMPLE_JWT_ISSUER", default="environmental-ams"),
    "AUTH_HEADER_TYPES": ("Bearer",),
    "AUTH_HEADER_NAME": "HTTP_AUTHORIZATION",
    "USER_ID_FIELD": "id",
    "USER_ID_CLAIM": "user_id",
    "TOKEN_TYPE_CLAIM": "token_type",
    "JTI_CLAIM": "jti",
    "TOKEN_OBTAIN_SERIALIZER": (
        "apps.accounts.api.serializers.EmailTokenObtainPairSerializer"
    ),
}

PASSWORD_RESET_TIMEOUT = env.int("PASSWORD_RESET_TIMEOUT", default=3600)

SPECTACULAR_SETTINGS = {
    "TITLE": "Environmental AMS API",
    "DESCRIPTION": (
        "Versioned backend API platform for the Environmental Association "
        "Management System. The API supports JWT authentication, committee "
        "governance, member lifecycle management, generic approval workflows, "
        "publications, jobs, QR certificate verification, secure document "
        "access, immutable finance tracking, reports, dashboards, CSV "
        "exports, "
        "and audit-safe workflows. Developer integration guidance lives under "
        "backend/docs/api/."
    ),
    "VERSION": "0.2.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "SERVE_PERMISSIONS": ["rest_framework.permissions.AllowAny"],
    "COMPONENT_SPLIT_REQUEST": True,
    "SCHEMA_PATH_PREFIX": r"/api/v[0-9]",
    "SECURITY": [{"jwtAuth": []}],
    "CONTACT": {
        "name": "Environmental AMS Backend Team",
        "email": "support@example.com",
    },
    "LICENSE": {"name": "Proprietary"},
    "SERVERS": [
        {"url": "/api/v1", "description": "Current versioned API"},
        {
            "url": "/api/v2",
            "description": "Reserved for future breaking changes",
        },
    ],
    "TAGS": [
        {
            "name": "Authentication",
            "description": "JWT token lifecycle endpoints.",
        },
        {
            "name": "Accounts",
            "description": "Authenticated user profile and identity data.",
        },
        {
            "name": "Core",
            "description": "Core API platform endpoints.",
        },
        {
            "name": "Members",
            "description": "Membership application and lifecycle endpoints.",
        },
        {
            "name": "Approvals",
            "description": "Generic governance approval engine endpoints.",
        },
        {
            "name": "Certificates",
            "description": "QR-based certificate issuance and verification.",
        },
        {
            "name": "Documents",
            "description": "Governance-grade versioned document control.",
        },
        {
            "name": "Finance",
            "description": "Immutable financial governance endpoints.",
        },
        {
            "name": "Publications",
            "description": "Committee-governed publication endpoints.",
        },
        {
            "name": "Jobs",
            "description": "Committee-governed job board endpoints.",
        },
        {
            "name": "Reports",
            "description": "Central governance reporting and dashboards.",
        },
        {
            "name": "Dashboards",
            "description": "Compact committee and finance dashboard payloads.",
        },
        {
            "name": "Uploads",
            "description": (
                "Multipart upload and secure file streaming contracts."
            ),
        },
    ],
    "SWAGGER_UI_SETTINGS": {
        "deepLinking": True,
        "displayOperationId": True,
        "persistAuthorization": True,
    },
    "REDOC_UI_SETTINGS": {
        "hideDownloadButton": False,
        "nativeScrollbars": True,
    },
    "ENUM_NAME_OVERRIDES": {
        "MembershipStatusEnum": "apps.core.choices.MembershipStatus.choices",
        "ApprovalStatusEnum": "apps.core.choices.ApprovalStatus.choices",
        "PaymentStatusEnum": "apps.members.models.PaymentStatus.choices",
        "RenewalStatusEnum": "apps.members.models.RenewalStatus.choices",
        "DocumentVerificationStatusEnum": (
            "apps.members.models.DocumentVerificationStatus.choices"
        ),
        "PublicationLifecycleStatusEnum": (
            "apps.publications.models.PublicationStatus.choices"
        ),
        "PublicationVisibilityEnum": (
            "apps.publications.models.PublicationVisibility.choices"
        ),
        "PublicationReactionTypeEnum": (
            "apps.publications.models.ReactionType.choices"
        ),
        "PublicationReviewDecisionEnum": (
            "apps.publications.models.ReviewDecision.choices"
        ),
        "ApprovalVoteDecisionEnum": (
            "apps.approvals.models.APPROVAL_VOTE_DECISION_CHOICES"
        ),
        "CertificateStatusEnum": (
            "apps.certificates.models.CertificateStatus.choices"
        ),
        "CertificateVerificationResultEnum": (
            "apps.certificates.models.VerificationResult.choices"
        ),
        "DocumentStatusEnum": "apps.core.choices.DocumentStatus.choices",
        "DocumentVisibilityLevelEnum": (
            "apps.documents.models.DocumentVisibilityLevel.choices"
        ),
        "JobStatusEnum": "apps.jobs.models.JobStatus.choices",
        "JobVisibilityEnum": "apps.jobs.models.JobVisibility.choices",
        "EmploymentTypeEnum": "apps.jobs.models.EmploymentType.choices",
        "ExperienceLevelEnum": "apps.jobs.models.ExperienceLevel.choices",
        "FinanceTransactionTypeEnum": (
            "apps.finance.models.FinanceTransactionType.choices"
        ),
        "FinanceIncomeStatusEnum": (
            "apps.finance.models.IncomeStatus.choices"
        ),
        "FinanceExpenseStatusEnum": (
            "apps.finance.models.ExpenseStatus.choices"
        ),
        "FinancePaymentMethodEnum": (
            "apps.finance.models.PaymentMethod.choices"
        ),
        "FinanceAdjustmentStatusEnum": (
            "apps.finance.models.AdjustmentStatus.choices"
        ),
        "FinanceAttachmentTypeEnum": (
            "apps.finance.models.AttachmentType.choices"
        ),
    },
}

CORS_ALLOWED_ORIGINS = env_list("CORS_ALLOWED_ORIGINS")
CORS_ALLOW_CREDENTIALS = env.bool("CORS_ALLOW_CREDENTIALS", default=True)
CORS_ALLOW_ALL_ORIGINS = False
CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS")

SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = env.bool("CSRF_COOKIE_HTTPONLY", default=True)
SESSION_COOKIE_SECURE = env.bool("SESSION_COOKIE_SECURE", default=False)
CSRF_COOKIE_SECURE = env.bool("CSRF_COOKIE_SECURE", default=False)
SESSION_COOKIE_SAMESITE = env("SESSION_COOKIE_SAMESITE", default="Lax")
CSRF_COOKIE_SAMESITE = env("CSRF_COOKIE_SAMESITE", default="Lax")
X_FRAME_OPTIONS = "DENY"
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin"

AXES_ENABLED = env.bool("AXES_ENABLED", default=True)
AXES_HANDLER = "axes.handlers.database.AxesDatabaseHandler"
AXES_FAILURE_LIMIT = env.int("AXES_FAILURE_LIMIT", default=5)
AXES_COOLOFF_TIME = timedelta(hours=env.int("AXES_COOLOFF_HOURS", default=1))
AXES_LOCK_OUT_AT_FAILURE = True
AXES_RESET_ON_SUCCESS = True
AXES_USERNAME_FORM_FIELD = "email"
AXES_LOCKOUT_PARAMETERS = ["ip_address"]
AXES_IPWARE_META_PRECEDENCE_ORDER = [
    "HTTP_X_FORWARDED_FOR",
    "REMOTE_ADDR",
]

AUDITLOG_INCLUDE_ALL_MODELS = False
AUDITLOG_DISABLE_ON_RAW_SAVE = True

REDIS_URL = env("REDIS_URL", default="redis://localhost:6379/0")
CACHE_BACKEND = env("CACHE_BACKEND", default="locmem").lower()

if CACHE_BACKEND == "locmem":
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": env(
                "CACHE_LOCATION",
                default="environmental-ams-local",
            ),
        }
    }
elif CACHE_BACKEND == "redis":
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.redis.RedisCache",
            "LOCATION": env("CACHE_REDIS_URL", default=REDIS_URL),
            "KEY_PREFIX": env("CACHE_KEY_PREFIX", default="environmental_ams"),
            "TIMEOUT": env.int("CACHE_TIMEOUT_SECONDS", default=300),
        }
    }
else:
    raise ImproperlyConfigured(
        "CACHE_BACKEND must be either 'locmem' or 'redis'."
    )

CELERY_BROKER_URL = env("CELERY_BROKER_URL", default="") or REDIS_URL
CELERY_RESULT_BACKEND = (
    env("CELERY_RESULT_BACKEND", default="") or CELERY_BROKER_URL
)
CELERY_TIMEZONE = TIME_ZONE
CELERY_ENABLE_UTC = True
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_TIME_LIMIT = env.int("CELERY_TASK_TIME_LIMIT", default=30 * 60)
CELERY_TASK_SOFT_TIME_LIMIT = env.int(
    "CELERY_TASK_SOFT_TIME_LIMIT",
    default=25 * 60,
)
CELERY_TASK_ALWAYS_EAGER = env.bool(
    "CELERY_TASK_ALWAYS_EAGER",
    default=False,
)
CELERY_WORKER_SEND_TASK_EVENTS = True
CELERY_TASK_SEND_SENT_EVENT = True

EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = env("EMAIL_HOST", default="localhost")
EMAIL_PORT = env.int("EMAIL_PORT", default=25)
EMAIL_HOST_USER = env("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", default="")
EMAIL_USE_TLS = env.bool("EMAIL_USE_TLS", default=False)
DEFAULT_FROM_EMAIL = env(
    "DEFAULT_FROM_EMAIL",
    default="Environmental AMS <noreply@example.com>",
)

LOG_LEVEL = env("LOG_LEVEL", default="INFO")
DJANGO_LOG_LEVEL = env("DJANGO_LOG_LEVEL", default=LOG_LEVEL)
SECURITY_LOG_LEVEL = env("SECURITY_LOG_LEVEL", default="WARNING")

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": (
                "%(asctime)s %(levelname)s %(name)s "
                "%(process)d %(thread)d %(message)s"
            )
        },
        "simple": {"format": "%(levelname)s %(name)s %(message)s"},
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "simple",
            "level": LOG_LEVEL,
        },
        "django_file": {
            "class": "logging.handlers.RotatingFileHandler",
            "filename": str(LOG_DIR / "django.log"),
            "maxBytes": env.int(
                "LOG_MAX_BYTES",
                default=5 * 1024 * 1024,
            ),
            "backupCount": env.int("LOG_BACKUP_COUNT", default=5),
            "formatter": "verbose",
            "level": DJANGO_LOG_LEVEL,
            "encoding": "utf-8",
        },
        "errors_file": {
            "class": "logging.handlers.RotatingFileHandler",
            "filename": str(LOG_DIR / "errors.log"),
            "maxBytes": env.int(
                "LOG_MAX_BYTES",
                default=5 * 1024 * 1024,
            ),
            "backupCount": env.int("LOG_BACKUP_COUNT", default=5),
            "formatter": "verbose",
            "level": "ERROR",
            "encoding": "utf-8",
        },
    },
    "root": {
        "handlers": ["console", "django_file"],
        "level": LOG_LEVEL,
    },
    "loggers": {
        "django": {
            "handlers": ["console", "django_file"],
            "level": DJANGO_LOG_LEVEL,
            "propagate": False,
        },
        "django.request": {
            "handlers": ["console", "errors_file"],
            "level": "ERROR",
            "propagate": False,
        },
        "django.security": {
            "handlers": ["console", "errors_file"],
            "level": SECURITY_LOG_LEVEL,
            "propagate": False,
        },
        "axes": {
            "handlers": ["console", "django_file"],
            "level": SECURITY_LOG_LEVEL,
            "propagate": False,
        },
    },
}
