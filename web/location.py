"""Выбранные страна и город. Берутся из адреса раздела (/c/parikmakhery/budapest/), из ?country= и ?city=
(запоминаются в cookie) или из cookie. Один объект на запрос: им пользуются страницы, шапка (выбор места и каталог)
и LocationMiddleware. Всё считается при первом обращении, поэтому страницы без шапки сайта (админка) запросов не
делают."""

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
        self.remember = False  # город пришёл из адреса страницы — запомнить его в cookie
        self.country_from_path = False  # и страна тоже: город из адреса оказался в другой стране
        self.base = ""  # страница раздела без города («/c/hairdressers/»): выбор города ведёт на её адреса

    def use_city(self, city):
        """Город из адреса раздела (/g/…/<город>/) важнее cookie и запоминается, как выбранный в шапке."""
        self.__dict__["city"] = city
        self.remember = True

    @cached_property
    def cookie_city(self):
        """Город, запомненный в cookie (без учёта ?city= и адреса); None — все города."""
        slug = self.request.COOKIES.get(CITY_COOKIE, "")
        if self.country is None or not slug or slug == "all":
            return None
        return City.objects.filter(country=self.country, slug=slug, is_active=True).first()

    def find_city(self, slug):
        """Город по слагу из адреса страницы: сначала в выбранной стране, потом в остальных открытых
        (ссылка /c/…/berlin/ должна открываться и у того, кто смотрит другую страну) — тогда страна
        переключается на страну города. None — такого города нет."""
        if self.country is None:
            return None
        city = City.objects.filter(country=self.country, slug=slug, is_active=True).first()
        if city is None:
            found = list(
                City.objects.filter(country__is_active=True, slug=slug, is_active=True)
                .exclude(slug=OTHER_CITY_SLUG)
                .select_related("country")
            )
            # одноимённые города в разных странах: берём страну, где больше объявлений
            found.sort(key=lambda c: -self.country_counts.get(c.country_id, 0))
            city = found[0] if found else None
            if city is not None:
                self.use_country(city.country)
        return city

    def use_country(self, country):
        """Страна из адреса страницы: всё, что уже посчитано для прежней страны, сбрасывается."""
        for name in ("city", "cookie_city", "countries", "_counts", "cities"):
            self.__dict__.pop(name, None)
        self.__dict__["country"] = country
        self.country_from_path = True

    @cached_property
    def all_countries(self):
        return list(Country.objects.filter(is_active=True).order_by("order", "code"))

    @cached_property
    def country_counts(self):
        """Сколько опубликованных объявлений в каждой стране: {id страны: число}; пустых стран здесь нет."""
        return dict(queries.published().values_list("country_id").annotate(n=Count("id")).order_by())

    @cached_property
    def country(self):
        """Открытая страна из ?country= или cookie; по умолчанию — первая, где есть объявления
        (если пусто везде — просто первая). None — ни одна страна не открыта."""
        if not self.all_countries:
            return None
        code = (self.request.GET.get("country") or self.request.COOKIES.get(COUNTRY_COOKIE) or "").upper()
        chosen = next((c for c in self.all_countries if c.code == code), None)
        if chosen is not None:
            return chosen
        return next((c for c in self.all_countries if c.id in self.country_counts), self.all_countries[0])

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
        """Страны для выбора места: только те, где есть опубликованные объявления, и выбранная сейчас.
        Сначала страны, где объявлений больше."""
        shown = [c for c in self.all_countries if c.id in self.country_counts or c == self.country]
        shown.sort(key=lambda c: -self.country_counts.get(c.id, 0))  # при равном числе порядок прежний
        return [
            {
                "code": c.code,
                "name": c.get_name(self.lang),
                "active": c == self.country,
                "count": self.country_counts.get(c.id, 0),
            }
            for c in shown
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
        города, вписанные авторами анкет, появляются сами, когда в них есть опубликованное заведение.
        Города из начального списка, где пока пусто, помечены empty: в списке их не видно, поиск их находит."""
        if self.country is None:
            return []
        cities = [
            c
            for c in self.country.cities.filter(is_active=True)
            .exclude(slug=OTHER_CITY_SLUG)
            .order_by("order", "name_uk")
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
                # город без объявлений в списке не показываем (кроме выбранного) — его находит только поиск
                "empty": not self._counts.get(c.id, 0) and not (self.city is not None and c.id == self.city.id),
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

    @property
    def keep_query(self):
        """То же для адреса без своих параметров: «?q=…&verified=1»."""
        return "?" + self.keep[1:] if self.keep else ""

    @property
    def city_part(self):
        """Часть адреса раздела с городом: «budapest/» или пусто."""
        return f"{self.city.slug}/" if self.city else ""


class LocationMiddleware:
    """Запоминает выбранные страну и город в cookie на любой странице сайта."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        place = getattr(request, "_site_place", None)
        from_path = place is not None and place.remember
        if "country" not in request.GET and "city" not in request.GET and not from_path:
            return response
        if place is None or response.status_code >= 400 or place.country is None:
            return response
        if "country" in request.GET or place.country_from_path:
            response.set_cookie(COUNTRY_COOKIE, place.country.code, max_age=YEAR, samesite="Lax")
        if "city" in request.GET or from_path:
            response.set_cookie(CITY_COOKIE, place.city.slug if place.city else "all", max_age=YEAR, samesite="Lax")
        return response
