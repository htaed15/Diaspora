"""Языки платформы и выбор перевода поля. Без зависимостей от Django."""

LANGS = ("uk", "ru", "en")
DEFAULT_LANG = "uk"

LANG_NAMES = {"uk": "Українська", "ru": "Русский", "en": "English"}
LANG_FLAGS = {"uk": "🇺🇦", "ru": "🌍", "en": "🇬🇧"}

# Языки, на которых заведение обслуживает клиентов (включая венгерский)
SERVED_LANGS = ("uk", "ru", "en", "hu")
SERVED_LANG_LABELS = {"uk": "UA", "ru": "RU", "en": "EN", "hu": "HU"}

# Английские названия языков для промпта переводчика
LANG_ENGLISH_NAMES = {"uk": "Ukrainian", "ru": "Russian", "en": "English"}


def normalize_lang(code):
    """Код языка из Telegram (например, 'uk', 'ru-RU') → один из LANGS или ''."""
    if not code:
        return ""
    code = code.lower().split("-")[0]
    return code if code in LANGS else ""


def fallback_order(lang):
    """Порядок поиска перевода: сначала нужный язык, потом остальные."""
    lang = lang if lang in LANGS else DEFAULT_LANG
    return [lang] + [code for code in LANGS if code != lang]


def localized(obj, field, lang):
    """Значение поля `<field>_<lang>` с запасными языками; '' если нигде не заполнено."""
    for code in fallback_order(lang):
        value = getattr(obj, f"{field}_{code}", "")
        if value:
            return value
    return ""


def format_served_langs(codes):
    return ", ".join(SERVED_LANG_LABELS[c] for c in SERVED_LANGS if c in (codes or []))
