"""Значки на кнопках входа через Google и Telegram.

Логотипы — товарные знаки этих сервисов, и оба сервиса требуют брать их из своих официальных наборов,
а не рисовать самим. Поэтому в коде их нет: это файлы из наборов Google и Telegram, положенные без изменений
в web/static/web/brand/ (какие именно и откуда — README.md в этой папке). Нет файла — кнопка остаётся
с одной подписью.
"""

from functools import lru_cache

from django.contrib.staticfiles import finders
from django.templatetags.static import static

PROVIDERS = ("google", "telegram")
FORMATS = ("svg", "png")


@lru_cache(maxsize=1)
def icons():
    """Адреса значков: {'google': '/static/web/brand/google.svg', 'telegram': ''}. Папку читаем один раз за запуск."""
    found = {}
    for provider in PROVIDERS:
        paths = (f"web/brand/{provider}.{kind}" for kind in FORMATS)
        found[provider] = next((static(path) for path in paths if finders.find(path)), "")
    return found
