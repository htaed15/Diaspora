from django.core.management.base import BaseCommand
from django.db import transaction

from catalog.models import Business, Category, City, Country, Review, TelegramUser
from catalog.seed_data import CATEGORIES, CITIES_HU, COUNTRY_HU, DEMO_BUSINESSES, DEMO_EXTRAS, DEMO_REVIEWS


def upsert(model, lookup, defaults, update):
    """Создаёт запись, если её нет. Существующую обновляет только с --update,
    чтобы не затирать то, что поправили в админке."""
    if update:
        obj, _ = model.objects.update_or_create(**lookup, defaults=defaults)
    else:
        obj, _ = model.objects.get_or_create(**lookup, defaults=defaults)
    return obj


class Command(BaseCommand):
    help = (
        "Создаёт Венгрию, города и категории (только недостающие). "
        "--update перезаписывает названия из seed_data.py, --demo добавляет 6 демо-заведений с отзывами."
    )

    def add_arguments(self, parser):
        parser.add_argument("--demo", action="store_true", help="Добавить демо-заведения для проверки бота")
        parser.add_argument("--update", action="store_true", help="Перезаписать названия и порядок из seed_data.py")

    @transaction.atomic
    def handle(self, *args, **options):
        update = options["update"]
        uk, ru, en = COUNTRY_HU["names"]
        country = upsert(
            Country,
            {"code": COUNTRY_HU["code"]},
            # Венгрия — стартовая страна, сразу открыта. Новые страны создаются закрытыми.
            {"currency": COUNTRY_HU["currency"], "name_uk": uk, "name_ru": ru, "name_en": en, "is_active": True},
            update,
        )

        for order, (slug, uk, ru, en) in enumerate(CITIES_HU):
            upsert(
                City,
                {"country": country, "slug": slug},
                {"name_uk": uk, "name_ru": ru, "name_en": en, "order": 999 if slug == "other" else order},
                update,
            )

        for order, (slug, emoji, (uk, ru, en), children) in enumerate(CATEGORIES):
            parent = upsert(
                Category,
                {"slug": slug},
                {"parent": None, "emoji": emoji, "name_uk": uk, "name_ru": ru, "name_en": en, "order": order},
                update,
            )
            for child_order, (child_slug, (c_uk, c_ru, c_en)) in enumerate(children):
                upsert(
                    Category,
                    {"slug": child_slug},
                    {"parent": parent, "name_uk": c_uk, "name_ru": c_ru, "name_en": c_en, "order": child_order},
                    update,
                )

        self.stdout.write(
            self.style.SUCCESS(
                f"Страна {country.code}: городов {country.cities.count()}, категорий {Category.objects.count()}"
            )
        )

        if options["demo"]:
            created = 0
            for cat_slug, city_slug, name, description, phone, telegram, langs, hours in DEMO_BUSINESSES:
                if Business.objects.filter(name=name).exists():
                    continue
                business = Business(
                    country=country,
                    city=City.objects.get(country=country, slug=city_slug),
                    category=Category.objects.get(slug=cat_slug),
                    name=name,
                    phone=phone,
                    telegram=telegram,
                    languages=langs,
                    hours=hours,
                    address="Andrássy út 1" if city_slug == "budapest" else "",
                    announced=True,  # демо не публикуем в каналы
                )
                business.set_description(description, "uk")
                business.approve()
                business.save()
                created += 1
            self.stdout.write(self.style.SUCCESS(f"Демо-заведений добавлено: {created}"))
            self._demo_extras()

    def _demo_extras(self):
        """Партнёр, «Проверено» и отзывы у демо-заведений. Только у демо и только один раз."""
        for name, fields in DEMO_EXTRAS.items():
            business = Business.objects.filter(name=name).first()
            if business and not (business.is_partner or business.is_verified):
                for field_name, value in fields.items():
                    setattr(business, field_name, value)
                business.save()
        for name, telegram_id, author_name, rating, text in DEMO_REVIEWS:
            business = Business.objects.filter(name=name).first()
            if not business:
                continue
            author, _ = TelegramUser.objects.get_or_create(
                telegram_id=telegram_id, defaults={"first_name": author_name, "language": "ru", "is_blocked": True}
            )
            if not Review.objects.filter(business=business, author=author).exists():
                Review.objects.create(business=business, author=author, rating=rating, text=text, language="ru")
