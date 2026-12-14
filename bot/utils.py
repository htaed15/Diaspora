"""Проверка и разбор того, что вводит пользователь. Без зависимостей от Django и aiogram."""

import re
from html import escape as _escape

NAME_MIN, NAME_MAX = 2, 150
DESCRIPTION_MIN, DESCRIPTION_MAX = 20, 1000
SHORT_FIELD_MAX = 255
MAX_PHOTOS = 5
MAX_VIDEOS = 2
REVIEW_MAX = 1000

_TG_USERNAME = re.compile(r"^[A-Za-z][A-Za-z0-9_]{3,31}$")
_TG_INVITE = re.compile(r"^(?:\+|joinchat/)[A-Za-z0-9_-]{8,64}$")  # приглашение в группу или канал
_IG_USERNAME = re.compile(r"^[A-Za-z0-9._]{1,30}$")
_IG_NOT_PROFILE = {"p", "reel", "reels", "tv", "explore", "accounts", "direct", "about", "legal"}
# пометки рядом с номером: «+36 30 123 4567 (Viber)», «тел.: …», «WhatsApp …»
_PHONE_NOTE = re.compile(r"\(?\b(?:viber|whats\s?app|telegram|signal|телефон|тел|моб|tel|mob|phone)\b\.?\)?:?", re.I)


def escape(text):
    """Экранирование для parse_mode=HTML."""
    return _escape(text or "", quote=False)


def clean_text(text):
    """Схлопывает пробелы в строке, но сохраняет переносы строк."""
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in (text or "").strip().splitlines()]
    return "\n".join(lines).strip()


def truncate(text, limit):
    if len(text) <= limit:
        return text
    return text[: max(0, limit - 1)].rstrip() + "…"


def validate_name(text):
    value = clean_text(text).replace("\n", " ")
    return value if NAME_MIN <= len(value) <= NAME_MAX else None


def validate_description(text):
    """Возвращает (значение или None, длина)."""
    value = clean_text(text)
    ok = DESCRIPTION_MIN <= len(value) <= DESCRIPTION_MAX
    return (value if ok else None), len(value)


def validate_short(text, limit=SHORT_FIELD_MAX):
    value = clean_text(text).replace("\n", ", ")
    return value if 0 < len(value) <= limit else None


def normalize_phone(text):
    """'+36 30 123-45-67' → '+36 30 123-45-67'; не телефон → None. От 7 до 15 цифр.
    Принимает и венгерскую запись через косую черту («06 30/123-4567»); пометки вроде «(Viber)» и «тел.:» убирает.
    Два номера в одном поле — None (см. split_phones)."""
    value = _PHONE_NOTE.sub(" ", (text or "")).strip(" \t,;:")
    if not value or not re.fullmatch(r"[+\d\s\-().\/]+", value):
        return None
    digits = re.sub(r"\D", "", value)
    if not 7 <= len(digits) <= 15:
        return None
    value = re.sub(r"\s+", " ", value)
    return value if len(value) <= 50 else None  # длина поля в базе


def split_phones(text):
    """Несколько номеров через запятую, точку с запятой или «или» → список номеров; иначе []."""
    parts = [p for p in re.split(r"\s*(?:[,;]|\bили\b|\bабо\b|\bor\b)\s*", text or "", flags=re.I) if p.strip()]
    phones = [normalize_phone(p) for p in parts]
    return phones if len(phones) > 1 and all(phones) else []


def normalize_telegram(value):
    """Что стоит после t.me/ в ссылке на Telegram, или None:
    @name, t.me/name, https://t.me/name?start=… → name;
    приглашение в группу или канал (t.me/+AbC…, t.me/joinchat/AbC…) → «+AbC…», «joinchat/AbC…»;
    номер телефона с «+» → «+36301234567» (ссылка t.me/+номер открывает чат с этим номером)."""
    value = (value or "").strip()
    match = re.match(
        r"^(?:https?://)?(?:www\.)?(?:t\.me|telegram\.me|telegram\.dog)/(?:s/)?([^?#]+?)/?(?:[?#].*)?$", value, re.I
    )
    if match:
        value = match.group(1)
        if _TG_INVITE.match(value):
            return value
    elif value.startswith("@"):
        value = value[1:]
    elif value.startswith("+"):
        phone = normalize_phone(value)
        return "+" + re.sub(r"\D", "", phone) if phone else None
    else:
        return None
    return value if _TG_USERNAME.match(value) else None


def normalize_instagram(value):
    """instagram.com/name, https://www.instagram.com/name/reels/?igsh=… , instagram.com/stories/name/… → name;
    ссылка на пост или что-то другое → None."""
    value = (value or "").strip()
    match = re.match(r"^(?:https?://)?(?:www\.|m\.)?instagram\.com/([^?#]+?)/?(?:[?#].*)?$", value, re.I)
    if not match:
        return None
    parts = [part for part in match.group(1).split("/") if part]
    if not parts:
        return None
    if parts[0].lower() == "stories" and len(parts) > 1:
        name = parts[1]
    elif parts[0].lower() in _IG_NOT_PROFILE:
        return None  # ссылка на пост или раздел, а не на профиль
    else:
        name = parts[0]
    return name if _IG_USERNAME.match(name) else None


def normalize_website(value):
    value = (value or "").strip()
    if not value or " " in value or "." not in value:
        return None
    if not re.match(r"^https?://", value, re.I):
        value = "https://" + value
    if not re.match(r"^https?://[\w\-.~%]+\.(?:[A-Za-z]{2,}|[^\W\d_]{2,})(?:[:/?#].*)?$", value):
        return None
    return value if len(value) <= 200 else None  # длина поля в базе


def parse_links(text):
    """Разбирает сообщение со ссылками (по одной на строку или через пробел).

    Возвращает dict с ключами telegram, instagram, website (пустые строки, если нет)
    и список нераспознанных фрагментов.
    """
    result = {"telegram": "", "instagram": "", "website": ""}
    unknown = []
    for token in re.split(r"[\s,]+", (text or "").strip()):
        if not token:
            continue
        tg = normalize_telegram(token)
        if tg and not result["telegram"]:
            result["telegram"] = tg
            continue
        ig = normalize_instagram(token)
        if ig and not result["instagram"]:
            result["instagram"] = ig
            continue
        site = normalize_website(token)
        if site and not result["website"] and "t.me/" not in site and "instagram.com" not in site:
            result["website"] = site
            continue
        unknown.append(token)
    return result, unknown


def telegram_url(username):
    return f"https://t.me/{username}" if username else ""


def instagram_url(username):
    return f"https://instagram.com/{username}" if username else ""
