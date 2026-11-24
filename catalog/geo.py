"""Координаты по адресу через OpenStreetMap Nominatim (бесплатно, не чаще 1 запроса в секунду)."""
import json
import urllib.parse
import urllib.request

from django.conf import settings


def geocode(query, country_code=""):
    """(широта, долгота) или None, если адрес не найден. Сетевые ошибки пробрасываются.
    country_code — двухбуквенный код страны, чтобы не находить одноимённые улицы в других странах."""
    params = {"q": query, "format": "json", "limit": 1}
    if country_code:
        params["countrycodes"] = country_code.lower()
    params = urllib.parse.urlencode(params)
    request = urllib.request.Request(
        f"https://nominatim.openstreetmap.org/search?{params}",
        headers={"User-Agent": f"{settings.PROJECT_NAME} directory ({settings.SITE_URL or 'local'})"},
    )
    with urllib.request.urlopen(request, timeout=8) as response:  # noqa: S310 — адрес фиксированный
        results = json.loads(response.read().decode("utf-8"))
    if not results:
        return None
    return float(results[0]["lat"]), float(results[0]["lon"])
