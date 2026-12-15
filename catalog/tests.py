"""Тесты моделей и команды seed_hu. Запуск: python manage.py test"""

import io
import json
import urllib.error
from datetime import timedelta
from types import SimpleNamespace
from unittest import mock
from urllib.parse import parse_qs, urlsplit

from django.contrib import admin as django_admin
from django.contrib.auth import get_user_model
from django.contrib.messages.storage.fallback import FallbackStorage
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings
from django.utils import timezone

from . import geo, kinds, queries, services
from .models import (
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
    SiteLogin,
    TelegramUser,
    international_phone,
)
from .seed_data import DEMO_BUSINESSES, DEMO_VIDEOS


class SeedTest(TestCase):
    def test_seed_is_idempotent(self):
        call_command("seed_hu", "--demo", verbosity=0)
        call_command("seed_hu", "--demo", verbosity=0)
        self.assertEqual(Country.objects.count(), 1)
        self.assertTrue(Country.objects.get(code="HU").is_active)
        self.assertGreaterEqual(City.objects.count(), 15)
        self.assertTrue(Category.objects.filter(parent__isnull=True).exists())
        self.assertEqual(Business.objects.filter(name__startswith="Демо").count(), len(DEMO_BUSINESSES))
        # у каждого демо две картинки, у части — видео; повторный запуск их не удваивает
        self.assertEqual(BusinessPhoto.objects.count(), 2 * len(DEMO_BUSINESSES))
        self.assertEqual(BusinessVideo.objects.count(), len(DEMO_VIDEOS))
        self.assertFalse(Business.objects.filter(name__startswith="Демо", latitude__isnull=True).exists())
        cafe = Business.objects.get(name="Демо: Кафе «Варенична»")
        self.assertTrue(cafe.is_partner)
        self.assertEqual(cafe.priority, 2)
        self.assertEqual(cafe.rating_count, 2)
        self.assertEqual(cafe.rating_avg, 4.5)


class CatalogGroupsTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_hu", "--demo", verbosity=0)

    def test_every_section_has_group(self):
        self.assertFalse(Category.objects.filter(parent__isnull=True, group__isnull=True).exists())
        self.assertEqual(
            list(CategoryGroup.objects.values_list("slug", flat=True)),
            ["venues", "masters", "services", "transport", "places", "events", "jobs", "housing"],
        )

    def test_market_is_removed_from_old_database(self):
        """Старая база с торговой площадкой: пустые разделы и демо удаляются,
        раздел с настоящим объявлением только скрывается вместе с надразделом."""
        market = CategoryGroup.objects.create(
            slug="market", name_uk="Торговий майданчик", name_ru="Торговая площадка", order=8
        )
        empty = Category.objects.create(slug="market-clothes", name_uk="Одяг", group=market)
        demo_only = Category.objects.create(slug="market-electronics", name_uk="Електроніка", group=market)
        used = Category.objects.create(slug="free-stuff", name_uk="Віддам даром", group=market)
        budapest = City.objects.get(slug="budapest")
        Business.objects.create(name="Демо: iPhone 13, 128 ГБ", category=demo_only, city=budapest, status="approved")
        real = Business.objects.create(name="Отдам диван", category=used, city=budapest, status="approved")
        call_command("seed_hu", "--demo", verbosity=0)
        self.assertFalse(Category.objects.filter(pk__in=[empty.pk, demo_only.pk]).exists())
        self.assertFalse(Business.objects.filter(name__startswith="Демо: iPhone").exists())
        used.refresh_from_db()
        market.refresh_from_db()
        self.assertEqual((used.is_active, market.is_active), (False, False))
        self.assertTrue(Business.objects.filter(pk=real.pk).exists())
        # когда настоящих объявлений не остаётся, надраздел исчезает совсем
        real.delete()
        call_command("seed_hu", verbosity=0)
        self.assertFalse(CategoryGroup.objects.filter(slug="market").exists())

    def test_old_database_gets_groups(self):
        """База, созданная до надразделов: разделы получают надраздел и название из seed_data."""
        CategoryGroup.objects.all().delete()
        Category.objects.filter(slug="services").update(name_ru="Услуги")
        call_command("seed_hu", verbosity=0)
        section = Category.objects.get(slug="services")
        self.assertEqual(section.group.slug, "services")
        self.assertEqual(section.name_ru, "Право, финансы, бизнес")

    def test_transport_becomes_group(self):
        """Старая база: «Перевозки» — раздел с подкатегориями. После seed — надраздел, раздел удалён."""
        old = Category.objects.create(slug="transport", name_uk="Перевезення", name_ru="Перевозки")
        trips = Category.objects.get(slug="to-ukraine")
        Category.objects.filter(slug__in=["to-ukraine", "parcels", "taxi-transfer", "moving"]).update(
            parent=old, group=None
        )
        business = Business.objects.get(name="Демо: Перевезення Будапешт — Київ")
        business.category = old
        business.save()
        call_command("seed_hu", verbosity=0)
        self.assertFalse(Category.objects.filter(slug="transport").exists())
        trips.refresh_from_db()
        self.assertIsNone(trips.parent_id)
        self.assertEqual(trips.group.slug, "transport")
        business.refresh_from_db()
        self.assertEqual(business.category_id, trips.id)

    def test_places_become_tourist_places(self):
        """Старая база: в «Местах» были общины и церкви. Клуб переезжает в «События», старые разделы исчезают."""
        places = CategoryGroup.objects.get(slug="places")
        old = Category.objects.create(slug="community", name_uk="Громади", name_ru="Общины", group=places)
        Category.objects.create(slug="churches", name_uk="Церкви", name_ru="Церкви", group=places)
        club = Business.objects.get(name="Демо: Разговорный клуб по четвергам")
        club.category = old
        club.save()
        call_command("seed_hu", verbosity=0)
        self.assertFalse(Category.objects.filter(slug__in=["community", "churches", "official", "sights"]).exists())
        club.refresh_from_db()
        self.assertEqual(club.category.slug, "clubs")
        self.assertEqual(club.category.group.slug, "events")
        self.assertEqual(
            set(Category.objects.filter(group=places).values_list("slug", flat=True)),
            {"attractions", "museums", "baths", "parks", "with-kids", "day-trips", "markets-food", "tours"},
        )

    def test_new_tree_applied_once(self):
        """База со старым деревом (до 26.11.2026): новая версия переписывает названия и место разделов один раз,
        объявление прямо в «Заводе и складе» уходит в «Операторов», Danich Olha — в «Тритментологов»."""
        from .models import BotState

        places = CategoryGroup.objects.get(slug="places")
        Category.objects.filter(slug="castles").update(parent=None, group=places, name_ru="Замки")
        Category.objects.filter(slug="sport").update(parent=Category.objects.get(slug="leisure"), group=None)
        Category.objects.filter(slug="food").update(name_ru="Еда")
        budapest = City.objects.get(slug="budapest")
        factory, hair = Category.objects.get(slug="jobs-factory"), Category.objects.get(slug="hairdressers")
        job = Business.objects.create(name="Оператор станка", category=factory, city=budapest, status="approved")
        olha = Business.objects.create(
            name="Danich Olha — Hair Treatment Specialist", category=hair, city=budapest, status="approved"
        )
        BotState.set("catalog_revision", 1)
        call_command("seed_hu", verbosity=0)
        castles = Category.objects.get(slug="castles")
        self.assertEqual(
            (castles.parent.slug, castles.group_id, castles.name_ru), ("attractions", None, "Замки и дворцы")
        )
        sport = Category.objects.get(slug="sport")
        self.assertEqual((sport.parent_id, sport.group.slug), (None, "venues"))
        self.assertEqual(Category.objects.get(slug="food").name_ru, "Продукты и еда на заказ")
        job.refresh_from_db()
        olha.refresh_from_db()
        self.assertEqual((job.category.slug, olha.category.slug), ("job-operators", "hair-treatment"))
        self.assertEqual(BotState.get("catalog_revision"), "2")
        # второй запуск ничего не переносит: «Другое» в разделе остаётся «Другим»
        other = Business.objects.create(name="Наладчик", category=factory, city=budapest, status="approved")
        Category.objects.filter(slug="food").update(name_ru="Кухня")
        call_command("seed_hu", verbosity=0)
        other.refresh_from_db()
        self.assertEqual(other.category_id, factory.id)
        self.assertEqual(Category.objects.get(slug="food").name_ru, "Кухня")
        self.assertEqual(Category.objects.filter(parent__isnull=True).count(), 60)
        self.assertEqual(Category.objects.filter(parent__isnull=False).count(), 341)

    def test_admin_edits_survive_reseed(self):
        Category.objects.filter(slug="food").update(name_ru="Кухня")
        call_command("seed_hu", verbosity=0)
        self.assertEqual(Category.objects.get(slug="food").name_ru, "Кухня")

    def test_bot_navigation(self):
        from asgiref.sync import async_to_sync

        from bot import db

        root = async_to_sync(db.list_categories)(0, "ru")
        self.assertEqual(len(root), 8)
        self.assertTrue(all(item_id < 0 for item_id, _label in root))
        venues = CategoryGroup.objects.get(slug="venues")
        food = Category.objects.get(slug="food")
        self.assertIn(food.id, [item_id for item_id, _label in async_to_sync(db.list_categories)(-venues.id, "ru")])
        self.assertEqual(async_to_sync(db.category_info)(food.id, "ru")["back_to"], -venues.id)
        budapest = City.objects.get(slug="budapest")
        page = async_to_sync(db.list_by_category)(-venues.id, budapest.id, 0, "ru")
        self.assertIn("Заведения", page.title)
        self.assertGreaterEqual(page.total, 2)
        # из подраздела — к его разделу, из раздела без подразделов — к надразделу
        concerts = Category.objects.get(slug="concerts")
        live = Category.objects.get(slug="concerts-live")
        self.assertEqual(async_to_sync(db.list_by_category)(live.id, budapest.id, 0, "ru").back_to, concerts.id)
        other_jobs = Category.objects.get(slug="jobs-other")
        page = async_to_sync(db.list_by_category)(other_jobs.id, budapest.id, 0, "ru")
        self.assertEqual(page.back_to, -CategoryGroup.objects.get(slug="jobs").id)


class ListingKindsTest(TestCase):
    """Типы анкет: вакансия, событие, жильё, туристическое место."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_hu", "--demo", verbosity=0)

    def demo(self, name):
        return Business.objects.select_related("category__group", "category__parent__group").get(name=name)

    def test_groups_define_kind(self):
        found = dict(CategoryGroup.objects.values_list("slug", "kind"))
        self.assertEqual(
            {slug: kind for slug, kind in found.items() if kind != "business"},
            {"places": "place", "events": "event", "jobs": "job", "housing": "housing"},
        )
        # тип анкеты задаётся кодом: правка в админке не переживает seed
        CategoryGroup.objects.filter(slug="jobs").update(kind="business")
        call_command("seed_hu", verbosity=0)
        self.assertEqual(CategoryGroup.objects.get(slug="jobs").kind, "job")
        self.assertEqual(self.demo("Демо: Повар в кафе").kind, "job")
        self.assertEqual(self.demo("Демо: Кафе «Варенична»").kind, "business")
        self.assertEqual(self.demo("Демо: Рыбацкий бастион").kind, "place")

    def test_jobs_and_housing_expire(self):
        job = self.demo("Демо: Повар в кафе")
        self.assertAlmostEqual(job.expires_at, timezone.now() + timedelta(days=30), delta=timedelta(minutes=5))
        self.assertIsNotNone(self.demo("Демо: Комната для студента").expires_at)
        self.assertIsNone(self.demo("Демо: Кафе «Варенична»").expires_at)
        self.assertIsNone(self.demo("Демо: Рыбацкий бастион").expires_at)
        Business.objects.filter(pk=job.pk).update(expires_at=timezone.now() - timedelta(minutes=1))
        self.assertFalse(queries.published().filter(pk=job.pk).exists())
        job.refresh_from_db()
        self.assertTrue(job.is_expired())
        job.refresh_expiry()
        job.save()
        self.assertTrue(queries.published().filter(pk=job.pk).exists())

    def test_owner_is_warned_before_listing_expires(self):
        from asgiref.sync import async_to_sync

        from bot import worker

        owner = TelegramUser.objects.create(telegram_id=7001, first_name="Олена", language="uk")
        job = self.demo("Демо: Повар в кафе")
        flat = self.demo("Демо: Квартира, 2 комнаты, VII район")
        concert = self.demo("Демо: Вечер живой музыки")
        Business.objects.filter(pk__in=[job.pk, flat.pk, concert.pk]).update(owner=owner)
        self.assertEqual(async_to_sync(worker._expiring_listings)(), [])  # до конца срока ещё далеко
        soon = timezone.now() + timedelta(days=1)
        Business.objects.filter(pk__in=[job.pk, concert.pk]).update(expires_at=soon)
        found = async_to_sync(worker._expiring_listings)()
        # о вакансии предупреждаем; событие просто проходит, о нём не пишем
        self.assertEqual([(row[0], row[1], row[2]) for row in found], [(job.pk, 7001, "uk")])
        async_to_sync(worker._mark_expiry_notified)(job.pk)
        self.assertEqual(async_to_sync(worker._expiring_listings)(), [])
        # после продления о новом сроке предупредим заново
        job.refresh_from_db()
        job.refresh_expiry()
        self.assertFalse(job.expiry_notified)

    def test_event_is_shown_until_it_is_over(self):
        concert = self.demo("Демо: Вечер живой музыки")
        self.assertGreater(concert.starts_at, timezone.now())
        self.assertEqual(concert.expires_at, concert.starts_at + timedelta(days=1))
        concert.starts_at = timezone.now() - timedelta(days=3)
        concert.approve()
        concert.save()
        self.assertFalse(queries.published().filter(pk=concert.pk).exists())
        # повторный запуск seed переносит прошедшее демо-событие в будущее
        call_command("seed_hu", "--demo", verbosity=0)
        self.assertTrue(queries.published().filter(pk=concert.pk).exists())
        # событие без даты (клуб по четвергам) не исчезает
        self.assertIsNone(self.demo("Демо: Разговорный клуб по четвергам").expires_at)

    def test_card_fact_and_rows(self):
        nbsp = "\u00a0"
        flat = self.demo("Демо: Квартира, 2 комнаты, VII район")
        self.assertEqual(kinds.card_fact(flat, flat.kind, "ru"), f"280{nbsp}000{nbsp}Ft в месяц · 2 комн. · 52 м²")
        job = self.demo("Демо: Оператор линии на завод")
        rows = {row["label"]: row["value"] for row in kinds.detail_rows(job, job.kind, "ru")}
        self.assertEqual(rows["Зарплата"], f"от 320{nbsp}000{nbsp}Ft в месяц")
        self.assertEqual(rows["Условия"], "Жильё предоставляется, Можно без знания местного языка")
        self.assertEqual(kinds.detail_rows(job, job.kind, "en")[0]["label"], "Salary")
        club = self.demo("Демо: Разговорный клуб по четвергам")
        self.assertEqual(kinds.card_fact(club, club.kind, "ru"), "Каждый четверг, 19:00–22:00 · Вход свободный")
        cafe = self.demo("Демо: Кафе «Варенична»")
        self.assertEqual((kinds.card_fact(cafe, cafe.kind, "ru"), kinds.detail_rows(cafe, cafe.kind, "ru")), ("", []))

    def test_clean_details(self):
        data = {
            "salary_from": None,
            "salary_to": None,
            "salary_currency": "HUF",
            "salary_period": "month",
            "employment": "",
            "employer": "Kft",
            "housing_provided": False,
            "hack": "x",
        }
        self.assertEqual(kinds.clean_details("job", data), {"employer": "Kft"})
        self.assertEqual(kinds.clean_details("business", {"price": 5}), {})
        self.assertEqual(
            kinds.clean_details("housing", {"price": 100, "price_currency": "EUR", "price_period": "day", "rooms": 0}),
            {"price": 100, "price_currency": "EUR", "price_period": "day"},
        )

    def test_bot_card_shows_details(self):
        from bot import db

        job = self.demo("Демо: Повар в кафе")
        text = db.card_fields(job, "ru")["description"]
        self.assertTrue(text.startswith("Зарплата: 400"))
        self.assertIn("Ищем повара горячего цеха", text)


class UserCitiesTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_hu", "--demo", verbosity=0)

    def test_clean_city_name(self):
        from . import services

        self.assertEqual(services.clean_city_name("  эгер  "), "Эгер")
        self.assertEqual(services.clean_city_name("Kiskunfélegyháza"), "Kiskunfélegyháza")
        self.assertEqual(services.clean_city_name("Сен-Дені"), "Сен-Дені")
        for bad in ("", "Я", "12345", "<b>Эгер</b>", "http://x.hu", "а" * 61):
            self.assertEqual(services.clean_city_name(bad), "", bad)

    def test_find_or_create_and_lists(self):
        from asgiref.sync import async_to_sync

        from bot import db

        from . import services

        hu = Country.objects.get(code="HU")
        # город из списка находится по названию на любом языке и второй раз не создаётся
        self.assertEqual(services.find_or_create_city(hu, "будапешт").slug, "budapest")
        self.assertEqual(services.find_or_create_city(hu, "Эгер").slug, "eger")
        # города, которого в списке нет, — создаётся
        town = services.find_or_create_city(hu, "Вечеш")
        self.assertEqual((town.slug, town.order, town.country_id), ("vechesh", services.USER_CITY_ORDER, hu.id))
        self.assertEqual(services.find_or_create_city(hu, "вечеш").id, town.id)
        # в списках города нет, пока в нём нет опубликованного заведения
        listed = lambda: [c.slug for c in services.listed_cities(City.objects.filter(country=hu))]  # noqa: E731
        self.assertNotIn("vechesh", listed())
        self.assertEqual(listed()[-1], "other")
        self.assertIn("vechesh", [c.slug for c in services.listed_cities(keep_id=town.id)])
        business = Business(
            country=hu, city=town, category=Category.objects.get(slug="barbers"), name="Барбер", phone="+36 1"
        )
        business.approve()
        business.save()
        self.assertIn("vechesh", listed())
        self.assertIn(town.id, [city_id for city_id, _name in async_to_sync(db.list_cities)(hu.id, "ru")])


class CountryTest(TestCase):
    def test_new_country_starts_closed(self):
        country = Country.objects.create(code="DE", name_uk="Німеччина")
        self.assertFalse(country.is_active)

    def test_channels_only_filled(self):
        country = Country(code="SK", name_uk="Словаччина", channel_ru="@sk_ru", channel_en="")
        self.assertEqual(country.channels(), {"ru": "@sk_ru"})


class BusinessFlowTest(TestCase):
    def setUp(self):
        call_command("seed_hu", verbosity=0)
        self.owner = TelegramUser.objects.create(telegram_id=1001, language="ru")
        self.business = Business(
            owner=self.owner,
            city=City.objects.get(slug="budapest"),
            category=Category.objects.get(slug="hairdressers"),
            name="Салон",
        )
        self.business.set_description("Стрижки и окрашивание, запись в Telegram", "ru")
        self.business.save()

    def test_country_is_taken_from_city(self):
        self.assertEqual(self.business.country.code, "HU")

    def test_approve_queues_translation_and_notification(self):
        self.business.approve()
        self.business.save()
        self.business.refresh_from_db()
        self.assertEqual(self.business.status, Business.Status.APPROVED)
        self.assertEqual(self.business.translation_status, Business.TranslationStatus.PENDING)
        self.assertFalse(self.business.owner_notified)
        self.assertIsNotNone(self.business.approved_at)
        self.assertEqual(sorted(self.business.missing_languages()), ["en", "uk"])

    def test_description_fallback(self):
        self.assertEqual(self.business.get_description("en"), "Стрижки и окрашивание, запись в Telegram")

    def test_name_is_shown_in_the_reader_language_once_translated(self):
        original = self.business.name
        self.assertEqual(self.business.get_name("en"), original)  # перевода ещё нет — как написал автор
        self.business.name_en = "Beauty salon «Оксана»"
        self.assertEqual(self.business.get_name("en"), "Beauty salon «Оксана»")
        self.assertEqual(self.business.get_name("uk"), original)
        self.assertEqual(self.business.get_name("de"), original)  # такого языка на сайте нет
        self.assertEqual(self.business.missing_name_languages(), ["uk", "ru"])

    def test_new_name_clears_its_translations(self):
        self.business.name_en, self.business.name_uk = "Beauty salon", "Салон краси"
        self.business.set_name(self.business.name)  # название то же — переводы остаются
        self.assertEqual((self.business.name_en, self.business.name_uk), ("Beauty salon", "Салон краси"))
        self.business.set_name("Барбершоп «Борода»")
        self.assertEqual(
            (self.business.name, self.business.name_en, self.business.name_uk), ("Барбершоп «Борода»", "", "")
        )

    def test_new_description_clears_translations(self):
        self.business.description_en = "Haircuts"
        self.business.set_description("Нове описание салона для клиентов", "uk")
        self.assertEqual(self.business.description_en, "")
        self.assertEqual(self.business.source_language, "uk")

    def test_partner_and_verified_priority(self):
        self.business.is_verified = True
        self.business.admin_review = "Проверено лично"
        self.business.save()
        self.assertEqual(self.business.priority, 1)
        self.assertIsNotNone(self.business.verified_at)
        self.business.is_partner = True
        self.business.partner_offer = "−10% на первый визит"
        self.business.save()
        self.assertEqual(self.business.priority, 2)

    def test_expired_partner_is_not_on_top(self):
        self.business.is_partner = True
        self.business.partner_until = timezone.localdate() - timedelta(days=1)
        self.business.save()
        self.assertEqual(self.business.priority, 0)

    def test_partner_needs_offer_and_language_note(self):
        self.business.is_partner = True
        self.business.languages = ["hu", "en"]
        with self.assertRaises(ValidationError) as ctx:
            self.business.clean()
        self.assertIn("partner_offer", ctx.exception.message_dict)
        self.assertIn("no_language_note", ctx.exception.message_dict)
        self.business.partner_offer = "Скидка 10%"
        self.business.no_language_note = "Онлайн-запись и меню на английском"
        self.business.clean()

    def test_verified_needs_admin_review(self):
        self.business.is_verified = True
        with self.assertRaises(ValidationError):
            self.business.clean()

    def test_reviews_update_rating(self):
        first = TelegramUser.objects.create(telegram_id=2001)
        second = TelegramUser.objects.create(telegram_id=2002)
        Review.objects.create(business=self.business, author=first, rating=5)
        review = Review.objects.create(business=self.business, author=second, rating=2)
        self.business.refresh_from_db()
        self.assertEqual((self.business.rating_count, self.business.rating_avg), (2, 3.5))
        review.is_visible = False
        review.save()
        self.business.refresh_from_db()
        self.assertEqual((self.business.rating_count, self.business.rating_avg), (1, 5.0))
        Review.objects.filter(author=first).first().delete()
        self.business.refresh_from_db()
        self.assertEqual(self.business.rating_count, 0)

    def test_ad_pick_respects_targeting(self):
        hu = Country.objects.get(code="HU")
        beauty = Category.objects.get(slug="hairdressers").parent
        Ad.objects.create(title="Везде")
        Ad.objects.create(title="Красота", category=beauty, placement=Ad.Placement.BOT, country=hu)
        Ad.objects.create(title="Выключена", is_active=False)
        Ad.objects.create(title="Прошла", ends_on=timezone.localdate() - timedelta(days=1))
        hair = Category.objects.get(slug="hairdressers")
        titles = {Ad.pick("bot", hu.id, hair.id).title for _ in range(30)}
        self.assertEqual(titles, {"Везде", "Красота"})
        self.assertEqual({Ad.pick("site", hu.id, hair.id).title for _ in range(10)}, {"Везде"})
        self.assertGreater(Ad.objects.get(title="Везде").shows, 0)

    def test_maps_url(self):
        self.business.address = "Andrássy út 1"
        self.assertIn("Andr%C3%A1ssy", self.business.maps_url())
        self.assertIn("Budapest", self.business.maps_url())


class SiteLoginTest(TestCase):
    def test_confirm_once(self):
        user = TelegramUser.objects.create(telegram_id=3001)
        login = SiteLogin.start()
        self.assertEqual(SiteLogin.confirm(login.token, user.id), "ok")
        login.refresh_from_db()
        self.assertEqual(login.user, user)
        SiteLogin.objects.filter(pk=login.pk).update(used_at=timezone.now())
        self.assertEqual(SiteLogin.confirm(login.token, user.id), "unknown")
        self.assertEqual(SiteLogin.confirm("nope", user.id), "unknown")

    def test_expired(self):
        user = TelegramUser.objects.create(telegram_id=3002)
        login = SiteLogin.start()
        SiteLogin.objects.filter(pk=login.pk).update(created_at=timezone.now() - timedelta(hours=1))
        self.assertEqual(SiteLogin.confirm(login.token, user.id), "expired")


class ReviewServiceTest(TestCase):
    def setUp(self):
        call_command("seed_hu", "--demo", verbosity=0)
        self.owner = TelegramUser.objects.create(telegram_id=4001)
        self.client_user = TelegramUser.objects.create(telegram_id=4002)
        self.business = Business.objects.get(name="Демо: Перукарня «Оксана»")
        self.business.owner = self.owner
        self.business.save()
        Review.objects.filter(business=self.business).delete()  # у демо уже есть отзывы — считаем только свои

    def test_owner_cannot_review(self):
        self.assertIsNone(services.submit_review(self.business.id, self.owner.id, 5, "", "ru"))

    def test_bad_rating(self):
        self.assertIsNone(services.submit_review(self.business.id, self.client_user.id, 7, "", "ru"))
        self.assertIsNone(services.submit_review(self.business.id, self.client_user.id, "x", "", "ru"))

    def test_site_review_is_queued_for_owner(self):
        result = services.submit_review(
            self.business.id, self.client_user.id, "4", "Хорошо", "ru", notify_owner_later=True
        )
        self.assertEqual(result["owner_chat"], 4001)
        review = Review.objects.get(business=self.business, author=self.client_user)
        self.assertFalse(review.owner_notified)
        # повторная оценка заменяет прежнюю
        services.submit_review(self.business.id, self.client_user.id, 2, "", "ru")
        self.assertEqual(Review.objects.filter(business=self.business).count(), 1)
        self.business.refresh_from_db()
        self.assertEqual(self.business.rating_avg, 2.0)


class CompanionTest(TestCase):
    """Логика бота-помощника: подписки, напоминания, оценки, жалобы, заявки, сводка, поиск из чата."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_hu", "--demo", verbosity=0)
        cls.hu = Country.objects.get(code="HU")
        cls.budapest = City.objects.get(slug="budapest")
        cls.gyor = City.objects.get(slug="gyor")
        cls.jobs = CategoryGroup.objects.get(slug="jobs")
        cls.reader = TelegramUser.objects.create(telegram_id=8001, first_name="Ира", language="ru")
        cls.owner = TelegramUser.objects.create(telegram_id=8002, first_name="Олег", username="oleg", language="uk")

    def listing(self, name, category, city=None, owner=None, approve=True, **fields):
        city = city or self.budapest
        business = Business(
            owner=owner,
            country=city.country,
            city=city,
            category=Category.objects.get(slug=category),
            name=name,
            phone="+36 1 000 0000",
            **fields,
        )
        for code in ("uk", "ru", "en"):  # описание есть на всех языках — перевод не нужен
            setattr(business, f"description_{code}", f"Описание: {name}")
        if approve:
            business.approve()
        business.save()
        return business

    # --- подписки ---

    def test_subscribe_payload_and_checks(self):
        from . import companion

        payload = companion.subscribe_payload("g", self.jobs.id, 0, "HU")
        self.assertEqual(payload, f"sub_g{self.jobs.id}_0_HU")
        self.assertEqual(
            companion.parse_subscribe_payload(payload),
            {"target": "g", "target_id": self.jobs.id, "city_id": 0, "country_code": "HU"},
        )
        for bad in ("", "sub_", "sub_x1_0_HU", "sub_g1_0", "sub_g1_0_HUN", "sub_g1_0_HU; drop", "login_abc"):
            self.assertIsNone(companion.parse_subscribe_payload(bad), bad)

        status, sub = companion.subscribe(self.reader.id, "g", self.jobs.id, 0, "HU")
        self.assertEqual(status, "ok")
        self.assertEqual(sub.label("ru"), "Вакансии · Венгрия")
        self.assertEqual(companion.subscribe(self.reader.id, "g", self.jobs.id, 0, "HU")[0], "exists")
        self.assertEqual(companion.subscribe(self.reader.id, "g", 99999, 0, "HU")[0], "unknown")
        self.assertEqual(companion.subscribe(self.reader.id, "c", 99999, self.budapest.id)[0], "unknown")
        self.assertEqual(companion.subscribe(self.reader.id, "g", self.jobs.id, 99999)[0], "unknown")
        self.assertEqual(companion.list_subscriptions(self.reader.id, "ru"), [(sub.id, "Вакансии · Венгрия")])
        self.assertIsNone(companion.unsubscribe(self.owner.id, sub.id, "ru"))  # чужую подписку не отменить
        self.assertEqual(companion.unsubscribe(self.reader.id, sub.id, "ru"), "Вакансии · Венгрия")
        self.assertEqual(companion.list_subscriptions(self.reader.id, "ru"), [])

    def test_subscription_limit(self):
        from . import companion
        from .models import Subscription

        categories = list(Category.objects.filter(is_active=True)[: Subscription.LIMIT + 1])
        results = [companion.subscribe(self.reader.id, "c", cat.id, 0, "HU")[0] for cat in categories]
        self.assertEqual(results, ["ok"] * Subscription.LIMIT + ["limit"])

    def test_new_listing_goes_to_subscribers_once(self):
        from . import companion
        from .models import Subscription

        # демо-объявления появились до подписки — их не рассылаем
        self.assertEqual(companion.next_subscription_batch(), [])
        self.assertFalse(Business.objects.filter(status="approved", subs_sent=False).exists())

        factory = Category.objects.get(slug="jobs-factory")
        _, by_group = companion.subscribe(self.reader.id, "g", self.jobs.id, 0, "HU")
        _, by_city = companion.subscribe(self.reader.id, "c", factory.id, self.gyor.id)
        companion.subscribe(self.owner.id, "g", self.jobs.id, 0, "HU")  # автор тоже подписан на раздел
        Subscription.objects.update(created_at=timezone.now() - timedelta(minutes=5))

        cafe = self.listing("Новая пекарня", "bakery")  # другой раздел — никому
        job = self.listing("Оператор станка", "jobs-factory", city=self.gyor, owner=self.owner)
        waiting = self.listing("Упаковщик", "jobs-factory", city=self.gyor, approve=False)

        batch = companion.next_subscription_batch()
        self.assertEqual([item["business_id"] for item in batch], [job.id])
        cafe.refresh_from_db()
        self.assertTrue(cafe.subs_sent)  # подписчиков нет — отмечено сразу
        recipients = batch[0]["recipients"]
        # автору его же объявление не шлём; читателю — одно сообщение, хотя подходят обе его подписки
        self.assertEqual([r["chat_id"] for r in recipients], [8001])
        self.assertEqual(sorted(recipients[0]["subscription_ids"]), sorted([by_group.id, by_city.id]))
        self.assertEqual(recipients[0]["card"]["name"], "Оператор станка")
        self.assertEqual(recipients[0]["card"]["path"], f"/b/{job.id}/")

        # связь оборвалась после отправки читателю: повторно объявление ему не уйдёт
        companion.mark_subscription_delivered(recipients[0]["subscription_ids"], batch[0]["approved_at"])
        self.assertEqual(companion.next_subscription_batch(), [])
        job.refresh_from_db()
        self.assertTrue(job.subs_sent)

        # заявку одобрили позже — она уходит подписчикам; пока ждёт перевода — нет
        waiting.description_uk = waiting.description_en = ""
        waiting.approve()
        waiting.save()
        self.assertEqual(waiting.translation_status, "pending")
        self.assertEqual(companion.next_subscription_batch(), [])
        Business.objects.filter(pk=waiting.pk).update(translation_status="done")
        batch = companion.next_subscription_batch()
        self.assertEqual([(item["business_id"], len(item["recipients"])) for item in batch], [(waiting.id, 2)])

        # повторная модерация после правки рассылку не повторяет
        companion.mark_subscribers_done(waiting.id)
        waiting.refresh_from_db()
        waiting.status = "pending"
        waiting.approve()
        waiting.save()
        self.assertEqual(companion.next_subscription_batch(), [])

    def test_subscription_respects_city(self):
        from . import companion
        from .models import Subscription

        self.assertEqual(companion.next_subscription_batch(), [])  # подписок ещё нет: старое помечено разосланным
        companion.subscribe(self.reader.id, "g", self.jobs.id, self.budapest.id)
        Subscription.objects.update(created_at=timezone.now() - timedelta(minutes=5))
        self.listing("Сварщик", "jobs-factory", city=self.gyor)
        self.assertEqual(companion.next_subscription_batch(), [])
        cook = self.listing("Пекарь", "jobs-food", city=self.budapest)
        batch = companion.next_subscription_batch()
        self.assertEqual([item["business_id"] for item in batch], [cook.id])
        self.assertEqual(batch[0]["recipients"][0]["label"], "Вакансии · Будапешт")

    # --- напоминание о событии ---

    def test_event_reminder(self):
        from . import companion

        concert = Business.objects.get(name="Демо: Вечер живой музыки")
        club = Business.objects.get(name="Демо: Разговорный клуб по четвергам")
        cafe = Business.objects.get(name="Демо: Кафе «Варенична»")
        self.assertEqual(companion.add_event_reminder(self.reader.id, cafe.id, "ru")[0], "none")
        self.assertEqual(companion.add_event_reminder(self.reader.id, 99999, "ru"), ("none", None))
        if club.starts_at is None:
            self.assertEqual(companion.add_event_reminder(self.reader.id, club.id, "ru")[0], "nodate")

        Business.objects.filter(pk=concert.pk).update(starts_at=timezone.now() + timedelta(days=3))
        status, info = companion.add_event_reminder(self.reader.id, concert.id, "ru")
        self.assertEqual((status, info["name"]), ("ok", concert.name))
        self.assertEqual(companion.add_event_reminder(self.reader.id, concert.id, "ru")[0], "exists")
        self.assertEqual(companion.due_event_reminders(), [])  # до события ещё три дня

        Business.objects.filter(pk=concert.pk).update(starts_at=timezone.now() + timedelta(hours=20))
        self.assertEqual(companion.add_event_reminder(self.owner.id, concert.id, "ru")[0], "soon")
        due = companion.due_event_reminders()
        self.assertEqual([(row["chat_id"], row["name"]) for row in due], [(8001, concert.name)])
        companion.mark_reminder_sent(due[0]["id"])
        self.assertEqual(companion.due_event_reminders(), [])

        Business.objects.filter(pk=concert.pk).update(
            starts_at=timezone.now() - timedelta(hours=1), expires_at=timezone.now() + timedelta(hours=23)
        )
        self.assertEqual(companion.add_event_reminder(self.owner.id, concert.id, "ru")[0], "past")

    # --- оценка после обращения ---

    def test_review_request_a_week_after_contact_click(self):
        from . import companion
        from .models import ContactClick

        salon = Business.objects.get(name="Демо: Перукарня «Оксана»")
        nails = Business.objects.get(name="Демо: Маникюр Nail Room")
        job = Business.objects.get(name="Демо: Повар в кафе")
        Business.objects.filter(pk=salon.pk).update(owner=self.owner)
        self.assertTrue(companion.record_contact_click(self.reader.id, salon.id))
        self.assertTrue(companion.record_contact_click(self.reader.id, salon.id))  # второй раз — та же запись
        self.assertTrue(companion.record_contact_click(self.reader.id, nails.id))
        self.assertFalse(companion.record_contact_click(self.reader.id, job.id))  # у вакансий отзывов нет
        self.assertFalse(companion.record_contact_click(self.owner.id, salon.id))  # владелец смотрит своё
        self.assertEqual(ContactClick.objects.count(), 2)
        self.assertEqual(companion.due_review_requests(), [])  # неделя ещё не прошла

        ContactClick.objects.update(created_at=timezone.now() - timedelta(days=8))
        due = companion.due_review_requests()
        # два мастера у одного человека — спрашиваем по одному в сутки
        self.assertEqual(len(due), 1)
        self.assertEqual((due[0]["chat_id"], due[0]["business_id"]), (8001, salon.id))
        companion.mark_review_asked(due[0]["id"])
        self.assertEqual(companion.due_review_requests(), [])

        self.assertEqual(companion.rate(self.reader.id, salon.id, 5, "ru"), salon.name)
        review = Review.objects.get(business=salon, author=self.reader)
        self.assertEqual((review.rating, review.text, review.owner_notified), (5, "", False))
        self.assertEqual(companion.add_review_text(self.reader.id, salon.id, "Отличная стрижка", "ru"), salon.name)
        review.refresh_from_db()
        self.assertEqual((review.rating, review.text), (5, "Отличная стрижка"))
        # новая оценка кнопкой не стирает уже написанный текст
        companion.rate(self.reader.id, salon.id, 4, "ru")
        review.refresh_from_db()
        self.assertEqual((review.rating, review.text), (4, "Отличная стрижка"))
        self.assertIsNone(companion.rate(self.owner.id, salon.id, 5, "uk"))  # своё оценить нельзя

        # отзыв уже есть — об оценке больше не спрашиваем
        ContactClick.objects.update(asked_at=None)
        Review.objects.create(business=nails, author=self.reader, rating=4)
        self.assertEqual(companion.due_review_requests(), [])
        self.assertFalse(ContactClick.objects.filter(asked_at__isnull=True).exists())

    # --- жалобы ---

    def test_complaint_hides_listing_with_reason_for_owner(self):
        from . import companion
        from .models import Complaint

        salon = Business.objects.get(name="Демо: Перукарня «Оксана»")
        Business.objects.filter(pk=salon.pk).update(owner=self.owner)
        first = companion.add_complaint(self.reader.id, salon.id, "closed", "  Закрылись   в октябре ")
        self.assertEqual((first.reason, first.text), ("closed", "Закрылись в октябре"))
        self.assertEqual(companion.add_complaint(self.reader.id, salon.id, "spam").id, first.id)  # повтор
        other = companion.add_complaint(self.owner.id, salon.id, "нет такой причины")
        self.assertEqual(other.reason, "other")
        self.assertIsNone(companion.add_complaint(self.reader.id, 99999, "spam"))
        pending = companion.pending_complaints()
        self.assertEqual([c["id"] for c in pending], [first.id, other.id])
        self.assertEqual((pending[0]["name"], pending[0]["reporter"], pending[0]["review"]), (salon.name, "Ира", None))
        companion.mark_complaint_notified(first.id)
        self.assertEqual([c["id"] for c in companion.pending_complaints()], [other.id])

        result = companion.decide_complaint(first.id, True, reason_text=lambda lang, code: f"{lang}:{code}")
        self.assertEqual(result["status"], "hidden")
        salon.refresh_from_db()
        # владелец получит причину на своём языке и сможет исправить объявление
        self.assertEqual((salon.status, salon.reject_reason, salon.owner_notified), ("rejected", "uk:closed", False))
        self.assertEqual(Complaint.objects.get(pk=other.pk).status, "hidden")  # вторая жалоба закрыта тем же решением
        self.assertEqual(companion.decide_complaint(first.id, False), "")
        self.assertIsNone(companion.decide_complaint(99999, True))

    def test_complaint_about_review(self):
        from . import companion

        cafe = Business.objects.get(name="Демо: Кафе «Варенична»")
        review = cafe.reviews.filter(is_visible=True).first()
        count = cafe.rating_count
        complaint = companion.add_complaint(self.reader.id, cafe.id, "offensive", review_id=review.id)
        self.assertEqual(companion.pending_complaints()[0]["review"]["rating"], review.rating)
        self.assertIsNone(companion.add_complaint(self.reader.id, cafe.id, "spam", review_id=99999))
        companion.decide_complaint(complaint.id, True)
        review.refresh_from_db()
        cafe.refresh_from_db()
        self.assertFalse(review.is_visible)
        self.assertEqual((cafe.status, cafe.rating_count), ("approved", count - 1))  # скрыт отзыв, не объявление
        kept = companion.add_complaint(self.owner.id, cafe.id, "wrong")
        self.assertEqual(companion.decide_complaint(kept.id, False)["status"], "kept")
        cafe.refresh_from_db()
        self.assertEqual(cafe.status, "approved")

    def test_too_many_complaints_a_day(self):
        from . import companion

        ids = list(
            Business.objects.filter(status="approved").values_list("id", flat=True)[: companion.COMPLAINTS_PER_DAY + 1]
        )
        results = [companion.add_complaint(self.reader.id, pk, "spam") for pk in ids]
        self.assertTrue(all(results[:-1]))
        self.assertIsNone(results[-1])

    # --- заявки на продвижение, конец партнёрства ---

    def test_promo_request_and_partner_reminder(self):
        from . import companion

        salon = Business.objects.get(name="Демо: Перукарня «Оксана»")
        Business.objects.filter(pk=salon.pk).update(owner=self.owner)
        self.assertEqual(companion.add_promo_request(self.reader.id, salon.id, "partner"), (None, False))  # не владелец
        self.assertEqual(companion.add_promo_request(self.owner.id, salon.id, "gold"), (None, False))
        request, created = companion.add_promo_request(self.owner.id, salon.id, "verified")
        self.assertTrue(created)
        self.assertEqual(companion.add_promo_request(self.owner.id, salon.id, "verified"), (request, False))
        self.assertEqual(companion.open_promo_requests(self.owner.id), {salon.id: {"verified"}})
        pending = companion.pending_promo_requests()
        self.assertEqual(
            [(p["kind"], p["name"], p["user"], p["username"]) for p in pending],
            [("verified", salon.name, "@oleg", "oleg")],
        )
        companion.mark_promo_notified(request.id)
        self.assertEqual(companion.pending_promo_requests(), [])

        today = timezone.localdate()
        Business.objects.filter(is_partner=True).update(partner_until=today + timedelta(days=30))
        self.assertEqual(companion.partners_ending(), [])
        Business.objects.filter(pk=salon.pk).update(
            is_partner=True, partner_offer="-10%", partner_until=today + timedelta(days=3)
        )
        ending = companion.partners_ending()
        self.assertEqual([(p["id"], p["owner_chat"], p["owner_lang"]) for p in ending], [(salon.id, 8002, "uk")])
        companion.mark_partner_reminded(salon.id, ending[0]["until"])
        self.assertEqual(companion.partners_ending(), [])
        # партнёрство продлили и срок снова подходит — напомним ещё раз
        Business.objects.filter(pk=salon.pk).update(partner_until=today + timedelta(days=5))
        self.assertEqual(len(companion.partners_ending()), 1)

    # --- «Мои объявления» ---

    def test_owner_listings_and_renew(self):
        from . import companion

        job = Business.objects.get(name="Демо: Повар в кафе")
        cafe = Business.objects.get(name="Демо: Кафе «Варенична»")
        Business.objects.filter(pk__in=[job.pk, cafe.pk]).update(owner=self.owner)
        Business.objects.filter(pk=job.pk).update(expires_at=timezone.now() - timedelta(hours=1), expiry_notified=True)
        items = {item["name"]: item for item in companion.owner_listings(self.owner.id, "ru")}
        self.assertEqual(set(items), {job.name, cafe.name})
        self.assertEqual(
            (items[job.name]["status"], items[job.name]["can_renew"], items[job.name]["is_public"]),
            ("expired", True, False),
        )
        self.assertEqual(
            (items[cafe.name]["status"], items[cafe.name]["can_renew"], items[cafe.name]["can_hide"]),
            ("approved", False, True),
        )
        self.assertIsNone(companion.renew(self.reader.id, job.id))  # чужое
        self.assertIsNone(companion.renew(self.owner.id, cafe.id))  # у кафе нет срока показа
        until = companion.renew(self.owner.id, job.id)
        self.assertGreater(until, timezone.now() + timedelta(days=29))
        job.refresh_from_db()
        self.assertFalse(job.expiry_notified)
        self.assertEqual(companion.owner_listing(self.owner.id, job.id, "ru")["status"], "approved")
        self.assertEqual(companion.set_visibility(self.owner.id, cafe.id, False), "hidden")
        self.assertEqual(companion.owner_listing(self.owner.id, cafe.id, "ru")["can_show"], True)
        self.assertEqual(companion.set_visibility(self.owner.id, cafe.id, True), "approved")
        self.assertIsNone(companion.set_visibility(self.reader.id, cafe.id, False))

    # --- сводка за неделю ---

    def test_weekly_stats(self):
        from datetime import datetime
        from zoneinfo import ZoneInfo

        from . import companion
        from .models import BotState

        cafe = Business.objects.get(name="Демо: Кафе «Варенична»")
        salon = Business.objects.get(name="Демо: Перукарня «Оксана»")
        Business.objects.update(views_count=10, views_week_base=10)
        Business.objects.filter(pk=cafe.pk).update(views_count=25)
        Business.objects.filter(pk=salon.pk).update(views_count=13)
        self.listing("Ждёт модерации", "bakery", approve=False)
        companion.remember_login(self.reader)
        companion.subscribe(self.reader.id, "g", self.jobs.id, 0, "HU")
        stats = companion.weekly_stats()
        self.assertEqual(stats["popular"], [(cafe.id, cafe.name, 15), (salon.id, salon.name, 3)])
        self.assertEqual((stats["pending"], stats["logins"], stats["subscriptions"]), (1, 1, 1))
        self.assertEqual(stats["new_users"], TelegramUser.objects.count())
        self.assertEqual(stats["new_listings"], Business.objects.count())

        monday = datetime(2026, 11, 23, 9, 30, tzinfo=ZoneInfo("Europe/Budapest"))
        with self.settings(ADMIN_STATS_WEEKDAY=0, ADMIN_STATS_HOUR=9):
            self.assertTrue(companion.stats_due(monday))
            self.assertFalse(companion.stats_due(monday.replace(hour=8)))  # ещё рано
            self.assertFalse(companion.stats_due(monday + timedelta(days=1)))  # не тот день недели
            companion.mark_stats_sent(monday)
            self.assertFalse(companion.stats_due(monday))  # на этой неделе уже отправляли
            self.assertTrue(companion.stats_due(monday + timedelta(days=7)))
        self.assertEqual(BotState.get(companion.STATS_KEY), "2026-W48")
        self.assertEqual(companion.weekly_stats()["popular"], [])  # новая неделя просмотров — с нуля

    # --- поиск из любого чата ---

    def test_inline_search(self):
        from . import companion

        found = companion.inline_search("перукарня будапешт", "ru")
        self.assertEqual([item["name"] for item in found], ["Демо: Перукарня «Оксана»"])
        self.assertEqual(found[0]["path"], f"/b/{found[0]['id']}/")
        self.assertTrue(found[0]["photo_path"].startswith("/media/"))
        self.assertEqual(companion.inline_search("перукарня дебрецен", "ru"), [])
        # только заведения и мастера: мест, событий, вакансий и жилья в подсказках нет
        self.assertEqual(companion.inline_search("повар в кафе", "ru"), [])
        self.assertEqual(companion.inline_search("бастион", "ru"), [])
        top = companion.inline_search("", "ru", limit=50)
        groups = {
            (b.category.group or b.category.parent.group).slug
            for b in Business.objects.filter(id__in=[item["id"] for item in top]).select_related(
                "category__group", "category__parent__group"
            )
        }
        self.assertEqual(groups, {"venues", "masters"})
        self.assertTrue(top[0]["is_partner"])  # без запроса — партнёры первыми
        hidden = Business.objects.get(name="Демо: Перукарня «Оксана»")
        Business.objects.filter(pk=hidden.pk).update(status="hidden")
        self.assertEqual(companion.inline_search("перукарня будапешт", "ru"), [])


class MessengerLinksTest(TestCase):
    def test_international_phone(self):
        self.assertEqual(international_phone("+36 30 123-45-67"), "36301234567")
        self.assertEqual(international_phone("+380 (67) 123 45 67"), "380671234567")
        self.assertEqual(international_phone("0036 30 123 4567"), "36301234567")
        self.assertEqual(international_phone("06 30/123-4567", "HU"), "36301234567")
        # без кода страны номер не угадываем
        self.assertEqual(international_phone("06 30/123-4567"), "")
        self.assertEqual(international_phone("30 123 4567", "HU"), "")
        self.assertEqual(international_phone("+36 1"), "")
        self.assertEqual(international_phone(""), "")

    def test_links_only_for_marked_messengers(self):
        call_command("seed_hu", verbosity=0)
        business = Business(
            city=City.objects.get(slug="budapest"),
            category=Category.objects.get(slug="hairdressers"),
            name="Салон",
            phone="+36 30 123 4567",
        )
        business.save()
        self.assertEqual(business.messenger_links(), [])
        business.messengers = ["viber", "whatsapp", "signal"]
        self.assertEqual(
            [(m["label"], m["url"]) for m in business.messenger_links()],
            [("WhatsApp", "https://wa.me/36301234567"), ("Viber", "viber://chat?number=%2B36301234567")],
        )
        business.phone = "30 123 4567"
        self.assertEqual(business.messenger_links(), [])


class TranslationNoticeTest(TestCase):
    """Админка подсказывает над списком объявлений, почему описания не переведены."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_hu", verbosity=0)
        cls.admin_user = get_user_model().objects.create_superuser("root", "root@example.test", "pass")
        business = Business(
            city=City.objects.get(slug="budapest"), category=Category.objects.get(slug="hairdressers"), name="Салон"
        )
        business.set_description("Стрижки", "ru")
        business.approve()
        business.translation_status = Business.TranslationStatus.FAILED
        business.save()

    def notices(self, query=""):
        """Сообщения, которые список объявлений показывает админу (страница не рисуется — только собирается)."""
        request = RequestFactory().get("/" + query)
        request.user = self.admin_user
        request.session = {}
        request._messages = FallbackStorage(request)
        django_admin.site._registry[Business].changelist_view(request)
        return [str(message) for message in request._messages]

    @override_settings(ANTHROPIC_API_KEY="")
    def test_missing_key_is_named(self):
        (notice,) = self.notices()
        self.assertIn("Автоперевод выключен", notice)
        self.assertIn("ANTHROPIC_API_KEY", notice)
        self.assertIn("Объявлений без перевода: 1", notice)
        self.assertEqual(self.notices("?_popup=1"), [])  # окно выбора объявления — без подсказки

    @override_settings(ANTHROPIC_API_KEY="key")
    def test_last_error_is_shown(self):
        BotState.set("translate_error", "07.12 15:00 — HTTP 401: invalid x-api-key")
        (notice,) = self.notices()
        self.assertIn("Не переведено объявлений: 1", notice)
        self.assertIn("HTTP 401: invalid x-api-key", notice)

    @override_settings(ANTHROPIC_API_KEY="key")
    def test_no_notice_when_everything_is_translated(self):
        Business.objects.update(translation_status=Business.TranslationStatus.DONE)
        self.assertEqual(self.notices(), [])


class NameTranslationAdminTest(TestCase):
    """Переводы названия в админке: сбрасываются вместе со старым названием, правятся руками, заказываются заново."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_hu", verbosity=0)
        cls.admin_user = get_user_model().objects.create_superuser("root", "root@example.test", "pass")
        cls.business = Business(
            city=City.objects.get(slug="budapest"),
            category=Category.objects.get(slug="hairdressers"),
            name="Салон красоты «Оксана»",
            name_uk="Салон краси «Оксана»",
            name_en="Beauty salon «Оксана»",
        )
        cls.business.set_description("Стрижки", "ru")
        cls.business.approve()
        cls.business.save()

    def setUp(self):
        self.admin = django_admin.site._registry[Business]
        self.request = RequestFactory().post("/")
        self.request.user = self.admin_user
        self.request.session = {}
        self.request._messages = FallbackStorage(self.request)

    def save(self, changed, **values):
        business = Business.objects.get(pk=self.business.pk)
        for field, value in values.items():
            setattr(business, field, value)
        self.admin.save_model(self.request, business, SimpleNamespace(changed_data=changed), change=True)
        business.refresh_from_db()
        return business.name_uk, business.name_en

    def test_new_name_drops_the_translations_of_the_old_one(self):
        self.assertEqual(self.save(["name"], name="Барбершоп «Борода»"), ("", ""))

    def test_translations_edited_together_with_the_name_are_kept(self):
        saved = self.save(["name", "name_en"], name="Барбершоп «Борода»", name_en="Barbershop «Борода»")
        self.assertEqual(saved, ("Салон краси «Оксана»", "Barbershop «Борода»"))

    def test_other_edits_leave_the_translations_alone(self):
        self.assertEqual(
            self.save(["phone"], phone="+36 30 111 2233"), ("Салон краси «Оксана»", "Beauty salon «Оксана»")
        )

    def test_action_queues_the_names_for_translation_again(self):
        self.admin.retranslate_names_selected(self.request, Business.objects.filter(pk=self.business.pk))
        self.business.refresh_from_db()
        self.assertEqual(self.business.missing_name_languages(), ["uk", "ru", "en"])
        self.assertEqual([str(message) for message in self.request._messages], ["Названий в очереди на перевод: 1"])


@override_settings(PROJECT_NAME="Diasporain", SITE_URL="https://example.test")
class GeoTest(SimpleTestCase):
    """Запросы к картам OpenStreetMap подменены: проверяем, что уходит в запросе и как читается ответ."""

    def reply(self, payload):
        return mock.patch("urllib.request.urlopen", return_value=io.BytesIO(json.dumps(payload).encode()))

    def test_address_gives_coordinates(self):
        with self.reply([{"lat": "47.4979", "lon": "19.0402"}]) as urlopen:
            self.assertEqual(geo.geocode("Király utca 10, Budapest", "HU"), (47.4979, 19.0402))
        request = urlopen.call_args[0][0]
        self.assertTrue(request.full_url.startswith("https://nominatim.openstreetmap.org/search?"))
        self.assertEqual(
            parse_qs(urlsplit(request.full_url).query),
            {"q": ["Király utca 10, Budapest"], "format": ["json"], "limit": ["1"], "countrycodes": ["hu"]},
        )
        # Nominatim просит называть себя в каждом запросе
        self.assertEqual(request.get_header("User-agent"), "Diasporain directory (https://example.test)")

    def test_unknown_address_gives_nothing(self):
        with self.reply([]) as urlopen:
            self.assertIsNone(geo.geocode("нет такой улицы"))
        self.assertNotIn("countrycodes", urlopen.call_args[0][0].full_url)  # страна не задана — ищем везде

    def test_network_error_is_left_to_the_caller(self):
        failure = urllib.error.URLError("timed out")
        with mock.patch("urllib.request.urlopen", side_effect=failure), self.assertRaises(urllib.error.URLError):
            geo.geocode("Király utca 10")

    def test_country_at_a_point(self):
        with self.reply({"address": {"country_code": "hu"}}) as urlopen:
            self.assertEqual(geo.country_at(47.4979, 19.0402), "HU")
        request = urlopen.call_args[0][0]
        self.assertTrue(request.full_url.startswith("https://nominatim.openstreetmap.org/reverse?"))
        query = parse_qs(urlsplit(request.full_url).query)
        self.assertEqual((query["lat"], query["lon"], query["zoom"]), (["47.497900"], ["19.040200"], ["3"]))

    def test_point_in_the_sea_has_no_country(self):
        for payload in ({"error": "Unable to geocode"}, {"address": None}, {"address": {}}):
            with self.subTest(payload=payload), self.reply(payload):
                self.assertEqual(geo.country_at(43.0, 34.0), "")
