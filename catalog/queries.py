"""Общие запросы каталога для бота и сайта."""
from django.db.models import Q
from django.utils import timezone

from .models import Business, Category


def published():
    """Опубликованные объявления, срок показа которых не истёк (вакансии и жильё — 30 дней, событие — до своей даты)."""
    return Business.objects.filter(status=Business.Status.APPROVED).filter(
        Q(expires_at__isnull=True) | Q(expires_at__gt=timezone.now())
    )


def in_category(qs, category_id):
    """Категория вместе с её подкатегориями (для раздела — всё в разделе)."""
    return qs.filter(Q(category_id=category_id) | Q(category__parent_id=category_id))


def in_group(qs, group_id):
    """Всё в надразделе: заведения его разделов и их подкатегорий."""
    return qs.filter(Q(category__group_id=group_id) | Q(category__parent__group_id=group_id))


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
            # по названию города: «парикмахер» и «Эгер» ищутся одинаково
            | Q(city__name_uk__icontains=variant)
            | Q(city__name_ru__icontains=variant)
            | Q(city__name_en__icontains=variant)
        )
    return qs.filter(condition)


def sections():
    return Category.objects.filter(is_active=True, parent__isnull=True).order_by("order", "name_uk")
