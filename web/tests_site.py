"""Тесты доработок сайта: фото и превью ссылок, снятые объявления, адреса разделов по городам и разметка
для поисковиков, фильтры и сортировка, сохранённые, статистика, ответы на отзывы, «закрыто», предложения
партнёров, заявки, политика безопасности страниц. Запуск: python manage.py test web"""

import json
import re
import shutil
import tempfile
from datetime import timedelta
from io import BytesIO

from asgiref.sync import async_to_sync
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import RequestFactory, TestCase, override_settings
from django.utils import timezone

from catalog import companion
from catalog import photos as photo_tools
from catalog.models import (
    Business,
    BusinessPhoto,
    Category,
    City,
    DailyStat,
    PromoRequest,
    Review,
    SavedListing,
    SearchMiss,
    TelegramUser,
)

from . import og
from .tests import category_post

MEDIA = tempfile.mkdtemp(prefix="diaspora-test-site-")
BROWSER = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/140.0 Safari/537.36"
SETTINGS = {
    "TELEGRAM_BOT_TOKEN": "",
    "TELEGRAM_BOT_USERNAME": "test_bot",
    "SITE_DEFAULT_LANG": "ru",
    "MEDIA_ROOT": MEDIA,
    "BOT_MODE": "auth",
    "SITE_URL": "https://example.test",
    "TELEGRAM_ADMIN_IDS": [9001],
    "ADMIN_LANGUAGE": "ru",
}


def tearDownModule():
    shutil.rmtree(MEDIA, ignore_errors=True)


def jpeg(width=3000, height=2000, gps=True):
    """Фото с телефона: большое и с EXIF (в нём бывает место съёмки)."""
    from PIL import Image

    image = Image.new("RGB", (width, height), (200, 120, 40))
    exif = Image.Exif()
    exif[0x010F] = "PhoneMaker"  # производитель камеры
    if gps:
        exif[0x8825] = {1: "N", 2: (47.0, 30.0, 0.0)}  # координаты
    out = BytesIO()
    image.save(out, "JPEG", exif=exif.tobytes())
    return out.getvalue()


class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_hu", "--demo", verbosity=0)
        cls.user = TelegramUser.objects.create(telegram_id=6101, first_name="Иван", language="ru")
        cls.owner = TelegramUser.objects.create(telegram_id=6102, first_name="Оксана", language="uk")
        cls.salon = Business.objects.get(name="Демо: Перукарня «Оксана»")
        Business.objects.filter(pk=cls.salon.pk).update(owner=cls.owner)
        cls.job = Business.objects.get(name="Демо: Повар в кафе")
        cls.factory = Business.objects.get(name="Демо: Оператор линии на завод")
        cls.flat = Business.objects.get(name="Демо: Квартира, 2 комнаты, VII район")
        cls.room = Business.objects.get(name="Демо: Комната для студента")
        cls.concert = Business.objects.get(name="Демо: Вечер живой музыки")
        cls.club = Business.objects.get(name="Демо: Разговорный клуб по четвергам")
        cls.cafe = Business.objects.get(name="Демо: Кафе «Варенична»")

    def login(self, user):
        session = self.client.session
        session["tg_user_id"] = user.id
        session.save()


@override_settings(**SETTINGS)
class PhotoAndPreviewTest(Base):
    def test_upload_is_shrunk_turned_and_stripped(self):
        from PIL import Image

        prepared = photo_tools.prepare(jpeg())
        self.assertIsNotNone(prepared)
        main, thumb = prepared
        with Image.open(BytesIO(main.read())) as image:
            self.assertEqual(image.size, (1600, 1067))
            self.assertEqual(len(image.getexif()), 0)  # EXIF убран целиком: и камера, и координаты
        with Image.open(BytesIO(thumb.read())) as image:
            self.assertEqual(max(image.size), 640)
        self.assertIsNone(photo_tools.prepare(b"not an image"))

    def test_png_with_transparency_becomes_jpeg(self):
        from PIL import Image

        out = BytesIO()
        Image.new("RGBA", (800, 600), (0, 0, 0, 0)).save(out, "PNG")
        main, _thumb = photo_tools.prepare(out.getvalue())
        with Image.open(BytesIO(main.read())) as image:
            self.assertEqual((image.format, image.mode, image.getpixel((5, 5))), ("JPEG", "RGB", (255, 255, 255)))

    def test_site_upload_and_old_photos(self):
        self.login(self.owner)
        data = {
            "name": "Студия маникюра",
            **category_post("nails"),
            "city": City.objects.get(slug="budapest").id,
            "address": "Király utca 10",
            "latitude": "47.4990",
            "longitude": "19.0600",
            "location_ok": "on",
            "phone": "+36 30 111 2233",
            "telegram": "",
            "instagram": "",
            "website": "",
            "languages": ["ru"],
            "hours": "",
            "description": "Маникюр и педикюр на дому, говорю по-русски.",
            "no_language_note": "",
            "consent": "on",
            "photos": SimpleUploadedFile("IMG_0001.JPG", jpeg(), content_type="image/jpeg"),
        }
        self.assertRedirects(self.client.post("/my/new/", data), "/my/")
        photo = BusinessPhoto.objects.get(business__name="Студия маникюра")
        self.assertTrue(photo.optimized)
        self.assertTrue(photo.image.name.endswith(".jpg") and photo.thumb.name.endswith(".jpg"))
        self.assertLess(photo.thumb.size, photo.image.size)
        # фото, загруженное до обработки, воркер уменьшает и заменяет файл
        old = BusinessPhoto.objects.create(business=self.salon, image=SimpleUploadedFile("old.jpg", jpeg(gps=False)))
        old_name = old.image.name
        self.assertTrue(photo_tools.optimize(old))
        old.refresh_from_db()
        self.assertNotEqual(old.image.name, old_name)
        self.assertFalse(old.image.storage.exists(old_name))
        self.assertTrue(old.thumb)
        # в карточке списка — миниатюра, на странице объявления — фото
        from .views import thumb_url

        self.assertEqual(thumb_url(old), old.thumb.url)

    def test_listing_preview_image(self):
        response = self.client.get(f"/b/{self.job.id}/og.jpg?lang=uk")
        self.assertEqual((response.status_code, response["Content-Type"]), (200, "image/jpeg"))
        from PIL import Image

        with Image.open(BytesIO(b"".join(response.streaming_content))) as image:
            self.assertEqual(image.size, (1200, 630))
        # картинка рисуется один раз и меняется вместе с текстом
        files = list((og.Path(MEDIA) / "og").glob(f"b{self.job.id}-uk-*.jpg"))
        self.assertEqual(len(files), 1)
        Business.objects.filter(pk=self.job.pk).update(name="Повар на кухню")
        self.client.get(f"/b/{self.job.id}/og.jpg?lang=uk")
        self.assertEqual(len(list((og.Path(MEDIA) / "og").glob(f"b{self.job.id}-uk-*.jpg"))), 1)
        self.assertEqual(self.client.get("/og.jpg?lang=en")["Content-Type"], "image/jpeg")
        Business.objects.filter(pk=self.job.pk).update(status="hidden")
        self.assertEqual(self.client.get(f"/b/{self.job.id}/og.jpg").status_code, 404)

    def test_preview_meta_tags(self):
        BusinessPhoto.objects.filter(business=self.factory).delete()
        page = self.client.get(f"/b/{self.factory.id}/?lang=uk").content.decode()
        self.assertIn(
            f'<meta property="og:image" content="https://example.test/b/{self.factory.id}/og.jpg?lang=uk">', page
        )
        self.assertIn('<meta property="og:title" content="Демо: Оператор линии на завод', page)
        page = self.client.get(f"/b/{self.cafe.id}/").content.decode()
        self.assertRegex(page, r'<meta property="og:image" content="https://example\.test/media/[^"]+">')
        # у остальных страниц — визитка сайта; номер оформления в адресе заставляет соцсети скачать новую картинку
        self.assertIn(
            f'content="https://example.test/og.jpg?lang=ru&amp;v={og.SITE_VERSION}"',
            self.client.get("/rules/?lang=ru").content.decode(),
        )

    def test_site_card(self):
        from unittest import mock

        from PIL import Image

        response = self.client.get("/og.jpg?lang=uk")
        self.assertEqual((response.status_code, response["Content-Type"]), (200, "image/jpeg"))
        with Image.open(BytesIO(b"".join(response.streaming_content))) as image:
            self.assertEqual(image.size, (1200, 630))
            # визитка на фирменном синем, а не на белом
            red, green, blue = image.convert("RGB").getpixel((20, 20))
            self.assertTrue(blue > 200 and red < 80, (red, green, blue))
        # на визитке — страна, языки, надразделы и приглашение; чисел страниц и городов нет
        with mock.patch.object(og, "cached", wraps=og.cached) as cached:
            self.client.get("/og.jpg?lang=ru")
        card = cached.call_args.args[1]
        self.assertEqual(card["country"], "Венгрия")
        self.assertEqual(card["stats"], ["На украинском, русском и английском"])
        self.assertIn("Мастера", card["topics"])
        self.assertFalse(any(char.isdigit() for char in " ".join(card["stats"] + [card["cta"], card["title"]])))
        # от числа объявлений картинка не зависит — рисуется один раз
        folder = og.Path(MEDIA) / "og"
        (first,) = folder.glob("site-uk-*.jpg")
        Business.objects.filter(pk=self.job.pk).update(status="hidden")
        self.client.get("/og.jpg?lang=uk")
        self.assertEqual(list(folder.glob("site-uk-*.jpg")), [first])

    def test_site_card_draws_with_any_texts(self):
        # длинные и пустые значения не роняют рисование: без страны, без цифр, длинный заголовок без тире
        card = {
            "layout": "site",
            "brand": "Diasporain",
            "title": "Очень длинный заголовок без тире " * 4,
            "country": "",
            "stats": [],
            "topics": ["Надраздел с длинным-предлинным названием"] * 12,
            "cta": "",
            "domain": "",
        }
        self.assertTrue(og.render(card).startswith(b"\xff\xd8"))
        self.assertTrue(
            og.render({**card, "title": "Коротко", "topics": [], "country": "Венгрия · Словакия"}).startswith(
                b"\xff\xd8"
            )
        )


@override_settings(**SETTINGS)
class GoneAndLimitTest(Base):
    def test_closed_job_page_and_similar(self):
        Business.objects.filter(pk=self.factory.pk).update(status=Business.Status.CLOSED)
        response = self.client.get(f"/b/{self.factory.id}/")
        self.assertContains(response, "Вакансия закрыта: работодатель уже нашёл человека.", status_code=410)
        self.assertContains(response, "Демо: Повар в кафе", status_code=410)  # похожие: вакансии
        Business.objects.filter(pk=self.flat.pk).update(status=Business.Status.CLOSED)
        self.assertContains(self.client.get(f"/b/{self.flat.id}/"), "Жильё уже сдано или продано.", status_code=410)
        Business.objects.filter(pk=self.concert.pk).update(expires_at=timezone.now() - timedelta(hours=1))
        self.assertContains(self.client.get(f"/b/{self.concert.id}/"), "Событие уже прошло.", status_code=410)
        # правка опубликованного объявления — на повторной проверке, не «удалено навсегда»
        Business.objects.filter(pk=self.cafe.pk).update(status=Business.Status.PENDING)
        self.assertContains(self.client.get(f"/b/{self.cafe.id}/"), "скоро вернётся", status_code=404)

    @override_settings(LISTINGS_PER_DAY=2)
    def test_daily_limit_for_new_listings(self):
        self.login(self.user)
        for i in range(2):
            Business.objects.create(
                owner=self.user,
                country=self.salon.country,
                city=self.salon.city,
                category=self.salon.category,
                name=f"Объявление {i}",
            )
        response = self.client.post("/my/new/", {"name": "Третье"}, follow=True)
        self.assertContains(response, "За сутки можно добавить не больше 2 объявлений")
        self.assertFalse(Business.objects.filter(name="Третье").exists())
        # админам ограничения нет: проверка доходит до формы
        admin = TelegramUser.objects.create(telegram_id=9001, first_name="Админ")
        Business.objects.filter(owner=self.user).update(owner=admin)
        self.login(admin)
        self.assertEqual(self.client.post("/my/new/", {"name": "Третье"}).status_code, 200)


@override_settings(**SETTINGS)
class FormSendTest(Base):
    """Анкета, которую страница отправляет сама (form.js): короткий ответ вместо новой страницы."""

    AJAX = {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}

    def data(self, **extra):
        from catalog.models import City

        fields = {
            "name": "Магазин Тест",
            **category_post("barbers"),
            "city": City.objects.get(slug="budapest").id,
            "address": "Király utca 10",
            "latitude": "47.4990",
            "longitude": "19.0600",
            "location_ok": "on",
            "phone": "+36 30 111 2233",
            "telegram": "",
            "instagram": "",
            "website": "",
            "languages": ["ru", "uk"],
            "hours": "Пн–Сб 10–20",
            "description": "Продукты из дома, говорим по-русски и по-украински.",
            "no_language_note": "",
            "consent": "on",
        }
        fields.update(extra)
        return fields

    def test_page_gets_short_answer_instead_of_new_page(self):
        self.login(self.user)
        photo = SimpleUploadedFile("shop.jpg", jpeg(), content_type="image/jpeg")
        response = self.client.post(
            "/my/new/?kind=business", {**self.data(), "photos": [photo], "submit_id": "one"}, **self.AJAX
        )
        self.assertEqual(response.json(), {"ok": True, "redirect": "/my/"})
        shop = Business.objects.get(name="Магазин Тест")
        self.assertEqual(shop.photos.count(), 1)
        self.assertContains(self.client.get("/my/"), "Магазин Тест")

    def test_remarks_come_as_list_and_nothing_is_saved(self):
        self.login(self.user)
        response = self.client.post("/my/new/?kind=business&lang=ru", self.data(name="", location_ok=""), **self.AJAX)
        reply = response.json()
        self.assertFalse(reply["ok"])
        fields = {row["field"]: row for row in reply["errors"]}
        self.assertIn("name", fields)
        self.assertIn("location_ok", fields)
        self.assertTrue(fields["name"]["label"])
        self.assertEqual(fields["location_ok"]["label"], "")  # фраза и так понятна без подписи поля
        self.assertFalse(Business.objects.filter(owner=self.user).exists())
        # лишний файл — замечание ко всей анкете
        photos = [SimpleUploadedFile(f"p{i}.jpg", jpeg(), content_type="image/jpeg") for i in range(6)]
        reply = self.client.post(
            "/my/new/?kind=business&lang=ru", {**self.data(), "photos": photos}, **self.AJAX
        ).json()
        self.assertEqual([row["text"] for row in reply["errors"]], ["Максимум 5 фото."])

    def test_repeated_send_is_not_saved_twice(self):
        self.login(self.user)
        for _ in range(2):  # ответ потерялся по дороге — страница отправила ту же анкету ещё раз
            reply = self.client.post("/my/new/?kind=business", {**self.data(), "submit_id": "same"}, **self.AJAX).json()
            self.assertEqual(reply, {"ok": True, "redirect": "/my/"})
        self.assertEqual(Business.objects.filter(owner=self.user).count(), 1)
        # и без номера отправки: двойное нажатие на кнопку в обычной форме
        self.assertRedirects(self.client.post("/my/new/?kind=business", self.data()), "/my/")
        self.assertEqual(Business.objects.filter(owner=self.user).count(), 1)
        # второй филиал с тем же названием по другому адресу — это другое объявление
        self.client.post("/my/new/?kind=business", self.data(address="Váci út 1"))
        self.assertEqual(Business.objects.filter(owner=self.user).count(), 2)

    def test_edit_repeated_send_does_not_add_photos_twice(self):
        self.login(self.owner)
        before = self.salon.photos.count()
        for _ in range(2):
            photo = SimpleUploadedFile("new.jpg", jpeg(), content_type="image/jpeg")
            page = self.client.get(f"/my/{self.salon.id}/edit/")
            fields = {k: v for k, v in page.context["form"].initial.items() if v is not None}
            fields.update(location_ok="on", photos=[photo], submit_id="edit-1")
            reply = self.client.post(f"/my/{self.salon.id}/edit/", fields, **self.AJAX).json()
            self.assertTrue(reply["ok"], reply)
        self.assertEqual(self.salon.photos.count(), before + 1)

    def test_contacts_as_people_type_them(self):
        self.login(self.user)
        reply = self.client.post(
            "/my/new/?kind=business&lang=ru", self.data(phone="+36 70 123 4567, +36 30 765 4321"), **self.AJAX
        ).json()
        self.assertEqual(
            [row["text"] for row in reply["errors"]], ["Здесь помещается один номер. Второй можно написать в описании."]
        )
        reply = self.client.post(
            "/my/new/?kind=business&lang=ru",
            self.data(
                phone="06 30/123-4567 (Viber)",
                telegram="https://t.me/+AbCdEfGh123",
                instagram="https://www.instagram.com/multi.market/reels/?igsh=MTN2",
                website="facebook.com/multimarket",
            ),
            **self.AJAX,
        ).json()
        self.assertTrue(reply["ok"], reply)
        shop = Business.objects.get(name="Магазин Тест")
        self.assertEqual(
            (shop.phone, shop.telegram, shop.instagram, shop.website),
            ("06 30/123-4567", "+AbCdEfGh123", "multi.market", "https://facebook.com/multimarket"),
        )
        page = self.client.get(f"/b/{shop.id}/", HTTP_USER_AGENT=BROWSER).content.decode()
        self.assertIn('href="tel:06301234567"', page)
        self.assertIn('href="https://t.me/+AbCdEfGh123"', page)

    def test_daily_limit_answer_leads_to_cabinet(self):
        self.login(self.user)
        with override_settings(LISTINGS_PER_DAY=0):
            reply = self.client.post("/my/new/?kind=business", self.data(), **self.AJAX).json()
            self.assertEqual(reply, {"ok": False, "redirect": "/my/"})
            # и анкету заполнять не дают — сразу кабинет с объяснением
            for path in ("/my/new/", "/my/new/?kind=job"):
                response = self.client.get(path + "&lang=ru" if "?" in path else path + "?lang=ru", follow=True)
                self.assertEqual(response.request["PATH_INFO"], "/my/")
                self.assertContains(response, "За сутки можно добавить не больше 0 объявлений")
        self.assertEqual(self.client.get("/my/new/").status_code, 200)

    def test_address_without_pin_when_map_did_not_load(self):
        self.login(self.user)
        no_point = self.data(latitude="", longitude="", location_ok="")
        reply = self.client.post("/my/new/?kind=business&lang=ru", no_point, **self.AJAX).json()
        self.assertEqual(
            [row["field"] for row in reply["errors"]], ["location_ok"]
        )  # карта была — метку надо подтвердить
        reply = self.client.post("/my/new/?kind=business", {**no_point, "location_auto": "1"}, **self.AJAX).json()
        self.assertTrue(reply["ok"], reply)
        shop = Business.objects.get(name="Магазин Тест")
        self.assertEqual(
            (shop.address, shop.latitude, shop.geocoded_address), ("Király utca 10", None, "")
        )  # точку найдёт воркер

    def test_form_page_carries_limits_and_texts_for_the_page_script(self):
        self.login(self.user)
        page = self.client.get("/my/new/?kind=business&lang=ru").content.decode()
        self.assertIn('data-max-photos="5" data-max-videos="2" data-photo-mb="10" data-video-mb="20"', page)
        self.assertIn('data-send-retry="Связь прервалась, пробуем ещё раз…"', page)
        self.assertIn("data-send-errors hidden", page)
        self.assertIn("data-send-status", page)


@override_settings(**SETTINGS, PREMODERATION=False)
class NoReviewTest(FormSendTest):
    """Проверка до публикации выключена: объявление с сайта появляется сразу, карточка админам всё равно уходит."""

    def test_new_listing_is_live_at_once(self):
        self.login(self.user)
        page = self.client.get("/my/new/?kind=business&lang=ru").content.decode()
        self.assertIn("Сохранить и опубликовать", page)
        self.assertIn("объявление сразу появится на сайте", page)
        self.assertNotIn("отправить на проверку", page)

        response = self.client.post("/my/new/?kind=business&lang=ru", self.data(), follow=True)
        self.assertContains(response, "Объявление опубликовано.")
        shop = Business.objects.get(name="Магазин Тест")
        self.assertEqual(shop.status, "approved")
        self.assertIsNotNone(shop.approved_at)
        self.assertFalse(shop.admin_notified)  # карточку админам отправит воркер
        self.assertFalse(shop.owner_notified)  # и владельцу бот напишет «опубликовано»
        self.client.logout()
        self.assertContains(self.client.get(f"/b/{shop.id}/", HTTP_USER_AGENT=BROWSER), "Магазин Тест")
        self.assertContains(self.client.get("/c/barbers/budapest/?lang=ru"), "Магазин Тест")

    def test_edit_stays_live(self):
        self.login(self.owner)
        self.assertEqual(self.salon.status, "approved")
        page = self.client.get(f"/my/{self.salon.id}/edit/")
        fields = {k: v for k, v in page.context["form"].initial.items() if v is not None}
        fields.update(location_ok="on", hours="Пн–Нд 9–21")
        response = self.client.post(f"/my/{self.salon.id}/edit/?lang=ru", fields, follow=True)
        self.assertContains(response, "Изменения сохранены и опубликованы.")
        self.salon.refresh_from_db()
        self.assertEqual(
            (self.salon.status, self.salon.hours, self.salon.admin_notified), ("approved", "Пн–Нд 9–21", False)
        )

    def test_rejected_listing_goes_to_review_after_edit(self):
        Business.objects.filter(pk=self.salon.pk).update(status="rejected", reject_reason="Нет контактов")
        self.login(self.owner)
        page = self.client.get(f"/my/{self.salon.id}/edit/?lang=ru")
        self.assertContains(page, "Сохранить и отправить на проверку")
        fields = {k: v for k, v in page.context["form"].initial.items() if v is not None}
        fields.update(location_ok="on")
        response = self.client.post(f"/my/{self.salon.id}/edit/?lang=ru", fields, follow=True)
        self.assertContains(response, "Изменения сохранены и отправлены на проверку.")
        self.assertEqual(Business.objects.get(pk=self.salon.pk).status, "pending")

    @override_settings(PREMODERATION=True)
    def test_with_review_listing_waits(self):
        self.login(self.user)
        self.assertContains(self.client.get("/my/new/?kind=business&lang=ru"), "Сохранить и отправить на проверку")
        response = self.client.post("/my/new/?kind=business&lang=ru", self.data(), follow=True)
        self.assertContains(response, "Объявление отправлено на проверку.")
        shop = Business.objects.get(name="Магазин Тест")
        self.assertEqual((shop.status, shop.approved_at, shop.admin_notified), ("pending", None, False))


@override_settings(**SETTINGS)
class SearchEnginesTest(Base):
    def head(self, path, **extra):
        return self.client.get(path, **extra).content.decode()

    def test_language_versions_and_canonical(self):
        page = self.head("/c/hairdressers/")
        self.assertIn('<link rel="canonical" href="https://example.test/c/hairdressers/">', page)
        for code in ("uk", "ru", "en"):
            self.assertIn(f'hreflang="{code}" href="https://example.test/c/hairdressers/?lang={code}"', page)
        self.assertIn('hreflang="x-default" href="https://example.test/c/hairdressers/"', page)
        self.assertNotIn('name="robots"', page)
        page = self.head("/c/hairdressers/?lang=uk&page=2")
        self.assertIn('<link rel="canonical" href="https://example.test/c/hairdressers/?lang=uk&amp;page=2">', page)
        # отфильтрованные и пустые страницы поисковикам не нужны
        self.assertIn('name="robots" content="noindex', self.head("/c/hairdressers/?verified=1"))
        self.assertIn('name="robots" content="noindex', self.head("/c/clothes/"))
        self.assertIn('name="robots" content="noindex', self.head("/my/", follow=True))

    def test_section_in_city_has_its_own_address(self):
        page = self.head("/c/hairdressers/budapest/")
        self.assertIn("<title>Парикмахеры · Будапешт — Diasporain</title>", page)
        self.assertIn('page-title__place">· Будапешт', page)
        self.assertIn('content="Парикмахеры · Будапешт — объявлений: 1.', page)
        # выбор города в шапке ведёт сразу на адрес раздела в городе
        self.assertIn('href="/c/hairdressers/debrecen/"', page)
        self.assertIn('href="/c/hairdressers/?city=all"', page)
        # раздел в городе запоминает город: в каталоге ссылки сразу с городом, раздел без города ведёт в него
        page = self.head("/")
        self.assertIn('href="/c/hairdressers/budapest/"', page)
        self.assertIn('href="/g/jobs/budapest/"', page)
        self.assertRedirects(self.client.get("/g/housing/"), "/g/housing/budapest/", fetch_redirect_response=False)
        # ссылки на этот раздел по городам, где есть объявления
        page = self.head("/g/housing/?city=all", follow=True)
        self.assertIn('href="/g/housing/budapest/"', page)
        self.assertIn('href="/g/housing/debrecen/"', page)

    def test_listing_markup(self):
        data = self.ld(f"/b/{self.job.id}/")
        job = next(item for item in data["@graph"] if item["@type"] == "JobPosting")
        self.assertEqual(job["title"], "Демо: Повар в кафе")
        self.assertEqual(
            job["baseSalary"]["value"],
            {"@type": "QuantitativeValue", "unitText": "MONTH", "minValue": 400000, "maxValue": 480000},
        )
        self.assertEqual(job["jobLocation"]["address"]["addressCountry"], "HU")
        self.assertEqual(job["employmentType"], "FULL_TIME")
        self.assertIn("validThrough", job)
        crumbs = next(item for item in data["@graph"] if item["@type"] == "BreadcrumbList")
        self.assertEqual(crumbs["itemListElement"][-1]["name"], "Демо: Повар в кафе")
        self.assertEqual(crumbs["itemListElement"][1]["item"], "https://example.test/g/jobs/budapest/")

        event = next(i for i in self.ld(f"/b/{self.concert.id}/")["@graph"] if i["@type"] == "Event")
        self.assertTrue(event["startDate"].startswith(str(timezone.localtime(self.concert.starts_at).date())))
        business = next(i for i in self.ld(f"/b/{self.cafe.id}/")["@graph"] if i["@type"] == "LocalBusiness")
        self.assertEqual(business["aggregateRating"]["reviewCount"], self.cafe.rating_count)
        self.assertEqual(self.ld("/")["@type"], "WebSite")

    def test_markup_cannot_close_the_script_tag(self):
        Business.objects.filter(pk=self.job.pk).update(name="</script><script>alert(1)</script>")
        page = self.head(f"/b/{self.job.id}/")
        block = re.search(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', page, re.S).group(1)
        self.assertNotIn("<", block)
        self.assertIn("\\u003c/script\\u003e", block)

    def ld(self, path):
        page = self.head(path)
        return json.loads(re.search(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', page, re.S).group(1))

    def test_sitemap(self):
        xml = self.head("/sitemap.xml")
        self.assertIn('xmlns:xhtml="http://www.w3.org/1999/xhtml"', xml)
        self.assertIn("<loc>https://example.test/c/hairdressers/budapest/?lang=uk</loc>", xml)
        self.assertIn("<loc>https://example.test/g/jobs/gyor/?lang=en</loc>", xml)
        self.assertIn(f"<loc>https://example.test/b/{self.job.id}/?lang=ru</loc>", xml)
        self.assertIn('hreflang="x-default" href="https://example.test/offers/"', xml)
        self.assertNotIn("/c/hairdressers/debrecen/", xml)  # в разделе нет объявлений этого города
        # пустые разделы закрыты от поисковиков, в карте сайта им делать нечего
        self.assertIn("<loc>https://example.test/c/hairdressers/?lang=ru</loc>", xml)
        self.assertNotIn("/c/barbers/", xml)
        Business.objects.filter(category__group__slug="places").delete()
        Business.objects.filter(category__parent__group__slug="places").delete()
        self.assertNotIn("/g/places/", self.head("/sitemap.xml"))

    def test_empty_city_leads_to_other_cities(self):
        # в Дьёре жилья нет, а в стране есть: вместо тупика — выход во все города
        response = self.client.get("/g/housing/gyor/?lang=ru")
        self.assertEqual(response.context["items"], [])
        self.assertContains(response, "здесь пока пусто. В других городах объявлений: 2.")
        self.assertContains(response, 'href="/g/housing/?city=all">Показать все города</a>')
        # «Все города» со страницы города забывают запомненный город — посетителя не возвращает обратно
        self.assertContains(self.client.get("/g/housing/budapest/"), 'href="/g/housing/?city=all"')
        response = self.client.get("/g/housing/?city=all", follow=True)
        self.assertEqual(response.request["PATH_INFO"], "/g/housing/")
        self.assertEqual(len(response.context["items"]), 2)
        self.assertEqual(self.client.get("/g/housing/").status_code, 200)
        self.assertContains(response, 'chip chip--small is-active" href="/g/housing/"')

    def test_empty_section_text_fits_the_kind(self):
        used = set(Business.objects.values_list("category_id", flat=True))
        used |= set(Business.objects.values_list("category__parent_id", flat=True))
        empty_job = Category.objects.filter(group__kind="job", is_active=True).exclude(id__in=used).first()
        response = self.client.get(f"/c/{empty_job.slug}/?lang=ru")
        self.assertContains(response, "Вакансий здесь пока нет.")
        self.assertNotContains(response, "Знаете хорошего мастера")
        self.assertNotContains(response, "Показать все города")
        # кнопка ведёт в анкету вакансии; пустому разделу фильтры и «Найдено: 0» не нужны
        self.assertContains(response, 'href="/my/new/?kind=job">Добавить бесплатно</a>')
        self.assertNotContains(response, 'class="filters"')
        self.assertNotContains(response, "Найдено: 0")
        # фильтр ничего не нашёл — строка фильтров остаётся, иначе его не сбросить
        response = self.client.get(f"/c/{empty_job.slug}/?lang=ru&nolang=1")
        self.assertContains(response, 'class="filters"')
        self.assertContains(response, "Найдено: 0")

    def test_empty_business_section_invites_to_be_first(self):
        used = set(Business.objects.values_list("category_id", flat=True))
        used |= set(Business.objects.values_list("category__parent_id", flat=True))
        empty = (
            Category.objects.filter(group__kind="business", is_active=True, parent__isnull=True)
            .exclude(id__in=used)
            .first()
        )
        response = self.client.get(f"/c/{empty.slug}/?lang=ru")
        self.assertContains(response, "Добавьте свою страницу первым — это бесплатно.")
        self.assertContains(response, 'href="/my/new/?kind=business">Добавить бесплатно</a>')
        self.assertNotContains(response, "Найдено: 0")
        # поиск без результатов — прежний текст, счётчик и общая кнопка
        response = self.client.get("/search/?q=zzzzzz&lang=ru")
        self.assertContains(response, "Знаете хорошего мастера? Расскажите ему")
        self.assertNotContains(response, "Добавьте свою страницу первым")
        self.assertContains(response, "Найдено: 0")
        self.assertContains(response, 'href="/my/new/">Добавить бесплатно</a>')

    def test_listing_description_is_one_line(self):
        Business.objects.filter(pk=self.salon.pk).update(description_uk="Перший рядок.\n\nДругий рядок опису салону.")
        page = self.head(f"/b/{self.salon.id}/?lang=uk")
        self.assertIn('<meta name="description" content="Перший рядок. Другий рядок опису салону.">', page)


@override_settings(**SETTINGS)
class FiltersTest(Base):
    def names(self, path):
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200, path)
        return [it["name"] for it in response.context["items"]]

    def test_job_filters_and_sorting(self):
        everything = self.names("/g/jobs/")
        self.assertEqual(set(everything), {"Демо: Повар в кафе", "Демо: Оператор линии на завод"})
        self.assertEqual(self.names("/g/jobs/?salary=450000"), ["Демо: Повар в кафе"])  # 400–480 тыс.
        self.assertEqual(self.names("/g/jobs/?housing=1"), ["Демо: Оператор линии на завод"])
        self.assertEqual(set(self.names("/g/jobs/?nolang=1")), set(everything))
        self.assertEqual(self.names("/g/jobs/?sort=salary"), ["Демо: Повар в кафе", "Демо: Оператор линии на завод"])
        # неожиданное значение в поле анкеты (поправили руками в админке) не роняет страницу
        Business.objects.filter(pk=self.job.pk).update(details={"salary_from": "договорная", "salary_to": None})
        self.assertEqual(self.names("/g/jobs/?salary=100000"), ["Демо: Оператор линии на завод"])
        self.assertEqual(self.names("/g/jobs/?sort=salary")[0], "Демо: Оператор линии на завод")
        self.assertEqual(len(self.names("/g/jobs/?salary=abc")), 2)

    def test_housing_filters(self):
        self.assertEqual(self.names("/g/housing/?price=100000"), ["Демо: Комната для студента"])
        self.assertEqual(self.names("/g/housing/?rooms=2"), ["Демо: Квартира, 2 комнаты, VII район"])
        self.assertEqual(self.names("/g/housing/?kids=1"), ["Демо: Квартира, 2 комнаты, VII район"])
        self.assertEqual(self.names("/g/housing/?pets=1"), [])
        self.assertEqual(
            self.names("/g/housing/?sort=cheap"), ["Демо: Комната для студента", "Демо: Квартира, 2 комнаты, VII район"]
        )
        self.assertEqual(self.names("/g/housing/?sort=expensive")[0], "Демо: Квартира, 2 комнаты, VII район")

    def test_event_filters(self):
        # событие сегодня и ещё не началось — в какое бы время суток ни шли тесты (раньше стояло 23:00,
        # и после 23:00 тест падал)
        now = timezone.localtime()
        today = min(now + timedelta(minutes=5), now.replace(hour=23, minute=59, second=59, microsecond=0))
        Business.objects.filter(pk=self.concert.pk).update(starts_at=today, expires_at=today + timedelta(days=1))
        self.assertEqual(self.names("/g/events/?when=today"), ["Демо: Вечер живой музыки"])
        self.assertEqual(self.names("/g/events/?free=1"), ["Демо: Разговорный клуб по четвергам"])
        self.assertIn("Демо: Вечер живой музыки", self.names("/g/events/?when=week"))
        page = self.client.get("/g/events/").content.decode()
        self.assertIn('name="when"', page)
        self.assertNotIn('name="salary"', page)

    def test_filters_paginate_and_page_reset(self):
        for i in range(25):
            business = Business(
                country=self.job.country,
                city=self.job.city,
                category=self.job.category,
                name=f"Вакансия {i:02d}",
                details={"salary_from": 300000 + i * 1000, "salary_currency": "HUF", "salary_period": "month"},
            )
            business.approve()
            business.save()
        first = self.client.get("/g/jobs/?sort=salary")
        self.assertEqual(len(first.context["items"]), 20)
        self.assertContains(first, "?sort=salary&amp;page=2")
        second = self.client.get("/g/jobs/?sort=salary&page=2")
        self.assertEqual(len(second.context["items"]), 7)

    def test_search_without_results_is_logged(self):
        self.client.get("/search/", {"q": "Ветеринар"})
        self.client.get("/search/", {"q": "ветеринар  "})
        self.client.get("/search/", {"q": "суші"})  # нашлось — не записываем
        miss = SearchMiss.objects.get()
        self.assertEqual((miss.query, miss.count, miss.source), ("ветеринар", 2, "site"))
        companion.inline_search("сантехник дебрецен", "ru")
        self.assertTrue(SearchMiss.objects.filter(source="bot", query="сантехник дебрецен").exists())

    def test_map_groups_points(self):
        self.assertContains(self.client.get("/map/"), "leaflet.markercluster@1.5.3")


@override_settings(**SETTINGS)
class VisitorAndOwnerTest(Base):
    def test_save_listing(self):
        self.assertContains(self.client.get(f"/b/{self.cafe.id}/"), f'href="/login/?next=/b/{self.cafe.id}/"')
        self.login(self.user)
        response = self.client.post(f"/b/{self.cafe.id}/save/", follow=True)
        self.assertContains(response, "★ Сохранено")
        self.assertEqual(SavedListing.objects.filter(user=self.user).count(), 1)
        self.assertContains(self.client.get("/saved/"), "Демо: Кафе «Варенична»")
        self.assertContains(self.client.get("/my/"), "Демо: Кафе «Варенична»")  # блок «Сохранённые» в кабинете
        Business.objects.filter(pk=self.cafe.pk).update(status="hidden")
        self.assertNotContains(self.client.get("/saved/"), "Демо: Кафе «Варенична»")
        Business.objects.filter(pk=self.cafe.pk).update(status="approved")
        self.client.post(f"/b/{self.cafe.id}/save/")  # второе нажатие убирает
        self.assertFalse(SavedListing.objects.filter(user=self.user).exists())

    def test_owner_statistics(self):
        for _ in range(3):
            self.client.get(f"/b/{self.salon.id}/", HTTP_USER_AGENT=BROWSER)
        self.client.post(f"/b/{self.salon.id}/contact/", HTTP_USER_AGENT=BROWSER)
        DailyStat.objects.create(
            business=self.salon, day=timezone.localdate() - timedelta(days=20), views=7, contacts=2
        )
        self.login(self.owner)
        cabinet = self.client.get("/my/").content.decode()
        self.assertIn("За 30 дней просмотров: 10 · открыли контакты: 3", cabinet)
        response = self.client.get(f"/my/{self.salon.id}/stats/")
        rows = response.context["rows"]
        self.assertEqual(len(rows), 12)
        self.assertEqual((rows[0]["views"], rows[0]["contacts"]), (3, 1))  # эта неделя — первая
        self.assertEqual((response.context["total_views"], response.context["total_contacts"]), (10, 3))
        self.login(self.user)
        self.assertEqual(self.client.get(f"/my/{self.salon.id}/stats/").status_code, 404)

    def test_owner_reply_to_review(self):
        review = Review.objects.create(business=self.salon, author=self.user, rating=4, text="Хорошо")
        url = f"/b/{self.salon.id}/reviews/{review.id}/reply/"
        self.login(self.user)
        self.assertEqual(self.client.post(url, {"reply": "Чужой ответ"}).status_code, 404)
        self.login(self.owner)
        self.assertContains(self.client.get(f"/b/{self.salon.id}/"), 'class="reply-form"')
        self.client.post(url, {"reply": "  Спасибо,   ждём снова!\n\nОксана "})
        review.refresh_from_db()
        self.assertEqual((review.reply, review.reply_notified), ("Спасибо, ждём снова!\n\nОксана", False))
        self.assertContains(self.client.get(f"/b/{self.salon.id}/"), "Ответ владельца")
        found = companion.pending_reply_notifications()
        self.assertEqual([(n["chat_id"], n["name"]) for n in found], [(6101, self.salon.name)])
        self.client.post(url, {"reply": ""})
        review.refresh_from_db()
        self.assertEqual((review.reply, review.reply_notified), ("", True))

    def test_close_and_reopen(self):
        Business.objects.filter(pk=self.job.pk).update(owner=self.owner)
        self.login(self.owner)
        self.assertContains(self.client.get("/my/"), "Вакансия закрыта")
        response = self.client.post(f"/my/{self.job.id}/close/", follow=True)
        self.assertContains(response, "Вакансия закрыта. Посетители по старой ссылке")
        self.assertEqual(Business.objects.get(pk=self.job.pk).status, "closed")
        self.assertNotContains(self.client.get("/g/jobs/"), "Демо: Повар в кафе")
        self.assertContains(self.client.get("/my/"), "Открыть снова")
        self.client.post(f"/my/{self.job.id}/close/", {"action": "reopen"})
        job = Business.objects.get(pk=self.job.pk)
        self.assertEqual(job.status, "approved")
        self.assertGreater(job.expires_at, timezone.now() + timedelta(days=29))
        # у заведений и событий такой кнопки нет
        self.client.post(f"/my/{self.salon.id}/close/")
        self.assertEqual(Business.objects.get(pk=self.salon.pk).status, "approved")

    def test_partner_offers_page(self):
        response = self.client.get("/offers/")
        self.assertContains(response, "Предложения партнёров")
        self.assertContains(response, "−10% на первый заказ")
        self.assertNotContains(response, "Демо: Перукарня «Оксана»")
        self.assertContains(self.client.get("/"), 'href="/offers/"')

    def test_requests_from_for_business_page(self):
        self.assertContains(self.client.get("/for-business/"), "/login/?next=%2Ffor-business%2F%23request")
        self.login(self.owner)
        page = self.client.get("/for-business/")
        self.assertContains(page, f'<option value="{self.salon.id}">')
        self.client.post("/for-business/request/", {"kind": "partner", "business": str(self.salon.id)})
        self.client.post("/for-business/request/", {"kind": "ad", "business": ""})  # реклама — без объявления
        response = self.client.post("/for-business/request/", {"kind": "verified", "business": ""}, follow=True)
        self.assertContains(response, "выберите своё объявление")
        self.assertEqual(
            sorted(PromoRequest.objects.values_list("kind", "business_id")),
            [("ad", None), ("partner", self.salon.id)],
        )
        self.assertEqual([r["name"] for r in companion.pending_promo_requests()], [self.salon.name, ""])

    def test_rules_page(self):
        self.assertContains(self.client.get("/rules/"), "Что не принимаем")
        self.assertContains(self.client.get("/rules/?lang=uk"), "Що не приймаємо")
        self.assertContains(self.client.get("/rules/?lang=en"), "What we don't accept")


@override_settings(**SETTINGS)
class AdminAndWorkerTest(Base):
    def test_fourth_partner_warning(self):
        from django.contrib.messages.storage.fallback import FallbackStorage

        from catalog.admin import BusinessAdmin

        for i in range(3):  # три партнёра в той же категории того же города
            Business.objects.create(
                country=self.salon.country,
                city=self.salon.city,
                category=self.salon.category,
                name=f"Салон {i}",
                is_partner=True,
                partner_offer="-10%",
                status="approved",
            )
        request = RequestFactory().post("/")
        request.session = self.client.session
        request._messages = FallbackStorage(request)
        admin_view = BusinessAdmin(Business, None)
        self.salon.is_partner, self.salon.partner_offer = True, "-5%"
        admin_view._warn_partner_limit(request, self.salon)
        texts = [str(m) for m in request._messages]
        self.assertEqual(len(texts), 1)
        self.assertIn("теперь 4 партнёра", texts[0])

    def test_verified_badge_anniversary(self):
        from bot import worker

        Business.objects.filter(pk=self.salon.pk).update(
            is_verified=True, admin_review="Проверили", verified_at=timezone.localdate() - timedelta(days=355)
        )
        Business.objects.filter(pk=self.cafe.pk).update(verified_at=timezone.localdate() - timedelta(days=30))
        found = companion.verified_ending()
        self.assertEqual([(i["id"], i["owner_chat"]) for i in found], [(self.salon.id, 6102)])

        class Bot:
            def __init__(self):
                self.sent = []

            async def send_message(self, chat_id, text, reply_markup=None, **kwargs):
                self.sent.append((chat_id, text))

        bot = Bot()
        async_to_sync(worker.remind_verified)(bot)
        self.assertEqual([chat for chat, _ in bot.sent], [6102, 9001])
        self.assertIn("Знак «Перевірено»", bot.sent[0][1])  # владельцу — на его языке
        self.assertEqual(companion.verified_ending(), [])
        # после повторной проверки (новая дата) напомним через год снова
        Business.objects.filter(pk=self.salon.pk).update(verified_at=timezone.localdate() - timedelta(days=360))
        self.assertEqual(len(companion.verified_ending()), 1)


@override_settings(**SETTINGS)
class SecurityPolicyTest(Base):
    def test_strict_policy_with_nonce(self):
        response = self.client.get(f"/b/{self.cafe.id}/")
        policy = response["Content-Security-Policy"]
        nonce = re.search(r"'nonce-([^']+)'", policy).group(1)
        self.assertIn("script-src 'self' 'nonce-", policy)
        self.assertNotIn("'unsafe-inline'", policy.split("script-src")[1].split(";")[0])
        self.assertIn("frame-ancestors 'none'", policy)
        scripts = re.findall(r"<script(?![^>]*\bsrc=)([^>]*)>", response.content.decode())
        executable = [attrs for attrs in scripts if "application/json" not in attrs]
        self.assertTrue(executable)
        for attrs in executable:
            self.assertIn(f'nonce="{nonce}"', attrs)
        # встроенных обработчиков событий (onclick=…) на страницах нет — они бы не сработали
        for path in ("/", "/map/", "/c/hairdressers/", f"/b/{self.cafe.id}/", "/login/", "/for-business/", "/rules/"):
            page = self.client.get(path, follow=True).content.decode()
            self.assertIsNone(re.search(r"\son[a-z]+=", page), path)

    def test_telegram_page_may_be_framed_by_telegram(self):
        policy = self.client.get("/app/")["Content-Security-Policy"]
        self.assertIn("frame-ancestors https://web.telegram.org https://*.telegram.org", policy)
        self.assertIn("script-src 'self' 'nonce-", policy)


@override_settings(**SETTINGS, PREMODERATION=False)
class CategoryChoiceTest(Base):
    """Категория в два шага: раздел и до трёх подразделов (решение 26.11.2026)."""

    AJAX = FormSendTest.AJAX
    data = FormSendTest.data

    def cat(self, slug):
        return Category.objects.get(slug=slug)

    def post(self, **extra):
        return self.client.post("/my/new/?kind=business", self.data(name="Студия Бровь", **extra), **self.AJAX).json()

    def test_master_in_several_subsections(self):
        self.login(self.user)
        beauty, nails, brows = self.cat("beauty"), self.cat("nails"), self.cat("brows-lashes")
        reply = self.post(section=beauty.id, subcats=[brows.id, nails.id])
        self.assertTrue(reply["ok"], reply)
        studio = Business.objects.get(name="Студия Бровь")
        # основной — первый по порядку каталога, остальные — дополнительные
        self.assertEqual(studio.category_id, nails.id)
        self.assertEqual(list(studio.extra_categories.values_list("slug", flat=True)), ["brows-lashes"])
        self.assertContains(self.client.get("/c/brows-lashes/"), "Студия Бровь")
        self.assertContains(self.client.get("/c/nails/"), "Студия Бровь")
        page = self.client.get(f"/b/{studio.id}/")
        self.assertContains(page, "Маникюр и педикюр, Брови и ресницы")
        # в меню каталога «Брови» появились, а раздел считает объявление один раз
        sections = {s["slug"]: s for g in self.client.get("/").context["catalog_menu"].groups for s in g["sections"]}
        subs = {c["slug"]: c["count"] for c in sections["beauty"]["subs"]}
        self.assertEqual(subs["brows-lashes"], 1)
        before = Business.objects.filter(status="approved").filter(category__parent=beauty).count()
        self.assertEqual(sections["beauty"]["count"], before)
        # находится и по названию дополнительного подраздела
        self.assertContains(self.client.get("/search/", {"q": "ресниц"}), "Студия Бровь")
        # и попадает в карту сайта
        self.assertContains(self.client.get("/sitemap.xml"), "/c/brows-lashes/")

    def test_limits_other_and_wrong_section(self):
        self.login(self.user)
        beauty = self.cat("beauty")
        four = [self.cat(s).id for s in ("nails", "brows-lashes", "makeup", "massage")]
        reply = self.post(section=beauty.id, subcats=four)
        self.assertIn("не больше 3 подразделов, сейчас 4", reply["errors"][0]["text"])
        reply = self.post(section=beauty.id, subcats=[])
        self.assertEqual(reply["errors"][0]["field"], "subcats")
        # отметка в другом разделе (передумали) не считается
        reply = self.post(section=beauty.id, subcats=[self.cat("plumbers").id])
        self.assertEqual(reply["errors"][0]["field"], "subcats")
        self.assertFalse(Business.objects.filter(name="Студия Бровь").exists())
        # «Другое» — объявление стоит в самом разделе
        reply = self.post(section=beauty.id, subcats=[beauty.id])
        self.assertTrue(reply["ok"], reply)
        self.assertEqual(Business.objects.get(name="Студия Бровь").category_id, beauty.id)

    def test_section_without_subsections_and_job_kind(self):
        self.login(self.user)
        other_jobs = self.cat("jobs-other")
        data = {**self.data(name="Помощник на склад", section=other_jobs.id), "employer": "Kft"}
        data.pop("subcats")
        for name in ("languages", "no_language_note"):
            data.pop(name)
        reply = self.client.post("/my/new/?kind=job", data, **self.AJAX).json()
        self.assertTrue(reply["ok"], reply)
        self.assertEqual(Business.objects.get(name="Помощник на склад").category_id, other_jobs.id)
        # раздел заведений в анкете вакансии не принимается
        data["section"] = self.cat("beauty").id
        reply = self.client.post("/my/new/?kind=job", {**data, "name": "Ещё"}, **self.AJAX).json()
        self.assertEqual(reply["errors"][0]["field"], "section")

    def test_edit_keeps_main_and_shows_ticks(self):
        self.login(self.user)
        beauty, hair, coloring = self.cat("beauty"), self.cat("hairdressers"), self.cat("hair-coloring")
        treatment = self.cat("hair-treatment")
        self.assertTrue(self.post(section=beauty.id, subcats=[coloring.id, treatment.id])["ok"])
        studio = Business.objects.get(name="Студия Бровь")
        self.assertEqual(studio.category_id, coloring.id)
        page = self.client.get(f"/my/{studio.id}/edit/")
        self.assertContains(page, f'value="{coloring.id}" checked')
        self.assertContains(page, f'value="{treatment.id}" checked')
        # при правке основной подраздел остаётся основным, даже если выше по списку отметили ещё один
        data = self.data(name="Студия Бровь", section=beauty.id, subcats=[hair.id, coloring.id, treatment.id])
        data.pop("consent")
        reply = self.client.post(f"/my/{studio.id}/edit/", data, **self.AJAX).json()
        self.assertTrue(reply["ok"], reply)
        studio.refresh_from_db()
        self.assertEqual(studio.category_id, coloring.id)
        self.assertEqual(
            set(studio.extra_categories.values_list("slug", flat=True)), {"hairdressers", "hair-treatment"}
        )

    def test_subscribers_of_extra_subsection(self):
        from catalog import companion
        from catalog.models import Subscription

        brows = self.cat("brows-lashes")
        fan = TelegramUser.objects.create(telegram_id=6201, first_name="Аня", language="ru")
        Subscription.objects.create(user=fan, country=self.salon.country, category=brows)
        self.login(self.user)
        self.assertTrue(self.post(section=self.cat("beauty").id, subcats=[self.cat("nails").id, brows.id])["ok"])
        studio = Business.objects.get(name="Студия Бровь")
        self.assertIn(fan.id, [entry["user"].id for entry in companion._subscribers(studio)])


@override_settings(**SETTINGS)
class PlacesImportTest(TestCase):
    """Туристические места из catalog/places_hu.py: команда import_places при деплое."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_hu", verbosity=0)

    def run_import(self, *args, fail=False):
        from unittest import mock

        from catalog.management.commands import import_places as command

        calls = []

        def fake_download(url):
            calls.append(url)
            if fail:
                raise OSError("нет сети")
            return jpeg(800, 500, gps=False)

        with mock.patch.object(command, "download", fake_download), mock.patch.object(command, "PAUSE", 0):
            call_command("import_places", *args, stdout=BytesIO_text(), stderr=BytesIO_text())
        return calls

    def places(self):
        return Business.objects.filter(details__has_key="place_key")

    def test_data_is_consistent(self):
        from catalog.places_hu import NEW_CITIES, PLACES
        from catalog.seed_data import CATALOG, CITIES_HU

        keys = [p.key for p in PLACES]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(len(PLACES), 62)  # 65 «Оставить» без трёх закрытых купален
        from catalog.places_hu import ALIASES

        self.assertEqual(set(ALIASES), set(keys))
        self.assertFalse({"gellert-bath", "kiraly", "rac"} & set(keys))
        place_group = next(g for g in CATALOG if g[0] == "places")
        sections = {child: section for section, _, _, children in place_group[-1] for child, _ in children}
        cities = {c[0] for c in CITIES_HU} | set(NEW_CITIES)
        for place in PLACES:
            with self.subTest(place.key):
                self.assertIn(place.category, sections)
                for extra in place.extra:
                    self.assertEqual(sections[extra], sections[place.category])
                self.assertIn(place.city, cities)
                self.assertTrue(45.7 < place.lat < 48.6 and 16.1 < place.lng < 22.9)
                self.assertTrue(place.uk and place.ru and place.en and place.address)
                self.assertLessEqual(len(place.name), 150)
                name, author, license_name = place.photo
                self.assertTrue(name and author and license_name)

    def test_every_place_has_names_in_russian_and_english(self):
        from catalog.places_hu import NAMES, PLACES

        self.assertEqual(set(NAMES), {place.key for place in PLACES})
        for place in PLACES:
            russian, english = NAMES[place.key]
            with self.subTest(place.key):
                self.assertTrue(russian and english)
                self.assertLessEqual(max(len(russian), len(english)), 150)
                self.assertNotRegex(english, "[а-яА-ЯёЁіїєґІЇЄҐ]")  # английское название — без кириллицы
                self.assertNotRegex(russian, "[іїєґІЇЄҐ]")  # русское — без украинских букв

    def test_places_are_named_from_the_list_in_three_languages(self):
        self.run_import("--no-photos")
        bastion = self.places().get(details__place_key="fishermens")
        self.assertEqual(
            (bastion.name_uk, bastion.name_ru, bastion.name_en),
            (
                "Рибальський бастіон (Halászbástya)",
                "Рыбацкий бастион (Halászbástya)",
                "Fisherman's Bastion (Halászbástya)",
            ),
        )
        self.assertFalse(self.places().filter(name_en="").exists())
        self.assertFalse(self.places().filter(name_ru="").exists())
        self.assertContains(
            self.client.get(f"/b/{bastion.id}/?lang=en"), "<h1>Fisherman&#x27;s Bastion (Halászbástya)</h1>"
        )
        self.assertContains(self.client.get(f"/b/{bastion.id}/?lang=ru"), "<h1>Рыбацкий бастион (Halászbástya)</h1>")

    def test_list_names_fill_gaps_and_replace_other_names_only_when_the_list_changes(self):
        from catalog.models import BotState

        self.run_import("--no-photos")
        bastion = self.places().get(details__place_key="fishermens")
        # пустое поле заполняется при каждом запуске; исправленное админом остаётся
        Business.objects.filter(pk=bastion.pk).update(name_ru="", name_en="The Bastion")
        self.run_import("--no-photos")
        bastion.refresh_from_db()
        self.assertEqual((bastion.name_ru, bastion.name_en), ("Рыбацкий бастион (Halászbástya)", "The Bastion"))

        # список названий обновился — его названия ставятся заново
        BotState.set("places_names_version", "0")
        self.run_import("--no-photos")
        bastion.refresh_from_db()
        self.assertEqual(bastion.name_en, "Fisherman's Bastion (Halászbástya)")

        # место, переименованное в админке, команда не трогает
        Business.objects.filter(pk=bastion.pk).update(name="Бастіон", name_en="Bastion")
        BotState.set("places_names_version", "0")
        self.run_import("--no-photos")
        bastion.refresh_from_db()
        self.assertEqual((bastion.name, bastion.name_en), ("Бастіон", "Bastion"))

    def test_import_creates_quiet_listings_with_photos(self):
        from catalog.places_hu import PLACES
        from catalog.services import USER_CITY_ORDER

        calls = self.run_import()
        self.assertEqual(len(calls), len(PLACES))
        self.assertTrue(
            all("commons.wikimedia.org/wiki/Special:FilePath/" in url and "width=1280" in url for url in calls)
        )
        places = self.places()
        self.assertEqual(places.count(), len(PLACES))
        # справочник: опубликован сразу, без постов в каналы, рассылки подписчикам и перевода
        self.assertFalse(places.exclude(status=Business.Status.APPROVED).exists())
        self.assertFalse(places.filter(announced=False).exists())
        self.assertFalse(places.filter(subs_sent=False).exists())
        self.assertFalse(places.exclude(translation_status=Business.TranslationStatus.DONE).exists())
        self.assertFalse(places.filter(owner__isnull=False).exists())
        self.assertTrue(all(b.kind == "place" for b in places))

        bastion = places.get(details__place_key="fishermens")
        self.assertEqual(bastion.category.slug, "viewpoints")
        self.assertEqual(list(bastion.extra_categories.values_list("slug", flat=True)), ["architecture"])
        self.assertIn("Рыбацкий бастион", bastion.details["aliases"])
        from catalog import queries

        self.assertIn(bastion, queries.text_search(Business.objects.all(), "рыбацкий бастион"))
        self.assertIn(bastion, queries.text_search(Business.objects.all(), "Fisherman's Bastion"))
        self.assertEqual((bastion.latitude, bastion.longitude), (47.50222, 19.03472))
        photo = bastion.photos.get()
        self.assertTrue(photo.optimized and photo.thumb)
        self.assertEqual(photo.credit, "TUX / Wikimedia Commons, CC BY-SA 2.5 HU")
        self.assertTrue(photo.source_url.startswith("https://commons.wikimedia.org/wiki/File:Hal"))

        siofok = places.get(details__place_key="siofok")
        self.assertEqual(
            (siofok.city.slug, siofok.city.name_ru, siofok.city.order), ("siofok", "Шиофок", USER_CITY_ORDER)
        )
        self.assertTrue(siofok.details.get("is_free"))

    def test_second_run_adds_nothing_and_deleted_place_stays_deleted(self):
        self.run_import()
        count = self.places().count()
        self.places().get(details__place_key="budapest-eye").delete()
        calls = self.run_import()
        self.assertEqual(calls, [])
        self.assertEqual(self.places().count(), count - 1)
        self.assertFalse(self.places().filter(details__place_key="budapest-eye").exists())

    def test_photo_retried_next_time(self):
        self.run_import(fail=True)
        self.assertEqual(self.places().count(), 62)
        self.assertFalse(BusinessPhoto.objects.filter(business__in=self.places()).exists())
        self.run_import()
        self.assertEqual(BusinessPhoto.objects.filter(business__in=self.places()).count(), 62)

    def test_no_photos_flag(self):
        calls = self.run_import("--no-photos")
        self.assertEqual(calls, [])
        self.assertEqual(self.places().count(), 62)

    def test_page_and_bot_card_show_photo_credit(self):
        from bot import db
        from bot.cards import build_card_text

        self.run_import()
        terror = self.places().get(details__place_key="terror")
        page = self.client.get(f"/b/{terror.id}/?lang=ru").content.decode()
        self.assertIn('class="gallery__credit"', page)
        self.assertIn("Fred Romero / Wikimedia Commons, CC BY 2.0", page)
        self.assertIn("https://commons.wikimedia.org/wiki/File:Budapest_-_Terror_H", page)
        self.assertIn("Андраши, 60", page)
        text = build_card_text(**db.card_fields(terror, "ru"))
        self.assertIn("Фото: Fred Romero / Wikimedia Commons, CC BY 2.0", text)
        self.assertIn(
            "Вход: бесплатно", build_card_text(**db.card_fields(self.places().get(details__place_key="andrassy"), "ru"))
        )


def BytesIO_text():
    from io import StringIO

    return StringIO()
