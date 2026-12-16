"""Настройки проекта. Все секреты и параметры берутся из переменных окружения (.env)."""

import os
import sys
from pathlib import Path
from urllib.parse import urlparse

from django.utils.csp import CSP

BASE_DIR = Path(__file__).resolve().parent.parent

try:  # локально читаем .env; в Docker переменные приходят из env_file
    from dotenv import load_dotenv

    load_dotenv(BASE_DIR / ".env")
except ImportError:  # pragma: no cover
    pass


TESTING = sys.argv[1:2] == ["test"]

# Ключи внешних сервисов. В тестах они не читаются вовсе: на рабочем ноутбуке в .env лежат настоящие,
# и тест, который забыл подменить настройку, пошёл бы с ними в Telegram, к переводчику или в почту.
# То, что тесту нужно, он задаёт сам через override_settings.
SECRETS = frozenset(
    {
        "TELEGRAM_BOT_TOKEN",
        "TELEGRAM_BOT_USERNAME",
        "ANTHROPIC_API_KEY",
        "GOOGLE_CLIENT_ID",
        "GOOGLE_CLIENT_SECRET",
        "EMAIL_API_KEY",
        "EMAIL_HOST",
        "EMAIL_HOST_USER",
        "EMAIL_HOST_PASSWORD",
        "SENTRY_DSN",
    }
)


def env(name, default=""):
    if TESTING and name in SECRETS:
        return default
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
if not DEBUG and (SECRET_KEY.startswith(("dev-insecure", "замени")) or len(SECRET_KEY) < 32):
    raise RuntimeError(
        "В .env нужен свой DJANGO_SECRET_KEY — случайная строка от 32 символов. "
        'Получить: python -c "import secrets; print(secrets.token_urlsafe(50))"'
    )
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")
# домен сайта добавляется сам — из SITE_DOMAIN и SITE_URL
for _host in (env("SITE_DOMAIN").strip(), urlparse(env("SITE_URL")).hostname):
    if _host and _host not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append(_host)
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
    "django.middleware.csp.ContentSecurityPolicyMiddleware",
    "web.middleware.SecurityHeadersMiddleware",
    "web.middleware.SiteLanguageMiddleware",
    "web.location.LocationMiddleware",
    "web.auth.SiteUserMiddleware",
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
                "django.template.context_processors.csp",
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
            "CONN_HEALTH_CHECKS": True,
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
MEDIA_ROOT = Path(env("MEDIA_ROOT", str(BASE_DIR / "media")))  # загрузки с сайта, реклама, кэш фото из Telegram
DATA_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024  # поля формы; сами файлы пишутся во временные файлы
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}

if not DEBUG:  # на сервере за Caddy (HTTPS)
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 60 * 60 * 24 * 30  # месяц: браузер сам открывает сайт по https

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"simple": {"format": "%(asctime)s %(levelname)s %(name)s: %(message)s"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "simple"}},
    "root": {"handlers": ["console"], "level": env("LOG_LEVEL", "INFO")},
    "loggers": {"aiogram.event": {"level": "WARNING"}},
}

# --- Бот и платформа --------------------------------------------------------

PROJECT_NAME = env("PROJECT_NAME", "Diasporain")  # рабочее название: в приветствии бота и шапке админки
SITE_URL = env("SITE_URL")  # адрес сайта, например https://diasporain.com — для ссылок из бота
ADMIN_PATH = env("ADMIN_PATH", "admin/").strip("/") + "/"  # на сервере лучше неочевидный путь
# Язык сайта, если браузер не подсказал свой. На нём же соцсети и мессенджеры показывают превью ссылки
# без ?lang= (их роботы язык не сообщают), а поисковики видят страницы без ?lang=.
SITE_DEFAULT_LANG = env("SITE_DEFAULT_LANG", "uk")

TELEGRAM_BOT_TOKEN = env("TELEGRAM_BOT_TOKEN")
TELEGRAM_BOT_USERNAME = env("TELEGRAM_BOT_USERNAME").lstrip("@")  # для кнопок сайта; пусто — узнаем по токену
TELEGRAM_ADMIN_IDS = [int(x) for x in env_list("TELEGRAM_ADMIN_IDS")]
# Что умеет бот: "auth" — только подтверждает вход на сайт (каталог, анкеты и отзывы живут на сайте);
# "full" — в боте работает и весь каталог: поиск, анкеты, отзывы.
BOT_MODE = "full" if env("BOT_MODE", "auth").strip().lower() == "full" else "auth"
# Страны и их новостные каналы настраиваются в админке (Страны), а не здесь.
ADMIN_LANGUAGE = env("ADMIN_LANGUAGE", "ru")  # язык сообщений админам в боте
# Политика конфиденциальности: по умолчанию — страница /privacy/ на сайте
PRIVACY_URL = env("PRIVACY_URL") or (f"{SITE_URL.rstrip('/')}/privacy/" if SITE_URL.startswith("https://") else "")
OPERATOR_NAME = env("OPERATOR_NAME")  # кто отвечает за данные (имя или компания) — для политики конфиденциальности
SUPPORT_CONTACT = env("SUPPORT_CONTACT")  # куда писать по вопросам данных: @username или e-mail

# Автоперевод через Anthropic API. Без ключа показывается оригинал описания.
ANTHROPIC_API_KEY = env("ANTHROPIC_API_KEY")
LLM_MODEL = env("LLM_MODEL", "claude-haiku-5-5")

WORKER_INTERVAL_SECONDS = env_int("WORKER_INTERVAL_SECONDS", 30)
DIGEST_WEEKDAY = env_int("DIGEST_WEEKDAY", 6)  # 0 = понедельник, 6 = воскресенье
DIGEST_HOUR = env_int("DIGEST_HOUR", 18)
# Отчёт владельцу о просмотрах: каждые N дней после публикации, в дневное время
OWNER_REPORT_DAYS = env_int("OWNER_REPORT_DAYS", 30)
# Сколько новых объявлений один человек может добавить за сутки (админам — без ограничения)
LISTINGS_PER_DAY = env_int("LISTINGS_PER_DAY", 5)
# Проверка объявлений до публикации. 0 — объявление с сайта публикуется сразу, а админам в бот приходит его
# карточка с кнопками «Оставить» / «Снять с сайта». 1 — объявление ждёт кнопки «Одобрить».
PREMODERATION = env_bool("PREMODERATION", False)
# Сводка за неделю админам в бот (новые объявления, отзывы, входы, самое просматриваемое)
ADMIN_STATS_WEEKDAY = env_int("ADMIN_STATS_WEEKDAY", 0)  # 0 = понедельник
ADMIN_STATS_HOUR = env_int("ADMIN_STATS_HOUR", 9)
# Политика безопасности страниц (Content-Security-Policy): что странице можно загружать и выполнять.
# Встроенные скрипты — только с одноразовым кодом {{ csp_nonce }}; внешние — свои, карта с unpkg.com, Telegram.
# Админка получает мягкую политику (web/middleware.py).
SECURE_CSP = {
    "default-src": [CSP.SELF],
    "script-src": [CSP.SELF, CSP.NONCE, "https://unpkg.com", "https://telegram.org"],
    "style-src": [CSP.SELF, CSP.UNSAFE_INLINE, "https://unpkg.com"],
    "img-src": [
        CSP.SELF,
        "data:",
        "blob:",
        "https://tile.openstreetmap.org",
        "https://*.tile.openstreetmap.org",
        "https://unpkg.com",
    ],
    "media-src": [CSP.SELF, "blob:"],
    "font-src": [CSP.SELF],
    "connect-src": [CSP.SELF, "https://nominatim.openstreetmap.org"],
    "object-src": [CSP.NONE],
    "base-uri": [CSP.SELF],
    "form-action": [CSP.SELF],
    "frame-ancestors": [CSP.NONE],
}
# Карты OpenStreetMap показываются только если браузер сообщает серверу карт адрес нашего сайта (Referer).
# Django по умолчанию это запрещает ("same-origin") — разрешаем передавать только домен, без пути страницы.
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"

# Координаты заведений по адресу для карты (OpenStreetMap Nominatim, бесплатно, 1 запрос в секунду)
GEOCODING_ENABLED = env_bool("GEOCODING_ENABLED", True)
# Метка на карте должна стоять в стране объявления. Точный ответ даёт сервис карт (страна в точке);
# в тестах к нему не ходим — там работает только грубая проверка по рамке страны.
PIN_COUNTRY_LOOKUP = env_bool("PIN_COUNTRY_LOOKUP", GEOCODING_ENABLED and not TESTING)

# --- Вход на сайт без Telegram: Google и код из письма ----------------------------
# Вход через Google включается, когда заданы оба значения (их выдаёт Google Cloud Console).
# Адрес возврата, который там нужно указать: <SITE_URL>/login/google/callback/
GOOGLE_CLIENT_ID = env("GOOGLE_CLIENT_ID").strip()
GOOGLE_CLIENT_SECRET = env("GOOGLE_CLIENT_SECRET").strip()
GOOGLE_LOGIN = bool(GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET)

# Письма: код входа и уведомления тем, у кого нет Telegram. Почтовые порты у хостинга закрыты,
# поэтому письма уходят через почтовый сервис Resend по HTTPS (EMAIL_API_KEY) — или через SMTP
# любого сервиса на незакрытом порту (EMAIL_HOST, EMAIL_PORT=2525, EMAIL_HOST_USER, EMAIL_HOST_PASSWORD).
EMAIL_API_KEY = env("EMAIL_API_KEY").strip()
EMAIL_TIMEOUT = 10
if env("EMAIL_FROM").strip():
    DEFAULT_FROM_EMAIL = env("EMAIL_FROM").strip()  # например: Diasporain <login@diasporain.com>
if EMAIL_API_KEY:
    EMAIL_BACKEND = "catalog.mail.ResendBackend"
elif env("EMAIL_HOST").strip():
    EMAIL_HOST = env("EMAIL_HOST").strip()
    EMAIL_PORT = env_int("EMAIL_PORT", 2525)
    EMAIL_HOST_USER = env("EMAIL_HOST_USER")
    EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD")
    EMAIL_USE_TLS = env_bool("EMAIL_USE_TLS", True)
else:
    EMAIL_BACKEND = "django.core.mail.backends.dummy.EmailBackend"
# Вход по почте и письма-уведомления работают, только когда есть и отправитель, и способ отправки
MAIL_ENABLED = bool(env("EMAIL_FROM").strip() and (EMAIL_API_KEY or env("EMAIL_HOST").strip()))
# Защита от злоупотреблений: не больше стольких писем с кодом в сутки на весь сайт
# (у бесплатного тарифа почтового сервиса есть суточный предел)
EMAIL_CODES_PER_DAY = env_int("EMAIL_CODES_PER_DAY", 80)

SENTRY_DSN = env("SENTRY_DSN")
if SENTRY_DSN:  # pragma: no cover
    try:
        import sentry_sdk

        sentry_sdk.init(dsn=SENTRY_DSN, traces_sample_rate=0.0)
    except ImportError:
        pass
