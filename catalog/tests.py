"""Тесты моделей и команды seed_hu. Запуск: python manage.py test"""
from datetime import timedelta

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from . import kinds, queries, services
from .models import (
    Ad,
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
        market = CategoryGroup.objects.create(slug="market", name_uk="Торговий майданчик", name_ru="Торговая площадка", order=8)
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
        self.assertEqual(section.name_ru, "Деловые услуги")

    def test_transport_becomes_group(self):
        """Старая база: «Перевозки» — раздел с подкатегориями. После seed — надраздел, раздел удалён."""
        old = Category.objects.create(slug="transport", name_uk="Перевезення", name_ru="Перевозки")
        trips = Category.objects.get(slug="to-ukraine")
        Category.objects.filter(slug__in=["to-ukraine", "parcels", "taxi-transfer", "moving"]).update(parent=old, group=None)
        business = Business.objects.get(category=trips)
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
            {"attractions", "museums", "castles", "baths", "parks", "viewpoints", "with-kids", "tours"},
        )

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
        concerts = Category.objects.get(slug="concerts")
        page = async_to_sync(db.list_by_category)(concerts.id, budapest.id, 0, "ru")
        self.assertEqual(page.back_to, -CategoryGroup.objects.get(slug="events").id)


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
        data = {"salary_from": None, "salary_to": None, "salary_currency": "HUF", "salary_period": "month",
                "employment": "", "employer": "Kft", "housing_provided": False, "hack": "x"}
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
        business = Business(country=hu, city=town, category=Category.objects.get(slug="barbers"), name="Барбер", phone="+36 1")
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
        result = services.submit_review(self.business.id, self.client_user.id, "4", "Хорошо", "ru", notify_owner_later=True)
        self.assertEqual(result["owner_chat"], 4001)
        review = Review.objects.get(business=self.business, author=self.client_user)
        self.assertFalse(review.owner_notified)
        # повторная оценка заменяет прежнюю
        services.submit_review(self.business.id, self.client_user.id, 2, "", "ru")
        self.assertEqual(Review.objects.filter(business=self.business).count(), 1)
        self.business.refresh_from_db()
        self.assertEqual(self.business.rating_avg, 2.0)
