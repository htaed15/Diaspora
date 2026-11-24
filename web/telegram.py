"""Связь сайта с Telegram: имя бота для ссылок и фото/видео заведений.

Фото и видео хранятся в Telegram (file_id). Сайт скачивает файл через Bot API один раз,
кладёт в MEDIA_ROOT/tg/ и дальше отдаёт как обычный файл (на сервере — через Caddy)."""
import hashlib
import json
import logging
import os
import threading
import time
import urllib.parse
import urllib.request

from django.conf import settings
from django.urls import reverse

logger = logging.getLogger(__name__)

API = "https://api.telegram.org"
TIMEOUT = 20
MAX_BYTES = 20 * 1024 * 1024  # Bot API отдаёт файлы до 20 МБ
EXTENSIONS = {"photo": "jpg", "video": "mp4"}

_username = {"value": "", "checked_at": 0.0}


def bot_username():
    """@username бота: из TELEGRAM_BOT_USERNAME или по токену (getMe, с кэшем)."""
    if settings.TELEGRAM_BOT_USERNAME:
        return settings.TELEGRAM_BOT_USERNAME
    if _username["value"] or not settings.TELEGRAM_BOT_TOKEN:
        return _username["value"]
    if time.monotonic() - _username["checked_at"] < 600:  # не дёргаем API на каждый запрос после ошибки
        return ""
    _username["checked_at"] = time.monotonic()
    try:
        data = _api("getMe")
        _username["value"] = data.get("username", "")
    except Exception as error:  # сеть, неверный токен
        logger.warning("Не удалось узнать имя бота: %s", error)
    return _username["value"]


def bot_link(payload=""):
    username = bot_username()
    if not username:
        return ""
    return f"https://t.me/{username}" + (f"?start={payload}" if payload else "")


def _api(method, **params):
    url = f"{API}/bot{settings.TELEGRAM_BOT_TOKEN}/{method}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=TIMEOUT) as response:  # noqa: S310 — адрес фиксированный
        payload = json.loads(response.read().decode("utf-8"))
    if not payload.get("ok"):
        raise RuntimeError(payload.get("description", "Telegram API error"))
    return payload["result"]


def cache_name(file_id, kind):
    digest = hashlib.sha256(file_id.encode()).hexdigest()[:40]
    return f"tg/{digest}.{EXTENSIONS.get(kind, 'bin')}"


def media_url(file_id, kind):
    """Готовый файл — прямая ссылка; ещё не скачан — ссылка, которая скачает и перенаправит."""
    name = cache_name(file_id, kind)
    if (settings.MEDIA_ROOT / name).exists():
        return settings.MEDIA_URL + name
    return reverse("web:tg_file", args=[kind, file_id])


def fetch(file_id, kind):
    """Скачивает файл из Telegram в кэш. Возвращает имя внутри MEDIA_ROOT или None."""
    name = cache_name(file_id, kind)
    target = settings.MEDIA_ROOT / name
    if target.exists():
        return name
    if not settings.TELEGRAM_BOT_TOKEN:
        return None
    temp = target.with_suffix(target.suffix + f".{os.getpid()}-{threading.get_ident()}.part")
    try:
        info = _api("getFile", file_id=file_id)
        if info.get("file_size", 0) > MAX_BYTES or not info.get("file_path"):
            return None
        url = f"{API}/file/bot{settings.TELEGRAM_BOT_TOKEN}/{info['file_path']}"
        target.parent.mkdir(parents=True, exist_ok=True)
        size = 0
        with urllib.request.urlopen(url, timeout=TIMEOUT) as response, open(temp, "wb") as out:  # noqa: S310
            while chunk := response.read(64 * 1024):
                size += len(chunk)
                if size > MAX_BYTES:
                    raise RuntimeError("file too large")
                out.write(chunk)
        os.replace(temp, target)
        return name
    except Exception as error:
        logger.warning("Файл из Telegram не скачан (%s): %s", kind, error)
        temp.unlink(missing_ok=True)
        return None
