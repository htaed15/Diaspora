"""Общие запросы каталога для бота и сайта."""

from django.db.models import Count, Q
from django.utils import timezone

from .models import Business, Category


def published():
    """Опубликованные объявления, срок показа которых не истёк (вакансии и жильё — 30 дней, событие — до своей даты)."""
    return Business.objects.filter(status=Business.Status.APPROVED).filter(
        Q(expires_at__isnull=True) | Q(expires_at__gt=timezone.now())
    )


def _extra_ids(**condition):
    """id объявлений, у которых среди дополнительных подразделов есть подходящий (подзапрос, без повторов строк)."""
    return Business.extra_categories.through.objects.filter(**condition).values("business_id")


def in_category(qs, category_id):
    """Категория вместе с её подкатегориями (для раздела — всё в разделе). В подразделе — и объявления,
    у которых он дополнительный: мастер маникюра, который делает и брови, есть и в «Бровях»."""
    return qs.filter(
        Q(category_id=category_id) | Q(category__parent_id=category_id) | Q(pk__in=_extra_ids(category_id=category_id))
    )


def category_counts(qs):
    """{id категории: число объявлений} — по основной категории и по дополнительным подразделам.
    Объявление считается в каждом своём подразделе один раз; раздел считают по основной категории."""
    counts = dict(qs.values_list("category_id").annotate(n=Count("id")).order_by())
    extra = (
        Business.extra_categories.through.objects.filter(business__in=qs.values("id"))
        .values_list("category_id")
        .annotate(n=Count("business_id"))
        .order_by()
    )
    for category_id, n in extra:
        counts[category_id] = counts.get(category_id, 0) + n
    return counts


def in_group(qs, group_id):
    """Всё в надразделе: заведения его разделов и их подкатегорий."""
    return qs.filter(Q(category__group_id=group_id) | Q(category__parent__group_id=group_id))


def text_search(qs, query):
    # SQLite ищет без учёта регистра только латиницу, поэтому пробуем несколько написаний
    condition = Q()
    for variant in {query, query.lower(), query.capitalize()}:
        condition |= (
            Q(name__icontains=variant)
            | Q(name_uk__icontains=variant)
            | Q(name_ru__icontains=variant)
            | Q(name_en__icontains=variant)
            | Q(description_uk__icontains=variant)
            | Q(description_ru__icontains=variant)
            | Q(description_en__icontains=variant)
            # другие названия места («Рыбацкий бастион» у «Рибальського бастіону») — catalog/places_hu.py
            | Q(details__aliases__icontains=variant)
            | Q(category__name_uk__icontains=variant)
            | Q(category__name_ru__icontains=variant)
            | Q(category__name_en__icontains=variant)
            | Q(pk__in=_extra_ids(category__name_uk__icontains=variant))
            | Q(pk__in=_extra_ids(category__name_ru__icontains=variant))
            | Q(pk__in=_extra_ids(category__name_en__icontains=variant))
            # по названию города: «парикмахер» и «Эгер» ищутся одинаково
            | Q(city__name_uk__icontains=variant)
            | Q(city__name_ru__icontains=variant)
            | Q(city__name_en__icontains=variant)
        )
    return qs.filter(condition)


def sections():
    return Category.objects.filter(is_active=True, parent__isnull=True).order_by("order", "name_uk")
