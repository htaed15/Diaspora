"""Фильтры и сортировка списков. У каждого типа объявлений свои: у вакансий — зарплата от, «без языка»,
«с жильём»; у жилья — цена до, комнаты, дети, животные, мебель; у событий — когда и бесплатно.

Поля вакансий и жилья лежат в Business.details (JSON). Их проверяем в Python, а не в базе: в админке их можно
поправить руками, и неожиданное значение (текст вместо числа) просто не пройдёт фильтр, а не уронит страницу."""

from dataclasses import dataclass, field
from datetime import datetime, time, timedelta
from urllib.parse import urlencode

from django.core.paginator import Paginator
from django.db.models import F
from django.utils import timezone

from catalog import kinds
from catalog.i18n import SERVED_LANG_LABELS, SERVED_LANGS

from .texts import tr

PAGE_SIZE = 20

ORDER_RATING = ["-priority", "-rating_avg", "name", "id"]
ORDER_NEW = ["-priority", "-approved_at", "-id"]
ORDER_DATE = [F("starts_at").asc(nulls_last=True), "-priority", "name", "id"]

# сортировки по типу: первая — по умолчанию. Партнёры всегда вверху: это обещано им на странице «Для бизнеса».
SORTS = {
    kinds.BUSINESS: ["rating", "new"],
    kinds.PLACE: ["rating", "new"],
    kinds.EVENT: ["date", "new"],
    kinds.JOB: ["new", "salary"],
    kinds.HOUSING: ["new", "cheap", "expensive"],
}
DB_ORDER = {"rating": ORDER_RATING, "new": ORDER_NEW, "date": ORDER_DATE}

WHEN = ["today", "weekend", "week"]
ROOMS = ["1", "2", "3"]


def _int(value):
    try:
        number = int(str(value).replace(" ", "").replace(" ", ""))
    except (TypeError, ValueError):
        return None
    return number if number > 0 else None


def _number(details, name):
    """Число из details или None (пусто, текст, ноль)."""
    try:
        value = details.get(name)
        return float(value) if value not in (None, "", False) else None
    except (TypeError, ValueError, AttributeError):
        return None


def salary_top(details, currency):
    """Верх зарплатной вилки в месяц в валюте страны; None — зарплаты нет, она в час или в другой валюте."""
    if details.get("salary_currency", "HUF") != currency or details.get("salary_period", "month") != "month":
        return None
    high, low = _number(details, "salary_to"), _number(details, "salary_from")
    return high or low


def housing_price(details, currency):
    if details.get("price_currency", "HUF") != currency:
        return None
    return _number(details, "price")


@dataclass
class Choice:
    """Выбранные фильтры и сортировка одного списка."""

    kind: str
    currency: str
    sort: str = ""
    speaks: str = ""
    verified: bool = False
    rating: bool = False
    salary_min: int | None = None
    no_language: bool = False
    with_housing: bool = False
    price_max: int | None = None
    rooms: str = ""
    kids: bool = False
    pets: bool = False
    furnished: bool = False
    when: str = ""
    free: bool = False
    checks: list = field(default_factory=list)  # проверки details в Python

    @property
    def active(self):
        return any(
            [
                self.speaks,
                self.verified,
                self.rating,
                self.salary_min,
                self.no_language,
                self.with_housing,
                self.price_max,
                self.rooms,
                self.kids,
                self.pets,
                self.furnished,
                self.when,
                self.free,
            ]
        )


def read(params, kind, currency):
    """Фильтры из адресной строки; незнакомые значения просто не применяются."""
    choice = Choice(kind=kind, currency=currency)
    sorts = SORTS.get(kind, SORTS[kinds.BUSINESS])
    choice.sort = params.get("sort") if params.get("sort") in sorts else sorts[0]
    choice.verified = params.get("verified") == "1"
    if kind in kinds.WITH_SPEAKS_FILTER and params.get("speaks") in SERVED_LANGS:
        choice.speaks = params["speaks"]
    if kind in kinds.WITH_REVIEWS:
        choice.rating = params.get("rating") == "4"
    if kind == kinds.JOB:
        choice.salary_min = _int(params.get("salary"))
        choice.no_language = params.get("nolang") == "1"
        choice.with_housing = params.get("housing") == "1"
    elif kind == kinds.HOUSING:
        choice.price_max = _int(params.get("price"))
        choice.rooms = params.get("rooms") if params.get("rooms") in ROOMS else ""
        choice.kids = params.get("kids") == "1"
        choice.pets = params.get("pets") == "1"
        choice.furnished = params.get("furnished") == "1"
    elif kind == kinds.EVENT:
        choice.when = params.get("when") if params.get("when") in WHEN else ""
    if kind in (kinds.EVENT, kinds.PLACE):
        choice.free = params.get("free") == "1"
    return choice


def _when_range(when, now):
    today = timezone.localtime(now).date()
    start_of = lambda day: timezone.make_aware(datetime.combine(day, time.min))  # noqa: E731
    if when == "today":
        return now, start_of(today + timedelta(days=1))
    if when == "week":
        return now, start_of(today + timedelta(days=8))
    # выходные: ближайшие суббота и воскресенье (в выходной день — оставшаяся часть выходных)
    saturday = today + timedelta(days=(5 - today.weekday()) % 7)
    if today.weekday() == 6:
        saturday = today - timedelta(days=1)
    return max(now, start_of(saturday)), start_of(saturday + timedelta(days=2))


def apply(qs, choice, now=None):
    """Фильтры, которые проверяет база, и список проверок details для Python."""
    if choice.speaks:
        # языки хранятся списком в JSON — ищем код в кавычках, это работает и в SQLite, и в PostgreSQL
        qs = qs.filter(languages__icontains=f'"{choice.speaks}"')
    if choice.verified:
        qs = qs.filter(is_verified=True)
    if choice.rating:
        qs = qs.filter(rating_avg__gte=4)
    if choice.when:
        start, end = _when_range(choice.when, now or timezone.now())
        qs = qs.filter(starts_at__gte=start, starts_at__lt=end)
    checks = []
    currency = choice.currency
    if choice.salary_min:
        checks.append(lambda d: (salary_top(d, currency) or 0) >= choice.salary_min)
    if choice.no_language:
        checks.append(lambda d: d.get("no_language_ok") is True)
    if choice.with_housing:
        checks.append(lambda d: d.get("housing_provided") is True)
    if choice.price_max:
        checks.append(lambda d: (housing_price(d, currency) or float("inf")) <= choice.price_max)
    if choice.rooms:
        checks.append(lambda d: (_number(d, "rooms") or 0) >= int(choice.rooms))
    for flag, name in ((choice.kids, "kids_ok"), (choice.pets, "pets_ok"), (choice.furnished, "furnished")):
        if flag:
            checks.append(lambda d, name=name: d.get(name) is True)
    if choice.free:
        checks.append(lambda d: d.get("is_free") is True)
    choice.checks = checks
    return qs


def _sort_key(choice):
    currency = choice.currency
    if choice.sort == "salary":
        return lambda row: (-row[2], (salary_top(row[1], currency) is None), -(salary_top(row[1], currency) or 0))
    if choice.sort == "cheap":
        return lambda row: (-row[2], housing_price(row[1], currency) is None, housing_price(row[1], currency) or 0)
    if choice.sort == "expensive":
        return lambda row: (-row[2], housing_price(row[1], currency) is None, -(housing_price(row[1], currency) or 0))
    return None


def paginate(qs, choice, page_number, related=(), prefetch=()):
    """Страница списка: (страница, объявления на ней). Если нужны проверки details или сортировка по цене —
    сначала отбираем номера объявлений в Python, потом загружаем только объявления этой страницы."""
    key = _sort_key(choice)
    if not choice.checks and key is None:
        page = Paginator(qs.order_by(*DB_ORDER[choice.sort]), PAGE_SIZE).get_page(page_number)
        return page, list(page.object_list)
    rows = []
    for row in qs.order_by(*ORDER_NEW).values_list("id", "details", "priority"):
        details = row[1] if isinstance(row[1], dict) else {}
        row = (row[0], details, row[2])
        try:
            if all(check(details) for check in choice.checks):
                rows.append(row)
        except (TypeError, ValueError, AttributeError):
            continue
    if key is not None:
        rows.sort(key=key)
    elif choice.sort in DB_ORDER and choice.sort != "new":
        order = {pk: i for i, pk in enumerate(qs.order_by(*DB_ORDER[choice.sort]).values_list("id", flat=True))}
        rows.sort(key=lambda row: order.get(row[0], 0))
    page = Paginator([row[0] for row in rows], PAGE_SIZE).get_page(page_number)
    found = qs.model.objects.select_related(*related).prefetch_related(*prefetch).in_bulk(list(page.object_list))
    return page, [found[pk] for pk in page.object_list if pk in found]


def form(choice, lang, params):
    """Что показать в форме фильтров над списком."""
    sorts = SORTS.get(choice.kind, SORTS[kinds.BUSINESS])
    kept = {k: v for k, v in params.items() if k in {"q"}}
    return {
        "kind": choice.kind,
        "choice": choice,
        "active": choice.active,
        "show_speaks": choice.kind in kinds.WITH_SPEAKS_FILTER,
        "show_rating": choice.kind in kinds.WITH_REVIEWS,
        "show_free": choice.kind in (kinds.EVENT, kinds.PLACE),
        "currency": kinds.CURRENCY.get(choice.currency, choice.currency),
        "speaks_options": [
            {"code": c, "label": SERVED_LANG_LABELS[c], "selected": c == choice.speaks} for c in SERVED_LANGS
        ],
        "sort_options": [{"code": s, "label": tr(lang, f"sort_{s}"), "selected": s == choice.sort} for s in sorts],
        "when_options": [{"code": w, "label": tr(lang, f"when_{w}"), "selected": w == choice.when} for w in WHEN],
        "rooms_options": [
            {"code": r, "label": tr(lang, "rooms_min", n=r), "selected": r == choice.rooms} for r in ROOMS
        ],
        "reset_url": "?" + urlencode(kept) if kept else "?",
    }


def any_filter_param(params):
    return bool(
        set(params)
        & {
            "speaks",
            "verified",
            "rating",
            "salary",
            "nolang",
            "housing",
            "price",
            "rooms",
            "kids",
            "pets",
            "furnished",
            "when",
            "free",
            "sort",
        }
    )
