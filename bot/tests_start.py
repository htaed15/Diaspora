"""Первый экран бота в обоих режимах: /start, /help, список команд и описание в Telegram."""

import re
from types import SimpleNamespace

from aiogram.exceptions import TelegramAPIError
from django.core.management import call_command
from django.test import TestCase, override_settings

from catalog.i18n import LANGS
from catalog.models import City

from . import app, db
from . import keyboards as kb
from .handlers import auth_only, menu
from .tests_companion import Bot, Chat, State, buttons, labels, run
from .texts import t

SITE = "https://example.test"
EMOJI = re.compile("[\U0001f000-\U0001faff\u2600-\u27bf\ufe0f]")


def reply_labels(markup):
    """Подписи кнопок клавиатуры под полем ввода (главное меню полного бота)."""
    return [button.text for row in markup.keyboard for button in row]


class Telegram:
    """Вместо Telegram при запуске бота: записывает, что бот о себе сообщил."""

    def __init__(self, error=None):
        self.error, self.descriptions, self.short, self.commands = error, {}, {}, {}

    async def set_my_description(self, description, language_code=None):
        if self.error:
            raise self.error
        self.descriptions[language_code] = description

    async def set_my_short_description(self, short_description, language_code=None):
        self.short[language_code] = short_description

    async def set_my_commands(self, commands, language_code=None):
        self.commands[language_code] = [command.command for command in commands]


@override_settings(BOT_MODE="auth", SITE_URL=SITE, PROJECT_NAME="Diasporain", SUPPORT_CONTACT="@support")
class CompanionStartTest(TestCase):
    """Бот-помощник сайта (BOT_MODE=auth) — режим, в котором бот работает сейчас."""

    def person(self, language="ru"):
        chat = Chat(7001, language)
        return chat, run(db.ensure_user, 7001, "", "Тест")

    def start(self, chat, user, bot=None):
        command = SimpleNamespace(args=None)
        run(auth_only.cmd_start, chat.message("/start"), user, State(), command, bot or Bot())
        return chat.last

    def test_start_is_three_lines_and_the_first_button_opens_the_catalogue(self):
        chat, user = self.person()
        bot = Bot()
        _, text, markup = self.start(chat, user, bot)
        self.assertLessEqual(len(text.splitlines()), 3)
        self.assertIn("Diasporain", text)
        self.assertIn("/help", text)
        first = buttons(markup)[0]
        self.assertEqual((first.text, first.web_app.url), ("Открыть каталог", f"{SITE}/app/"))
        self.assertEqual(labels(markup)[1:], ["Добавить объявление", "Мои объявления", "Мои подписки", "Язык"])
        self.assertEqual(len(bot.menu_buttons), 1)  # кнопка «Каталог» рядом с полем ввода

    def test_start_speaks_the_language_of_the_person(self):
        seen = set()
        for number, language in enumerate(LANGS):
            chat = Chat(7010 + number, language)
            user = run(db.ensure_user, 7010 + number, "", "Тест")
            _, text, markup = self.start(chat, user)
            self.assertLessEqual(len(text.splitlines()), 3, language)
            self.assertEqual(buttons(markup)[0].text, t(language, "btn_catalog"))
            seen.add(text)
        self.assertEqual(len(seen), len(LANGS))

    @override_settings(SITE_URL="")
    def test_without_a_site_address_there_is_no_dead_button(self):
        chat, user = self.person()
        _, _text, markup = self.start(chat, user)
        # кнопку с пустым адресом Telegram не примет — остаются только кнопки самого бота
        self.assertEqual(labels(markup), ["Мои объявления", "Мои подписки", "Язык"])

    def test_help_tells_what_the_bot_does_and_keeps_the_menu(self):
        chat, user = self.person()
        state = State()
        run(state.set_state, "что-то незаконченное")
        run(auth_only.cmd_help, chat.message("/help"), user, state)
        _, text, markup = chat.last
        self.assertIsNone(state.state)
        for part in ("Что он делает", "подтверждает вход на сайт", "/my", "/subs", "/lang", "/privacy"):
            self.assertIn(part, text)
        self.assertEqual(buttons(markup)[0].web_app.url, f"{SITE}/app/")

    def test_help_is_longer_than_start_in_every_language(self):
        for language in LANGS:
            self.assertGreater(
                len(t(language, "companion_help", name="Diasporain")),
                2 * len(t(language, "companion_start", name="Diasporain")),
                language,
            )


@override_settings(BOT_MODE="full", SITE_URL=SITE, PROJECT_NAME="Diasporain", SUPPORT_CONTACT="@support")
class FullStartTest(TestCase):
    """Полный бот с каталогом в чате (BOT_MODE=full)."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_hu", verbosity=0)
        cls.budapest = City.objects.get(slug="budapest")

    def person(self, with_city=True):
        chat = Chat(7101, "ru")
        user = run(db.ensure_user, 7101, "", "Тест")
        run(db.set_language, user.id, "ru")
        user = user.with_lang("ru")
        return chat, user.with_city(self.budapest.id) if with_city else user

    def start(self, chat, user):
        run(menu.cmd_start, chat.message("/start"), user, State(), Bot(), SimpleNamespace(args=None))

    def test_start_is_two_lines_with_the_catalogue_button_then_the_menu(self):
        chat, user = self.person()
        self.start(chat, user)
        (_, welcome, catalogue), (_, _hint, menu_keys) = chat.log
        self.assertLessEqual(len(welcome.splitlines()), 3)
        self.assertIn("Diasporain", welcome)
        self.assertIn("/help", welcome)
        first = buttons(catalogue)[0]
        self.assertEqual((first.text, first.web_app.url), ("Открыть каталог", f"{SITE}/app/"))
        self.assertEqual(reply_labels(menu_keys), reply_labels(kb.main_menu("ru")))

    @override_settings(SITE_URL="")
    def test_without_a_site_address_the_welcome_has_no_button(self):
        chat, user = self.person()
        self.start(chat, user)
        self.assertIsNone(chat.log[0][2])

    def test_newcomer_is_asked_for_the_language_first(self):
        chat = Chat(7102, "ru")
        user = run(db.ensure_user, 7102, "", "Тест")
        self.start(chat, user)
        self.assertEqual(len(chat.log), 1)
        self.assertEqual(len(buttons(chat.last[2])), len(LANGS))

    def test_person_without_a_city_is_asked_for_it_after_the_welcome(self):
        chat, user = self.person(with_city=False)
        self.start(chat, user)
        self.assertIn("/help", chat.log[0][1])
        self.assertEqual(len(chat.log), 2)
        self.assertNotEqual(chat.log[1][1], t("ru", "menu_hint"))

    def test_help_names_every_button_of_the_menu(self):
        chat, user = self.person()
        state = State()
        run(state.set_state, "анкета")
        run(menu.cmd_help, chat.message("/help"), user, state)
        _, text, markup = chat.last
        self.assertIsNone(state.state)
        for label in reply_labels(markup):
            self.assertIn(f"«{label}»", text)
        self.assertEqual(reply_labels(markup), reply_labels(kb.main_menu("ru")))
        self.assertIn("/cancel", text)


class CommandsAndDescriptionTest(TestCase):
    """То, что бот сообщает Telegram о себе при запуске."""

    def test_help_is_in_the_command_list_of_both_modes(self):
        for mode in ("auth", "full"):
            with override_settings(BOT_MODE=mode):
                telegram = Telegram()
                run(app.set_commands, telegram)
                self.assertEqual(set(telegram.commands), {*LANGS, None}, mode)
                for commands in telegram.commands.values():
                    self.assertIn("help", commands, mode)
                    self.assertEqual(commands[0], "start", mode)

    @override_settings(PROJECT_NAME="Diasporain")
    def test_description_is_set_in_three_languages_within_telegram_limits(self):
        telegram = Telegram()
        run(app.set_descriptions, telegram)
        self.assertEqual(set(telegram.descriptions), {*LANGS, None})
        self.assertEqual(set(telegram.short), {*LANGS, None})
        for language in LANGS:
            description, short = telegram.descriptions[language], telegram.short[language]
            self.assertIn("Diasporain", description)
            self.assertLessEqual(len(description), 512, language)  # предел Telegram
            self.assertLessEqual(len(short), 120, language)
            self.assertIsNone(EMOJI.search(description + short), language)  # решение владельца: без смайликов
        self.assertEqual(len(set(telegram.descriptions[language] for language in LANGS)), len(LANGS))
        # без кода языка Telegram показывает то же, что и украинцам, — как со списком команд
        self.assertEqual(telegram.descriptions[None], telegram.descriptions["uk"])

    def test_refusal_from_telegram_does_not_stop_the_start(self):
        telegram = Telegram(error=TelegramAPIError(method=None, message="Too Many Requests: retry after 600"))
        with self.assertLogs("bot.app", level="WARNING") as logs:
            run(app.set_descriptions, telegram)
        self.assertIn("Описание бота не обновлено", logs.output[0])
