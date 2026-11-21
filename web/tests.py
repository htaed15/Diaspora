"""Тесты сайта. Запуск: python manage.py test web"""
from django.core.management import call_command
from django.test import TestCase, override_settings

from catalog.models import Ad, Business


@override_settings(TELEGRAM_BOT_TOKEN="", TELEGRAM_BOT_USERNAME="test_bot", SITE_DEFAULT_LANG="ru")
class SiteTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_hu", "--demo", verbosity=0)
        cls.cafe = Business.objects.get(name="Демо: Кафе «Варенична»")

    def test_home_shows_sections_partners_and_bot_link(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Демо: Кафе «Варенична»")
        self.assertContains(response, "Партнёр")
        self.assertContains(response, "https://t.me/test_bot?start=add")

    def test_language_switch_is_remembered(self):
        response = self.client.get("/?lang=en")
        self.assertContains(response, "Places and services nearby")
        self.assertEqual(response.cookies["site_lang"].value, "en")
        self.assertContains(self.client.get("/"), "Places and services nearby")

    def test_language_from_browser(self):
        response = self.client.get("/", HTTP_ACCEPT_LANGUAGE="uk-UA,uk;q=0.9")
        self.assertContains(response, "Заклади й послуги поруч")

    def test_category_page_and_city_filter(self):
        response = self.client.get("/c/auto/")
        self.assertContains(response, "Автосервіс «Майстер»")
        response = self.client.get("/c/auto/?city=budapest")
        self.assertNotContains(response, "Автосервіс «Майстер»")
        # город запоминается
        self.assertNotContains(self.client.get("/c/auto/"), "Автосервіс «Майстер»")
        self.assertContains(self.client.get("/c/auto/?city=all"), "Автосервіс «Майстер»")

    def test_partner_is_first_in_section(self):
        response = self.client.get("/c/food/")
        items = response.context["items"]
        self.assertTrue(items[0]["is_partner"])

    def test_business_page(self):
        response = self.client.get(f"/b/{self.cafe.id}/")
        self.assertContains(response, "−10% на первый заказ")
        self.assertContains(response, "Проверили лично")
        self.assertContains(response, "Очень вкусно")
        self.assertContains(response, f"https://t.me/test_bot?start=review_{self.cafe.id}")
        self.cafe.refresh_from_db()
        self.assertEqual(self.cafe.views_count, 1)

    def test_hidden_business_is_404(self):
        Business.objects.filter(pk=self.cafe.pk).update(status=Business.Status.HIDDEN)
        self.assertEqual(self.client.get(f"/b/{self.cafe.id}/").status_code, 404)

    def test_search(self):
        response = self.client.get("/search/", {"q": "суші"})
        self.assertContains(response, "Доставка суші Kyoto")
        self.assertRedirects(self.client.get("/search/", {"q": "a"}), "/")

    def test_unknown_telegram_file_is_404(self):
        self.assertEqual(self.client.get("/tg/photo/AgACAgIAAxkBAAI/").status_code, 404)
        self.assertEqual(self.client.get("/tg/other/abc/").status_code, 404)

    def test_ad_banner_and_click(self):
        ad = Ad.objects.create(title="Обмен валют", url="https://example.com", placement=Ad.Placement.SITE)
        self.assertContains(self.client.get("/"), "Обмен валют")
        response = self.client.get(f"/go/ad/{ad.id}/")
        self.assertEqual(response["Location"], "https://example.com")
        ad.refresh_from_db()
        self.assertEqual((ad.shows, ad.clicks), (1, 1))
