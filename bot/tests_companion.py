"""Тесты бота-помощника с базой, но без Telegram: обработчики вызываются напрямую,
а вместо сообщений, кнопок и самого бота — простые записывающие заглушки.
Запуск: python manage.py test bot"""

import re
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from asgiref.sync import async_to_sync
from django.conf import settings
from django.core.management import call_command
from django.db import connections
from django.test import TestCase, override_settings
from django.utils import timezone

from catalog import companion
from catalog.models import (
    BotState,
    Business,
    Category,
    CategoryGroup,
    City,
    Complaint,
    ContactClick,
    Review,
    SiteLogin,
    Subscription,
    TelegramUser,
)

from . import db, worker
from . import keyboards as kb
from .handlers import admin, auth_only, inline, moderation, owner, rating, subs
from .states import ModForm, RateForm

ADMIN_ID = 9001


class Chat:
    """Записывает всё, что бот ответил в чате: (вид, текст, кнопки)."""

    def __init__(self, telegram_id, language="ru"):
        self.person = SimpleNamespace(
            id=telegram_id, language_code=language, username="", first_name="Тест", is_bot=False
        )
        self.log = []

    def message(self, text="", reply_markup=None):
        return Message(self, text, reply_markup)

    def press(self, data="", reply_markup=None):
        return SimpleNamespace(
            data=data, from_user=self.person, message=self.message(reply_markup=reply_markup), answer=self._alert
        )

    async def _alert(self, text=None, show_alert=False, **kwargs):
        if text:
            self.log.append(("alert", text, None))

    def texts(self, kind=None):
        return [text for what, text, _markup in self.log if text and (kind is None or what == kind)]

    @property
    def last(self):
        return self.log[-1]


class Message:
    def __init__(self, chat, text="", reply_markup=None):
        self._chat, self.text, self.reply_markup = chat, text, reply_markup
        self.from_user = chat.person
        self.chat = SimpleNamespace(id=chat.person.id, type="private")

    async def answer(self, text, reply_markup=None, **kwargs):
        self._chat.log.append(("answer", text, reply_markup))
        return Message(self._chat, text, reply_markup)

    reply = answer

    async def edit_text(self, text, reply_markup=None, **kwargs):
        self._chat.log.append(("edit", text, reply_markup))

    async def edit_reply_markup(self, reply_markup=None, **kwargs):
        self._chat.log.append(("markup", "", reply_markup))


class State:
    def __init__(self):
        self.state, self.data = None, {}

    async def set_state(self, state=None):
        self.state = state

    async def update_data(self, **kwargs):
        self.data.update(kwargs)

    async def get_data(self):
        return dict(self.data)

    async def clear(self):
        self.state, self.data = None, {}


class Bot:
    def __init__(self):
        self.sent, self.menu_buttons = [], []

    async def send_message(self, chat_id, text, reply_markup=None, **kwargs):
        self.sent.append((chat_id, text, reply_markup))

    async def set_chat_menu_button(self, **kwargs):
        self.menu_buttons.append(kwargs)

    async def me(self):
        return SimpleNamespace(username="test_bot")


def buttons(markup):
    """Все кнопки клавиатуры одним списком."""
    return [button for row in (markup.inline_keyboard if markup else []) for button in row]


def labels(markup):
    return [button.text for button in buttons(markup)]


def run(handler, *args, **kwargs):
    return async_to_sync(handler)(*args, **kwargs)


@override_settings(
    BOT_MODE="auth",
    SITE_URL="https://example.test",
    TELEGRAM_ADMIN_IDS=[ADMIN_ID],
    ADMIN_LANGUAGE="ru",
    SITE_DEFAULT_LANG="ru",
    PROJECT_NAME="Diasporain",
    SUPPORT_CONTACT="@support",
)
class CompanionBotTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_hu", "--demo", verbosity=0)
        Business.objects.update(translation_status="done", subs_sent=True)
        cls.budapest = City.objects.get(slug="budapest")
        cls.jobs = CategoryGroup.objects.get(slug="jobs")
        cls.salon = Business.objects.get(name="Демо: Перукарня «Оксана»")
        cls.job = Business.objects.get(name="Демо: Повар в кафе")
        cls.concert = Business.objects.get(name="Демо: Вечер живой музыки")

    def person(self, telegram_id, language="ru", saved_language=""):
        """Чат и пользователь бота (как его видит обработчик)."""
        chat = Chat(telegram_id, language)
        user = run(db.ensure_user, telegram_id, "", "Тест")
        if saved_language:
            run(db.set_language, user.id, saved_language)
            user = user.with_lang(saved_language)
        return chat, user

    def start(self, chat, user, args="", bot=None, state=None):
        message = chat.message("/start " + args)
        run(auth_only.cmd_start, message, user, state or State(), SimpleNamespace(args=args or None), bot or Bot())

    def pending(self, name, owner_language="uk"):
        owner = TelegramUser.objects.create(telegram_id=7100 + Business.objects.count(), language=owner_language)
        business = Business(
            owner=owner,
            country=self.budapest.country,
            city=self.budapest,
            name=name,
            phone="+36 1 000 0000",
            category=Category.objects.get(slug="hairdressers"),
        )
        business.set_description("Стрижки и окрашивание", "ru")
        business.save()
        return business

    # --- меню, язык, вход ---

    def test_start_shows_menu_with_catalog_button(self):
        chat, user = self.person(5001, language="uk")
        bot = Bot()
        self.start(chat, user, bot=bot)
        _kind, text, markup = chat.last
        self.assertIn("Це бот каталогу Diasporain", text)
        self.assertIn("/help", text)  # что умеет бот, теперь рассказывает /help, а не приветствие
        catalog, add, mine, my_subs, language = buttons(markup)
        self.assertEqual(catalog.web_app.url, "https://example.test/app/")  # сайт внутри Telegram, уже со входом
        # анкета тоже внутри Telegram: /app/ входит на сайт сам и открывает /my/new/
        self.assertEqual(
            (add.text, add.web_app.url), ("Додати оголошення", "https://example.test/app/?next=%2Fmy%2Fnew%2F")
        )
        self.assertEqual(
            [mine.callback_data, my_subs.callback_data, language.callback_data],
            [kb.MENU_MY, kb.MENU_SUBS, kb.MENU_LANG],
        )
        self.assertEqual(bot.menu_buttons[0]["chat_id"], 5001)
        self.assertEqual(bot.menu_buttons[0]["menu_button"].web_app.url, "https://example.test/app/")
        # любое другое сообщение — та же подсказка с меню, без «каталога в чате»
        run(auth_only.any_message, chat.message("привіт"), user, State())
        self.assertIn("не веду листування", chat.last[1])
        self.assertEqual(len(buttons(chat.last[2])), 5)

    def test_add_links_open_the_form_in_telegram(self):
        # ссылки из приглашений: t.me/<бот>?start=add, add_job, add_housing, add_event
        chat, user = self.person(5005, language="ru")
        bot = Bot()
        for arg, url in (
            ("add", "https://example.test/app/?next=%2Fmy%2Fnew%2F"),
            ("add_job", "https://example.test/app/?next=%2Fmy%2Fnew%2F%3Fkind%3Djob"),
            ("add_housing", "https://example.test/app/?next=%2Fmy%2Fnew%2F%3Fkind%3Dhousing"),
            ("add_event", "https://example.test/app/?next=%2Fmy%2Fnew%2F%3Fkind%3Devent"),
        ):
            self.start(chat, user, arg, bot=bot)
            self.assertIn("Размещение в Diasporain бесплатное", chat.last[1])
            (button,) = buttons(chat.last[2])
            self.assertEqual((button.text, button.web_app.url), ("Добавить объявление", url))
        self.assertEqual(bot.menu_buttons[-1]["menu_button"].web_app.url, "https://example.test/app/")
        # без https-адреса — обычная ссылка на сайт не получится (Telegram её не примет), но текст приходит
        with self.settings(SITE_URL="http://localhost:8000"):
            self.start(chat, user, "add_job", bot=Bot())
        self.assertIn("Размещение в Diasporain бесплатное", chat.last[1])
        self.assertIsNone(chat.last[2])

    def test_without_https_site_there_is_no_web_app_button(self):
        chat, user = self.person(5002)
        with self.settings(SITE_URL="http://localhost:8000"):
            bot = Bot()
            self.start(chat, user, bot=bot)
        self.assertEqual([b.callback_data for b in buttons(chat.last[2])], [kb.MENU_MY, kb.MENU_SUBS, kb.MENU_LANG])
        self.assertEqual(bot.menu_buttons, [])

    def test_language_choice_is_saved(self):
        chat, user = self.person(5003)
        run(auth_only.cmd_lang, chat.message("/lang"))
        self.assertEqual(len(buttons(chat.last[2])), 3)
        bot = Bot()
        run(auth_only.on_language, chat.press(), kb.LangCb(code="en"), user, bot)
        self.assertEqual(TelegramUser.objects.get(telegram_id=5003).language, "en")
        self.assertIn("Language set: English.", chat.texts())
        self.assertIn("This is the bot of the Diasporain directory", chat.last[1])
        self.assertEqual(bot.menu_buttons[0]["menu_button"].text, "Directory")

    def test_login_link_asks_to_confirm(self):
        chat, user = self.person(5004)
        login = SiteLogin.start()
        self.start(chat, user, f"login_{login.token}")
        self.assertIn("Войти на сайт Diasporain?", chat.last[1])
        yes, no = buttons(chat.last[2])
        self.assertEqual((yes.callback_data, no.callback_data), (f"login:{login.token}", "login:no"))
        run(auth_only.on_login_confirm, chat.press(yes.callback_data), user)
        login.refresh_from_db()
        self.assertEqual(login.user_id, user.id)
        self.assertIn("Вы вошли на сайт", chat.last[1])

    # --- «Мои объявления» ---

    def test_my_listings_renew_and_hide(self):
        chat, user = self.person(5010)
        run(owner.cmd_my, chat.message("/my"), user)
        self.assertIn("пока нет объявлений", chat.last[1])
        self.assertEqual(buttons(chat.last[2])[0].web_app.url, "https://example.test/app/?next=%2Fmy%2Fnew%2F")

        Business.objects.filter(pk__in=[self.job.pk, self.salon.pk]).update(owner_id=user.id)
        Business.objects.filter(pk=self.job.pk).update(expires_at=timezone.now() - timedelta(hours=2))
        run(owner.cmd_my, chat.message("/my"), user)
        names = labels(chat.last[2])
        self.assertIn("Демо: Повар в кафе — срок показа истёк", names)
        self.assertIn("Демо: Перукарня «Оксана» — опубликовано", names)

        run(owner.on_listing, chat.press(), kb.MyCb(id=self.job.id, action="open"), user)
        _kind, text, markup = chat.last
        self.assertIn("Срок показа закончился", text)
        self.assertEqual(buttons(markup)[0].callback_data, kb.MyCb(id=self.job.id, action="renew").pack())
        self.assertNotIn("https://example.test/b/", [b.url or "" for b in buttons(markup)][1])  # истёкшее не открыть

        run(owner.on_listing, chat.press(), kb.MyCb(id=self.job.id, action="renew"), user)
        self.job.refresh_from_db()
        self.assertFalse(self.job.is_expired())
        self.assertTrue(any("продлено до" in text for text in chat.texts("answer")))
        self.assertIn("Показывается до", chat.last[1])  # карточка обновилась
        self.assertIn(f"https://example.test/b/{self.job.id}/", [b.url for b in buttons(chat.last[2])])

        run(owner.on_listing, chat.press(), kb.MyCb(id=self.salon.id, action="hide"), user)
        self.assertEqual(Business.objects.get(pk=self.salon.pk).status, "hidden")
        self.assertIn("скрыто", chat.last[1])
        run(owner.on_listing, chat.press(), kb.MyCb(id=self.salon.id, action="show"), user)
        self.assertEqual(Business.objects.get(pk=self.salon.pk).status, "approved")

        # чужое объявление продлить нельзя
        stranger_chat, stranger = self.person(5011)
        Business.objects.filter(pk=self.job.pk).update(expires_at=timezone.now() - timedelta(hours=2))
        run(owner.on_listing, stranger_chat.press(), kb.MyCb(id=self.job.id, action="renew"), stranger)
        self.assertEqual(stranger_chat.last[0], "alert")
        self.assertTrue(Business.objects.get(pk=self.job.pk).is_expired())

    def test_expiry_reminder_has_renew_button(self):
        chat, user = self.person(5012, saved_language="ru")
        Business.objects.filter(pk=self.job.pk).update(
            owner_id=user.id, expires_at=timezone.now() + timedelta(days=1), expiry_notified=False
        )
        bot = Bot()
        run(worker.notify_owners_about_expiry, bot)
        ((chat_id, text, markup),) = bot.sent
        self.assertEqual(chat_id, 5012)
        self.assertIn("кнопкой ниже", text)
        renew = buttons(markup)[0]
        self.assertEqual(renew.callback_data, kb.MyCb(id=self.job.id, action="rr").pack())
        # нажатие под напоминанием продлевает и убирает кнопку
        run(owner.on_listing, chat.press(reply_markup=markup), kb.MyCb(id=self.job.id, action="rr"), user)
        self.job.refresh_from_db()
        self.assertGreater(self.job.expires_at, timezone.now() + timedelta(days=29))
        self.assertEqual(chat.last, ("markup", "", None))

    # --- отклонение с причиной ---

    def test_reject_with_standard_reason(self):
        business = self.pending("Салон «Весна»", owner_language="uk")
        chat, moderator = self.person(ADMIN_ID)
        card = kb.card(
            [("Instagram", "https://instagram.com/vesna")], extra_rows=[kb.moderation_row(business.id, "ru")]
        )
        state = State()
        run(
            moderation.on_moderate,
            chat.press(reply_markup=card),
            kb.ModCb(id=business.id, action="reject"),
            moderator,
            state,
        )
        shown = chat.last[2]
        self.assertEqual(labels(shown)[0], "Instagram")  # ссылки объявления остались
        self.assertIn("Нет контактов", labels(shown))
        self.assertIn("Своя причина", labels(shown))
        self.assertEqual(Business.objects.get(pk=business.pk).status, "pending")  # пока ничего не решено

        run(
            moderation.on_moderate,
            chat.press(reply_markup=shown),
            kb.ModCb(id=business.id, action="r_contacts"),
            moderator,
            state,
        )
        business.refresh_from_db()
        self.assertEqual(business.status, "rejected")
        # владельцу причина уйдёт на его языке, админ видит её на своём
        self.assertTrue(business.reject_reason.startswith("Немає контактів"))
        self.assertIn("Причина: Нет контактов или они не работают", chat.last[1])
        self.assertFalse(business.owner_notified)

        bot = Bot()
        run(worker.notify_owners, bot)
        self.assertIn("Причина: Немає контактів", bot.sent[0][1])
        self.assertIn("https://example.test/my/", bot.sent[0][1])

    def test_reject_with_custom_reason_and_back(self):
        business = self.pending("Салон «Лето»")
        chat, moderator = self.person(ADMIN_ID)
        state = State()
        card = kb.moderation(business.id, "ru")
        run(
            moderation.on_moderate,
            chat.press(reply_markup=card),
            kb.ModCb(id=business.id, action="reject"),
            moderator,
            state,
        )
        run(
            moderation.on_moderate,
            chat.press(reply_markup=chat.last[2]),
            kb.ModCb(id=business.id, action="back"),
            moderator,
            state,
        )
        self.assertEqual(labels(chat.last[2]), ["Одобрить", "Отклонить"])

        run(
            moderation.on_moderate,
            chat.press(reply_markup=card),
            kb.ModCb(id=business.id, action="custom"),
            moderator,
            state,
        )
        self.assertEqual(state.state, ModForm.reason)
        self.assertIn(f"#{business.id}", chat.last[1])
        run(moderation.on_custom_reason, chat.message("Фото  чужого салона,\nзамените на свои"), moderator, state)
        business.refresh_from_db()
        self.assertEqual(
            (business.status, business.reject_reason), ("rejected", "Фото чужого салона, замените на свои")
        )
        self.assertIsNone(state.state)
        # повторное нажатие на старую кнопку ничего не меняет
        run(
            moderation.on_moderate,
            chat.press(reply_markup=card),
            kb.ModCb(id=business.id, action="approve"),
            moderator,
            state,
        )
        self.assertEqual(Business.objects.get(pk=business.pk).status, "rejected")
        self.assertIn("уже рассмотрена", chat.texts("alert")[-1])

    def test_bot_texts_have_no_emoji(self):
        import re

        from .texts import LANG_PROMPT, TEXTS

        emoji = re.compile(r"[\U0001F000-\U0001FAFF\u2600-\u26FF\u2700-\u27BF\u2B00-\u2BFF\u2300-\u23FF\uFE0F]")
        found = {
            key: text
            for key, variants in TEXTS.items()
            for text in variants.values()
            if emoji.search(text.replace("✓", ""))
        }
        self.assertEqual(found, {})
        self.assertIsNone(emoji.search(LANG_PROMPT))

    # --- без проверки до публикации (PREMODERATION=0) ---

    @override_settings(PREMODERATION=False)
    def test_listing_published_without_review_still_comes_to_admin(self):
        business = self.pending("Магазин «Сразу»", owner_language="uk")
        business.submit()  # так объявление сохраняет анкета сайта
        business.save()
        self.assertEqual((business.status, business.admin_notified), ("approved", False))
        bot = Bot()
        run(worker.notify_admins_about_site_listings, bot)
        ((chat_id, text, markup),) = bot.sent
        self.assertEqual(chat_id, ADMIN_ID)
        self.assertIn(f"Новое объявление #{business.id} — уже на сайте", text)
        self.assertEqual(labels(markup)[-2:], ["Оставить", "Снять с сайта"])
        run(worker.notify_admins_about_site_listings, bot)
        self.assertEqual(len(bot.sent), 1)  # второй раз карточка не приходит

        # «Оставить»: ничего не меняется, кнопки убираются
        chat, moderator = self.person(ADMIN_ID)
        state = State()
        run(
            moderation.on_moderate,
            chat.press(reply_markup=markup),
            kb.ModCb(id=business.id, action="approve"),
            moderator,
            state,
        )
        self.assertEqual(Business.objects.get(pk=business.pk).status, "approved")
        self.assertIn("Оставлено на сайте", chat.last[1])

        # правка владельца: объявление остаётся на сайте, админу приходит «изменено»
        Business.objects.filter(pk=business.pk).update(created_at=timezone.now() - timedelta(hours=2))
        business.refresh_from_db()
        business.phone = "+36 1 999 9999"
        business.submit()
        business.save()
        self.assertEqual(business.status, "approved")
        run(worker.notify_admins_about_site_listings, bot)
        self.assertIn(f"Объявление #{business.id} изменено — уже на сайте", bot.sent[-1][1])

        # «Снять с сайта» с причиной: объявление отклонено, владелец узнаёт причину на своём языке
        card = bot.sent[-1][2]
        run(
            moderation.on_moderate,
            chat.press(reply_markup=card),
            kb.ModCb(id=business.id, action="reject"),
            moderator,
            state,
        )
        self.assertIn("Не по правилам", labels(chat.last[2]))
        run(
            moderation.on_moderate,
            chat.press(reply_markup=chat.last[2]),
            kb.ModCb(id=business.id, action="back"),
            moderator,
            state,
        )
        self.assertEqual(labels(chat.last[2]), ["Оставить", "Снять с сайта"])
        run(
            moderation.on_moderate,
            chat.press(reply_markup=card),
            kb.ModCb(id=business.id, action="r_rules"),
            moderator,
            state,
        )
        business.refresh_from_db()
        self.assertEqual(business.status, "rejected")
        self.assertFalse(business.owner_notified)
        self.assertIn("Отклонено", chat.last[1])

        # отклонённое после правки ждёт решения даже без проверки до публикации
        business.submit()
        business.save()
        self.assertEqual(business.status, "pending")
        run(worker.notify_admins_about_site_listings, bot)
        self.assertIn(f"Заявка #{business.id} изменена", bot.sent[-1][1])
        self.assertEqual(labels(bot.sent[-1][2])[-2:], ["Одобрить", "Отклонить"])

    @override_settings(PREMODERATION=True)
    def test_with_review_published_listing_cannot_be_taken_down_from_old_card(self):
        business = self.pending("Салон «Зима»")
        business.submit()
        business.save()
        self.assertEqual(business.status, "pending")
        chat, moderator = self.person(ADMIN_ID)
        run(moderation.on_moderate, chat.press(), kb.ModCb(id=business.id, action="approve"), moderator, State())
        self.assertEqual(Business.objects.get(pk=business.pk).status, "approved")
        # другой админ жмёт «Отклонить» под своей копией заявки — она уже рассмотрена
        run(moderation.on_moderate, chat.press(), kb.ModCb(id=business.id, action="r_rules"), moderator, State())
        self.assertEqual(Business.objects.get(pk=business.pk).status, "approved")
        self.assertIn("уже рассмотрена", chat.texts("alert")[-1])

    def test_only_admin_moderates(self):
        business = self.pending("Салон «Осень»")
        chat, user = self.person(5020)
        run(moderation.on_moderate, chat.press(), kb.ModCb(id=business.id, action="approve"), user, State())
        self.assertEqual(chat.last[0], "alert")
        self.assertEqual(Business.objects.get(pk=business.pk).status, "pending")

    # --- подписки и напоминания ---

    def test_subscribe_from_site_link_and_in_bot(self):
        chat, user = self.person(5030)
        self.start(chat, user, companion.subscribe_payload("g", self.jobs.id, self.budapest.id, "HU"))
        self.assertIn("Подписка оформлена: Вакансии · Будапешт", chat.texts()[0])
        subscription = Subscription.objects.get(user_id=user.id)
        self.assertEqual(labels(chat.last[2]), ["Отписаться: Вакансии · Будапешт", "Подписаться на раздел"])
        self.start(chat, user, companion.subscribe_payload("g", self.jobs.id, self.budapest.id, "HU"))
        self.assertTrue(any("Вы уже подписаны" in text for text in chat.texts()))
        self.start(chat, user, "sub_g999999_0_HU")
        self.assertIn("Такого раздела больше нет", chat.last[1])

        # выбор раздела и города прямо в боте
        run(subs.on_subscription, chat.press(), kb.SubCb(a="add"), user)
        self.assertEqual(len(buttons(chat.last[2])), CategoryGroup.objects.filter(is_active=True).count() + 1)
        housing = CategoryGroup.objects.get(slug="housing")
        run(subs.on_subscription, chat.press(), kb.SubCb(a="g", t=housing.id), user)
        self.assertIn("в каком городе?", chat.last[1])
        self.assertEqual(buttons(chat.last[2])[0].callback_data, kb.SubCb(a="s", t=housing.id, c=0).pack())
        run(subs.on_subscription, chat.press(), kb.SubCb(a="s", t=housing.id, c=0), user)
        self.assertEqual(Subscription.objects.filter(user_id=user.id).count(), 2)
        self.assertTrue(any("Жильё · Венгрия" in text for text in chat.texts("answer")))

        run(subs.on_subscription, chat.press(), kb.SubCb(a="off", t=subscription.id), user)
        self.assertEqual(Subscription.objects.filter(user_id=user.id).count(), 1)
        self.assertEqual(labels(chat.last[2])[0], "Отписаться: Жильё · Венгрия")

    def test_event_reminder_from_site_link(self):
        chat, user = self.person(5040)
        Business.objects.filter(pk=self.concert.pk).update(starts_at=timezone.now() + timedelta(days=4))
        self.start(chat, user, f"rem_{self.concert.id}")
        self.assertIn("Напомню за день до начала: «Демо: Вечер живой музыки»", chat.last[1])
        self.assertEqual(buttons(chat.last[2])[0].url, f"https://example.test/b/{self.concert.id}/")
        self.start(chat, user, f"rem_{self.concert.id}")
        self.assertIn("Напоминание уже стоит", chat.last[1])
        self.start(chat, user, f"rem_{self.salon.id}")
        self.assertIn("Событие не найдено", chat.last[1])
        self.start(chat, user, "rem_abc")
        self.assertIn("Событие не найдено", chat.last[1])

    # --- оценка после обращения ---

    def test_rating_by_button_then_words(self):
        chat, user = self.person(5050)
        state = State()
        run(rating.on_rate, chat.press(), kb.RateCb(id=self.salon.id, v=5), user, state)
        review = Review.objects.get(business=self.salon, author_id=user.id)
        self.assertEqual((review.rating, review.text), (5, ""))
        self.assertIn("Оценка ★★★★★", chat.last[1])
        self.assertEqual(state.state, RateForm.text)
        run(rating.on_rate_text, chat.message("  Быстро и   аккуратно "), user, state)
        review.refresh_from_db()
        self.assertEqual(review.text, "Быстро и аккуратно")
        self.assertIsNone(state.state)
        self.assertIn("отзыв дополнен", chat.last[1])

        other_chat, other = self.person(5051)
        run(rating.on_rate, other_chat.press(), kb.RateCb(id=self.salon.id, v=0), other, State())
        self.assertIn("спасибо за ответ", other_chat.last[1])
        self.assertFalse(Review.objects.filter(business=self.salon, author_id=other.id).exists())
        run(rating.on_rate, other_chat.press(), kb.RateCb(id=999999, v=4), other, State())
        self.assertIn("Не получилось сохранить оценку", other_chat.last[1])

    # --- админу: жалобы и сводка ---

    def test_admin_decides_complaint(self):
        reporter_chat, reporter = self.person(5060)
        _owner_chat, salon_owner = self.person(5061, saved_language="ru")
        Business.objects.filter(pk=self.salon.pk).update(owner_id=salon_owner.id)
        complaint = companion.add_complaint(reporter.id, self.salon.id, "closed", "Там теперь кофейня")
        chat, moderator = self.person(ADMIN_ID)
        run(admin.on_complaint, reporter_chat.press(), kb.CmpCb(id=complaint.id, a="hide"), reporter)
        self.assertEqual(reporter_chat.last[0], "alert")  # не админ
        self.assertEqual(Complaint.objects.get(pk=complaint.pk).status, "new")

        run(admin.on_complaint, chat.press(), kb.CmpCb(id=complaint.id, a="hide"), moderator)
        self.assertEqual(Complaint.objects.get(pk=complaint.pk).status, "hidden")
        salon = Business.objects.get(pk=self.salon.pk)
        self.assertEqual(salon.status, "rejected")
        self.assertIn("не работает или неактуально", salon.reject_reason)
        self.assertIn("Скрыто", chat.last[1])
        run(admin.on_complaint, chat.press(), kb.CmpCb(id=complaint.id, a="keep"), moderator)
        self.assertIn("уже рассмотрели", chat.texts("alert")[-1])

    def test_stats_command_is_for_admins(self):
        chat, user = self.person(5070)
        run(admin.cmd_stats, chat.message("/stats"), user)
        self.assertEqual(chat.last[1], "Только для админов.")
        admin_chat, moderator = self.person(ADMIN_ID)
        run(admin.cmd_stats, admin_chat.message("/stats"), moderator)
        self.assertIn("Сводка за 7 дней", admin_chat.last[1])
        self.assertIn("Всего в каталоге: 29", admin_chat.last[1])

    # --- поиск из любого чата ---

    def test_inline_search_returns_cards_with_links(self):
        answers = []

        async def answer(results, **kwargs):
            answers.append((results, kwargs))

        person = SimpleNamespace(id=5080, language_code="ru")
        run(inline.on_inline_query, SimpleNamespace(query="перукарня будапешт", from_user=person, answer=answer), Bot())
        results, options = answers[-1]
        self.assertEqual([r.title for r in results], ["Демо: Перукарня «Оксана»"])
        card = results[0]
        url = f"https://example.test/b/{self.salon.id}/"
        # под карточкой — объявление на сайте и сам бот: люди в чате видят, откуда она и как пользоваться
        self.assertEqual(
            [(b.text, b.url) for b in buttons(card.reply_markup)],
            [("Открыть объявление", url), ("Открыть бота Diasporain", "https://t.me/test_bot")],
        )
        self.assertIn("<b>Демо: Перукарня «Оксана»</b>", card.input_message_content.message_text)
        self.assertTrue(card.input_message_content.message_text.endswith(f'<a href="{url}">Diasporain</a> · @test_bot'))
        self.assertTrue(card.thumbnail_url.startswith("https://example.test/media/"))
        self.assertTrue(options["is_personal"])
        self.assertFalse(TelegramUser.objects.filter(telegram_id=5080).exists())  # ищущих в базу не пишем

        run(inline.on_inline_query, SimpleNamespace(query="такого точно нет", from_user=person, answer=answer), Bot())
        results, options = answers[-1]
        self.assertEqual(results, [])
        self.assertEqual(options["button"].start_parameter, "menu")

    # --- воркер: рассылки бота-помощника ---

    def test_worker_delivers_everything_once(self):
        reader_chat, reader = self.person(5090, saved_language="ru")
        owner_chat, owner_user = self.person(5091, saved_language="uk")
        # подписка читателя на вакансии Будапешта, новое объявление от владельца
        companion.subscribe(reader.id, "g", self.jobs.id, self.budapest.id)
        Subscription.objects.update(created_at=timezone.now() - timedelta(minutes=5))
        job = Business(
            owner_id=owner_user.id,
            country=self.budapest.country,
            city=self.budapest,
            name="Бариста в кофейню",
            category=Category.objects.get(slug="jobs-food"),
            phone="+36 1 111 1111",
            details={"salary_from": 350000, "salary_currency": "HUF", "salary_period": "month"},
        )
        for code in ("uk", "ru", "en"):
            setattr(job, f"description_{code}", "Ищем бариста в кофейню в центре")
        job.approve()
        job.owner_notified = True
        job.save()
        # напоминание о событии, которое завтра
        Business.objects.filter(pk=self.concert.pk).update(starts_at=timezone.now() + timedelta(days=3))
        companion.add_event_reminder(reader.id, self.concert.id, "ru")
        Business.objects.filter(pk=self.concert.pk).update(starts_at=timezone.now() + timedelta(hours=20))
        # контакты салона открыты восемь дней назад
        companion.record_contact_click(reader.id, self.salon.id)
        ContactClick.objects.update(created_at=timezone.now() - timedelta(days=8))
        # жалоба, заявка на продвижение, партнёрство кончается через три дня
        cafe = Business.objects.get(name="Демо: Кафе «Варенична»")
        complaint = companion.add_complaint(reader.id, cafe.id, "wrong", "Телефон не отвечает")
        Business.objects.filter(is_partner=True).update(partner_until=None)
        Business.objects.filter(pk=cafe.pk).update(
            owner_id=owner_user.id, is_partner=True, partner_until=timezone.localdate() + timedelta(days=3)
        )
        companion.add_promo_request(owner_user.id, cafe.id, "verified")

        bot = Bot()
        now = timezone.localtime()
        with self.settings(ADMIN_STATS_WEEKDAY=now.weekday(), ADMIN_STATS_HOUR=0):
            run(worker.companion_tick, bot)
            by_chat = {}
            for chat_id, text, markup in bot.sent:
                by_chat.setdefault(chat_id, []).append((text, markup))

            reader_texts = [text for text, _ in by_chat[5090]]
            self.assertEqual(len(reader_texts), 3)
            self.assertIn("Новое в разделе «Вакансии · Будапешт»", reader_texts[0])
            self.assertIn("<b>Бариста в кофейню</b>", reader_texts[0])
            self.assertIn("350", reader_texts[0])  # зарплата — в карточке
            open_button, unsubscribe = buttons(by_chat[5090][0][1])
            self.assertEqual(open_button.url, f"https://example.test/b/{job.id}/")
            self.assertTrue(unsubscribe.callback_data.startswith("sub:bye:"))
            self.assertIn("Напоминание: «Демо: Вечер живой музыки»", reader_texts[1])
            self.assertIn("Неделю назад вы смотрели контакты «Демо: Перукарня «Оксана»»", reader_texts[2])
            self.assertEqual(len(buttons(by_chat[5090][2][1])), 6)  # пять оценок и «не обращался»

            self.assertEqual([text for text, _ in by_chat[5091]][0][:12], "Партнерство ")  # владельцу — на его языке
            self.assertIn("@support", by_chat[5091][0][0])

            admin_texts = [text for text, _ in by_chat[ADMIN_ID]]
            self.assertIn(f"Жалоба #{complaint.id} на объявление «Демо: Кафе «Варенична»»", admin_texts[0])
            self.assertIn("Причина: неверные данные", admin_texts[0])
            self.assertIn("«Телефон не отвечает»", admin_texts[0])
            self.assertEqual(labels(by_chat[ADMIN_ID][0][1])[:2], ["Скрыть", "Оставить"])
            self.assertIn("Заявка на продвижение", admin_texts[1])
            self.assertIn("знак «Проверено»", admin_texts[1])
            self.assertIn("Партнёрство", admin_texts[2])
            self.assertIn("Сводка за 7 дней", admin_texts[3])

            # второй круг ничего не повторяет
            sent = len(bot.sent)
            run(worker.companion_tick, bot)
            self.assertEqual(len(bot.sent), sent)

        # «Отписаться» под присланным объявлением: подписка удаляется, кнопка «Открыть» остаётся
        subscription = Subscription.objects.get(user_id=reader.id)
        markup = by_chat[5090][0][1]
        run(subs.on_subscription, reader_chat.press(reply_markup=markup), kb.SubCb(a="bye", t=subscription.id), reader)
        self.assertFalse(Subscription.objects.filter(user_id=reader.id).exists())
        self.assertEqual(labels(reader_chat.last[2]), ["Открыть объявление"])


class FakeTranslator:
    """Переводчик без сети: отдаёт «[язык] текст» или ошибку."""

    enabled = True

    def __init__(self, error=""):
        self.error, self.last_error, self.calls, self.name_calls = error, "", 0, 0

    async def translate(self, text, source, target):
        self.calls += 1
        self.last_error = self.error
        return None if self.error else f"[{target}] {text}"

    async def translate_name(self, name, source, target):
        self.name_calls += 1
        self.last_error = self.error
        return None if self.error else f"{name} ({target})"


class TranslationRetryTest(TestCase):
    """Описания, которые не перевелись (ключ API добавили позже, сбой), воркер переводит сам."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_hu", verbosity=0)
        cls.budapest = City.objects.get(slug="budapest")

    def listing(self, name="Салон"):
        business = Business(city=self.budapest, category=Category.objects.get(slug="hairdressers"), name=name)
        business.set_description("Стрижки и окрашивание", "ru")
        business.approve()
        business.save()
        return business

    def test_listing_published_without_key_is_translated_once_key_appears(self):
        business = self.listing()
        run(worker._skip_translations)  # ключа нет: оригинал остаётся, перевод помечен «не удалось»
        business.refresh_from_db()
        self.assertEqual(business.translation_status, "failed")

        # ключ добавили и перезапустили воркер
        self.assertEqual(run(worker._requeue_failed_translations, force=True), 1)
        translator = FakeTranslator()
        run(worker.process_translations, translator)
        business.refresh_from_db()
        self.assertEqual(business.translation_status, "done")
        self.assertEqual(business.description_uk, "[uk] Стрижки и окрашивание")
        self.assertEqual(business.description_en, "[en] Стрижки и окрашивание")
        self.assertEqual(business.description_ru, "Стрижки и окрашивание")  # оригинал не тронут
        self.assertEqual(BotState.get(worker.TRANSLATE_ERROR_KEY), "")

    def test_failure_is_noted_for_admin_and_retried_once_a_day(self):
        business = self.listing()
        translator = FakeTranslator(error="HTTP 401: invalid x-api-key")
        run(worker.process_translations, translator)
        business.refresh_from_db()
        self.assertEqual(business.translation_status, "failed")
        self.assertEqual(business.description_uk, "")
        self.assertIn("HTTP 401: invalid x-api-key", BotState.get(worker.TRANSLATE_ERROR_KEY))

        self.assertEqual(run(worker._requeue_failed_translations), 1)  # первая попытка за сегодня
        Business.objects.filter(pk=business.pk).update(translation_status="failed")
        self.assertEqual(run(worker._requeue_failed_translations), 0)  # сегодня уже пробовали
        BotState.set(worker.TRANSLATE_RETRY_KEY, "2000-01-01")
        self.assertEqual(run(worker._requeue_failed_translations), 1)  # новый день — пробуем снова

    def test_only_listings_that_miss_a_language_are_requeued(self):
        done = self.listing("Готовый")
        Business.objects.filter(pk=done.pk).update(
            description_uk="Стрижки", description_en="Haircuts", translation_status="failed"
        )
        hidden = self.listing("Скрытый")
        Business.objects.filter(pk=hidden.pk).update(status="hidden", translation_status="failed")
        self.assertEqual(run(worker._requeue_failed_translations, force=True), 0)


class NameTranslationTest(TestCase):
    """Воркер переводит названия опубликованных объявлений на остальные языки сайта."""

    NAME = "Салон красоты «Оксана»"

    @classmethod
    def setUpTestData(cls):
        call_command("seed_hu", verbosity=0)
        cls.budapest = City.objects.get(slug="budapest")

    def listing(self, **fields):
        category = Category.objects.get(slug="hairdressers")
        business = Business(city=self.budapest, category=category, name=self.NAME, **fields)
        business.set_description("Стрижки и окрашивание", "ru")
        business.approve()
        business.save()
        return business

    def names(self, business):
        business.refresh_from_db()
        return business.name_uk, business.name_ru, business.name_en

    def test_published_listing_gets_its_name_in_three_languages(self):
        business = self.listing()
        translator = FakeTranslator()
        run(worker.process_name_translations, translator)
        # язык оригинала получает название как написано, остальные — перевод
        self.assertEqual(self.names(business), (f"{self.NAME} (uk)", self.NAME, f"{self.NAME} (en)"))
        self.assertEqual(translator.name_calls, 2)
        self.assertEqual(business.get_name("en"), f"{self.NAME} (en)")
        self.assertEqual(business.name, self.NAME)

        run(worker.process_name_translations, translator)  # всё переведено — новых запросов нет
        self.assertEqual(translator.name_calls, 2)

    def test_translation_corrected_by_admin_is_kept(self):
        business = self.listing(name_en="Oksana Beauty Salon")
        run(worker.process_name_translations, FakeTranslator())
        self.assertEqual(self.names(business), (f"{self.NAME} (uk)", self.NAME, "Oksana Beauty Salon"))

    def test_listing_that_is_not_published_waits(self):
        business = self.listing()
        Business.objects.filter(pk=business.pk).update(status="pending")
        translator = FakeTranslator()
        run(worker.process_name_translations, translator)
        self.assertEqual(translator.name_calls, 0)
        self.assertEqual(self.names(business), ("", "", ""))

    def test_failure_saves_nothing_and_pauses_for_an_hour(self):
        business = self.listing()
        failing = FakeTranslator(error="HTTP 401: invalid x-api-key")
        with self.assertLogs("bot.worker", level="WARNING") as logs:
            run(worker.process_name_translations, failing)
        self.assertIn("HTTP 401: invalid x-api-key", logs.output[0])
        self.assertEqual(self.names(business), ("", "", ""))
        self.assertEqual(failing.name_calls, 1)  # после первой неудачи остальные языки не пробуем

        working = FakeTranslator()
        run(worker.process_name_translations, working)  # идёт пауза: в API не стучимся
        self.assertEqual(working.name_calls, 0)
        BotState.set(worker.NAME_RETRY_KEY, (timezone.now() - timedelta(minutes=1)).isoformat())
        run(worker.process_name_translations, working)  # пауза кончилась
        self.assertEqual(self.names(business), (f"{self.NAME} (uk)", self.NAME, f"{self.NAME} (en)"))

    def test_tourist_places_are_not_given_to_the_translator(self):
        # их названия на трёх языках ставит import_places из готового списка
        category = Category.objects.filter(parent__group__kind="place").first()
        place = Business(city=self.budapest, category=category, name="Рибальський бастіон (Halászbástya)")
        place.set_description("Оглядовий майданчик над Дунаєм", "uk")
        place.approve()
        place.save()
        translator = FakeTranslator()
        run(worker.process_name_translations, translator)
        self.assertEqual(translator.name_calls, 0)
        self.assertEqual(self.names(place), ("", "", ""))

    def test_answer_without_text_keeps_the_name_and_does_not_hold_the_queue(self):
        class Silent(FakeTranslator):
            async def translate_name(self, name, source, target):
                self.name_calls += 1
                self.last_error = "пустой ответ"
                return ""

        first, second = self.listing(), self.listing()
        silent = Silent()
        with self.assertLogs("bot.worker", level="WARNING") as logs:
            run(worker.process_name_translations, silent)
        self.assertIn("оставлено как написано", logs.output[0])
        self.assertEqual(self.names(first), (self.NAME, self.NAME, self.NAME))
        self.assertEqual(self.names(second), (self.NAME, self.NAME, self.NAME))
        self.assertEqual(silent.name_calls, 4)
        self.assertEqual(BotState.get(worker.NAME_RETRY_KEY), "")  # паузы нет: запросы проходят

    def test_restarted_worker_does_not_wait_for_the_pause_to_end(self):
        business = self.listing()
        with self.assertLogs("bot.worker", level="WARNING"):
            run(worker.process_name_translations, FakeTranslator(error="HTTP 529: overloaded"))
        self.assertTrue(BotState.get(worker.NAME_RETRY_KEY))
        run(worker._resume_names)
        run(worker.process_name_translations, FakeTranslator())
        self.assertEqual(self.names(business), (f"{self.NAME} (uk)", self.NAME, f"{self.NAME} (en)"))

    def test_name_changed_while_it_was_translated_gets_no_stale_translation(self):
        business = self.listing()
        run(worker._save_names, business.id, "Прежнее название", {"en": "Former name"})
        self.assertEqual(self.names(business), ("", "", ""))


class TranslatedOnceTest(TestCase):
    """Перевод по API делается один раз — когда объявление опубликовано — и хранится в базе.
    Страницы сайта читают готовый текст; сколько бы раз их ни открывали, переводчик не вызывается."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_hu", verbosity=0)
        cls.budapest = City.objects.get(slug="budapest")

    def created(self):
        """Объявление, как его создаёт автор на сайте: текст на одном языке и отправка."""
        category = Category.objects.get(slug="hairdressers")
        business = Business(city=self.budapest, category=category, name="Салон красоты")
        business.set_description("Стрижки и окрашивание", "ru")
        business.submit()
        business.save()
        return business

    def work(self, translator, passes=1):
        for _ in range(passes):
            run(worker.process_translations, translator)
            run(worker.process_name_translations, translator)

    @override_settings(PREMODERATION=False)
    def test_new_listing_is_translated_once_and_pages_read_the_stored_text(self):
        business = self.created()
        translator = FakeTranslator()
        self.work(translator)
        # два других языка сайта: по одному запросу на описание и на название
        self.assertEqual((translator.calls, translator.name_calls), (2, 2))
        business.refresh_from_db()
        self.assertEqual(business.translation_status, "done")
        self.assertEqual(business.description_uk, "[uk] Стрижки и окрашивание")
        self.assertEqual(business.description_en, "[en] Стрижки и окрашивание")
        self.assertEqual(business.name_en, "Салон красоты (en)")

        # воркер проходит снова и снова, страницу открывают на всех языках — новых запросов нет
        self.work(translator, passes=3)
        for lang in ("uk", "ru", "en"):
            for _ in range(2):
                self.assertEqual(self.client.get(f"/b/{business.id}/?lang={lang}").status_code, 200)
        page = self.client.get(f"/b/{business.id}/?lang=en")
        self.assertContains(page, "[en] Стрижки и окрашивание")
        self.assertContains(page, "Салон красоты (en)")
        self.assertEqual((translator.calls, translator.name_calls), (2, 2))

    @override_settings(PREMODERATION=True)
    def test_listing_waiting_for_the_moderator_is_not_translated_yet(self):
        business = self.created()
        self.assertEqual(business.status, "pending")
        translator = FakeTranslator()
        self.work(translator, passes=2)
        # отклонённое объявление так и не будет стоить ни одного запроса
        self.assertEqual((translator.calls, translator.name_calls), (0, 0))

        business.approve()
        business.save()
        self.work(translator, passes=2)
        self.assertEqual((translator.calls, translator.name_calls), (2, 2))

    @override_settings(PREMODERATION=False)
    def test_changed_text_is_translated_once_more_and_no_further(self):
        business = self.created()
        translator = FakeTranslator()
        self.work(translator)
        business.refresh_from_db()
        business.set_description("Стрижки, окрашивание и укладка", "ru")
        business.set_name("Салон «Оксана»")
        business.submit()
        business.save()
        self.work(translator, passes=3)
        self.assertEqual((translator.calls, translator.name_calls), (4, 4))
        business.refresh_from_db()
        self.assertEqual(business.description_en, "[en] Стрижки, окрашивание и укладка")
        self.assertEqual(business.name_en, "Салон «Оксана» (en)")

    @override_settings(PREMODERATION=False)
    def test_saving_without_changing_the_text_asks_for_nothing(self):
        business = self.created()
        translator = FakeTranslator()
        self.work(translator)
        business.refresh_from_db()
        business.phone = "+36 30 123 4567"  # владелец поправил телефон, текст прежний
        business.submit()
        business.save()
        self.work(translator, passes=2)
        self.assertEqual((translator.calls, translator.name_calls), (2, 2))

    def test_only_the_worker_knows_the_translation_api(self):
        # ни страницы сайта, ни модели, ни админка к переводчику не обращаются: он создаётся в bot/app.py
        # и передаётся воркеру, так что открытая страница не может стоить запроса
        root = Path(settings.BASE_DIR)
        for folder in ("web", "catalog", "core"):
            for path in sorted((root / folder).rglob("*.py")):
                source = path.read_text(encoding="utf-8")
                self.assertIsNone(
                    re.search(r"bot\.translation|from bot import[^\n]*translation|\bTranslator\(", source), path
                )


class StaleConnectionsTest(TestCase):
    """Бот и воркер закрывают протухшие соединения, но не соединение с открытой транзакцией."""

    def test_connection_inside_a_transaction_is_left_alone(self):
        wrapper = connections["default"]
        self.assertTrue(wrapper.in_atomic_block)  # каждый тест идёт в своей транзакции
        with mock.patch.object(wrapper, "close_if_unusable_or_obsolete") as close:
            db.close_stale_connections()
        close.assert_not_called()

    def test_idle_connection_is_checked(self):
        wrapper = connections["default"]
        with (
            mock.patch.object(wrapper, "in_atomic_block", False),
            mock.patch.object(wrapper, "close_if_unusable_or_obsolete") as close,
        ):
            db.close_stale_connections()
        close.assert_called_once_with()

    def test_database_still_answers_after_the_bot_meets_a_user(self):
        user = run(db.ensure_user, 4242, "olena", "Олена")
        self.assertEqual(TelegramUser.objects.get(telegram_id=4242).id, user.id)
