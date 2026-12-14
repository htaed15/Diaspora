import shutil
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from catalog.europe import FRAMES
from catalog.models import (
    Ad,
    BotState,
    Business,
    BusinessPhoto,
    BusinessVideo,
    Category,
    CategoryGroup,
    City,
    Country,
    Review,
    TelegramUser,
)
from catalog.seed_data import (
    CATALOG,
    CATALOG_REVISION,
    CITIES_HU,
    COUNTRY_HU,
    DEMO_BUSINESSES,
    DEMO_DETAILS,
    DEMO_EXTRAS,
    DEMO_REVIEWS,
    DEMO_VIDEOS,
    GROUP_KINDS,
    LISTING_MOVES,
    REMOVED_GROUPS,
    RETIRED,
    SECTION_MOVES,
)

DEMO_MEDIA_DIR = Path(__file__).resolve().parent.parent.parent / "demo_media"
REVISION_KEY = "catalog_revision"  # в BotState: какая версия дерева из seed_data.py уже записана в базу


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
        "Создаёт Венгрию, города и каталог: надразделы, разделы, подкатегории (только недостающие). "
        "--update перезаписывает названия из seed_data.py, --demo добавляет демо-объявления с картинками и отзывами."
    )

    def add_arguments(self, parser):
        parser.add_argument("--demo", action="store_true", help="Добавить демо-заведения для проверки бота")
        parser.add_argument("--update", action="store_true", help="Перезаписать названия и порядок из seed_data.py")

    @transaction.atomic
    def handle(self, *args, **options):
        update = options["update"]
        # Новая версия дерева (CATALOG_REVISION): один раз переписываем названия, порядок и место разделов
        # и подкатегорий, как с --update, и делаем разовые переносы объявлений.
        new_revision = BotState.get(REVISION_KEY) != str(CATALOG_REVISION)
        uk, ru, en = COUNTRY_HU["names"]
        country = upsert(
            Country,
            {"code": COUNTRY_HU["code"]},
            # Венгрия — стартовая страна, сразу открыта. Новые страны создаются закрытыми.
            {"currency": COUNTRY_HU["currency"], "name_uk": uk, "name_ru": ru, "name_en": en, "is_active": True},
            update,
        )

        if country.bounds() is None:  # рамка страны на карте: по ней анкета показывает страну и проверяет метку
            country.south, country.west, country.north, country.east = FRAMES[country.code]
            country.save(update_fields=["south", "west", "north", "east"])

        for order, (slug, uk, ru, en) in enumerate(CITIES_HU):
            upsert(
                City,
                {"country": country, "slug": slug},
                {"name_uk": uk, "name_ru": ru, "name_en": en, "order": 999 if slug == "other" else order},
                update,
            )

        section_order = 0
        for group_order, (group_slug, group_emoji, (g_uk, g_ru, g_en), sections) in enumerate(CATALOG):
            group = upsert(
                CategoryGroup,
                {"slug": group_slug},
                {"emoji": group_emoji, "name_uk": g_uk, "name_ru": g_ru, "name_en": g_en, "order": group_order},
                update or new_revision,
            )
            # тип анкеты (вакансия, событие, жильё, место) задаётся кодом, а не админкой
            kind = GROUP_KINDS.get(group_slug, "business")
            if group.kind != kind:
                group.kind = kind
                group.save(update_fields=["kind"])
            for slug, emoji, (uk, ru, en), children in sections:
                existing = Category.objects.filter(slug=slug).first()
                # Раздел впервые попадает в надраздел (база создана до надразделов) —
                # берём из seed_data его название, порядок и подкатегории, как при --update.
                regroup = update or new_revision or (existing is not None and existing.group_id is None)
                parent = upsert(
                    Category,
                    {"slug": slug},
                    {
                        "group": group,
                        "parent": None,
                        "emoji": emoji,
                        "name_uk": uk,
                        "name_ru": ru,
                        "name_en": en,
                        "order": section_order,
                    },
                    regroup,
                )
                section_order += 1
                for child_order, (child_slug, (c_uk, c_ru, c_en)) in enumerate(children):
                    # подкатегория, переехавшая в другой раздел (или бывший раздел), тоже обновляется
                    moved = Category.objects.filter(slug=child_slug).exclude(parent=parent).exists()
                    upsert(
                        Category,
                        {"slug": child_slug},
                        {
                            "parent": parent,
                            "group": None,
                            "name_uk": c_uk,
                            "name_ru": c_ru,
                            "name_en": c_en,
                            "order": child_order,
                        },
                        regroup or moved,
                    )

        if new_revision:
            self._one_time_moves()
            BotState.set(REVISION_KEY, CATALOG_REVISION)
        self._retire_sections()
        self._remove_groups()

        self.stdout.write(
            self.style.SUCCESS(
                f"Страна {country.code}: городов {country.cities.count()}, категорий {Category.objects.count()}"
            )
        )

        if options["demo"]:
            created = 0
            for item in DEMO_BUSINESSES:
                extra = DEMO_DETAILS.get(item["key"], {})
                business = Business.objects.filter(name=item["name"]).first()
                if business is None:
                    business = Business(
                        country=country,
                        city=City.objects.get(country=country, slug=item["city"]),
                        category=Category.objects.get(slug=item["category"]),
                        name=item["name"],
                        phone=item["phone"],
                        telegram=item["telegram"],
                        languages=item["languages"],
                        hours=item["hours"],
                        address=item["address"],
                        latitude=item["latitude"],
                        longitude=item["longitude"],
                        details=dict(extra.get("details", {})),
                        announced=True,  # демо не публикуем в каналы
                    )
                    business.set_description(item["description"], item["lang"])
                    self._demo_event_date(business, extra)
                    business.approve()
                    business.save()
                    created += 1
                else:
                    # демо из прежних версий: подраздел из нового дерева, точка на карте и поля анкеты по типу
                    if business.category.slug != item["category"]:
                        business.category = Category.objects.get(slug=item["category"])
                    if business.latitude is None:
                        business.address = item["address"]
                        business.latitude, business.longitude = item["latitude"], item["longitude"]
                    if extra.get("details") and not business.details:
                        business.details = dict(extra["details"])
                        business.hours = item["hours"]
                    self._demo_event_date(business, extra)
                    business.refresh_expiry()  # демо-вакансии и жильё не должны исчезать через месяц
                    business.save()
                self._demo_media(business, item["key"])
            self.stdout.write(self.style.SUCCESS(f"Демо-объявлений добавлено: {created}"))
            self._demo_extras()

    @staticmethod
    def _demo_event_date(business, extra):
        """Дата демо-события всегда в будущем: иначе оно само исчезнет из каталога."""
        if "event_in_days" not in extra:
            return
        now = timezone.now()
        if business.starts_at is None or business.starts_at < now:
            day = timezone.localtime(now) + timedelta(days=extra["event_in_days"])
            business.starts_at = day.replace(hour=extra.get("event_hour", 19), minute=0, second=0, microsecond=0)

    def _demo_media(self, business, key):
        """Нарисованные картинки и короткое видео из catalog/demo_media — только если у заведения их ещё нет.
        Файлы копируются в MEDIA_ROOT/demo/, как будто их загрузили через сайт."""
        target = Path(settings.MEDIA_ROOT) / "demo"
        target.mkdir(parents=True, exist_ok=True)

        def stored(name):
            source = DEMO_MEDIA_DIR / name
            if not source.exists():
                return ""
            if not (target / name).exists():
                shutil.copyfile(source, target / name)
            return f"demo/{name}"

        if not business.photos.exists():
            for order, name in enumerate((f"{key}-1.jpg", f"{key}-2.jpg")):
                path = stored(name)
                if path:
                    BusinessPhoto.objects.create(business=business, image=path, order=order)
        if key in DEMO_VIDEOS and not business.videos.exists():
            path = stored(f"{key}.mp4")
            if path:
                BusinessVideo.objects.create(business=business, video=path)

    def _one_time_moves(self):
        """Переносы при переходе на новую версию дерева: объявления прямо в разделе, который получил
        подразделы, — в подраздел; отдельные объявления — по началу названия."""
        for section_slug, target_slug in SECTION_MOVES.items():
            target = Category.objects.filter(slug=target_slug).first()
            if target is not None:
                Business.objects.filter(category__slug=section_slug).update(category=target)
        for from_slug, name_start, target_slug in LISTING_MOVES:
            target = Category.objects.filter(slug=target_slug).first()
            if target is not None:
                Business.objects.filter(category__slug=from_slug, name__startswith=name_start).update(category=target)

    def _retire_sections(self):
        """Убирает разделы из RETIRED, когда в них не осталось подкатегорий: заведения и реклама переезжают."""
        for old_slug, new_slug in RETIRED.items():
            old = Category.objects.filter(slug=old_slug).first()
            target = Category.objects.filter(slug=new_slug).first()
            if old is None or target is None or old.children.exists():
                continue
            Business.objects.filter(category=old).update(category=target)
            Ad.objects.filter(category=old).update(category=target)
            old.delete()

    def _remove_groups(self):
        """Убирает из каталога надразделы из REMOVED_GROUPS. Настоящие объявления не трогает:
        раздел с ними только скрывается; демо-объявления удаляются."""
        for slug in REMOVED_GROUPS:
            group = CategoryGroup.objects.filter(slug=slug).first()
            if group is None:
                continue
            for section in Category.objects.filter(group=group):
                categories = [section, *section.children.all()]
                Business.objects.filter(category__in=categories, name__startswith="Демо:").delete()
                in_use = (
                    Business.objects.filter(category__in=categories).exists()
                    or Ad.objects.filter(category__in=categories).exists()
                )
                if in_use:
                    Category.objects.filter(pk__in=[c.pk for c in categories]).update(is_active=False)
                else:
                    section.delete()
            if Category.objects.filter(group=group).exists():
                if group.is_active:
                    group.is_active = False
                    group.save(update_fields=["is_active"])
            else:
                group.delete()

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
