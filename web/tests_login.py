"""Вход без Telegram: код из письма, Google, привязка способов входа, уведомления письмом."""

import base64
import hashlib
import io
import json
import time
import urllib.error
from datetime import timedelta
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qs, urlparse

from asgiref.sync import async_to_sync
from django.conf import settings
from django.core import mail as django_mail
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone
from PIL import Image

from bot import worker
from bot.sender import Postman
from catalog import accounts, mail
from catalog.models import Business, Category, City, EmailLogin, Review, SavedListing, SiteLogin, TelegramUser

from . import brand, google

CHROME = "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Mobile Safari/537.36"
INSTAGRAM = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) "
    "Mobile/21F90 Instagram 340.0.0"
)
THREADS = "Mozilla/5.0 (Linux; Android 14; wv) AppleWebKit/537.36 Chrome/130.0 Mobile Safari/537.36 Barcelona 340.0.0"

SETTINGS = {
    "TELEGRAM_BOT_TOKEN": "",
    "TELEGRAM_BOT_USERNAME": "test_bot",
    "SITE_DEFAULT_LANG": "ru",
    "BOT_MODE": "auth",
    "SITE_URL": "https://example.test",
    "PROJECT_NAME": "Diasporain",
    "SUPPORT_CONTACT": "@support",
    "MAIL_ENABLED": True,
    "DEFAULT_FROM_EMAIL": "Diasporain <login@example.test>",
    "GOOGLE_LOGIN": True,
    "GOOGLE_CLIENT_ID": "client-1.apps.googleusercontent.com",
    "GOOGLE_CLIENT_SECRET": "secret",
}


def id_token(**claims):
    """Удостоверение Google для тестов: подпись не проверяется, важны только сведения внутри."""
    body = {
        "iss": "https://accounts.google.com",
        "aud": SETTINGS["GOOGLE_CLIENT_ID"],
        "exp": int(time.time()) + 3600,
        "sub": "1099",
        "email": "Olena@Gmail.com",
        "email_verified": True,
        "given_name": "Олена",
    }
    body.update(claims)
    part = base64.urlsafe_b64encode(json.dumps(body).encode()).decode().rstrip("=")
    return f"header.{part}.signature"


class Bot:
    def __init__(self):
        self.sent = []

    async def send_message(self, chat_id, text, reply_markup=None, **kwargs):
        self.sent.append((chat_id, text, reply_markup))


@override_settings(**SETTINGS)
class LoginBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_hu", verbosity=0)
        cls.city = City.objects.get(slug="budapest")
        cls.category = Category.objects.get(slug="hairdressers")

    def login(self, user):
        session = self.client.session
        session["tg_user_id"] = user.id
        session.save()

    def who(self):
        return TelegramUser.objects.filter(id=self.client.session.get("tg_user_id")).first()

    def listing(self, owner, name="Салон"):
        business = Business(owner=owner, city=self.city, category=self.category, name=name)
        business.set_description("Стрижки и окрашивание", "ru")
        business.approve()
        business.save()
        return business

    def code_from_mail(self):
        return django_mail.outbox[-1].subject.split()[0]

    def ask_code(self, email="olena@gmail.com", **extra):
        return self.client.post("/login/email/", {"email": email}, **extra)


class LoginPageTest(LoginBase):
    def test_page_offers_all_configured_methods(self):
        response = self.client.get("/login/?lang=ru", HTTP_USER_AGENT=CHROME)
        self.assertContains(response, "<h1>Вход</h1>")
        self.assertContains(response, "https://t.me/test_bot?start=login_")
        self.assertContains(response, 'href="/login/google/"')
        self.assertContains(response, 'action="/login/email/"')
        self.assertContains(response, 'name="robots" content="noindex')
        with self.settings(GOOGLE_LOGIN=False, MAIL_ENABLED=False):  # ключей нет — только Telegram, как раньше
            response = self.client.get("/login/")
            self.assertNotContains(response, "/login/google/")
            self.assertNotContains(response, "/login/email/")
            self.assertContains(response, "https://t.me/test_bot?start=login_")
            self.assertEqual(self.client.get("/login/google/").status_code, 404)
            self.assertEqual(self.client.get("/login/google/callback/?code=1&state=1").status_code, 404)
            self.assertEqual(self.ask_code().status_code, 404)
        with self.settings(TELEGRAM_BOT_USERNAME="", GOOGLE_LOGIN=False, MAIL_ENABLED=False):
            self.assertContains(self.client.get("/login/"), "Вход временно недоступен")
        with self.settings(TELEGRAM_BOT_USERNAME=""):  # бота нет, но войти можно
            response = self.client.get("/login/")
            self.assertNotContains(response, "Вход временно недоступен")
            self.assertNotContains(response, "login-status")

    def header_link(self, url):
        """Адрес кнопки «Войти» в шапке страницы."""
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        return response.context["nav_login_url"]

    def test_header_link_returns_the_visitor_to_the_page_they_left(self):
        self.assertEqual(self.header_link("/about/"), "/login/?next=/about/")
        self.assertEqual(self.header_link("/about/?lang=uk"), "/login/?next=/about/%3Flang%3Duk")
        self.assertContains(self.client.get("/about/"), 'href="/login/?next=/about/"')

    def test_header_link_on_the_login_page_does_not_point_at_itself(self):
        # человек пришёл со страницы «О проекте» и нажал «Войти» ещё раз: адрес возврата тот же
        self.assertEqual(self.header_link("/login/?next=/about/%3Flang%3Duk"), "/login/?next=/about/%3Flang%3Duk")
        self.assertEqual(self.header_link("/login/"), "/login/")
        self.assertEqual(self.header_link("/login/?lang=uk"), "/login/")
        # чужой сайт адресом возврата не становится
        self.assertEqual(self.header_link("/login/?next=https://evil.example/"), "/login/")
        self.assertEqual(self.header_link("/login/?next=//evil.example/"), "/login/")

    def test_return_address_that_is_the_login_page_itself_is_dropped(self):
        # Раньше шапка страницы входа ссылалась на вход «на уровень глубже», и роботы шли по цепочке без конца.
        chain = "/login/?next=/login/%3Fnext%3D/login/%253Fnext%253D/about/"
        self.assertRedirects(self.client.get(chain), "/login/", fetch_redirect_response=False)
        self.assertRedirects(self.client.get(chain + "&lang=uk"), "/login/?lang=uk", fetch_redirect_response=False)
        self.assertEqual(SiteLogin.objects.count(), 0)  # одноразовый код для такого запроса не заводится
        response = self.client.get(chain, follow=True)
        self.assertEqual(response.context["nav_login_url"], "/login/")
        self.assertNotContains(response, "next=/login")
        self.assertNotContains(response, "next=%2Flogin")

    def test_signed_in_visitor_is_still_sent_on(self):
        user = TelegramUser.objects.create(telegram_id=901, first_name="Олена")
        session = self.client.session
        session["tg_user_id"] = user.id
        session.save()
        self.assertRedirects(self.client.get("/login/?next=/about/"), "/about/", fetch_redirect_response=False)
        self.assertRedirects(self.client.get("/login/"), "/", fetch_redirect_response=False)
        chain = self.client.get("/login/?next=/login/", follow=True).redirect_chain
        self.assertEqual(chain, [("/login/", 302), ("/", 302)])

    def test_app_browsers_get_a_hint_instead_of_google_button(self):
        for agent in (INSTAGRAM, THREADS):
            response = self.client.get("/login/?lang=ru", HTTP_USER_AGENT=agent)
            self.assertNotContains(response, 'href="/login/google/"')
            self.assertContains(response, "Вход через Google не работает во встроенном браузере")
            self.assertContains(response, 'action="/login/email/"')  # почта и Telegram там работают


class ProviderIconsTest(LoginBase):
    """Значки на кнопках входа — официальные файлы Google и Telegram из web/static/web/brand/."""

    GOOGLE = "2bc2ae8e4c67de66d74bf1deed12cd8f22981270266a487576b671b0b4df361c"
    TELEGRAM = "54842d414c100f0110f90caf09ff58cd0d229629820e4576bd70befca88befd5"

    def page(self, files=None, agent=CHROME, url="/login/?lang=en"):
        # files — что «лежит» в папке на время этой страницы; None — то, что лежит на самом деле
        brand.icons.cache_clear()
        self.addCleanup(brand.icons.cache_clear)
        if files is None:
            return self.client.get(url, HTTP_USER_AGENT=agent).content.decode()
        with mock.patch("web.brand.finders.find", side_effect=lambda path: path if path in files else None):
            return self.client.get(url, HTTP_USER_AGENT=agent).content.decode()

    def test_buttons_have_no_icon_without_the_files(self):
        html = self.page(set())
        self.assertNotIn("btn__brand", html)
        self.assertIn('class="btn btn--big btn--provider" href="https://t.me/test_bot?start=login_', html)
        self.assertIn(
            '<a class="btn btn--ghost btn--big btn--provider" href="/login/google/" rel="nofollow">Sign in', html
        )

    def test_icon_stands_before_the_label(self):
        html = self.page({"web/brand/google.svg", "web/brand/telegram.png"})
        # Google: готовая кнопка 40×40 в окне, которое показывает её середину — сам знак
        google_icon = (
            '<span class="btn__brand btn__brand--google">'
            '<img src="/static/web/brand/google.svg" alt="" width="40" height="40"></span>'
        )
        telegram_icon = '<img class="btn__brand" src="/static/web/brand/telegram.png" alt="" width="24" height="24">'
        self.assertIn(f'rel="nofollow">{google_icon}Sign in with Google</a>', html)
        self.assertIn(f'rel="noopener">{telegram_icon}Open Telegram</a>', html)
        # один сервис без файла другому не мешает; svg важнее png
        html = self.page({"web/brand/google.png", "web/brand/google.svg"})
        self.assertIn("/static/web/brand/google.svg", html)
        self.assertNotIn("google.png", html)
        self.assertNotIn("brand/telegram", html)

    def test_icon_is_also_on_the_disabled_button_and_on_the_linking_page(self):
        files = {"web/brand/google.svg", "web/brand/telegram.svg"}
        html = self.page(files, agent=INSTAGRAM)
        self.assertIn(
            'is-off"><span class="btn__brand btn__brand--google"><img src="/static/web/brand/google.svg"', html
        )
        owner, _created = accounts.by_google("g-1", "ann@example.com", "Ann", "en")
        session = self.client.session
        session["tg_user_id"] = owner.id
        session.save()
        html = self.page(files, url="/my/link/telegram/?lang=en")
        self.assertIn('<img class="btn__brand" src="/static/web/brand/telegram.svg"', html)
        self.assertNotIn("brand/google", html)

    def test_official_files_are_in_place_and_untouched(self):
        folder = Path(settings.BASE_DIR) / "web" / "static" / "web" / "brand"
        self.assertTrue((folder / "README.md").is_file())  # там сказано, что это за файлы и откуда они
        # Файлы лежат такими, какими их отдали Google и Telegram. Меняя логотип на новый официальный,
        # обновите и отпечаток здесь; править сам файл нельзя.
        for name, digest in (("google.png", self.GOOGLE), ("telegram.svg", self.TELEGRAM)):
            self.assertEqual(hashlib.sha256((folder / name).read_bytes()).hexdigest(), digest, name)
        with Image.open(folder / "google.png") as picture:
            self.assertEqual(picture.size, (160, 160))  # кнопка 40×40 в четырёхкратном размере
        # и страница входа их показывает — без подмен
        html = self.page()
        self.assertIn('<img src="/static/web/brand/google.png" alt="" width="40" height="40">', html)
        self.assertIn('<img class="btn__brand" src="/static/web/brand/telegram.svg" alt="" width="24"', html)
        css = (folder.parent / "site.css").read_text(encoding="utf-8")
        self.assertIn(".btn__brand { width: 24px; height: 24px; flex: none; }", css)
        self.assertIn(".btn__brand--google img { width: 40px; height: 40px; max-width: none; margin: -8px; }", css)
        self.assertIn(".btn--ghost.btn--provider { color: var(--text); }", css)


class EmailLoginTest(LoginBase):
    def test_code_from_email_signs_in_and_creates_account(self):
        self.client.get("/login/?next=/my/new/&lang=uk")
        response = self.ask_code(" Olena@Gmail.com ")
        self.assertRedirects(response, "/login/email/code/", fetch_redirect_response=False)
        letter = django_mail.outbox[0]
        self.assertEqual((letter.to, letter.from_email), (["olena@gmail.com"], "Diasporain <login@example.test>"))
        code = self.code_from_mail()
        self.assertRegex(code, r"^\d{6}$")
        self.assertIn("код для входу на Diasporain", letter.subject)  # письмо на языке страницы
        self.assertIn(code, letter.body)
        self.assertIn(code, letter.alternatives[0][0])
        self.assertFalse(EmailLogin.objects.filter(code_hash__contains=code).exists())  # сам код в базе не лежит
        self.assertContains(self.client.get("/login/email/code/"), "olena@gmail.com")
        response = self.client.post("/login/email/code/", {"code": f"{code[:3]} {code[3:]}"})  # пробел не мешает
        self.assertRedirects(response, "/my/new/", fetch_redirect_response=False)
        user = self.who()
        self.assertEqual(
            (user.email, user.telegram_id, user.first_name, user.language), ("olena@gmail.com", None, "olena", "uk")
        )
        self.assertEqual(user.chat, "mail:olena@gmail.com")
        self.assertEqual(
            SiteLogin.objects.filter(user=user, used_at__isnull=False).count(), 1
        )  # вход посчитан в сводке
        self.assertContains(self.client.get("/my/?lang=ru"), "Вы вошли как olena")
        # второй вход — тот же аккаунт; старый код второй раз не работает
        self.client.post("/logout/")
        EmailLogin.objects.update(created_at=timezone.now() - timedelta(minutes=2))
        self.ask_code("olena@gmail.com")
        self.client.post("/login/email/code/", {"code": self.code_from_mail()})
        self.assertEqual((self.who().id, TelegramUser.objects.filter(email="olena@gmail.com").count()), (user.id, 1))

    def test_wrong_code_and_attempt_limit(self):
        self.ask_code()
        code = self.code_from_mail()
        wrong = "000000" if code != "000000" else "111111"
        response = self.client.post("/login/email/code/?lang=ru", {"code": wrong})
        self.assertContains(response, "Код не подходит. Осталось попыток: 4.")
        for _ in range(3):
            self.client.post("/login/email/code/", {"code": wrong})
        response = self.client.post("/login/email/code/?lang=ru", {"code": wrong}, follow=True)  # пятая — код сгорает
        self.assertContains(response, "Код больше не действует")
        self.ask_code("other@example.com")  # другой адрес, новый код
        login = EmailLogin.objects.get(email="olena@gmail.com")
        self.assertEqual(login.check_code(code), "expired")  # и верный код после пяти ошибок уже не подходит
        self.assertIsNone(self.who())

    def test_code_expires_and_new_code_cancels_old_one(self):
        self.ask_code()
        first = self.code_from_mail()
        EmailLogin.objects.update(created_at=timezone.now() - timedelta(minutes=2))
        self.ask_code()
        self.assertEqual(EmailLogin.objects.filter(used_at__isnull=True).count(), 1)
        second = self.code_from_mail()
        if first != second:
            self.assertContains(self.client.post("/login/email/code/?lang=ru", {"code": first}), "Код не подходит")
        EmailLogin.objects.filter(used_at__isnull=True).update(created_at=timezone.now() - timedelta(minutes=16))
        response = self.client.post("/login/email/code/?lang=ru", {"code": second}, follow=True)
        self.assertContains(response, "Код больше не действует")
        self.assertIsNone(self.who())
        self.assertRedirects(self.client.get("/login/email/code/"), "/login/", fetch_redirect_response=False)

    def test_limits_protect_mailboxes_and_the_sending_quota(self):
        self.assertContains(self.ask_code("not-an-address", QUERY_STRING="lang=ru"), "Проверьте адрес почты")
        self.assertEqual(len(django_mail.outbox), 0)
        self.ask_code()
        # тот же человек нажал ещё раз — попадает на страницу кода, второе письмо не уходит
        self.assertRedirects(self.ask_code(), "/login/email/code/", fetch_redirect_response=False)
        self.assertEqual(len(django_mail.outbox), 1)
        # с другого устройства на тот же адрес — просим подождать минуту
        other = self.client_class()
        self.assertContains(
            other.post("/login/email/?lang=ru", {"email": "olena@gmail.com"}), "Новый можно запросить через минуту"
        )
        # пять кодов в час на адрес
        for _ in range(4):
            EmailLogin.objects.update(created_at=timezone.now() - timedelta(minutes=2))
            self.ask_code()
        EmailLogin.objects.update(created_at=timezone.now() - timedelta(minutes=2))
        self.assertContains(self.ask_code(QUERY_STRING="lang=ru"), "Слишком много запросов кода")
        self.assertEqual(len(django_mail.outbox), 5)
        # пятнадцать в час с одного адреса в сети
        for n in range(15):
            self.ask_code(f"user{n}@example.com", HTTP_X_FORWARDED_FOR="203.0.113.7")
        response = self.ask_code("user99@example.com", HTTP_X_FORWARDED_FOR="203.0.113.7", QUERY_STRING="lang=ru")
        self.assertContains(response, "Слишком много запросов кода")
        self.assertEqual(self.ask_code("user98@example.com", HTTP_X_FORWARDED_FOR="203.0.113.8").status_code, 302)
        # суточный предел на весь сайт
        with self.settings(EMAIL_CODES_PER_DAY=EmailLogin.objects.count()):
            response = self.ask_code("user97@example.com", HTTP_X_FORWARDED_FOR="203.0.113.9", QUERY_STRING="lang=ru")
            self.assertContains(response, "Вход по почте сейчас недоступен")

    def test_mail_failure_is_reported_and_not_counted(self):
        with (
            mock.patch("catalog.mail.EmailMultiAlternatives.send", side_effect=mail.MailError("503")),
            self.assertLogs("catalog.mail", level="ERROR") as logs,
        ):
            response = self.ask_code(QUERY_STRING="lang=ru")
        # сбой почты уходит в журнал ошибок с трассировкой, но без адреса человека
        self.assertIn("MailError: 503", logs.output[0])
        self.assertNotIn("olena@gmail.com", logs.output[0])
        self.assertContains(response, "Не удалось отправить письмо")
        self.assertContains(response, 'value="olena@gmail.com"')  # адрес не нужно вводить заново
        self.assertEqual(EmailLogin.objects.count(), 0)
        self.assertEqual(self.ask_code().status_code, 302)

    def test_blocked_account_cannot_sign_in(self):
        TelegramUser.objects.create(email="olena@gmail.com", is_blocked=True)
        self.ask_code()
        response = self.client.post("/login/email/code/?lang=ru", {"code": self.code_from_mail()}, follow=True)
        self.assertContains(response, "Этот аккаунт заблокирован")
        self.assertIsNone(self.who())


class GoogleLoginTest(LoginBase):
    def start(self, client=None):
        response = (client or self.client).get("/login/google/?lang=uk")
        self.assertEqual(response.status_code, 302)
        return parse_qs(urlparse(response["Location"]).query)

    def finish(self, query, **claims):
        token = id_token(nonce=query["nonce"][0], **claims)
        with mock.patch("web.google._exchange", return_value={"id_token": token}) as exchange:
            response = self.client.get("/login/google/callback/", {"code": "4/abc", "state": query["state"][0]})
        return response, exchange

    def test_google_sign_in_creates_account(self):
        self.client.get("/login/?next=/saved/")
        response = self.client.get("/login/google/")
        self.assertTrue(response["Location"].startswith("https://accounts.google.com/o/oauth2/v2/auth?"))
        query = self.start()
        self.assertEqual(query["client_id"], [SETTINGS["GOOGLE_CLIENT_ID"]])
        self.assertEqual(query["redirect_uri"], ["https://example.test/login/google/callback/"])
        self.assertEqual(
            (query["response_type"], query["scope"], query["hl"]), (["code"], ["openid email profile"], ["uk"])
        )
        self.assertTrue(len(query["state"][0]) > 20 and len(query["nonce"][0]) > 20)
        response, exchange = self.finish(query)
        self.assertEqual(exchange.call_args.args, ("4/abc", "https://example.test/login/google/callback/"))
        self.assertRedirects(response, "/saved/", fetch_redirect_response=False)
        user = self.who()
        self.assertEqual(
            (user.google_sub, user.email, user.first_name, user.telegram_id), ("1099", "olena@gmail.com", "Олена", None)
        )
        # состояние одноразовое: тот же ответ Google второй раз не принимается
        self.client.post("/logout/")
        with mock.patch("web.google._exchange") as exchange:
            response = self.client.get(
                "/login/google/callback/", {"code": "4/abc", "state": query["state"][0], "lang": "ru"}, follow=True
            )
        exchange.assert_not_called()
        self.assertContains(response, "Не удалось войти через Google")
        # следующий вход — тот же аккаунт
        self.finish(self.start())
        self.assertEqual((self.who().id, TelegramUser.objects.count()), (user.id, 1))

    def test_google_and_email_with_same_address_are_one_account(self):
        self.ask_code("olena@gmail.com")
        self.client.post("/login/email/code/", {"code": self.code_from_mail()})
        by_mail = self.who()
        self.client.post("/logout/")
        self.finish(self.start())
        self.assertEqual(self.who().id, by_mail.id)
        self.assertEqual(self.who().google_sub, "1099")

    def test_bad_answers_are_refused(self):
        for claims in (
            {"aud": "another-app"},
            {"iss": "https://evil.example"},
            {"exp": int(time.time()) - 3600},
            {"sub": ""},
        ):
            response, _exchange = self.finish(self.start(), **claims)
            self.assertRedirects(response, "/login/", fetch_redirect_response=False)
            self.assertIsNone(self.who(), claims)
        # метка от другого входа
        query = self.start()
        with mock.patch("web.google._exchange", return_value={"id_token": id_token(nonce="someone-else")}):
            self.client.get("/login/google/callback/", {"code": "4/abc", "state": query["state"][0]})
        self.assertIsNone(self.who())
        # чужое состояние, нет кода, отказ человека, сбой связи
        query = self.start()
        self.assertRedirects(
            self.client.get("/login/google/callback/", {"code": "1", "state": "forged"}),
            "/login/",
            fetch_redirect_response=False,
        )
        query = self.start()
        self.assertRedirects(
            self.client.get("/login/google/callback/", {"state": query["state"][0]}),
            "/login/",
            fetch_redirect_response=False,
        )
        query = self.start()
        response = self.client.get(
            "/login/google/callback/", {"error": "access_denied", "state": query["state"][0]}, follow=True
        )
        self.assertNotContains(response, "Не удалось войти")  # сам передумал — без упрёков
        query = self.start()
        with mock.patch("web.google._exchange", side_effect=google.GoogleError("timeout")):
            response = self.client.get(
                "/login/google/callback/", {"code": "1", "state": query["state"][0], "lang": "ru"}, follow=True
            )
        self.assertContains(response, "Не удалось войти через Google")
        self.assertEqual(TelegramUser.objects.count(), 0)

    def test_every_refusal_leaves_its_reason_in_the_log(self):
        # человеку всегда показана одна фраза — найти причину можно только по журналу
        def refused(params, session=True):
            query = self.start() if session else {"state": ["none"]}
            params = {key: (query["state"][0] if value == "<state>" else value) for key, value in params.items()}
            with self.assertLogs("web.views_login", "WARNING") as log:
                self.client.get("/login/google/callback/", params)
            return log.output[0]

        self.assertIn("метка входа (state) не совпала", refused({"code": "1", "state": "forged"}))
        self.assertIn("в адресе возврата нет кода", refused({"state": "<state>"}))
        self.assertIn("в сессии нет начатого входа", refused({"code": "1", "state": "x"}, session=False))
        line = refused({"error": "invalid_request\nfake line", "state": "<state>"})
        self.assertIn("Google вернул ошибку invalid_requestfakeline", line)
        self.assertNotIn("\n", line)
        # отказ самого человека ошибкой не считается и в журнал не идёт
        query = self.start()
        with self.assertNoLogs("web.views_login", "WARNING"):
            self.client.get("/login/google/callback/", {"error": "access_denied", "state": query["state"][0]})
        # сбой после обмена кода записывался и раньше
        query = self.start()
        with (
            mock.patch(
                "web.google._exchange", side_effect=google.GoogleError("Google отклонил код: 401 invalid_client")
            ),
            self.assertLogs("web.views_login", "WARNING") as log,
        ):
            self.client.get("/login/google/callback/", {"code": "1", "state": query["state"][0]})
        self.assertIn("Google отклонил код: 401 invalid_client", log.output[0])

    def test_unverified_google_email_is_not_trusted(self):
        TelegramUser.objects.create(email="olena@gmail.com", first_name="Хозяйка")
        self.finish(self.start(), email_verified=False)
        user = self.who()
        self.assertEqual((user.google_sub, user.email), ("1099", None))  # чужой аккаунт с этой почтой не отдан
        self.assertEqual(TelegramUser.objects.count(), 2)

    def test_identity_reads_token_from_google(self):
        with mock.patch(
            "web.google._exchange", return_value={"id_token": id_token(nonce="n1", aud=[SETTINGS["GOOGLE_CLIENT_ID"]])}
        ):
            self.assertEqual(
                google.identity("code", "https://example.test/cb", "n1"),
                {"sub": "1099", "email": "olena@gmail.com", "name": "Олена"},
            )
        for broken in ({}, {"id_token": "garbage"}, {"id_token": "a.!!!.c"}):
            with mock.patch("web.google._exchange", return_value=broken), self.assertRaises(google.GoogleError):
                google.identity("code", "https://example.test/cb", "n1")

    def test_code_exchange_request_and_refusals(self):
        answer = mock.MagicMock()
        answer.__enter__.return_value.read.return_value = b'{"id_token": "x.y.z"}'
        with mock.patch("web.google.urllib.request.urlopen", return_value=answer) as urlopen:
            self.assertEqual(google._exchange("4/code", "https://example.test/cb"), {"id_token": "x.y.z"})
        request = urlopen.call_args.args[0]
        self.assertEqual((request.full_url, request.get_method()), (google.TOKEN_URL, "POST"))
        self.assertEqual(
            parse_qs(request.data.decode()),
            {
                "code": ["4/code"],
                "client_id": [SETTINGS["GOOGLE_CLIENT_ID"]],
                "client_secret": [SETTINGS["GOOGLE_CLIENT_SECRET"]],
                "redirect_uri": ["https://example.test/cb"],
                "grant_type": ["authorization_code"],
            },
        )
        # Отказ Google приходит JSON в несколько строк. В журнале сервера от него была видна только первая
        # строка — «401 {», без самой причины; теперь он записывается одной строкой.
        body = b'{\n  "error": "invalid_client",\n  "error_description": "Unauthorized"\n}'
        refusal = urllib.error.HTTPError(google.TOKEN_URL, 401, "Unauthorized", None, io.BytesIO(body))
        with (
            mock.patch("web.google.urllib.request.urlopen", side_effect=refusal),
            self.assertRaises(google.GoogleError) as caught,
        ):
            google._exchange("4/code", "https://example.test/cb")
        self.assertEqual(
            str(caught.exception),
            'Google отклонил код: 401 { "error": "invalid_client", "error_description": "Unauthorized" }',
        )
        with (
            mock.patch("web.google.urllib.request.urlopen", side_effect=OSError("timed out")),
            self.assertRaises(google.GoogleError) as caught,
        ):
            google._exchange("4/code", "https://example.test/cb")
        self.assertEqual(str(caught.exception), "нет ответа Google: timed out")


class LinkTest(LoginBase):
    def test_telegram_user_adds_email_and_google(self):
        owner = TelegramUser.objects.create(telegram_id=8001, first_name="Оксана", username="oksana")
        self.listing(owner)
        self.login(owner)
        page = self.client.get("/my/?lang=ru")
        self.assertContains(page, "Способы входа")
        self.assertContains(page, "✓ @oksana")
        self.assertContains(page, 'action="/login/email/"')
        self.assertContains(page, 'href="/login/google/"')
        self.assertNotContains(page, "/my/link/telegram/")
        self.ask_code("oksana@example.com")
        response = self.client.post("/login/email/code/?lang=ru", {"code": self.code_from_mail()}, follow=True)
        self.assertContains(response, "Способ входа добавлен")
        self.assertContains(response, "✓ oksana@example.com")
        owner.refresh_from_db()
        self.assertEqual(
            (owner.email, self.who().id, owner.chat), ("oksana@example.com", owner.id, 8001)
        )  # уведомления — в Telegram
        query = parse_qs(urlparse(self.client.get("/login/google/")["Location"]).query)
        with mock.patch(
            "web.google._exchange",
            return_value={"id_token": id_token(nonce=query["nonce"][0], email="other@gmail.com")},
        ):
            response = self.client.get("/login/google/callback/", {"code": "c", "state": query["state"][0]})
        self.assertRedirects(response, "/my/", fetch_redirect_response=False)
        owner.refresh_from_db()
        self.assertEqual((owner.google_sub, owner.email), ("1099", "oksana@example.com"))  # своя почта остаётся
        self.assertEqual(TelegramUser.objects.count(), 1)

    def test_email_user_links_telegram_and_gets_listings(self):
        """Частый случай: владелец заходил через Telegram, а с телефона вошёл по почте и не видит объявлений."""
        owner = TelegramUser.objects.create(telegram_id=8002, first_name="Оксана")
        salon = self.listing(owner)
        self.ask_code("oksana@example.com")
        self.client.post("/login/email/code/", {"code": self.code_from_mail()})
        newcomer = self.who()
        SavedListing.objects.create(user=newcomer, business=salon)
        page = self.client.get("/my/?lang=ru")
        self.assertContains(page, "Не видите своих объявлений?")
        self.assertContains(page, 'href="/my/link/telegram/"')
        response = self.client.get("/my/link/telegram/?lang=ru")
        self.assertContains(response, "Привязать Telegram")
        self.assertNotContains(response, "/login/google/")
        token = self.client.session["login_token"]
        SiteLogin.confirm(token, owner.id)  # человек нажал Start в боте
        self.assertEqual(self.client.get("/login/check/").json(), {"status": "ok", "next": "/my/"})
        self.assertEqual(self.who().id, owner.id)
        owner.refresh_from_db()
        self.assertEqual((owner.email, owner.telegram_id, owner.first_name), ("oksana@example.com", 8002, "Оксана"))
        self.assertFalse(TelegramUser.objects.filter(id=newcomer.id).exists())
        self.assertTrue(SavedListing.objects.filter(user=owner, business=salon).exists())  # сохранённое переехало
        page = self.client.get("/my/?lang=ru")
        self.assertContains(page, "теперь всё в одном аккаунте")
        self.assertContains(page, "Салон")

    def test_fresh_telegram_account_is_absorbed(self):
        self.ask_code("new@example.com")
        self.client.post("/login/email/code/", {"code": self.code_from_mail()})
        user = self.who()
        self.listing(user, "Кафе")
        fresh = TelegramUser.objects.create(
            telegram_id=8003, first_name="Ира", username="ira"
        )  # бот завёл при нажатии Start
        self.client.get("/my/link/telegram/")
        SiteLogin.confirm(self.client.session["login_token"], fresh.id)
        self.client.get("/login/check/")
        user.refresh_from_db()
        self.assertEqual((self.who().id, user.telegram_id, user.username, user.chat), (user.id, 8003, "ira", 8003))
        self.assertFalse(TelegramUser.objects.filter(id=fresh.id).exists())
        self.assertRedirects(
            self.client.get("/my/link/telegram/"), "/my/", fetch_redirect_response=False
        )  # уже привязан

    def test_two_accounts_with_listings_are_not_merged_silently(self):
        first = TelegramUser.objects.create(telegram_id=8004, first_name="Оксана")
        self.listing(first, "Салон")
        second = TelegramUser.objects.create(email="oksana@example.com", first_name="oksana")
        self.listing(second, "Кафе")
        self.login(second)
        self.client.get("/my/link/telegram/")
        SiteLogin.confirm(self.client.session["login_token"], first.id)
        self.client.get("/login/check/")
        self.assertEqual(self.who().id, second.id)
        self.assertContains(
            self.client.get("/my/?lang=ru"),
            "уже принадлежит другому аккаунту с объявлениями. Напишите нам — объединим вручную. @support",
        )
        self.assertEqual(TelegramUser.objects.count(), 2)
        # и в обратную сторону: вошедший через Telegram вводит почту второго аккаунта
        self.login(first)
        self.ask_code("oksana@example.com")
        self.client.post("/login/email/code/", {"code": self.code_from_mail()})
        first.refresh_from_db()
        self.assertEqual((first.email, self.who().id, TelegramUser.objects.count()), (None, first.id, 2))

    def test_plain_telegram_login_still_switches_account(self):
        owner = TelegramUser.objects.create(telegram_id=8005, first_name="Оксана")
        self.client.get("/login/")
        SiteLogin.confirm(self.client.session["login_token"], owner.id)
        self.assertEqual(self.client.get("/login/check/").json()["status"], "ok")
        self.assertEqual(self.who().id, owner.id)

    def test_account_rules(self):
        user, created = accounts.by_google("55", "a@example.com", "Анна", "en")
        self.assertTrue(created)
        self.assertEqual(
            accounts.by_google("55", "changed@example.com")[0].id, user.id
        )  # аккаунт узнаём по номеру, не по почте
        self.assertEqual(accounts.by_email("a@example.com")[0].id, user.id)
        self.assertEqual(accounts.link(user, google_sub="77")[0], "has")
        other = TelegramUser.objects.create(telegram_id=8006, is_blocked=True)
        self.assertEqual(accounts.link(user, telegram_id=8006), ("taken", user))
        other.delete()
        self.assertEqual(accounts.link(user, telegram_id=8006)[0], "ok")
        self.assertEqual(accounts.link(user, telegram_id=8006)[0], "ok")  # повтор ничего не ломает
        user.is_blocked = True
        user.save()
        with self.assertRaises(accounts.Blocked):
            accounts.by_google("55", "a@example.com")


class MailNoticeTest(LoginBase):
    def test_owner_without_telegram_is_notified_by_email(self):
        owner = TelegramUser.objects.create(email="oksana@example.com", first_name="oksana", language="ru")
        salon = self.listing(owner, "Салон «Весна»")
        Business.objects.filter(id=salon.id).update(owner_notified=False)
        bot = Bot()
        async_to_sync(worker.notify_owners)(Postman(bot))
        self.assertEqual(bot.sent, [])  # в Telegram ничего не ушло
        letter = django_mail.outbox[0]
        self.assertEqual(letter.to, ["oksana@example.com"])
        self.assertEqual(letter.subject, "«Салон «Весна»» опубликовано в каталоге!")
        self.assertIn(f"https://example.test/b/{salon.id}/", letter.body)
        self.assertIn(f'<a href="https://example.test/b/{salon.id}/">', letter.alternatives[0][0])
        self.assertTrue(Business.objects.get(id=salon.id).owner_notified)
        # новый отзыв
        author = TelegramUser.objects.create(telegram_id=8101, first_name="Иван")
        Review.objects.create(
            business=salon, author=author, rating=5, text="Отлично <3", language="ru", owner_notified=False
        )
        async_to_sync(worker.notify_owners_about_reviews)(Postman(bot))
        self.assertIn("Новый отзыв о «Салон «Весна»»", django_mail.outbox[1].subject)
        self.assertIn("Отлично <3", django_mail.outbox[1].body)  # в тексте письма — без кодов разметки
        self.assertIn("Отлично &lt;3", django_mail.outbox[1].alternatives[0][0])
        self.assertEqual(bot.sent, [])

    def test_expiry_reminder_by_email_gives_a_link_instead_of_a_button(self):
        owner = TelegramUser.objects.create(email="hr@example.com", language="ru")
        job_category = (
            Category.objects.filter(group__kind="job").first()
            or Category.objects.filter(parent__group__kind="job").first()
        )
        job = Business(owner=owner, city=self.city, category=job_category, name="Оператор линии")
        job.set_description("Работа на заводе, смены по 8 часов", "ru")
        job.approve()
        job.expires_at = timezone.now() + timedelta(days=1)
        job.save()
        bot = Bot()
        async_to_sync(worker.notify_owners_about_expiry)(Postman(bot))
        self.assertEqual(bot.sent, [])
        self.assertIn("продлите его", django_mail.outbox[0].body)
        self.assertIn("https://example.test/my/", django_mail.outbox[0].body)
        self.assertNotIn("кнопкой ниже", django_mail.outbox[0].body)

    def test_postman_routes_by_address(self):
        bot = Bot()
        postman = Postman(bot)
        markup = worker.kb.renew_reminder(5, "ru", 30, "https://example.test/my/")
        send = async_to_sync(postman.send_message)
        send(None, "Некому")
        send(7001, "В Telegram", reply_markup=markup)
        send("mail:a@example.com", "<b>Заголовок</b>\nТекст", reply_markup=markup)
        self.assertEqual(bot.sent, [(7001, "В Telegram", markup)])
        letter = django_mail.outbox[0]
        self.assertEqual((letter.subject, letter.to), ("Заголовок", ["a@example.com"]))
        self.assertIn("Изменить на сайте: https://example.test/my/", letter.body)  # кнопка-ссылка стала строкой
        self.assertNotIn("Продлить", letter.body)  # кнопка-действие в письме не работает
        with self.settings(MAIL_ENABLED=False):  # почта не настроена — письмо просто не уходит
            send("mail:a@example.com", "Текст")
        self.assertEqual(len(django_mail.outbox), 1)

    def test_resend_backend_request(self):
        sent = {}

        class Answer:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self):
                return b'{"id": "1"}'

        def fake_open(request, timeout=None):
            sent.update(
                url=request.full_url,
                headers=dict(request.header_items()),
                body=json.loads(request.data),
                method=request.get_method(),
            )
            return Answer()

        with (
            self.settings(EMAIL_BACKEND="catalog.mail.ResendBackend", EMAIL_API_KEY="re_test"),
            mock.patch("catalog.mail.urllib.request.urlopen", fake_open),
        ):
            self.assertTrue(mail.send("a@example.com", "Тема\nв две строки", "Текст", "<p>Текст</p>"))
        self.assertEqual((sent["url"], sent["method"]), ("https://api.resend.com/emails", "POST"))
        self.assertEqual(sent["headers"]["Authorization"], "Bearer re_test")
        self.assertTrue(sent["headers"]["User-agent"])  # без него сервис отвечает 403
        self.assertEqual(sent["body"]["from"], "Diasporain <login@example.test>")
        self.assertEqual(
            (sent["body"]["to"], sent["body"]["subject"], sent["body"]["text"]),
            (["a@example.com"], "Тема в две строки", "Текст"),
        )
        self.assertIn("<p>Текст</p>", sent["body"]["html"])


@override_settings(MAIL_ENABLED=False)
class WithoutMailTest(LoginBase):
    """Как сайт работает сейчас: писем не отправляет, войти можно через Telegram и Google."""

    def google_sign_in(self):
        query = parse_qs(urlparse(self.client.get("/login/google/")["Location"]).query)
        with mock.patch("web.google._exchange", return_value={"id_token": id_token(nonce=query["nonce"][0])}):
            self.client.get("/login/google/callback/", {"code": "c", "state": query["state"][0]})
        return self.who()

    def test_no_trace_of_email_sign_in(self):
        page = self.client.get("/login/?lang=ru", HTTP_USER_AGENT=CHROME)
        self.assertContains(page, 'href="/login/google/"')
        self.assertContains(page, "https://t.me/test_bot?start=login_")
        self.assertNotContains(page, "/login/email/")
        self.assertNotContains(page, "По почте")
        self.assertEqual(self.ask_code().status_code, 404)
        self.assertEqual(len(django_mail.outbox), 0)

    def test_google_owner_is_asked_to_link_telegram(self):
        owner = self.google_sign_in()
        self.assertEqual((owner.google_sub, owner.email), ("1099", "olena@gmail.com"))
        salon = self.listing(owner)
        page = self.client.get("/my/?lang=ru")
        self.assertContains(page, "приходят только в Telegram, а он ещё не привязан")
        self.assertContains(page, 'href="/my/link/telegram/"')
        self.assertContains(page, "Уведомления о ваших объявлениях и отзывах приходят в Telegram.")
        self.assertNotContains(page, "Ваша почта")  # строки почты и слов про письма в кабинете нет
        self.assertNotContains(page, "на почту")
        # уведомления такому владельцу никуда не уходят и очередь не останавливают
        Business.objects.filter(id=salon.id).update(owner_notified=False)
        bot = Bot()
        async_to_sync(worker.notify_owners)(Postman(bot))
        self.assertEqual((bot.sent, len(django_mail.outbox)), ([], 0))
        self.assertTrue(Business.objects.get(id=salon.id).owner_notified)
        # привязал Telegram — просьба исчезла, уведомления пошли в чат
        fresh = TelegramUser.objects.create(telegram_id=8201, first_name="Олена")
        self.client.get("/my/link/telegram/")
        SiteLogin.confirm(self.client.session["login_token"], fresh.id)
        self.client.get("/login/check/")
        owner.refresh_from_db()
        self.assertEqual(owner.chat, 8201)
        self.assertNotContains(self.client.get("/my/?lang=ru"), "он ещё не привязан")
        Business.objects.filter(id=salon.id).update(owner_notified=False)
        async_to_sync(worker.notify_owners)(Postman(bot))
        self.assertEqual(bot.sent[0][0], 8201)

    def test_telegram_user_sees_no_request(self):
        owner = TelegramUser.objects.create(telegram_id=8202, first_name="Оксана")
        self.login(owner)
        page = self.client.get("/my/?lang=ru")
        self.assertNotContains(page, "он ещё не привязан")
        self.assertContains(page, 'href="/login/google/"')  # Google можно добавить вторым способом

    def test_privacy_policy_matches_enabled_methods(self):
        page = self.client.get("/privacy/?lang=ru")
        self.assertContains(page, "Вход через Google:")
        self.assertContains(page, "писем на эту почту не отправляем")
        self.assertContains(page, "Google — если вы входите через Google;")
        self.assertNotContains(page, "Код из письма")
        self.assertNotContains(page, "почтовому сервису")
        with self.settings(GOOGLE_LOGIN=False):
            page = self.client.get("/privacy/?lang=ru")
            self.assertNotContains(page, "Google")
        with self.settings(MAIL_ENABLED=True):
            page = self.client.get("/privacy/?lang=ru")
            self.assertContains(page, "Вход по почте или через Google:")
            self.assertContains(page, "почтовому сервису")
        for lang, text in (("uk", "листів на цю пошту не надсилаємо"), ("en", "we do not send emails to this address")):
            self.assertContains(self.client.get(f"/privacy/?lang={lang}"), text)
