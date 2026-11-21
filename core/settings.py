"""Настройки проекта. Все секреты и параметры берутся из переменных окружения (.env)."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

try:  # локально читаем .env; в Docker переменные приходят из env_file
    from dotenv import load_dotenv

    load_dotenv(BASE_DIR / ".env")
except ImportError:  # pragma: no cover
    pass


def env(name, default=""):
    return os.environ.get(name, default)


def env_bool(name, default=False):
    value = os.environ.get(name)
    if value is None or value == "":
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def env_int(name, default):
    value = os.environ.get(name, "")
    return int(value) if value.strip() else default


def env_list(name, default=""):
    raw = os.environ.get(name, default)
    return [item.strip() for item in raw.split(",") if item.strip()]


# --- Django ---------------------------------------------------------------

SECRET_KEY = env("DJANGO_SECRET_KEY", "dev-insecure-change-me")
DEBUG = env_bool("DJANGO_DEBUG", True)
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")
CSRF_TRUSTED_ORIGINS = env_list("DJANGO_CSRF_TRUSTED_ORIGINS")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "catalog",
    "bot",
    "web",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "web.middleware.SiteLanguageMiddleware",
]

ROOT_URLCONF = "core.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "web.context.site",
            ],
        },
    },
]

WSGI_APPLICATION = "core.wsgi.application"

# DB_ENGINE=sqlite (по умолчанию, для локальной разработки) или postgres (Docker, сервер)
if env("DB_ENGINE", "sqlite") == "postgres":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": env("POSTGRES_DB", "community"),
            "USER": env("POSTGRES_USER", "community"),
            "PASSWORD": env("POSTGRES_PASSWORD", ""),
            "HOST": env("POSTGRES_HOST", "localhost"),
            "PORT": env("POSTGRES_PORT", "5432"),
            "CONN_MAX_AGE": 60,
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
]

LANGUAGE_CODE = "ru"  # язык админки
TIME_ZONE = env("TIME_ZONE", "Europe/Budapest")
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "/media/"
MEDIA_ROOT = Path(env("MEDIA_ROOT", str(BASE_DIR / "media")))  # картинки рекламы и кэш фото из Telegram
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}

if not DEBUG:  # на сервере за Caddy (HTTPS)
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"simple": {"format": "%(asctime)s %(levelname)s %(name)s: %(message)s"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "simple"}},
    "root": {"handlers": ["console"], "level": env("LOG_LEVEL", "INFO")},
    "loggers": {"aiogram.event": {"level": "WARNING"}},
}

# --- Бот и платформа --------------------------------------------------------

PROJECT_NAME = env("PROJECT_NAME", "Diaspora")  # рабочее название: в приветствии бота и шапке админки
SITE_URL = env("SITE_URL")  # адрес сайта, например https://diaspora.example — для ссылок из бота
ADMIN_PATH = env("ADMIN_PATH", "admin/").strip("/") + "/"  # на сервере лучше неочевидный путь
SITE_DEFAULT_LANG = env("SITE_DEFAULT_LANG", "ru")  # язык сайта, если браузер не подсказал свой

TELEGRAM_BOT_TOKEN = env("TELEGRAM_BOT_TOKEN")
TELEGRAM_BOT_USERNAME = env("TELEGRAM_BOT_USERNAME").lstrip("@")  # для кнопок сайта; пусто — узнаем по токену
TELEGRAM_ADMIN_IDS = [int(x) for x in env_list("TELEGRAM_ADMIN_IDS")]
# Страны и их новостные каналы настраиваются в админке (Страны), а не здесь.
ADMIN_LANGUAGE = env("ADMIN_LANGUAGE", "ru")  # язык сообщений админам в боте
PRIVACY_URL = env("PRIVACY_URL")  # ссылка на политику конфиденциальности (например, telegra.ph)
SUPPORT_CONTACT = env("SUPPORT_CONTACT")  # куда писать по вопросам данных: @username или e-mail

# Автоперевод через Anthropic API. Без ключа показывается оригинал описания.
ANTHROPIC_API_KEY = env("ANTHROPIC_API_KEY")
LLM_MODEL = env("LLM_MODEL", "claude-haiku-5-5")

WORKER_INTERVAL_SECONDS = env_int("WORKER_INTERVAL_SECONDS", 30)
DIGEST_WEEKDAY = env_int("DIGEST_WEEKDAY", 6)  # 0 = понедельник, 6 = воскресенье
DIGEST_HOUR = env_int("DIGEST_HOUR", 18)
# Отчёт владельцу о просмотрах: каждые N дней после публикации, в дневное время
OWNER_REPORT_DAYS = env_int("OWNER_REPORT_DAYS", 30)

SENTRY_DSN = env("SENTRY_DSN")
if SENTRY_DSN:  # pragma: no cover
    try:
        import sentry_sdk

        sentry_sdk.init(dsn=SENTRY_DSN, traces_sample_rate=0.0)
    except ImportError:
        pass
