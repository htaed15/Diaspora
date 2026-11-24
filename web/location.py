"""Выбранные страна и город. Берутся из ?country= и ?city= (запоминаются в cookie) или из cookie.
Один объект на запрос: им пользуются страницы, шапка (выбор места и каталог) и LocationMiddleware.
Всё считается при первом обращении, поэтому страницы без шапки сайта (админка) запросов не делают."""
from urllib.parse import urlencode

from django.conf import settings
from django.db.models import Count
from django.utils.functional import cached_property

from catalog import queries
from catalog.models import City, Country
from catalog.services import OTHER_CITY_SLUG, USER_CITY_ORDER

CITY_COOKIE = "site_city"
COUNTRY_COOKIE = "site_country"
YEAR = 60 * 60 * 24 * 365
# параметры, которые не переносятся при смене места; остальные (поиск, фильтры) сохраняются
NOT_KEPT = {"city", "country", "page", "lang"}


def get_place(request):
    place = getattr(request, "_site_place", None)
    if place is None:
        place = Place(request)
        request._site_place = place
    return place


class Place:
    def __init__(self, request):
        self.request = request
        self.lang = getattr(request, "site_lang", settings.SITE_DEFAULT_LANG)

    @cached_property
    def all_countries(self):
        return list(Country.objects.filter(is_active=True).order_by("order", "code"))

    @cached_property
    def country(self):
        """Открытая страна из ?country= или cookie; по умолчанию первая. None — ни одна не открыта."""
        if not self.all_countries:
            return None
        code = (self.request.GET.get("country") or self.request.COOKIES.get(COUNTRY_COOKIE) or "").upper()
        return next((c for c in self.all_countries if c.code == code), self.all_countries[0])

    @cached_property
    def city(self):
        """Город из ?city=slug или cookie; None — все города."""
        if self.country is None:
            return None
        slug = self.request.GET.get("city")
        if slug is None:
            slug = self.request.COOKIES.get(CITY_COOKIE, "")
        if not slug or slug == "all":
            return None
        return City.objects.filter(country=self.country, slug=slug, is_active=True).first()

    @property
    def country_name(self):
        return self.country.get_name(self.lang) if self.country else ""

    @property
    def city_name(self):
        return self.city.get_name(self.lang) if self.city else ""

    @cached_property
    def countries(self):
        return [
            {"code": c.code, "name": c.get_name(self.lang), "active": c == self.country}
            for c in self.all_countries
        ]

    @cached_property
    def _counts(self):
        if self.country is None:
            return {}
        return dict(
            queries.published().filter(country=self.country).values_list("city_id").annotate(n=Count("id")).order_by()
        )

    @cached_property
    def cities(self):
        """Города для выбора места: сначала те, где больше заведений. «Другого города» здесь нет —
        города, вписанные авторами анкет, появляются сами, когда в них есть опубликованное заведение."""
        if self.country is None:
            return []
        cities = [
            c for c in self.country.cities.filter(is_active=True).exclude(slug=OTHER_CITY_SLUG).order_by("order", "name_uk")
            if c.order < USER_CITY_ORDER or self._counts.get(c.id, 0)
        ]
        cities.sort(key=lambda c: -self._counts.get(c.id, 0))  # при равном числе порядок прежний
        return [
            {
                "slug": c.slug,
                "name": c.get_name(self.lang),
                # ищем по названию на всех языках: «Debrecen», «Дебрецен»
                "search": " ".join(filter(None, {c.name_uk, c.name_ru, c.name_en, c.slug})).lower(),
                "count": self._counts.get(c.id, 0),
                "active": self.city is not None and c.id == self.city.id,
            }
            for c in cities
        ]

    @property
    def total(self):
        return sum(self._counts.values())

    @cached_property
    def keep(self):
        """Поиск и фильтры текущей страницы, которые сохраняются при смене места: «&q=…&verified=1»."""
        kept = {k: v for k, v in self.request.GET.items() if k not in NOT_KEPT}
        return ("&" + urlencode(kept)) if kept else ""


class LocationMiddleware:
    """Запоминает выбранные страну и город в cookie на любой странице сайта."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if "country" not in request.GET and "city" not in request.GET:
            return response
        place = getattr(request, "_site_place", None)
        if place is None or response.status_code >= 400 or place.country is None:
            return response
        if "country" in request.GET:
            response.set_cookie(COUNTRY_COOKIE, place.country.code, max_age=YEAR, samesite="Lax")
        if "city" in request.GET:
            response.set_cookie(CITY_COOKIE, place.city.slug if place.city else "all", max_age=YEAR, samesite="Lax")
        return response
