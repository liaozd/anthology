"""
Django settings for the anthology project.

Every deployment-specific value comes from environment variables; the
defaults are tuned for local development (SQLite, DEBUG on, no providers).
"""
import json
import os
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

BASE_DIR = Path(__file__).resolve().parent.parent


def env(name, default=""):
    return os.environ.get(name, default)


def env_bool(name, default=False):
    return os.environ.get(name, "1" if default else "").strip().lower() in ("1", "true", "yes")


def env_int(name, default):
    try:
        return int(os.environ.get(name, ""))
    except ValueError:
        return default


def env_float(name, default):
    try:
        return float(os.environ.get(name, ""))
    except ValueError:
        return default


def env_json(name, default):
    raw = os.environ.get(name)
    if not raw:
        return default
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return default


def env_list(name, default=""):
    return [item.strip() for item in env(name, default).split(",") if item.strip()]


SECRET_KEY = env("SECRET_KEY", "django-insecure-dev-key-change-me")
DEBUG = env_bool("DEBUG", True)
ALLOWED_HOSTS = env_list("ALLOWED_HOSTS", "localhost,127.0.0.1")

INSTALLED_APPS = [
    "unfold",  # modern admin theme; must precede django.contrib.admin
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "whitenoise.runserver_nostatic",
    "django.contrib.staticfiles",
    "django.contrib.sitemaps",
    # public API
    "rest_framework",
    "drf_spectacular",
    # platform apps
    "common",
    "gallery",
    "llm_gateway",
    "api",
    # bid demo apps (one app per Upwork demo)
    "demos.hello_llm",
    "demos.vosynverse",
    "corsheaders",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "common.middleware.AnthologyLocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    # expired accounts (valid_until in the past) are treated as anonymous
    "common.middleware.ValidUntilMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "common.middleware.LanguageVaryMiddleware",
]

ROOT_URLCONF = "anthology.urls"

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
                "common.context_processors.canonical_origin",
                "common.context_processors.icp_filing_number",
            ],
        },
    },
]

WSGI_APPLICATION = "anthology.wsgi.application"


# Database: DATABASE_URL (sqlite:///path or postgres://user:pass@host:port/name)
# or SQLite fallback at BASE_DIR/db.sqlite3.

def _parse_database_url(url):
    if url.startswith("sqlite://"):
        path = url[len("sqlite://"):]
        while path.startswith("//"):
            path = path[1:]
        return {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": path,
            # single-writer DB behind a threaded server: wait on locks instead
            # of failing fast under concurrent gateway writes
            "OPTIONS": {"timeout": 20},
        }
    parsed = urlparse(url)
    if parsed.scheme not in ("postgres", "postgresql"):
        raise ValueError(f"Unsupported DATABASE_URL scheme: {parsed.scheme}")
    options = {}
    # ?sslmode=require (or verify-full, ...) is handed straight to libpq; it
    # matters whenever the database is reached over the public internet.
    sslmode = parse_qs(parsed.query).get("sslmode", [""])[0]
    if sslmode:
        options["sslmode"] = sslmode
    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": parsed.path.lstrip("/"),
        "USER": unquote(parsed.username or ""),
        "PASSWORD": unquote(parsed.password or ""),
        "HOST": parsed.hostname or "",
        "PORT": parsed.port or 5432,
        "OPTIONS": options,
        # A remote database pays several round trips per connect; keep one
        # connection alive per worker thread instead of reconnecting per request.
        "CONN_MAX_AGE": env_int("DB_CONN_MAX_AGE", 60),
    }


_db_url = env("DATABASE_URL")
if _db_url:
    DATABASES = {"default": _parse_database_url(_db_url)}
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }


# Cache: in-process memory (LocMem). Redis is deliberately deferred — swap the
# backend via CACHE_BACKEND when a multi-process setup actually needs it.
CACHES = {
    "default": {
        "BACKEND": env(
            "CACHE_BACKEND", "django.core.cache.backends.locmem.LocMemCache"
        ),
        "LOCATION": "anthology-default",
    }
}


AUTH_USER_MODEL = "common.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Auth flow: no registration anywhere; accounts are issued via the admin.
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "home"
LOGOUT_REDIRECT_URL = "home"


# Internationalization
LANGUAGE_CODE = "en"
LANGUAGES = [
    ("en", "English"),
    ("zh-hans", "简体中文"),
]
LOCALE_PATHS = [BASE_DIR / "locale"]
TIME_ZONE = "Asia/Shanghai"
USE_I18N = True
USE_TZ = True
LANGUAGE_COOKIE_NAME = "anthology_lang"
LANGUAGE_COOKIE_SECURE = env_bool("LANGUAGE_COOKIE_SECURE", not DEBUG)
LANGUAGE_COOKIE_HTTPONLY = True
LANGUAGE_COOKIE_SAMESITE = "Lax"


# Static files (whitenoise serves them; no separate static server)
STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": (
            "whitenoise.storage.CompressedManifestStaticFilesStorage"
            if not DEBUG
            else "django.contrib.staticfiles.storage.StaticFilesStorage"
        )
    },
}


# Security (TLS is terminated by a fronting gateway in production)
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
# Secure cookies default on outside DEBUG (required once TLS fronts the app).
# Set SESSION_COOKIE_SECURE=0 when serving plain HTTP (e.g. first bring-up on
# a raw IP:port) or browsers will silently drop the session cookie.
SESSION_COOKIE_SECURE = env_bool("SESSION_COOKIE_SECURE", not DEBUG)
CSRF_COOKIE_SECURE = env_bool("CSRF_COOKIE_SECURE", not DEBUG)

CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS")

# Canonical origin used in <link rel="canonical">; set to the public site URL
# (e.g. https://anthology.lumiq.top) once TLS fronts the app so bare-IP and
# domain entries don't compete for indexing. Falls back to the request host.
CANONICAL_ORIGIN = env("CANONICAL_ORIGIN")

# ICP filing number shown in the public footer; empty disables the MIIT link.
ICP_FILING_NUMBER = env("ICP_FILING_NUMBER")

# XFrameOptions keeps Django's default DENY: platform pages are never framed
# by anyone. The platform only acts as the *parent* of iframes (the embed host
# pages); the framed applications decide their own frame-ancestors policy.


# CORS: external frontends (EdgeOne-deployed React/Vue) that may call the APIs.
CORS_ALLOWED_ORIGINS = env_json("CORS_ALLOWED_ORIGINS", [])


# --- Public API (/api/v1/) --------------------------------------------------

REST_FRAMEWORK = {
    # Read-only JSON API; the interactive experience lives in /api/docs/
    # (Swagger UI), so the browsable renderer is deliberately disabled.
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
    # Uniform {"error": {...}} envelope for every DRF-raised error (404/405/...).
    "EXCEPTION_HANDLER": "api.exceptions.public_exception_handler",
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Anthology Public API",
    "DESCRIPTION": "Read-only public API for the Anthology bid-demo gallery.",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
}


# --- LLM gateway -----------------------------------------------------------

# Upstream providers: enable one per provider by setting LLM_<NAME>_API_KEY
# (base URL optional, falls back to the well-known default). Extra/override
# providers can be injected as JSON via LLM_PROVIDERS_JSON.
_DEFAULT_PROVIDER_BASE_URLS = {
    "openai": "https://api.openai.com/v1",
    "deepseek": "https://api.deepseek.com/v1",
    "qwen": "https://dashscope.aliyuncs.com/compatible-mode/v1",
    "kimi": "https://api.moonshot.cn/v1",
    "glm": "https://open.bigmodel.cn/api/paas/v4",
    "anthropic": "https://api.anthropic.com/v1",
}


def _llm_providers():
    providers = {}
    for name, default_base in _DEFAULT_PROVIDER_BASE_URLS.items():
        api_key = env(f"LLM_{name.upper()}_API_KEY")
        if api_key:
            providers[name] = {
                "base_url": env(f"LLM_{name.upper()}_BASE_URL", default_base),
                "api_key": api_key,
            }
    providers.update(env_json("LLM_PROVIDERS_JSON", {}))
    return providers


LLM_PROVIDERS = _llm_providers()

# Retry policy for upstream calls (network errors and 5xx only)
LLM_GATEWAY_RETRY_ATTEMPTS = env_int("LLM_GATEWAY_RETRY_ATTEMPTS", 3)
LLM_GATEWAY_RETRY_BACKOFF = env_float("LLM_GATEWAY_RETRY_BACKOFF", 0.5)
LLM_GATEWAY_TIMEOUT = env_float("LLM_GATEWAY_TIMEOUT", 300)

# Base URL demos use to reach the gateway (loopback in dev/compose)
ANTHOLOGY_GATEWAY_URL = env("ANTHOLOGY_GATEWAY_URL", "http://127.0.0.1:8000/api/llm/v1")

# Per-demo gateway tokens (issued via the admin, pasted into env by the operator)
HELLO_LLM_GATEWAY_TOKEN = env("HELLO_LLM_GATEWAY_TOKEN")
VOSYNVERSE_GATEWAY_TOKEN = env("VOSYNVERSE_GATEWAY_TOKEN")


DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
