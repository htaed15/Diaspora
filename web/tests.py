"""Тесты сайта. Запуск: python manage.py test web"""

import re
import shutil
import tempfile
from datetime import timedelta
from urllib.parse import urlencode

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from django.utils.html import strip_tags

from catalog import queries
from catalog.models import Ad, Business, BusinessPhoto, Category, CategoryGroup, City, Review, SiteLogin, TelegramUser

NBSP = "\u00a0"  # суммы пишутся с неразрывными пробелами: «350 000 Ft»
BROWSER = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/140.0 Safari/537.36"  # просмотры считаются только у людей

MEDIA = tempfile.mkdtemp(prefix="diaspora-test-media-")


def tearDownModule():
    shutil.rmtree(MEDIA, ignore_errors=True)


def category_post(*slugs):
    """Поля анкеты для выбора категории: раздел и отмеченные подразделы (раздел без подразделов — только он)."""
    cats = [Category.objects.select_related("parent").get(slug=slug) for slug in slugs]
    section = cats[0].parent or cats[0]
    data = {"section": section.id}
    if section.children.exists():
        data["subcats"] = [c.id for c in cats]
    return data


@override_settings(TELEGRAM_BOT_TOKEN="", TELEGRAM_BOT_USERNAME="test_bot", SITE_DEFAULT_LANG="ru", BOT_MODE="auth")
class SiteTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_hu", "--demo", verbosity=0)
        cls.cafe = Business.objects.get(name="Демо: Кафе «Варенична»")

    def test_home_shows_sections_partners_and_add_button(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Демо: Кафе «Варенична»")
        self.assertContains(response, "Партнёр")
        # объявления добавляются на сайте; бот нужен только для входа, поэтому ссылок на него нет
        self.assertContains(response, 'href="/my/new/"')
        self.assertNotContains(response, "t.me/test_bot")

    def test_empty_section_stays_open_and_invites_to_be_the_first(self):
        # решение владельца от 15.12.2026: пустые разделы не прячем — приглашаем добавить объявление первым
        response = self.client.get("/c/sport/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["items"], [])
        self.assertContains(response, "Добавьте свою страницу первым")
        self.assertContains(response, 'href="/my/new/?kind=business"')

    def test_home_counts_listings_cities_and_sections(self):
        cache.clear()
        live = list(queries.published().select_related("category"))
        listings = len(live)
        cities = len({b.city_id for b in live})
        sections = len({b.category.parent_id or b.category_id for b in live})
        self.assertGreater(listings, cities)  # иначе тест не отличил бы одно число от другого
        response = self.client.get("/")
        self.assertEqual(response.context["stats"], {"listings": listings, "cities": cities, "sections": sections})
        self.assertContains(response, f"Объявлений: <b>{listings}</b>")
        self.assertContains(response, f"Городов: <b>{cities}</b>")
        self.assertContains(response, f"Разделов: <b>{sections}</b>")

        # числа считаются раз в пять минут: снятое объявление уходит из них не сразу
        Business.objects.filter(pk=self.cafe.pk).update(status=Business.Status.HIDDEN)
        self.assertEqual(self.client.get("/").context["stats"]["listings"], listings)
        cache.clear()
        self.assertEqual(self.client.get("/").context["stats"]["listings"], listings - 1)

    def test_home_without_listings_shows_no_counters(self):
        cache.clear()
        Business.objects.update(status=Business.Status.HIDDEN)
        response = self.client.get("/")
        self.assertNotContains(response, "hero__stats")
        self.assertNotContains(response, "Объявлений:")

    def test_home_explains_how_it_works_in_three_languages(self):
        for lang, title, step in (
            ("uk", "Як це працює", "Зв&#x27;яжіться напряму"),
            ("ru", "Как это работает", "Свяжитесь напрямую"),
            ("en", "How it works", "Contact directly"),
        ):
            response = self.client.get(f"/?lang={lang}")
            self.assertContains(response, title)
            self.assertContains(response, step)

    def test_bot_links_only_in_full_mode(self):
        url = f"/b/{self.cafe.id}/"
        self.assertNotContains(self.client.get(url), "t.me/test_bot")
        with self.settings(BOT_MODE="full"):
            self.assertContains(self.client.get(url), f"https://t.me/test_bot?start=biz_{self.cafe.id}")
            self.assertContains(self.client.get("/"), 'href="https://t.me/test_bot"')

    def test_home_partner_row_and_pages(self):
        response = self.client.get("/")
        partners = [it["name"] for it in response.context["partners"]]
        self.assertEqual(len(partners), Business.objects.filter(priority=2).count())
        self.assertContains(response, "data-row")
        # события — своим рядом; вакансий и жилья на главной нет; заведения — по 20 на страницу, без повторов
        rows = {row["title"]: [it["name"] for it in row["items"]] for row in response.context["rows"]}
        self.assertEqual(list(rows), ["Ближайшие события"])
        self.assertContains(response, 'href="/g/events/"')  # «Все →» у ряда событий
        self.assertNotContains(response, "Демо: Повар в кафе")
        self.assertNotContains(response, "Демо: Квартира, 2 комнаты, VII район")
        first = [it["name"] for it in response.context["newest"]]
        in_rows = {name for names in rows.values() for name in names}
        self.assertFalse(set(first) & (set(partners) | in_rows))
        self.assertEqual(response.context["newest_title"], "Новые заведения и услуги")
        everyone = Business.objects.exclude(priority=2).count()
        # события без точной даты в ряд не попадают и остаются только в своём разделе
        self.assertLessEqual(len(first) + len(in_rows), everyone)
        self.assertGreater(len(first), 10)

    def test_home_lists_only_businesses_verified_first(self):
        # туристические места на главной не показываются — ни в списке, ни в ряду партнёров
        places = Business.objects.filter(category__parent__group__kind="place")
        self.assertTrue(places.exists())
        Business.objects.filter(pk=places.first().pk).update(is_partner=True, partner_offer="Скидка", priority=2)
        Business.objects.filter(pk=self.cafe.pk).update(is_verified=True, priority=1)
        response = self.client.get("/")
        shown = {it["name"] for it in response.context["newest"]} | {it["name"] for it in response.context["partners"]}
        self.assertFalse(shown & set(places.values_list("name", flat=True)))
        self.assertNotContains(response, "Рыбацкий бастион")
        # «Проверено» — перед обычными
        priority = dict(Business.objects.values_list("name", "priority"))
        order = [priority[it["name"]] for it in response.context["newest"]]
        self.assertEqual(order, sorted(order, reverse=True))
        self.assertEqual(order[0], 1)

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
        # город — часть адреса раздела; старая ссылка ?city= ведёт туда
        response = self.client.get("/c/auto/?city=budapest", follow=True)
        self.assertEqual(response.redirect_chain[-1][0], "/c/auto/budapest/")
        self.assertNotContains(response, "Автосервіс «Майстер»")
        # город запоминается: раздел без города открывается в нём
        response = self.client.get("/c/auto/", follow=True)
        self.assertEqual(response.redirect_chain[-1][0], "/c/auto/budapest/")
        response = self.client.get("/c/auto/?city=all", follow=True)
        self.assertEqual(response.redirect_chain[-1][0], "/c/auto/")
        self.assertContains(response, "Автосервіс «Майстер»")
        self.assertEqual(self.client.get("/c/auto/nowhere/").status_code, 404)

    def test_city_picker_hides_cities_without_listings(self):
        from catalog import queries

        with_listings = set(queries.published().values_list("city__slug", flat=True))
        cities = {c["slug"]: c for c in self.client.get("/").context["place"].cities}
        self.assertIn("budapest", with_listings)
        empty = next(slug for slug in cities if slug not in with_listings)
        self.assertFalse(cities["budapest"]["empty"])
        self.assertTrue(cities[empty]["empty"])
        response = self.client.get("/")
        # город без объявлений: в списке скрыт и без нуля, но поиск по названию его находит (site.js)
        self.assertRegex(response.content.decode(), rf'data-empty hidden><a class="" href="\?city={empty}">[^<]+</a>')
        self.assertNotContains(response, '<span class="loc__count">0</span>')
        # выбранный город виден всегда, даже пустой
        chosen = {c["slug"]: c for c in self.client.get(f"/?city={empty}").context["place"].cities}
        self.assertFalse(chosen[empty]["empty"])

    def test_catalog_menu(self):
        from catalog import queries

        response = self.client.get("/")
        self.assertContains(response, "data-cat")
        for href in ('href="/g/venues/"', 'href="/c/cafes/"', 'href="/c/restaurants/"', 'href="/g/housing/"'):
            self.assertContains(response, href)
        self.assertNotContains(response, "/g/market/")  # торговая площадка пока убрана
        groups = {g["slug"]: g for g in response.context["catalog_menu"].groups}
        self.assertEqual(
            list(groups), ["venues", "masters", "services", "transport", "places", "events", "jobs", "housing"]
        )
        cafes = Category.objects.get(slug="cafes")
        sections = {x["slug"]: x for x in groups["venues"]["sections"]}
        expected = queries.in_category(queries.published().filter(country__code="HU"), cafes.id).count()
        self.assertEqual(sections["cafes"]["count"], expected)
        subs = [c["slug"] for c in sections["cafes"]["subs"]]
        self.assertIn("restaurants", subs)
        # пустые подразделы посетителям не показываем; пустые разделы видны — без нуля и приглушены
        self.assertNotIn("coffee-shops", subs)
        self.assertEqual(sections["sport"]["count"], 0)
        self.assertNotContains(response, '<span class="cat__count">0</span>')
        self.assertContains(response, 'class="cat__section is-empty" href="/c/sport/"')
        self.assertContains(response, f'<span class="cat__count">{expected}</span>')
        Business.objects.filter(category__group__slug="housing").delete()
        Business.objects.filter(category__parent__group__slug="housing").delete()
        self.assertContains(self.client.get("/"), 'class="cat__group-link is-empty" data-cat-link href="/g/housing/"')
        # на странице подкатегории её надраздел раскрыт, в крошках — надраздел и раздел
        response = self.client.get("/c/restaurants/")
        self.assertContains(response, "cat__group is-current is-open")
        self.assertContains(response, '<a href="/g/venues/">Заведения</a>')

    def test_group_page(self):
        response = self.client.get("/g/venues/")
        self.assertContains(response, "Демо: Кафе «Варенична»")
        self.assertNotContains(response, "Автосервіс «Майстер»")
        self.assertContains(response, 'href="/c/cafes/"')
        self.assertEqual(self.client.get("/g/nope/").status_code, 404)

    def test_location_picker(self):
        response = self.client.get("/")
        self.assertContains(response, "data-loc-search")
        self.assertContains(response, "?country=HU&amp;city=all")
        cities = {c["slug"]: c for c in response.context["place"].cities}
        self.assertEqual(cities["debrecen"]["count"], 2)
        self.assertIn("debrecen", cities["debrecen"]["search"])
        # города идут по числу заведений, «Другого города» в выборе места нет
        counts = [c["count"] for c in response.context["place"].cities]
        self.assertEqual(counts, sorted(counts, reverse=True))
        self.assertEqual(list(cities)[0], "budapest")
        self.assertNotIn("other", cities)
        # при смене города поиск и фильтры сохраняются
        response = self.client.get("/search/", {"q": "суші", "verified": "1"})
        self.assertContains(response, "?city=budapest&amp;q=")
        # на страницах без списка заведений выбор места ведёт на главную, а город всё равно запоминается
        self.assertContains(self.client.get(f"/b/{self.cafe.id}/"), 'href="/?city=debrecen"')
        response = self.client.get("/about/?city=debrecen")
        self.assertEqual(response.cookies["site_city"].value, "debrecen")

    def test_partner_is_first_in_section(self):
        response = self.client.get("/c/cafes/")
        items = response.context["items"]
        self.assertTrue(items[0]["is_partner"])

    def test_business_page(self):
        response = self.client.get(f"/b/{self.cafe.id}/", HTTP_USER_AGENT=BROWSER)
        self.assertContains(response, "−10% на первый заказ")
        self.assertContains(response, "Проверили лично")
        self.assertContains(response, "Очень вкусно")
        self.assertContains(response, "/login/?next=")  # отзыв — после входа
        self.cafe.refresh_from_db()
        self.assertEqual(self.cafe.views_count, 1)
        # поисковые роботы и превью ссылок в мессенджерах просмотрами не считаются
        self.client.get(f"/b/{self.cafe.id}/", HTTP_USER_AGENT="Mozilla/5.0 (compatible; Googlebot/2.1)")
        self.client.get(f"/b/{self.cafe.id}/", HTTP_USER_AGENT="TelegramBot (like TwitterBot)")
        self.cafe.refresh_from_db()
        self.assertEqual(self.cafe.views_count, 1)

    def test_hidden_business_is_gone(self):
        Business.objects.filter(pk=self.cafe.pk).update(status=Business.Status.HIDDEN)
        response = self.client.get(f"/b/{self.cafe.id}/")
        # было в каталоге — «снято» и похожие; поисковики по ответу 410 уберут страницу
        self.assertEqual(response.status_code, 410)
        self.assertContains(response, "Объявление снято с каталога", status_code=410)
        self.assertContains(response, "Похожие объявления", status_code=410)
        self.assertContains(response, 'name="robots" content="noindex', status_code=410)
        # ни разу не публиковалось — как будто его нет
        Business.objects.filter(pk=self.cafe.pk).update(status=Business.Status.PENDING, approved_at=None)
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


@override_settings(
    TELEGRAM_BOT_TOKEN="",
    TELEGRAM_BOT_USERNAME="test_bot",
    SITE_DEFAULT_LANG="ru",
    MEDIA_ROOT=MEDIA,
    BOT_MODE="auth",
    PREMODERATION=True,  # здесь — объявления с проверкой до публикации; без неё — web/tests_site.py, NoReviewTest
)
class AccountTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_hu", "--demo", verbosity=0)
        cls.user = TelegramUser.objects.create(telegram_id=5001, first_name="Иван", language="ru")
        cls.owner = TelegramUser.objects.create(telegram_id=5002, first_name="Оксана")
        cls.salon = Business.objects.get(name="Демо: Перукарня «Оксана»")
        cls.salon.owner = cls.owner
        cls.salon.save()

    def login(self, user):
        session = self.client.session
        session["tg_user_id"] = user.id
        session.save()

    def form_data(self, **extra):
        data = {
            "name": "Барбершоп Тест",
            **category_post("barbers"),
            "city": City.objects.get(slug="budapest").id,
            "address": "Király utca 10",
            # точка найдена по адресу и подтверждена автором
            "latitude": "47.4990",
            "longitude": "19.0600",
            "location_ok": "on",
            "phone": "+36 30 111 2233",
            "telegram": "barber_test",
            "instagram": "",
            "website": "",
            "languages": ["ru", "uk"],
            "hours": "Пн–Сб 10–20",
            "description": "Мужские стрижки и бритьё, говорим по-русски и по-украински.",
            "no_language_note": "",
            "consent": "on",
        }
        data.update(extra)
        return data

    def test_login_flow_through_bot(self):
        response = self.client.get("/login/?next=/my/")
        self.assertContains(response, "https://t.me/test_bot?start=login_")
        token = self.client.session["login_token"]
        self.assertEqual(self.client.get("/login/check/").json()["status"], "wait")
        SiteLogin.confirm(token, self.user.id)
        data = self.client.get("/login/check/").json()
        self.assertEqual(data, {"status": "ok", "next": "/my/"})
        self.assertContains(self.client.get("/my/"), "Вы вошли как Иван")
        # код одноразовый
        self.assertEqual(self.client.get("/login/check/").json()["status"], "expired")
        self.client.post("/logout/")
        self.assertRedirects(self.client.get("/my/"), "/login/?next=%2Fmy%2F", fetch_redirect_response=False)

    def test_login_remembers_site_language(self):
        """Бот язык не спрашивает: уведомления придут на языке, на котором человек смотрит сайт."""
        self.client.get("/login/?lang=en")
        SiteLogin.confirm(self.client.session["login_token"], self.owner.id)
        self.assertEqual(self.client.get("/login/check/").json()["status"], "ok")
        self.owner.refresh_from_db()
        self.assertEqual(self.owner.language, "en")

    def test_review_on_site(self):
        self.login(self.user)
        response = self.client.post(f"/b/{self.salon.id}/review/", {"rating": "5", "text": "Отлично подстригли"})
        self.assertRedirects(response, f"/b/{self.salon.id}/#reviews", fetch_redirect_response=False)
        review = Review.objects.get(business=self.salon, author=self.user)
        self.assertFalse(review.owner_notified)  # уведомление владельцу отправит воркер
        self.assertContains(self.client.get(f"/b/{self.salon.id}/"), "Отлично подстригли")

    def neighbour(self, name, description="Стрижки", owner=None):
        """Ещё одно опубликованное объявление в том же подразделе и городе, что и салон."""
        business = Business(city=self.salon.city, category=self.salon.category, name=name, owner=owner)
        business.set_description(description, "ru")
        business.approve()
        business.save()
        return business

    def test_listing_page_offers_similar_listings(self):
        twin = self.neighbour("Салон по соседству")
        response = self.client.get(f"/b/{self.salon.id}/")
        similar = [it["id"] for it in response.context["similar"]]
        self.assertIn(twin.id, similar)  # тот же подраздел в том же городе — в первую очередь
        self.assertNotIn(self.salon.id, similar)
        self.assertLessEqual(len(similar), 4)
        self.assertContains(response, "Похожие объявления")
        self.assertContains(response, f'href="/b/{twin.id}/"')

        # скрытое объявление в похожие не попадает
        Business.objects.filter(pk=twin.pk).update(status=Business.Status.HIDDEN)
        self.assertNotIn(twin.id, [it["id"] for it in self.client.get(f"/b/{self.salon.id}/").context["similar"]])

    def test_similar_listings_cost_no_query_per_card(self):
        url = f"/b/{self.salon.id}/"
        Business.objects.exclude(pk=self.salon.pk).update(status=Business.Status.HIDDEN)
        self.client.get(url)
        with CaptureQueriesContext(connection) as alone:
            self.assertEqual(self.client.get(url).context["similar"], [])
        for number in range(4):
            self.neighbour(f"Сосед {number}")
        with CaptureQueriesContext(connection) as crowded:
            self.assertEqual(len(self.client.get(url).context["similar"]), 4)
        # Без похожих подбор проходит все три шага (подраздел в городе, раздел, надраздел). С четырьмя
        # соседями хватает первого шага и одного запроса за их фото — запросов не больше, чем было.
        # Запрос на каждую карточку дал бы здесь прирост.
        extra = [q["sql"][:150] for q in crowded.captured_queries[len(alone) :]]
        self.assertLessEqual(len(crowded), len(alone), extra)

    def test_cabinet_hints_at_missing_photo_and_short_description(self):
        self.salon.set_description("Стрижки, окрашивание, укладки и уход за волосами. " * 4, "ru")
        self.salon.save()
        bare = self.neighbour("Без фото", owner=self.owner)
        hidden = self.neighbour("Скрытое", owner=self.owner)
        Business.objects.filter(pk=hidden.pk).update(status=Business.Status.HIDDEN)
        self.login(self.owner)
        response = self.client.get("/my/")
        hints = {it["b"].id: it["hints"] for it in response.context["items"]}
        self.assertEqual(hints[self.salon.id], [])  # фото есть, описание подробное
        self.assertEqual(
            hints[bare.id],
            [
                "Добавьте фото — с ним объявление заметнее в списке.",
                "Расскажите подробнее: по словам из описания объявление находят в поиске.",
            ],
        )
        self.assertEqual(hints[hidden.id], [])  # скрытому объявлению советы не нужны
        self.assertContains(response, f'объявление заметнее в списке. <a href="/my/{bare.id}/edit/">Редактировать</a>')

    def test_owner_cannot_review_on_site(self):
        self.login(self.owner)
        self.assertNotContains(self.client.get(f"/b/{self.salon.id}/"), 'name="rating"')
        self.client.post(f"/b/{self.salon.id}/review/", {"rating": "5"})
        self.assertFalse(Review.objects.filter(business=self.salon, author=self.owner).exists())

    def test_create_business_with_photo(self):
        self.login(self.user)
        photo = SimpleUploadedFile("my photo.JPG", b"\xff\xd8\xff" + b"0" * 200, content_type="image/jpeg")
        response = self.client.post("/my/new/", {**self.form_data(), "photos": [photo]})
        self.assertRedirects(response, "/my/", fetch_redirect_response=False)
        business = Business.objects.get(name="Барбершоп Тест")
        self.assertEqual((business.owner, business.status, business.admin_notified), (self.user, "pending", False))
        self.assertEqual(business.telegram, "barber_test")
        stored = BusinessPhoto.objects.get(business=business)
        self.assertTrue(stored.image.name.endswith(".jpg"))
        self.assertNotIn("my photo", stored.image.name)
        self.assertContains(self.client.get("/my/"), "Барбершоп Тест")

    def test_bad_upload_and_missing_contacts(self):
        self.login(self.user)
        fake = SimpleUploadedFile("virus.jpg", b"MZ" + b"0" * 50, content_type="image/jpeg")
        response = self.client.post("/my/new/", {**self.form_data(), "photos": [fake]})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "virus.jpg")
        response = self.client.post("/my/new/", self.form_data(phone="", telegram=""))
        self.assertContains(response, "Нужен хотя бы один контакт")
        self.assertFalse(Business.objects.filter(name="Барбершоп Тест").exists())

    def test_translated_name_is_shown_and_found_in_the_reader_language(self):
        Business.objects.filter(pk=self.salon.pk).update(
            name_en="Demo: Coiffure «Оксана»", name_ru="Демо: Цирюльня «Оксана»"
        )
        url = f"/b/{self.salon.id}/"
        english = self.client.get(url + "?lang=en")
        self.assertContains(english, "<h1>Demo: Coiffure «Оксана»</h1>")
        self.assertContains(english, "<title>Demo: Coiffure «Оксана» — ")
        self.assertIn('"name":"Demo: Coiffure «Оксана»"', english.context["ld_json"])
        # украинского перевода нет — название как написал автор
        self.assertContains(self.client.get(url + "?lang=uk"), "<h1>Демо: Перукарня «Оксана»</h1>")

        # в поиске объявление находится по любому варианту названия, а показывается на языке читателя
        self.assertContains(self.client.get("/search/?q=Coiffure&lang=en"), "Demo: Coiffure «Оксана»")
        self.assertContains(self.client.get("/search/?q=Coiffure&lang=ru"), "Демо: Цирюльня «Оксана»")
        self.assertContains(self.client.get("/search/?q=Цирюльня&lang=uk"), "Демо: Перукарня «Оксана»")

    def test_renaming_a_listing_drops_the_translations_of_the_old_name(self):
        Business.objects.filter(pk=self.salon.pk).update(name_en="Demo: Coiffure «Оксана»", name_uk="Старий переклад")
        self.login(self.owner)
        data = self.form_data(name="Перукарня Оксана", category=self.salon.category_id, consent="")
        self.assertRedirects(
            self.client.post(f"/my/{self.salon.id}/edit/", data), "/my/", fetch_redirect_response=False
        )
        self.salon.refresh_from_db()
        self.assertEqual((self.salon.name, self.salon.name_en, self.salon.name_uk), ("Перукарня Оксана", "", ""))

    def test_owner_edit_goes_to_moderation(self):
        self.login(self.owner)
        url = f"/my/{self.salon.id}/edit/"
        self.assertContains(self.client.get(url), "Демо: Перукарня «Оксана»")
        data = self.form_data(name="Перукарня Оксана", category=self.salon.category_id, consent="")
        self.assertRedirects(self.client.post(url, data), "/my/", fetch_redirect_response=False)
        self.salon.refresh_from_db()
        self.assertEqual(
            (self.salon.name, self.salon.status, self.salon.admin_notified), ("Перукарня Оксана", "pending", False)
        )

    def test_other_city_needs_name_and_creates_city(self):
        self.login(self.user)
        other = City.objects.get(slug="other")
        response = self.client.post("/my/new/", self.form_data(city=other.id, city_name=""))
        self.assertContains(response, "Впишите название города")
        self.assertContains(
            self.client.post("/my/new/", self.form_data(city=other.id, city_name="123")), "Впишите название"
        )
        response = self.client.post("/my/new/", self.form_data(city=other.id, city_name="  вечеш "))
        self.assertRedirects(response, "/my/")
        business = Business.objects.get(name="Барбершоп Тест")
        self.assertEqual(business.city.name_ru, "Вечеш")
        self.assertEqual(business.city.country.code, "HU")
        # пока объявление на модерации, города в списках нет; после публикации есть и находится поиском
        slug = business.city.slug
        cities = lambda: [c["slug"] for c in self.client.get("/").context["place"].cities]  # noqa: E731
        self.assertNotIn(slug, cities())
        business.approve()
        business.save()
        self.assertIn(slug, cities())
        self.assertContains(self.client.get("/search/", {"q": "Вечеш"}), "Барбершоп Тест")
        # тот же город, написанный иначе, второй раз не создаётся; известный город находится по названию
        self.client.post("/my/new/", self.form_data(name="Второй барбершоп", city=other.id, city_name="ВЕЧЕШ"))
        self.assertEqual(City.objects.filter(name_ru="Вечеш").count(), 1)
        self.client.post("/my/new/", self.form_data(name="Третий барбершоп", city=other.id, city_name="дебрецен"))
        self.assertEqual(Business.objects.get(name="Третий барбершоп").city.slug, "debrecen")

    def test_address_needs_confirmed_point(self):
        self.login(self.user)
        for missing in ({"location_ok": ""}, {"latitude": "", "longitude": ""}):
            response = self.client.post("/my/new/", self.form_data(**missing))
            self.assertContains(response, "подтвердите, что метка стоит правильно")
        self.assertRedirects(self.client.post("/my/new/", self.form_data()), "/my/")
        business = Business.objects.get(name="Барбершоп Тест")
        self.assertEqual((business.latitude, business.longitude, business.geocoded_address), (47.499, 19.06, ""))
        # без адреса точка не нужна и не сохраняется
        self.client.post("/my/new/", self.form_data(name="Мастер без адреса", address=""))
        self.assertIsNone(Business.objects.get(name="Мастер без адреса").latitude)

    def test_messenger_marks_make_whatsapp_and_viber_buttons(self):
        self.login(self.user)
        # в анкете под телефоном — отметки мессенджеров
        self.assertContains(self.client.get("/my/new/?kind=business"), 'name="messengers" value="whatsapp"')
        self.client.post("/my/new/", self.form_data(messengers=["whatsapp", "viber"]))
        business = Business.objects.get(name="Барбершоп Тест")
        self.assertEqual(business.messengers, ["whatsapp", "viber"])
        business.approve()
        business.save()
        page = self.client.get(f"/b/{business.id}/").content.decode()
        self.assertIn('href="https://wa.me/36301112233" target="_blank" rel="noopener">WhatsApp</a>', page)
        self.assertIn('href="viber://chat?number=%2B36301112233">Viber</a>', page)
        # при правке отметки на месте; снятые — убирают кнопки
        self.assertContains(self.client.get(f"/my/{business.id}/edit/"), 'value="viber" id="id_messengers_1" checked')
        self.client.post(f"/my/{business.id}/edit/", self.form_data(messengers=["viber"]))
        business.refresh_from_db()
        self.assertEqual(business.messengers, ["viber"])

    def test_messenger_marks_need_a_number_with_country_code(self):
        self.login(self.user)
        # пометка рядом с номером — то же, что отметка; венгерскую запись «06…» понимаем
        self.client.post("/my/new/", self.form_data(phone="06 30/111-2233 (Viber)"))
        self.assertEqual(Business.objects.get(name="Барбершоп Тест").messengers, ["viber"])
        self.assertEqual(
            Business.objects.get(name="Барбершоп Тест").messenger_links()[0]["url"],
            "viber://chat?number=%2B36301112233",
        )
        # номер без кода страны: кнопка никуда бы не вела — просим дописать код
        response = self.client.post(
            "/my/new/", self.form_data(name="Второй", phone="30 111 2233", messengers=["whatsapp"])
        )
        self.assertContains(response, "напишите номер с кодом страны")
        self.assertFalse(Business.objects.filter(name="Второй").exists())
        # без отметок такой номер по-прежнему принимается
        self.client.post("/my/new/", self.form_data(name="Третий", phone="30 111 2233"))
        self.assertEqual(Business.objects.get(name="Третий").messengers, [])
        # телефона нет — отметки не сохраняются
        self.client.post("/my/new/", self.form_data(name="Четвёртый", phone="", messengers=["whatsapp"]))
        self.assertEqual(Business.objects.get(name="Четвёртый").messengers, [])

    def test_share_button_on_listing_and_in_cabinet(self):
        page = self.client.get(f"/b/{self.salon.id}/").content.decode()
        self.assertIn(f'data-share data-share-url="/b/{self.salon.id}/"', page)
        self.assertIn("Поделиться</button>", page)
        self.assertIn('data-share-done="Ссылка скопирована" hidden>', page)  # без JavaScript кнопки нет
        self.login(self.owner)
        self.assertContains(self.client.get("/my/"), f'data-share data-share-url="/b/{self.salon.id}/"')

    def test_geocode_endpoint(self):
        from unittest import mock

        budapest = City.objects.get(slug="budapest")
        url = f"/my/geocode/?city={budapest.id}&address=Király utca 10"
        self.assertEqual(self.client.get(url).status_code, 302)  # только после входа
        self.login(self.user)
        with (
            mock.patch("web.views_account.geocode", return_value=(47.5, 19.06)) as geocode,
            mock.patch("web.views_account.time.sleep"),
        ):
            data = self.client.get(url).json()
            self.assertEqual((data["found"], data["lat"], data["lng"]), ("house", 47.5, 19.06))
            self.assertEqual(geocode.call_args[0], ("Király utca 10, Budapest, Hungary", "HU"))
            self.assertEqual(self.client.get(url).status_code, 429)  # не чаще раза в секунду
        self.assertEqual(self.client.get(f"/my/geocode/?city={budapest.id}&address=").status_code, 400)
        with self.settings(GEOCODING_ENABLED=False):
            data = self.client.get(url).json()
            self.assertFalse(data["found"])  # карта страны, точку автор ставит сам
            self.assertEqual(data["zoom"], 7)

    def test_geocode_falls_back_to_street(self):
        from unittest import mock

        from web.views_account import address_variants

        self.assertEqual(
            address_variants("Fáskerti út 195/61"),
            [("Fáskerti út 195/61", "house"), ("Fáskerti út 195", "house"), ("Fáskerti út", "street")],
        )
        self.assertEqual(address_variants("Király utca 10"), [("Király utca 10", "house"), ("Király utca", "street")])
        self.assertEqual(address_variants("Népliget"), [("Népliget", "house")])
        self.login(self.user)
        other = City.objects.get(slug="other")
        url = f"/my/geocode/?city={other.id}&city_name=Вечеш&address=Fáskerti út 195/61"
        # город найден, дом не найден ни в одном написании, улица найдена
        answers = [(47.41, 19.26), None, None, (47.4, 19.27)]
        with (
            mock.patch("web.views_account.geocode", side_effect=answers) as geocode,
            mock.patch("web.views_account.time.sleep"),
        ):
            data = self.client.get(url).json()
        self.assertEqual((data["found"], data["lat"], data["zoom"]), ("street", 47.4, 16))
        self.assertEqual(geocode.call_args[0][0], "Fáskerti út, Вечеш, Hungary")
        # улицы на карте нет вовсе — показываем город; сервис не отвечает — тоже город (он уже в памяти)
        from django.core.cache import cache

        cache.clear()
        session = self.client.session
        session["geocode_at"] = 0
        session.save()
        with (
            mock.patch("web.views_account.geocode", side_effect=[(47.41, 19.26), None, OSError("нет сети")]),
            mock.patch("web.views_account.time.sleep"),
        ):
            data = self.client.get(url).json()
        self.assertEqual((data["found"], data["lat"], data["zoom"]), ("city", 47.41, 13))

    def test_kind_chooser_and_category_list(self):
        self.login(self.user)
        # первым шагом — что добавляем: от этого зависят поля анкеты
        response = self.client.get("/my/new/")
        self.assertNotContains(response, "{days}")
        for kind in ("business", "job", "event", "housing", "place"):
            self.assertContains(response, f'href="/my/new/?kind={kind}"')
        self.assertContains(response, "Показывается 30 дней")
        # в анкете заведения — только разделы заведений и услуг, в анкете вакансии — только вакансии
        response = self.client.get("/my/new/?kind=business")
        self.assertNotContains(response, "{brand}")
        choices = response.context["form"].fields["section"].choices[1:]  # первым — «выберите раздел»
        self.assertEqual([label for label, _options in choices], ["Заведения", "Мастера", "Услуги", "Перевозки"])
        self.assertIn("Кафе и рестораны", {name for _group, options in choices for _id, name in options})
        # подразделы — отметками (в анкете видны все, и пустые), «Другое» — сам раздел
        self.assertContains(response, 'name="subcats"')
        self.assertContains(response, "Тритментологи")
        self.assertContains(response, "Другое (нет подходящего)")
        self.assertContains(response, 'name="languages"')
        response = self.client.get("/my/new/?kind=job")
        self.assertEqual(
            [label for label, _options in response.context["form"].fields["section"].choices[1:]], ["Вакансии"]
        )
        self.assertContains(response, 'name="salary_from"')
        self.assertNotContains(response, 'name="languages"')
        self.assertContains(response, "Должность")
        # незнакомый тип — снова выбор
        self.assertContains(self.client.get("/my/new/?kind=nope"), 'href="/my/new/?kind=job"')

    def kind_data(self, slug, **extra):
        """Данные анкеты не-заведения: без языков обслуживания и заметки про язык."""
        data = self.form_data(**extra)
        data.pop("subcats", None)
        data.update(category_post(slug))
        for name in ("languages", "no_language_note"):
            data.pop(name)
        return data

    def publish(self, name):
        business = Business.objects.get(name=name)
        business.approve()
        business.save()
        return business

    def test_job_listing_expires_and_renews(self):
        self.login(self.user)
        data = self.kind_data(
            "jobs-food",
            name="Официант в ресторан",
            employer="Bistro Kft",
            salary_from="350000",
            salary_to="420000",
            salary_currency="HUF",
            salary_period="month",
            employment="full",
            housing_provided="on",
        )
        # зарплата «до» меньше «от» — ошибка; категория заведений в анкете вакансии не принимается
        self.assertContains(self.client.post("/my/new/?kind=job", {**data, "salary_to": "100"}), "меньше, чем «от»")
        wrong = {**data, **category_post("barbers")}
        self.assertEqual(self.client.post("/my/new/?kind=job", wrong).status_code, 200)
        self.assertRedirects(self.client.post("/my/new/?kind=job", data), "/my/")
        job = Business.objects.get(name="Официант в ресторан")
        self.assertEqual(job.kind, "job")
        self.assertEqual(job.details["salary_from"], 350000)
        self.assertTrue(job.details["housing_provided"])
        self.assertNotIn("no_language_ok", job.details)  # незаполненное не хранится
        self.assertEqual(job.languages, [])
        self.assertIsNone(job.expires_at)  # срок пойдёт с публикации
        job = self.publish(job.name)
        self.assertAlmostEqual(job.expires_at, timezone.now() + timedelta(days=30), delta=timedelta(minutes=1))
        salary = f"350{NBSP}000–420{NBSP}000{NBSP}Ft в месяц"
        self.assertContains(self.client.get("/g/jobs/"), salary)
        page = self.client.get(f"/b/{job.id}/")
        self.assertContains(page, salary)
        self.assertContains(page, "Bistro Kft")
        self.assertContains(page, "Жильё предоставляется")
        self.assertNotContains(page, 'id="reviews"')  # у вакансий отзывов нет
        self.client.post(f"/b/{job.id}/review/", {"rating": "5"})
        self.assertFalse(Review.objects.filter(business=job).exists())
        self.assertContains(self.client.get("/my/"), "Показывается до")
        # при редактировании поля анкеты подставляются
        self.assertContains(self.client.get(f"/my/{job.id}/edit/"), 'value="350000"')
        # через 30 дней вакансия исчезает из каталога, владелец продлевает её в кабинете
        Business.objects.filter(pk=job.pk).update(expires_at=timezone.now() - timedelta(hours=1))
        self.assertNotContains(self.client.get("/g/jobs/"), "Официант в ресторан")
        self.assertEqual(self.client.get(f"/b/{job.id}/").status_code, 410)  # срок вышел: «снято» и похожие
        self.assertContains(self.client.get("/my/"), "Срок показа истёк")
        self.client.post(f"/my/{job.id}/renew/")
        self.assertContains(self.client.get("/g/jobs/"), "Официант в ресторан")
        # чужое объявление продлить нельзя
        self.login(self.owner)
        self.assertEqual(self.client.post(f"/my/{job.id}/renew/").status_code, 404)

    def test_event_needs_date_or_schedule(self):
        self.login(self.user)
        data = self.kind_data("meetups", name="Встреча новичков", hours="", price="2 000 Ft")
        self.assertContains(self.client.post("/my/new/?kind=event", data), "Укажите дату и время начала")
        self.assertContains(
            self.client.post("/my/new/?kind=event", {**data, "starts_at": "2020-01-10T19:00"}), "Эта дата уже прошла"
        )
        when = timezone.localtime() + timedelta(days=10)
        self.assertRedirects(
            self.client.post("/my/new/?kind=event", {**data, "starts_at": when.strftime("%Y-%m-%dT%H:%M")}), "/my/"
        )
        event = self.publish("Встреча новичков")
        self.assertEqual(event.details, {"price": "2 000 Ft"})
        self.assertAlmostEqual(event.starts_at, when, delta=timedelta(minutes=1))
        self.assertAlmostEqual(event.expires_at, when + timedelta(days=1), delta=timedelta(minutes=1))
        page = self.client.get(f"/b/{event.id}/")
        self.assertContains(page, when.strftime("%H:%M"))
        self.assertContains(page, "2 000 Ft")
        self.assertContains(page, 'id="reviews"')
        # ближайшие события — первыми: демо-концерт позже этой встречи
        names = [it["name"] for it in self.client.get("/g/events/").context["items"]]
        self.assertLess(names.index("Встреча новичков"), names.index("Демо: Вечер живой музыки"))
        # событие без точной даты, но с расписанием — можно, и оно не исчезает
        weekly = {**data, "name": "Йога по средам", "hours": "Каждую среду, 18:00", "is_free": "on", "price": ""}
        self.assertRedirects(self.client.post("/my/new/?kind=event", weekly), "/my/")
        yoga = self.publish("Йога по средам")
        self.assertIsNone(yoga.expires_at)
        self.assertContains(self.client.get("/g/events/"), "Каждую среду, 18:00 · Вход свободный")

    def test_housing_listing(self):
        self.login(self.user)
        data = self.kind_data(
            "rent-flats",
            name="Студия у метро",
            price="210000",
            price_currency="HUF",
            price_period="month",
            rooms="1",
            area="28",
            deposit="2 месяца",
            available_from="2027-02-01",
            pets_ok="on",
        )
        data.pop("hours")  # у жилья нет часов работы
        self.assertContains(self.client.get("/my/new/?kind=housing"), 'name="rooms"')
        self.assertNotContains(self.client.get("/my/new/?kind=housing"), 'name="hours"')
        self.assertContains(
            self.client.post("/my/new/?kind=housing", {**data, "phone": "", "telegram": ""}),
            "Нужен хотя бы один контакт",
        )
        self.assertRedirects(self.client.post("/my/new/?kind=housing", data), "/my/")
        flat = self.publish("Студия у метро")
        self.assertEqual(flat.details["available_from"], "2027-02-01")
        self.assertIsNotNone(flat.expires_at)
        self.assertContains(self.client.get("/c/rent-flats/"), f"210{NBSP}000{NBSP}Ft в месяц · 1 комн. · 28 м²")
        page = self.client.get(f"/b/{flat.id}/")
        self.assertContains(page, "1 февраля 2027")
        self.assertContains(page, "Можно с животными")
        self.assertNotContains(page, 'id="reviews"')

    def test_place_needs_address_but_not_contacts(self):
        self.login(self.user)
        data = self.kind_data(
            "museums",
            name="Музей марципана",
            phone="",
            telegram="",
            is_free="on",
            how_to_get="Автобус 16",
            duration="1 час",
            address="Hess András tér 1",
        )
        self.assertContains(
            self.client.post("/my/new/?kind=place", {**data, "address": ""}), "Укажите адрес или название места"
        )
        self.assertRedirects(self.client.post("/my/new/?kind=place", data), "/my/")
        place = self.publish("Музей марципана")
        self.assertIsNone(place.expires_at)
        page = self.client.get(f"/b/{place.id}/")
        self.assertContains(page, "<dt>Вход</dt><dd>бесплатно</dd>")
        self.assertContains(page, "Автобус 16")
        self.assertContains(self.client.get("/c/museums/"), "Вход свободный")

    def test_listing_details_cannot_inject_code(self):
        self.login(self.user)
        attack = '<script>alert(1)</script>"><img src=x onerror=alert(2)>'
        data = self.kind_data("jobs-other", name="Работа с подвохом", employer=attack, hours=attack)
        self.assertRedirects(self.client.post("/my/new/?kind=job", data), "/my/")
        job = self.publish("Работа с подвохом")
        for url in (f"/b/{job.id}/", "/g/jobs/", f"/my/{job.id}/edit/", "/my/"):
            html = self.client.get(url).content.decode()
            self.assertNotIn("<script>alert(1)", html, url)
            self.assertNotIn("<img src=x", html, url)
        self.assertIn("&lt;script&gt;alert(1)", self.client.get(f"/b/{job.id}/").content.decode())

    def test_owner_sees_photo_of_pending_business(self):
        pending = Business.objects.create(
            owner=self.owner, city=self.salon.city, category=self.salon.category, name="На модерации", phone="+36 1"
        )
        BusinessPhoto.objects.create(business=pending, file_id="pending-file")
        # чужим и гостям — 404 ещё до обращения к Telegram
        self.assertEqual(self.client.get("/tg/photo/pending-file/").status_code, 404)
        self.login(self.user)
        self.assertEqual(self.client.get("/tg/photo/pending-file/").status_code, 404)

    def test_cannot_edit_foreign_business(self):
        self.login(self.user)
        self.assertEqual(self.client.get(f"/my/{self.salon.id}/edit/").status_code, 404)

    def test_hide_and_show(self):
        self.login(self.owner)
        self.client.post(f"/my/{self.salon.id}/visibility/")
        self.salon.refresh_from_db()
        self.assertEqual(self.salon.status, "hidden")
        self.client.post(f"/my/{self.salon.id}/visibility/")
        self.salon.refresh_from_db()
        self.assertEqual(self.salon.status, "approved")


@override_settings(TELEGRAM_BOT_TOKEN="", TELEGRAM_BOT_USERNAME="test_bot", SITE_DEFAULT_LANG="ru", BOT_MODE="auth")
class FiltersMapPagesTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_hu", "--demo", verbosity=0)

    def test_language_filter(self):
        response = self.client.get("/c/cafes/", {"speaks": "hu"})
        self.assertContains(response, "Варенична")
        self.assertNotContains(response, "Доставка суші Kyoto")

    def test_filters_fit_the_section(self):
        """У вакансий и жилья нет языков обслуживания и отзывов — эти фильтры там не показываются."""
        self.assertContains(self.client.get("/c/cafes/"), 'name="speaks"')
        response = self.client.get("/g/jobs/")
        self.assertNotContains(response, 'name="speaks"')
        self.assertNotContains(response, 'name="rating"')
        self.assertContains(response, 'name="verified"')
        self.assertContains(self.client.get("/g/places/"), 'name="rating"')

    def test_demo_listings_show_their_details(self):
        self.assertContains(self.client.get("/g/jobs/"), f"от 320{NBSP}000{NBSP}Ft в месяц")
        self.assertContains(self.client.get("/g/housing/"), f"280{NBSP}000{NBSP}Ft в месяц · 2 комн. · 52 м²")
        self.assertContains(self.client.get("/g/places/"), "Вход свободный")
        flat = Business.objects.get(name="Демо: Квартира, 2 комнаты, VII район")
        page = self.client.get(f"/b/{flat.id}/")
        for text in ("Депозит", "2 месяца", "С мебелью, Можно с детьми"):
            self.assertContains(page, text)

    def test_verified_and_rating_filters(self):
        response = self.client.get("/c/cafes/", {"verified": "1"})
        self.assertContains(response, "Варенична")
        self.assertNotContains(response, "Доставка суші Kyoto")
        response = self.client.get("/c/health/", {"rating": "4"})
        self.assertContains(response, "Стоматолог")

    def test_map(self):
        def names(url):
            # названия на карте лежат в JSON внутри страницы, поэтому смотрим данные, а не текст
            return [p["name"] for p in self.client.get(url).context["points"]]

        cafe_name = "Демо: Кафе «Варенична»"
        response = self.client.get("/map/")
        self.assertContains(response, "points-data")
        self.assertIn(cafe_name, names("/map/"))
        cafe = Business.objects.get(name=cafe_name)
        self.assertContains(self.client.get(f"/b/{cafe.id}/"), "mini-map")
        # фильтр карты: подкатегория, надраздел, пустой раздел
        self.assertEqual(names("/map/?c=restaurants"), [cafe_name])
        self.assertIn(cafe_name, names("/map/?g=venues"))
        self.assertNotIn(cafe_name, names("/map/?g=masters"))
        self.assertNotIn(cafe_name, names("/map/?c=auto"))
        self.assertContains(self.client.get("/map/?c=museums"), "Пока нет заведений")
        # без координат заведение на карту не попадает
        Business.objects.filter(pk=cafe.pk).update(latitude=None, longitude=None)
        self.assertNotIn(cafe_name, names("/map/"))

    def test_demo_photos_and_video(self):
        cafe = Business.objects.get(name="Демо: Кафе «Варенична»")
        response = self.client.get(f"/b/{cafe.id}/")
        self.assertContains(response, "/media/demo/cafe-1.jpg")
        self.assertContains(response, "/media/demo/cafe.mp4")
        self.assertContains(self.client.get("/c/cafes/"), "/media/demo/cafe-1.jpg")

    def test_user_text_cannot_inject_code(self):
        """Чужой код в названии, описании, отзыве и поиске показывается как текст, а не выполняется."""
        attack = '<script>alert(1)</script>"><img src=x onerror=alert(2)>'
        cafe = Business.objects.get(name="Демо: Кафе «Варенична»")
        Business.objects.filter(pk=cafe.pk).update(
            name=attack,
            description_uk=attack,
            description_ru=attack,
            description_en=attack,
            address=attack,
            hours=attack,
            partner_offer=attack,
            admin_review=attack,
            website="javascript:alert(3)",
        )
        Review.objects.filter(business=cafe).update(text=attack)
        pages = [
            f"/b/{cafe.id}/",
            "/",
            "/c/cafes/",
            "/g/venues/",
            "/map/",
            "/sitemap.xml",
            "/search/?" + urlencode({"q": attack}),
            "/?" + urlencode({"city": attack, "country": attack, "lang": attack}),
            "/c/cafes/?" + urlencode({"speaks": attack, "page": attack, "x": attack}),
        ]
        for url in pages:
            html = self.client.get(url).content.decode()
            self.assertNotIn("<script>alert(1)", html, url)
            self.assertNotIn("<img src=x", html, url)
            self.assertNotIn("javascript:alert", html, url)
        self.assertIn("&lt;script&gt;alert(1)", self.client.get(f"/b/{cafe.id}/").content.decode())

    def test_search_cannot_inject_sql(self):
        for query in (
            "' OR 1=1 --",
            "'; DROP TABLE catalog_business; --",
            '%" UNION SELECT password FROM auth_user --',
            "\\'",
        ):
            response = self.client.get("/search/", {"q": query})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(len(response.context["items"]), 0)
        self.assertTrue(Business.objects.exists())
        # фильтры и номера страниц с мусором не роняют сайт
        self.assertEqual(self.client.get("/c/cafes/?rating=x'&verified=1' OR '1&page=-1").status_code, 200)
        self.assertEqual(self.client.get("/b/1 OR 1=1/").status_code, 404)

    def test_security_headers(self):
        response = self.client.get("/")
        self.assertIn("frame-ancestors 'none'", response["Content-Security-Policy"])
        self.assertIn("form-action 'self'", response["Content-Security-Policy"])
        self.assertEqual(response["X-Frame-Options"], "DENY")
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")

    def test_robots_and_sitemap(self):
        self.assertContains(self.client.get("/robots.txt"), "Disallow: /my/")
        response = self.client.get("/sitemap.xml")
        self.assertContains(response, "/g/venues/")
        self.assertContains(response, "/c/cafes/")
        cafe = Business.objects.get(name__contains="Варенична")
        self.assertContains(response, f"/b/{cafe.id}/")

    def test_form_errors_in_site_language(self):
        user = TelegramUser.objects.create(telegram_id=5999, language="en")
        session = self.client.session
        session["tg_user_id"] = user.id
        session.save()
        response = self.client.post("/my/new/?lang=en", {})
        self.assertContains(response, "This field is required.")

    def test_pages(self):
        for url, text in (
            ("/about/", "Как это работает"),
            ("/for-business/", "Партнёрство"),
            ("/privacy/", "Политика конфиденциальности"),
        ):
            self.assertContains(self.client.get(url), text)
        page = self.client.get("/for-business/")
        self.assertNotContains(page, "Telegram-бот")
        # цен платных услуг на странице нет: условия сообщаем в ответ на заявку
        for lang in ("ru", "uk", "en"):
            response = self.client.get(f"/for-business/?lang={lang}")
            text = response.content.decode()
            # Цену ищем в том, что читает посетитель, а не во всей разметке: в ней есть одноразовый код
            # скриптов (nonce) — случайная строка, и «Ft» время от времени попадается в ней само.
            nonce = re.search(r"'nonce-([^']+)'", response.headers["Content-Security-Policy"]).group(1)
            self.assertIn(f'nonce="{nonce}"', text)
            visible = strip_tags(text)
            self.assertNotIn(nonce, visible)
            self.assertNotIn("Ft", visible, lang)
            self.assertNotIn(
                'offer__price">',
                text.replace('offer__price">Бесплатно', "")
                .replace('offer__price">Безкоштовно', "")
                .replace('offer__price">Free', ""),
                lang,
            )
        self.assertContains(page, "Чтобы узнать условия")
        self.assertContains(self.client.get("/for-business/?lang=en"), "To learn the terms")
        self.assertContains(self.client.get("/privacy/?lang=en"), "Privacy policy")


@override_settings(
    TELEGRAM_BOT_TOKEN="123456:TEST-TOKEN",
    TELEGRAM_BOT_USERNAME="test_bot",
    SITE_DEFAULT_LANG="ru",
    MEDIA_ROOT=MEDIA,
    BOT_MODE="auth",
)
class CompanionSiteTest(TestCase):
    """Связь сайта с ботом-помощником: подписка на раздел, напоминание о событии, жалобы,
    заявки на продвижение, отметка «открыл контакты» и вход из Telegram."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_hu", "--demo", verbosity=0)
        cls.user = TelegramUser.objects.create(telegram_id=6001, first_name="Иван", language="ru")
        cls.owner = TelegramUser.objects.create(telegram_id=6002, first_name="Оксана", language="uk")
        cls.salon = Business.objects.get(name="Демо: Перукарня «Оксана»")
        cls.salon.owner = cls.owner
        cls.salon.save()
        cls.concert = Business.objects.get(name="Демо: Вечер живой музыки")

    def login(self, user):
        session = self.client.session
        session["tg_user_id"] = user.id
        session.save()

    def test_subscribe_button_in_sections(self):
        jobs = CategoryGroup.objects.get(slug="jobs")
        budapest = City.objects.get(slug="budapest")
        response = self.client.get("/g/jobs/?city=all", follow=True)
        self.assertContains(response, f"https://t.me/test_bot?start=sub_g{jobs.id}_0_HU")
        self.assertContains(response, "Подписаться на новые")
        # выбран город — подписка на раздел в этом городе
        response = self.client.get("/g/jobs/budapest/")
        self.assertContains(response, f"https://t.me/test_bot?start=sub_g{jobs.id}_{budapest.id}_HU")
        factory = Category.objects.get(slug="jobs-factory")
        response = self.client.get("/c/jobs-factory/?city=all", follow=True)
        self.assertContains(response, f"https://t.me/test_bot?start=sub_c{factory.id}_0_HU")
        # в поиске и на главной подписываться не на что
        self.assertNotContains(self.client.get("/search/?q=кафе"), "start=sub_")
        self.assertNotContains(self.client.get("/"), "t.me/test_bot")
        with self.settings(BOT_MODE="full"):  # полный бот таких ссылок не понимает
            self.assertNotContains(self.client.get("/g/jobs/?city=all", follow=True), "start=sub_")

    def test_remind_button_only_for_events_ahead(self):
        url = f"/b/{self.concert.id}/"
        Business.objects.filter(pk=self.concert.pk).update(starts_at=timezone.now() + timedelta(days=5))
        self.assertContains(self.client.get(url), f"https://t.me/test_bot?start=rem_{self.concert.id}")
        # до события меньше суток — напоминать поздно
        Business.objects.filter(pk=self.concert.pk).update(starts_at=timezone.now() + timedelta(hours=5))
        self.assertNotContains(self.client.get(url), "start=rem_")
        self.assertNotContains(self.client.get(f"/b/{self.salon.id}/"), "start=rem_")

    def test_contact_click_is_remembered_for_signed_in_visitor(self):
        from catalog.models import ContactClick

        url = f"/b/{self.salon.id}/contact/"
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertEqual(self.client.post(url, HTTP_USER_AGENT=BROWSER).status_code, 204)
        # не вошёл — нажатие считается в статистике владельца, но просить оценку некого
        self.assertContains(self.client.get(f"/b/{self.salon.id}/"), "data-contact-ping")
        self.assertEqual(ContactClick.objects.count(), 0)
        self.login(self.owner)
        self.assertEqual(self.client.post(url, HTTP_USER_AGENT=BROWSER).status_code, 204)
        self.assertNotContains(self.client.get(f"/b/{self.salon.id}/"), "data-contact-ping")  # своё объявление
        self.assertEqual(ContactClick.objects.count(), 0)
        self.login(self.user)
        self.assertContains(self.client.get(f"/b/{self.salon.id}/"), f'data-contact-ping="{url}"')
        self.assertEqual(self.client.post(url, HTTP_USER_AGENT=BROWSER).status_code, 204)
        self.assertEqual(self.client.post(url, HTTP_USER_AGENT=BROWSER).status_code, 204)
        self.assertEqual(self.client.post(url).status_code, 204)  # без браузера (робот) — не считается
        self.assertEqual(
            list(ContactClick.objects.values_list("user_id", "business_id")), [(self.user.id, self.salon.id)]
        )
        # в статистике владельца: гость и дважды Иван; нажатие самого владельца не считается
        from catalog.models import DailyStat

        self.assertEqual(DailyStat.objects.get(business=self.salon).contacts, 3)

    def test_complaint_about_listing_and_review(self):
        from catalog.models import Complaint

        page = f"/b/{self.salon.id}/"
        url = f"{page}complain/"
        response = self.client.post(url, {"reason": "spam"})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response["Location"].startswith("/login/"))
        self.assertContains(self.client.get(page), "Пожаловаться на объявление")
        self.assertNotContains(self.client.get(page), f'action="{url}"')  # форма — только вошедшим

        self.login(self.user)
        self.assertContains(self.client.get(page), f'action="{url}"')
        response = self.client.post(url, {"reason": "closed", "text": "Закрылись", "review": ""}, follow=True)
        self.assertContains(response, "Жалоба отправлена модератору")
        complaint = Complaint.objects.get()
        self.assertEqual(
            (complaint.reporter_id, complaint.business_id, complaint.review_id, complaint.reason, complaint.text),
            (self.user.id, self.salon.id, None, "closed", "Закрылись"),
        )
        review = Review.objects.create(business=self.salon, author=self.owner, rating=1, text="Плохо")
        self.client.post(url, {"reason": "offensive", "review": str(review.id)})
        self.assertEqual(Complaint.objects.filter(review=review, reason="offensive").count(), 1)
        response = self.client.post(url, {"reason": "spam", "review": "999999"}, follow=True)
        self.assertContains(response, "Не удалось отправить жалобу")
        self.assertEqual(Complaint.objects.count(), 2)

    def test_promo_request_from_cabinet(self):
        from catalog.models import PromoRequest

        url = f"/my/{self.salon.id}/promo/"
        self.login(self.user)
        self.assertEqual(self.client.post(url, {"kind": "verified"}).status_code, 404)  # чужое объявление
        self.login(self.owner)
        cabinet = self.client.get("/my/?lang=ru")
        self.assertContains(cabinet, "Хочу знак «Проверено»")
        self.assertContains(cabinet, "Хочу партнёрство")
        response = self.client.post(url, {"kind": "verified"}, follow=True)
        self.assertContains(response, "Заявка отправлена. Мы напишем вам в Telegram.")
        self.assertNotContains(response, "Хочу знак «Проверено»")  # вместо кнопки — «заявка отправлена»
        self.assertContains(response, "Хочу партнёрство")
        self.client.post(url, {"kind": "verified"})
        self.assertEqual(PromoRequest.objects.filter(business=self.salon, kind="verified").count(), 1)
        self.assertEqual(self.client.post(url, {"kind": "gold"}).status_code, 404)

    def init_data(self, token="123456:TEST-TOKEN", age=10, **user):
        import json
        import time
        from urllib.parse import urlencode

        from . import telegram

        fields = {
            "auth_date": str(int(time.time()) - age),
            "query_id": "AAF-test",
            "user": json.dumps({"id": 6100, "first_name": "Марія", "username": "maria", **user}, ensure_ascii=False),
        }
        fields["hash"] = telegram.sign_init_data(fields, token)
        return urlencode(fields)

    def test_site_opens_signed_in_from_telegram(self):
        response = self.client.get("/app/")
        self.assertContains(response, "https://telegram.org/js/telegram-web-app.js")
        self.assertIn("frame-ancestors https://web.telegram.org", response["Content-Security-Policy"])
        self.assertNotIn("X-Frame-Options", response)
        # остальные страницы во фрейме по-прежнему открыть нельзя
        self.assertIn("frame-ancestors 'none'", self.client.get("/")["Content-Security-Policy"])
        self.assertContains(self.client.get("/robots.txt"), "Disallow: /app/")

        self.assertEqual(self.client.get("/app/login/").status_code, 405)
        response = self.client.post("/app/login/", {"init_data": self.init_data()})
        self.assertEqual(response.json(), {"status": "ok", "next": "/"})
        user = TelegramUser.objects.get(telegram_id=6100)
        self.assertEqual((user.first_name, user.username, user.language), ("Марія", "maria", "ru"))
        self.assertEqual(self.client.session["tg_user_id"], user.id)
        self.assertEqual(SiteLogin.objects.filter(user=user, used_at__isnull=False).count(), 1)  # вход учтён в сводке
        self.assertEqual(self.client.get("/app/").status_code, 302)  # уже вошёл — сразу на сайт

    def test_telegram_sign_in_rejects_forged_data(self):
        valid = self.init_data()
        for bad in (
            "",
            "user=%7B%22id%22%3A1%7D",  # без подписи
            valid.replace("6100", "6002"),  # подменили id человека
            self.init_data(token="999:OTHER-BOT"),  # подписано чужим ботом
            self.init_data(age=3 * 60 * 60),  # данные трёхчасовой давности
            self.init_data(is_bot=True),
            "a" * 5000,
        ):
            response = self.client.post("/app/login/", {"init_data": bad})
            self.assertEqual(response.status_code, 403, bad[:60])
            self.assertNotIn("tg_user_id", self.client.session)
        self.assertFalse(TelegramUser.objects.filter(telegram_id__in=[6100, 1]).exists())
        with self.settings(TELEGRAM_BOT_TOKEN=""):  # без токена бота вход из Telegram невозможен
            self.assertEqual(self.client.post("/app/login/", {"init_data": valid}).status_code, 403)
        blocked = TelegramUser.objects.create(telegram_id=6100, is_blocked=True)
        self.assertEqual(self.client.post("/app/login/", {"init_data": valid}).status_code, 403)
        self.assertNotIn("tg_user_id", self.client.session)
        blocked.delete()

    def test_add_button_in_bot_opens_the_form_signed_in(self):
        # кнопка «Добавить объявление» в боте: /app/?next=/my/new/?kind=job — вход по данным Telegram и сразу анкета
        response = self.client.get("/app/", {"next": "/my/new/?kind=job"})
        self.assertContains(response, 'value="/my/new/?kind=job"')
        login = self.client.post("/app/login/", {"init_data": self.init_data(), "next": "/my/new/?kind=job"})
        self.assertEqual(login.json(), {"status": "ok", "next": "/my/new/?kind=job"})
        self.assertEqual(self.client.get("/my/new/?kind=job").status_code, 200)
        # уже вошёл — /app/ сразу ведёт в анкету; на чужой сайт не уводит
        self.assertEqual(self.client.get("/app/", {"next": "/my/new/?kind=job"})["Location"], "/my/new/?kind=job")
        self.assertEqual(self.client.get("/app/", {"next": "https://evil.test/"})["Location"], "/")

    def test_bot_language_opens_site_in_that_language(self):
        TelegramUser.objects.create(telegram_id=6100, language="uk")
        response = self.client.post("/app/login/", {"init_data": self.init_data()})
        self.assertEqual(response.json()["next"], "/?lang=uk")
