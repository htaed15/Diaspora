"""Страны Европы и их крупные города: заводит недостающее, ничего не удаляет и не переписывает.

Запускается при каждой выкладке после seed_hu. Новая страна сразу открыта — в ней можно размещать объявления;
в каталоге она появится сама, когда в ней будет первое опубликованное объявление. Страну, закрытую в админке,
команда снова не открывает; названия и города, исправленные в админке, не трогает (кроме запуска с --update).
"""

from django.core.management.base import BaseCommand

from catalog.europe import EUROPE, OTHER_CITY
from catalog.models import City, Country

NEW_COUNTRY_ORDER = 10  # стартовая страна (Венгрия) стоит с порядком 0 и остаётся первой


class Command(BaseCommand):
    help = "Заводит страны Европы и их крупные города (catalog/europe.py). --update перезаписывает названия и рамки."

    def add_arguments(self, parser):
        parser.add_argument("--update", action="store_true", help="Перезаписать названия, валюту и рамки из europe.py")

    def handle(self, *args, **options):
        update = options["update"]
        new_countries = new_cities = 0
        for code, currency, (uk, ru, en), frame, cities in EUROPE:
            country, created = Country.objects.get_or_create(
                code=code,
                defaults={
                    "currency": currency,
                    "name_uk": uk,
                    "name_ru": ru,
                    "name_en": en,
                    "is_active": True,
                    "order": NEW_COUNTRY_ORDER,
                },
            )
            new_countries += created
            changed = []
            if update and not created:
                country.currency, country.name_uk, country.name_ru, country.name_en = currency, uk, ru, en
                changed += ["currency", "name_uk", "name_ru", "name_en"]
            if created or update or country.bounds() is None:
                country.south, country.west, country.north, country.east = frame
                changed += ["south", "west", "north", "east"]
            if changed:
                country.save(update_fields=changed)
            # «Другой город» есть у каждой страны: через него автор вписывает город, которого нет в списке
            for order, (slug, c_uk, c_ru, c_en) in enumerate([*cities, OTHER_CITY] if cities else []):
                defaults = {
                    "name_uk": c_uk,
                    "name_ru": c_ru,
                    "name_en": c_en,
                    "order": 999 if slug == "other" else order,
                }
                city, city_created = City.objects.get_or_create(country=country, slug=slug, defaults=defaults)
                new_cities += city_created
                if update and not city_created:
                    City.objects.filter(pk=city.pk).update(**defaults)
        self.stdout.write(
            f"Страны Европы: всего {len(EUROPE)}, новых стран — {new_countries}, новых городов — {new_cities}"
        )
