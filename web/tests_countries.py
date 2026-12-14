"""Несколько стран: страны Европы в начальных данных, выбор страны в каталоге и в анкете, метка только в своей стране."""

import shutil
import tempfile
from unittest import mock

from django.core.management import call_command
from django.test import TestCase, override_settings

from catalog.europe import EUROPE
from catalog.models import Business, Category, City, Country, TelegramUser

MEDIA = tempfile.mkdtemp(prefix="countries_media_")

# столицы и крайние города: (код страны, широта, долгота) — рамка страны должна их принимать
POINTS = [
    ("AL", 41.33, 19.82),
    ("AD", 42.507, 1.521),
    ("AT", 48.21, 16.37),
    ("BE", 50.85, 4.35),
    ("BA", 43.86, 18.41),
    ("BG", 42.70, 23.32),
    ("BG", 43.21, 27.91),
    ("HR", 45.81, 15.98),
    ("HR", 42.65, 18.09),
    ("CY", 35.17, 33.36),
    ("CZ", 50.08, 14.44),
    ("DK", 55.68, 12.57),
    ("DK", 55.10, 14.70),
    ("EE", 59.44, 24.75),
    ("EE", 59.38, 28.19),
    ("FI", 60.17, 24.94),
    ("FI", 65.01, 25.47),
    ("FR", 48.86, 2.35),
    ("FR", 41.92, 8.74),
    ("FR", 48.39, -4.49),
    ("DE", 52.52, 13.40),
    ("DE", 54.78, 9.44),
    ("DE", 51.15, 14.99),
    ("DE", 48.14, 11.58),
    ("GR", 37.98, 23.73),
    ("GR", 35.34, 25.13),
    ("GR", 36.43, 28.22),
    ("HU", 47.50, 19.04),
    ("HU", 47.68, 16.59),
    ("IS", 64.15, -21.94),
    ("IE", 53.35, -6.26),
    ("IT", 41.90, 12.50),
    ("IT", 38.12, 13.36),
    ("IT", 45.46, 9.19),
    ("XK", 42.66, 21.17),
    ("LV", 56.95, 24.11),
    ("LI", 47.14, 9.52),
    ("LT", 54.69, 25.28),
    ("LU", 49.61, 6.13),
    ("MT", 35.90, 14.51),
    ("MD", 47.01, 28.86),
    ("MC", 43.738, 7.424),
    ("ME", 42.44, 19.26),
    ("NL", 52.37, 4.90),
    ("MK", 41.99, 21.43),
    ("NO", 59.91, 10.75),
    ("NO", 69.65, 18.96),
    ("NO", 69.73, 30.05),
    ("PL", 52.23, 21.01),
    ("PL", 54.35, 18.65),
    ("PL", 50.04, 22.00),
    ("PT", 38.72, -9.14),
    ("PT", 37.02, -7.93),
    ("RO", 44.43, 26.10),
    ("RO", 44.18, 28.63),
    ("SM", 43.936, 12.447),
    ("RS", 44.79, 20.45),
    ("SK", 48.15, 17.11),
    ("SK", 48.72, 21.26),
    ("SI", 46.06, 14.51),
    ("ES", 40.42, -3.70),
    ("ES", 39.57, 2.65),
    ("ES", 35.89, -5.32),
    ("ES", 43.36, -8.41),
    ("SE", 59.33, 18.07),
    ("SE", 67.86, 20.23),
    ("CH", 46.95, 7.45),
    ("CH", 46.20, 6.14),
    ("UA", 50.45, 30.52),
    ("UA", 48.62, 22.29),
    ("UA", 48.57, 39.31),
    ("UA", 44.95, 34.10),
    ("GB", 51.51, -0.13),
    ("GB", 60.15, -1.15),
    ("GB", 54.60, -5.93),
]


def tearDownModule():
    shutil.rmtree(MEDIA, ignore_errors=True)


class EuropeDataTest(TestCase):
    def test_list_is_consistent(self):
        codes = [row[0] for row in EUROPE]
        all_slugs = [city[0] for row in EUROPE for city in row[4]]
        self.assertEqual(len(all_slugs), len(set(all_slugs)))  # адрес /c/…/<город>/ однозначен между странами
        self.assertEqual(len(codes), len(set(codes)))
        self.assertEqual(len(codes), 43)
        self.assertFalse({"RU", "BY"} & set(codes))  # их добавляет только владелец сайта
        for code, currency, names, (south, west, north, east), cities in EUROPE:
            self.assertEqual((len(code), len(currency)), (2, 3), code)
            self.assertTrue(all(names), code)
            self.assertTrue(south < north and west < east, code)
            slugs = [city[0] for city in cities]
            self.assertEqual(len(slugs), len(set(slugs)), code)
            self.assertNotIn("other", slugs)
            for slug, uk, ru, en in cities:
                self.assertRegex(slug, r"^[a-z]+(-[a-z]+)*$")
                self.assertTrue(uk and ru and en, slug)

    def test_frames_hold_capitals_and_far_cities(self):
        call_command("seed_europe", verbosity=0)
        countries = {c.code: c for c in Country.objects.all()}
        self.assertEqual({code for code, _lat, _lng in POINTS}, set(countries))
        for code, lat, lng in POINTS:
            self.assertTrue(countries[code].contains(lat, lng), (code, lat, lng))
        # рамка — грубая проверка: соседняя столица рядом с границей проходит, далёкая — нет
        self.assertTrue(countries["HU"].contains(48.21, 16.37))  # Вена
        self.assertFalse(countries["HU"].contains(52.52, 13.40))  # Берлин
        self.assertFalse(countries["DE"].contains(47.50, 19.04))  # Будапешт
        self.assertFalse(countries["PT"].contains(40.42, -3.70))  # Мадрид
        self.assertEqual(countries["HU"].map_view()[2], 7)
        self.assertEqual(countries["DE"].map_view()[2], 6)
        self.assertGreaterEqual(countries["MC"].map_view()[2], 12)

    def test_seeding_adds_missing_and_keeps_admin_changes(self):
        call_command("seed_hu", verbosity=0)
        hungary = Country.objects.get(code="HU")
        hungarian_cities = hungary.cities.count()
        call_command("seed_europe", verbosity=0)
        self.assertEqual(Country.objects.count(), 43)
        self.assertEqual(Country.objects.filter(is_active=True).count(), 43)  # в новых странах сразу можно размещать
        hungary.refresh_from_db()
        self.assertEqual((hungary.order, hungary.cities.count()), (0, hungarian_cities))  # Венгрия первая, города те же
        germany = Country.objects.get(code="DE")
        self.assertEqual((germany.currency, germany.get_name("ru"), germany.order), ("EUR", "Германия", 10))
        self.assertEqual(germany.cities.get(slug="munich").get_name("uk"), "Мюнхен")
        self.assertEqual(germany.cities.get(slug="other").order, 999)  # «Другой город» есть в каждой стране
        self.assertFalse(Country.objects.filter(cities__isnull=True).exists())
        # повторный запуск ничего не дублирует, закрытую страну не открывает, исправленное название не возвращает
        Country.objects.filter(code="DE").update(is_active=False, name_ru="ФРГ")
        cities = City.objects.count()
        call_command("seed_europe", verbosity=0)
        germany.refresh_from_db()
        self.assertEqual((Country.objects.count(), City.objects.count()), (43, cities))
        self.assertEqual((germany.is_active, germany.name_ru), (False, "ФРГ"))


@override_settings(
    TELEGRAM_BOT_TOKEN="",
    TELEGRAM_BOT_USERNAME="test_bot",
    SITE_DEFAULT_LANG="ru",
    MEDIA_ROOT=MEDIA,
    BOT_MODE="auth",
    PREMODERATION=False,
)
class CountriesTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_hu", "--demo", verbosity=0)
        call_command("seed_europe", verbosity=0)
        cls.user = TelegramUser.objects.create(telegram_id=7001, first_name="Иван", language="ru")
        cls.germany = Country.objects.get(code="DE")
        cls.berlin = City.objects.get(country=cls.germany, slug="berlin")
        cls.hairdressers = Category.objects.get(slug="hairdressers")

    def login(self):
        session = self.client.session
        session["tg_user_id"] = self.user.id
        session.save()

    def berlin_salon(self, name="Salon Berlin"):
        business = Business(city=self.berlin, category=self.hairdressers, name=name)
        business.set_description("Стрижки и окрашивание в центре Берлина", "ru")
        business.approve()
        business.save()
        return business

    def form_data(self, **extra):
        data = {
            "name": "Берлинский барбершоп",
            "section": self.hairdressers.parent_id or self.hairdressers.id,
            "subcats": [self.hairdressers.id] if self.hairdressers.parent_id else [],
            "city": self.berlin.id,
            "address": "Friedrichstraße 100",
            "latitude": "52.5200",
            "longitude": "13.3880",
            "location_ok": "on",
            "phone": "+49 30 1112233",
            "telegram": "",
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

    # --- каталог ---

    def test_catalog_lists_only_countries_with_listings(self):
        place = self.client.get("/").context["place"]
        self.assertEqual(place.country.code, "HU")
        self.assertEqual([c["code"] for c in place.countries], ["HU"])  # 42 пустые страны в каталоге не видны
        self.assertContains(self.client.get("/?lang=ru"), "Другие страны появятся здесь")
        self.berlin_salon()
        response = self.client.get("/?lang=ru")
        self.assertEqual([c["code"] for c in response.context["place"].countries], ["HU", "DE"])  # где больше — выше
        self.assertContains(response, 'href="?country=DE&amp;city=all"')
        self.assertNotContains(response, "Другие страны появятся здесь")
        # выбранная страна видна в списке, даже если в ней пусто (например, пришли по ссылке)
        place = self.client.get("/?country=PL").context["place"]
        self.assertEqual(place.country.code, "PL")
        self.assertEqual([c["code"] for c in place.countries], ["HU", "DE", "PL"])

    def test_first_visit_opens_a_country_that_has_listings(self):
        Business.objects.filter(country__code="HU").update(status="hidden")
        self.berlin_salon()
        self.assertEqual(self.client.get("/").context["place"].country.code, "DE")
        Business.objects.all().update(status="hidden")  # пусто везде — стартовая страна
        self.assertEqual(self.client.get("/").context["place"].country.code, "HU")

    def test_city_address_from_another_country_switches_country(self):
        salon = self.berlin_salon()
        section = salon.category.parent or salon.category
        response = self.client.get(f"/c/{section.slug}/berlin/?lang=ru")  # посетитель до этого смотрел Венгрию
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Salon Berlin")
        self.assertEqual(response.context["place"].country.code, "DE")
        self.assertEqual(
            (response.cookies["site_country"].value, response.cookies["site_city"].value), ("DE", "berlin")
        )
        self.assertEqual(self.client.get("/").context["place"].country.code, "DE")  # страна запомнилась
        self.assertEqual(self.client.get(f"/c/{section.slug}/atlantis/").status_code, 404)

    def test_preview_card_names_countries_that_have_listings(self):
        from . import og

        with mock.patch.object(og, "cached", wraps=og.cached) as cached:
            self.client.get("/og.jpg?lang=ru")
        self.assertEqual(cached.call_args.args[1]["country"], "Венгрия")  # открыты 43 страны, объявления — в одной

    # --- анкета ---

    def test_form_offers_country_and_its_cities(self):
        self.login()
        response = self.client.get("/my/new/?kind=business&lang=ru")
        form = response.context["form"]
        self.assertEqual(len(form.country_list), 43)
        self.assertEqual(form.start_country, "hu")  # страна, которую человек смотрит в каталоге
        names = [c["name"] for c in form.country_list]
        self.assertEqual(names, sorted(names, key=str.casefold))
        germany = next(c for c in form.country_list if c["code"] == "de")
        self.assertEqual(germany["cities"][0], [self.berlin.id, "Берлин"])
        self.assertEqual(germany["cities"][-1][1], "Другой город")
        self.assertEqual((germany["currency"], germany["view"][2]), ("EUR", 6))
        self.assertContains(response, 'data-country data-start="hu"')
        self.assertContains(response, '<label for="id_city">Город</label>')
        self.assertContains(response, '<optgroup label="Германия">')  # без JavaScript города сгруппированы по странам
        self.client.get("/?country=DE")
        self.assertEqual(self.client.get("/my/new/?kind=business").context["form"].start_country, "de")
        # вакансия в Германии по умолчанию в евро, в Польше можно указать злотые
        job_form = self.client.get("/my/new/?kind=job").context["form"]
        self.assertEqual(job_form.fields["salary_currency"].initial, "EUR")
        self.assertIn(("PLN", "zł (PLN)"), job_form.fields["salary_currency"].choices)

    def test_listing_in_another_country_is_saved_there(self):
        self.login()
        self.client.post("/my/new/", self.form_data())
        business = Business.objects.get(name="Берлинский барбершоп")
        self.assertEqual((business.country.code, business.city.slug, business.latitude), ("DE", "berlin", 52.52))
        # «Другой город» страны: город заводится в ней же
        other = City.objects.get(country=self.germany, slug="other")
        self.client.post(
            "/my/new/",
            self.form_data(
                name="Потсдамский", city=other.id, city_name="Potsdam", latitude="52.3989", longitude="13.0657"
            ),
        )
        potsdam = Business.objects.get(name="Потсдамский")
        self.assertEqual((potsdam.country.code, potsdam.city.name_en), ("DE", "Potsdam"))

    def test_pin_outside_the_country_is_refused(self):
        self.login()
        # метка в Будапеште у берлинского объявления: далеко за рамкой Германии
        response = self.client.post("/my/new/", self.form_data(latitude="47.4990", longitude="19.0600"))
        self.assertContains(response, "Метка на карте стоит за пределами страны «Германия»")
        self.assertFalse(Business.objects.filter(name="Берлинский барбершоп").exists())

    @override_settings(PIN_COUNTRY_LOOKUP=True)
    def test_map_service_decides_near_the_border(self):
        self.login()
        # Зальцбург в рамку Германии попадает, но сервис карт называет Австрию — метка не принимается
        with mock.patch("web.pins.geo.country_at", return_value="AT") as lookup:
            response = self.client.post("/my/new/", self.form_data(latitude="47.8095", longitude="13.0550"))
            self.assertContains(response, "Метка на карте стоит за пределами страны «Германия»")
            self.client.post("/my/new/", self.form_data(latitude="47.8095", longitude="13.0550"))
            self.assertEqual(lookup.call_count, 1)  # ответ сервиса запомнен
        with mock.patch("web.pins.geo.country_at", return_value="DE"):
            self.client.post("/my/new/", self.form_data(name="Мюнхенский", latitude="48.1372", longitude="11.5756"))
        self.assertTrue(Business.objects.filter(name="Мюнхенский").exists())
        # сервис не ответил или в точке нет страны (море) — решает рамка
        with mock.patch("web.pins.geo.country_at", side_effect=OSError("timeout")):
            self.client.post("/my/new/", self.form_data(name="Гамбургский", latitude="53.5511", longitude="9.9937"))
            response = self.client.post(
                "/my/new/", self.form_data(name="Римский", latitude="41.9000", longitude="12.5000")
            )
        self.assertTrue(Business.objects.filter(name="Гамбургский").exists())
        self.assertFalse(Business.objects.filter(name="Римский").exists())
        with mock.patch("web.pins.geo.country_at", return_value=""):
            self.client.post("/my/new/", self.form_data(name="Рюгенский", latitude="54.4000", longitude="13.6000"))
        self.assertTrue(Business.objects.filter(name="Рюгенский").exists())

    def test_pin_check_endpoint(self):
        url = f"/my/geocode/pin/?city={self.berlin.id}"
        self.assertEqual(self.client.get(url + "&lat=52.52&lng=13.39").status_code, 302)  # только для вошедших
        self.login()
        self.assertEqual(
            self.client.get(url + "&lat=52.52&lng=13.39&lang=ru").json(), {"ok": True, "country": "Германия"}
        )
        self.assertEqual(self.client.get(url + "&lat=47.5&lng=19.06").json()["ok"], False)
        for bad in ("&lat=x&lng=1", "&lat=95&lng=1", ""):
            self.assertEqual(self.client.get(url + bad).status_code, 400)
        self.assertEqual(self.client.get("/my/geocode/pin/?city=0&lat=1&lng=1").status_code, 400)
        with self.settings(PIN_COUNTRY_LOOKUP=True), mock.patch("web.pins.geo.country_at", return_value="AT"):
            self.assertEqual(self.client.get(url + "&lat=47.8095&lng=13.055").json()["ok"], False)
            self.assertEqual(
                self.client.get(url + "&lat=47.8095&lng=13.055").status_code, 429
            )  # не чаще раза в секунду
