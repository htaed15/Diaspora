"""Тесты моделей и команды seed_hu. Запуск: python manage.py test"""
from datetime import timedelta

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from .models import Ad, Business, Category, City, Country, Review, TelegramUser


class SeedTest(TestCase):
    def test_seed_is_idempotent(self):
        call_command("seed_hu", "--demo", verbosity=0)
        call_command("seed_hu", "--demo", verbosity=0)
        self.assertEqual(Country.objects.count(), 1)
        self.assertTrue(Country.objects.get(code="HU").is_active)
        self.assertGreaterEqual(City.objects.count(), 15)
        self.assertTrue(Category.objects.filter(parent__isnull=True).exists())
        self.assertEqual(Business.objects.filter(name__startswith="Демо").count(), 6)
        cafe = Business.objects.get(name="Демо: Кафе «Варенична»")
        self.assertTrue(cafe.is_partner)
        self.assertEqual(cafe.priority, 2)
        self.assertEqual(cafe.rating_count, 2)
        self.assertEqual(cafe.rating_avg, 4.5)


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
