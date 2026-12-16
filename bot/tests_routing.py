"""Проверка «проводки» бота-помощника с настоящим aiogram: событие Telegram проходит через диспетчер,
фильтры и состояния и попадает в нужный обработчик. Сети нет: вместо соединения с Telegram —
сессия, которая записывает запросы бота. Запуск: python manage.py test bot"""

import datetime
import unittest

import aiogram
from asgiref.sync import async_to_sync
from django.core.management import call_command
from django.test import TestCase, override_settings

from catalog.models import Business, Category, CategoryGroup, City, Review, Subscription, TelegramUser

from . import keyboards as kb

# Настоящий aiogram знает свою версию. Без него (например, с упрощённой заменой библиотеки) тест пропускается.
REAL_AIOGRAM = hasattr(aiogram, "__version__")
ADMIN_ID = 9001

if REAL_AIOGRAM:
    from aiogram import Bot
    from aiogram.client.session.base import BaseSession
    from aiogram.types import CallbackQuery, Chat, InlineQuery, Message, Update, User

    from .app import create_dispatcher

    def _now():
        return datetime.datetime.now(datetime.UTC)

    class RecordingSession(BaseSession):
        """Вместо Telegram: запоминает запросы бота и отвечает «принято»."""

        def __init__(self):
            super().__init__()
            self.requests = []

        async def close(self):
            return None

        async def make_request(self, bot, method, timeout=None):
            self.requests.append(method)
            if type(method).__name__ == "GetMe":
                return User(id=42, is_bot=True, first_name="Diasporain", username="test_bot")
            if type(method).__name__ == "SendMessage":
                chat = Chat(id=int(method.chat_id), type="private")
                return Message(message_id=1000 + len(self.requests), date=_now(), chat=chat, text=method.text)
            return True

        async def stream_content(self, url, headers=None, timeout=30, chunk_size=65536, raise_for_status=True):
            yield b""


@unittest.skipUnless(REAL_AIOGRAM, "нужен настоящий aiogram")
@override_settings(
    BOT_MODE="auth",
    SITE_URL="https://example.test",
    TELEGRAM_ADMIN_IDS=[ADMIN_ID],
    ADMIN_LANGUAGE="ru",
    SITE_DEFAULT_LANG="ru",
    PROJECT_NAME="Diasporain",
)
class RoutingTest(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.dispatcher = create_dispatcher()  # роутеры подключаются к диспетчеру один раз за запуск тестов

    @classmethod
    def setUpTestData(cls):
        call_command("seed_hu", "--demo", verbosity=0)
        cls.salon = Business.objects.get(name="Демо: Перукарня «Оксана»")
        cls.jobs = CategoryGroup.objects.get(slug="jobs")

    def setUp(self):
        self.session = RecordingSession()
        self.bot = Bot(token="42:TEST", session=self.session)
        self.counter = 0

    def person(self, user_id):
        return User(id=user_id, is_bot=False, first_name="Тест", language_code="ru")

    def feed(self, **fields):
        """Отдаёт событие диспетчеру; возвращает запросы, которые бот сделал в ответ: [(вид, запрос)]."""
        self.counter += 1
        seen = len(self.session.requests)
        async_to_sync(self.dispatcher.feed_update)(self.bot, Update(update_id=self.counter, **fields))
        return [(type(request).__name__, request) for request in self.session.requests[seen:]]

    def say(self, text, user_id=5):
        message = Message(
            message_id=self.counter + 1,
            date=_now(),
            chat=Chat(id=user_id, type="private"),
            from_user=self.person(user_id),
            text=text,
        )
        return self.feed(message=message)

    def press(self, data, user_id=5):
        source = Message(
            message_id=500, date=_now(), chat=Chat(id=user_id, type="private"), text="сообщение с кнопками"
        )
        callback = CallbackQuery(
            id=str(self.counter + 1), from_user=self.person(user_id), chat_instance="test", data=data, message=source
        )
        return self.feed(callback_query=callback)

    def texts(self, requests, kind="SendMessage"):
        return [request.text for name, request in requests if name == kind]

    def test_commands_buttons_and_free_text(self):
        requests = self.say("/start")
        self.assertIn("SetChatMenuButton", [name for name, _ in requests])
        self.assertIn("Это бот каталога Diasporain", self.texts(requests)[0])
        # подробности переехали из приветствия в /help; команда не должна попасть в «всё остальное»
        self.assertIn("Что он делает", self.texts(self.say("/help"))[0])

        self.assertIn("пока нет объявлений", self.texts(self.say("/my"))[0])
        self.assertIn("пока нет подписок", self.texts(self.press(kb.MENU_SUBS))[0])
        self.assertIn("Выберите язык", self.texts(self.press(kb.MENU_LANG))[0])
        self.assertIn("не веду переписку", self.texts(self.say("привет"))[0])

        requests = self.say(f"/start sub_g{self.jobs.id}_0_HU")
        self.assertIn("Подписка оформлена: Вакансии · Венгрия", self.texts(requests)[0])
        self.assertEqual(Subscription.objects.count(), 1)
        edits = self.texts(self.press(kb.SubCb(a="add").pack()), "EditMessageText")
        self.assertIn("На какой раздел подписаться?", edits[0])

        # незнакомая кнопка из старых сообщений — всплывающая подсказка, а не ошибка
        name, request = self.press("old:button")[0]
        self.assertEqual((name, request.show_alert), ("AnswerCallbackQuery", True))

    def test_custom_reject_reason_goes_through_state(self):
        owner = TelegramUser.objects.create(telegram_id=7001, language="ru")
        city = City.objects.get(slug="budapest")
        business = Business(
            owner=owner,
            country=city.country,
            city=city,
            name="Салон «Проверка»",
            phone="+36 1 000 0000",
            category=Category.objects.get(slug="hairdressers"),
        )
        business.set_description("Стрижки", "ru")
        business.save()

        # не админ решить заявку не может
        self.press(kb.ModCb(id=business.id, action="approve").pack(), user_id=5)
        self.assertEqual(Business.objects.get(pk=business.pk).status, "pending")

        requests = self.press(kb.ModCb(id=business.id, action="custom").pack(), user_id=ADMIN_ID)
        self.assertIn(f"#{business.id}", self.texts(requests)[0])
        requests = self.say("Нет цен, добавьте прайс", user_id=ADMIN_ID)
        business.refresh_from_db()
        self.assertEqual((business.status, business.reject_reason), ("rejected", "Нет цен, добавьте прайс"))
        self.assertIn("Отклонено", self.texts(requests)[0])
        # состояние сброшено: следующее сообщение админа — обычное
        self.assertIn("не веду переписку", self.texts(self.say("спасибо", user_id=ADMIN_ID))[0])

    def test_rating_button_then_words(self):
        self.press(kb.RateCb(id=self.salon.id, v=5).pack())
        user = TelegramUser.objects.get(telegram_id=5)
        self.assertEqual(Review.objects.get(business=self.salon, author=user).rating, 5)
        requests = self.say("Очень довольна")
        self.assertEqual(Review.objects.get(business=self.salon, author=user).text, "Очень довольна")
        self.assertIn("отзыв дополнен", self.texts(requests)[0])
        # команда во время ожидания слов не становится текстом отзыва
        self.press(kb.RateCb(id=self.salon.id, v=4).pack())
        self.say("/my")
        self.assertEqual(Review.objects.get(business=self.salon, author=user).text, "Очень довольна")

    def test_inline_query(self):
        query = InlineQuery(id="1", from_user=self.person(77), query="перукарня будапешт", offset="")
        requests = [(name, request) for name, request in self.feed(inline_query=query) if name != "GetMe"]
        ((name, request),) = requests
        self.assertEqual(name, "AnswerInlineQuery")
        self.assertEqual([result.title for result in request.results], ["Демо: Перукарня «Оксана»"])
        # вторая кнопка под карточкой ведёт в самого бота
        self.assertEqual(request.results[0].reply_markup.inline_keyboard[-1][0].url, "https://t.me/test_bot")
        self.assertFalse(TelegramUser.objects.filter(telegram_id=77).exists())
