"""Метка на карте ставится только внутри страны объявления.

Точный ответ даёт сервис карт OpenStreetMap: он называет страну в точке (границы — как на карте, которую видит
автор). Если сервис выключен, не отвечает или в точке нет страны (море), остаётся грубая проверка по рамке
страны (Country.contains). Ответы сервиса запоминаются, чтобы не спрашивать одно и то же при повторной отправке.
"""

import logging

from django.conf import settings
from django.core.cache import cache

from catalog import geo

logger = logging.getLogger(__name__)
UNKNOWN = "?"  # сервис ответил, что страны в точке нет


def country_code_at(lat, lng):
    """Код страны в точке; пустая строка — страны нет; None — сервис выключен или не ответил."""
    if not settings.PIN_COUNTRY_LOOKUP:
        return None
    key = f"pin:{lat:.4f}:{lng:.4f}"  # 4 знака ≈ 10 метров
    cached = cache.get(key)
    if cached is not None:
        return "" if cached == UNKNOWN else cached
    try:
        code = geo.country_at(lat, lng)
    except Exception as error:  # noqa: BLE001 — сеть, таймаут, лимит запросов, неожиданный ответ
        logger.warning("Сервис карт не назвал страну точки %.4f, %.4f: %s", lat, lng, error)
        return None
    cache.set(key, code or UNKNOWN, 60 * 60 * 24)
    return code


def pin_in_country(country, lat, lng):
    """Стоит ли точка в стране. Возвращает (да/нет, код страны, где она стоит на самом деле, — если известен)."""
    code = country_code_at(lat, lng)
    if code:
        return code == country.code, code
    return country.contains(lat, lng), ""
