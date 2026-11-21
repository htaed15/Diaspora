"""Общие запросы каталога для бота и сайта."""
from django.db.models import Q

from .models import Business, Category


def published():
    return Business.objects.filter(status=Business.Status.APPROVED)


def in_category(qs, category_id):
    """Категория вместе с её подкатегориями (для раздела — всё в разделе)."""
    return qs.filter(Q(category_id=category_id) | Q(category__parent_id=category_id))


def text_search(qs, query):
    # SQLite ищет без учёта регистра только латиницу, поэтому пробуем несколько написаний
    condition = Q()
    for variant in {query, query.lower(), query.capitalize()}:
        condition |= (
            Q(name__icontains=variant)
            | Q(description_uk__icontains=variant)
            | Q(description_ru__icontains=variant)
            | Q(description_en__icontains=variant)
            | Q(category__name_uk__icontains=variant)
            | Q(category__name_ru__icontains=variant)
            | Q(category__name_en__icontains=variant)
        )
    return qs.filter(condition)


def sections():
    return Category.objects.filter(is_active=True, parent__isnull=True).order_by("order", "name_uk")
