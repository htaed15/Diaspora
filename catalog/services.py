"""Действия с каталогом, общие для бота и сайта."""

import re
import unicodedata

from django.db import IntegrityError, transaction
from django.db.models import Count, Q

from . import queries
from .models import Business, City, Review

REVIEW_MAX = 1000


def submit_review(business_id, author_id, rating, text, lang, notify_owner_later=False):
    """Сохраняет (или заменяет) отзыв автора о заведении.
    Возвращает dict для уведомления владельца или None, если отзыв оставить нельзя.
    notify_owner_later=True — уведомление отправит воркер (отзыв пришёл с сайта)."""
    try:
        rating = int(rating)
    except (TypeError, ValueError):
        return None
    business = queries.published().select_related("owner").filter(id=business_id).first()
    if not business or business.owner_id == author_id or not 1 <= rating <= 5:
        return None
    text = (text or "").strip()[:REVIEW_MAX]
    try:
        with transaction.atomic():
            review = Review.objects.select_for_update().filter(business=business, author_id=author_id).first()
            review = review or Review(business=business, author_id=author_id)
            review.rating, review.text, review.language = rating, text, lang
            review.is_visible = True
            review.owner_notified = not notify_owner_later or business.owner_id is None
            review.save()
    except IntegrityError:  # двойное нажатие: первый отзыв уже сохранён
        return None
    owner = business.owner
    if not owner or owner.is_blocked:
        return {"owner_chat": None, "name": business.name}
    return {"owner_chat": owner.chat, "owner_lang": owner.language or "uk", "name": business.name}


# --- города, добавленные пользователями ---------------------------------------------------
# Автор выбирает «Другой город» и вписывает название. Такой город создаётся сразу, но в списках
# (выбор места на сайте, клавиатуры бота, анкета) появляется, когда в нём есть опубликованное заведение.

OTHER_CITY_SLUG = "other"
USER_CITY_ORDER = 1000  # порядок у городов от пользователей; в админке можно поставить обычный
CITY_NAME_MAX = 60

_CYRILLIC = {
    "а": "a",
    "б": "b",
    "в": "v",
    "г": "h",
    "ґ": "g",
    "д": "d",
    "е": "e",
    "ё": "e",
    "є": "ie",
    "ж": "zh",
    "з": "z",
    "и": "y",
    "і": "i",
    "ї": "i",
    "й": "i",
    "к": "k",
    "л": "l",
    "м": "m",
    "н": "n",
    "о": "o",
    "п": "p",
    "р": "r",
    "с": "s",
    "т": "t",
    "у": "u",
    "ф": "f",
    "х": "kh",
    "ц": "ts",
    "ч": "ch",
    "ш": "sh",
    "щ": "shch",
    "ъ": "",
    "ы": "y",
    "ь": "",
    "э": "e",
    "ю": "iu",
    "я": "ia",
}


def clean_city_name(raw):
    """Название города от пользователя: буквы, пробел, дефис, апостроф, точка; 2–60 символов. Иначе ""."""
    name = " ".join(str(raw or "").split())
    if not 2 <= len(name) <= CITY_NAME_MAX:
        return ""
    if not all(ch.isalpha() or ch in " -'’." for ch in name) or not name[0].isalpha():
        return ""
    return name[0].upper() + name[1:]


def _city_slug(name):
    text = "".join(_CYRILLIC.get(ch, ch) for ch in name.lower())
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")[:50]


def find_or_create_city(country, name):
    """Город страны с таким названием (на любом языке, без учёта регистра) или новый. name — после clean_city_name."""
    wanted = name.casefold()
    for city in City.objects.filter(country=country).exclude(slug=OTHER_CITY_SLUG):
        if wanted in {city.name_uk.casefold(), city.name_ru.casefold(), city.name_en.casefold()}:
            return city
    base = _city_slug(name) or "city"
    slug, n = base, 1
    while slug == OTHER_CITY_SLUG or City.objects.filter(country=country, slug=slug).exists():
        n += 1
        slug = f"{base}-{n}"
    return City.objects.create(
        country=country, slug=slug, name_uk=name, name_ru=name, name_en=name, order=USER_CITY_ORDER
    )


def listed_cities(qs=None, keep_id=None):
    """Города для списков: все обычные и добавленные пользователями, если в них есть опубликованное заведение.
    keep_id — город, который нужен в списке в любом случае (у редактируемого заведения). «Другой город» — последним."""
    qs = City.objects.all() if qs is None else qs
    published = Count("business", filter=Q(business__status=Business.Status.APPROVED))
    qs = qs.filter(is_active=True).annotate(published=published)
    condition = Q(order__lt=USER_CITY_ORDER) | Q(published__gt=0)
    if keep_id:
        condition |= Q(pk=keep_id)
    cities = list(qs.filter(condition).order_by("order", "name_uk"))
    return [c for c in cities if c.slug != OTHER_CITY_SLUG] + [c for c in cities if c.slug == OTHER_CITY_SLUG]
