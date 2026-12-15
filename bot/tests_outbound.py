"""Тесты исходящих вызовов бота без сети, без Telegram и без базы: перевод через API и доставка сообщений.
Вместо aiohttp и бота — простые записывающие заглушки. Запуск: python manage.py test bot.tests_outbound"""

import tempfile
from types import SimpleNamespace
from unittest import mock

import aiohttp
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError, TelegramNetworkError, TelegramRetryAfter
from asgiref.sync import async_to_sync
from django.test import SimpleTestCase, override_settings

from . import sender
from .cards import CAPTION_LIMIT
from .translation import API_URL, Translator


def run(handler, *args, **kwargs):
    return async_to_sync(handler)(*args, **kwargs)


# --- перевод ----------------------------------------------------------------------------------------


class Reply:
    """Ответ API перевода."""

    def __init__(self, status=200, data=None, text=""):
        self.status, self._data, self._text = status, data or {}, text

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    async def json(self):
        return self._data

    async def text(self):
        return self._text


def http(reply=None, error=None):
    """Подмена aiohttp.ClientSession: запоминает запросы, отдаёт подготовленный ответ или ошибку связи."""
    calls = []

    class Session:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            return False

        def post(self, url, json=None, headers=None):
            calls.append(SimpleNamespace(url=url, json=json, headers=headers))
            if error is not None:
                raise error
            return reply

    return mock.patch("bot.translation.aiohttp.ClientSession", Session), calls


def text_answer(*parts):
    return Reply(data={"content": [{"type": "text", "text": part} for part in parts]})


class TranslatorTest(SimpleTestCase):
    def translate(self, translator, text="Стрижки и укладки", source="ru", target="en"):
        return run(translator.translate, text, source, target)

    def test_request_and_answer(self):
        reply = Reply(data={"content": [{"type": "text", "text": " Haircuts "}, {"type": "other"}, {"type": "text"}]})
        session, calls = http(reply)
        translator = Translator("key-123", "claude-test")
        with session:
            self.assertEqual(self.translate(translator), "Haircuts")
        (call,) = calls
        self.assertEqual(call.url, API_URL)
        self.assertEqual(call.json["model"], "claude-test")
        self.assertEqual(call.json["messages"], [{"role": "user", "content": "Стрижки и укладки"}])
        self.assertIn("from Russian to English", call.json["system"])
        self.assertEqual(call.headers["x-api-key"], "key-123")
        self.assertEqual(translator.last_error, "")

    def test_nothing_is_sent_without_a_key_a_text_or_a_second_language(self):
        session, calls = http(text_answer("Haircuts"))
        with session:
            self.assertIsNone(self.translate(Translator("", "claude-test")))
            self.assertIsNone(self.translate(Translator("key", "claude-test"), text=""))
            self.assertIsNone(self.translate(Translator("key", "claude-test"), source="uk", target="uk"))
        self.assertEqual(calls, [])
        self.assertFalse(Translator("", "claude-test").enabled)
        self.assertTrue(Translator("key", "claude-test").enabled)

    def test_refusal_is_remembered_with_its_reason(self):
        body = '{"type": "error", "error": {"type": "authentication_error", "message": "invalid x-api-key"}}'
        session, _calls = http(Reply(status=401, text=body))
        translator = Translator("bad-key", "claude-test")
        with session, self.assertLogs("bot.translation", level="WARNING") as logs:
            self.assertIsNone(self.translate(translator))
        self.assertEqual(translator.last_error, "HTTP 401: invalid x-api-key")
        self.assertNotIn("bad-key", logs.output[0])

    def test_unreadable_error_page_is_cut_short(self):
        session, _calls = http(Reply(status=502, text="<html>" + "x" * 500))
        translator = Translator("key", "claude-test")
        with session, self.assertLogs("bot.translation", level="WARNING"):
            self.assertIsNone(self.translate(translator))
        self.assertTrue(translator.last_error.startswith("HTTP 502: <html>xxx"))
        self.assertEqual(len(translator.last_error), len("HTTP 502: ") + 150)

    def test_lost_connection_and_timeout_do_not_stop_the_worker(self):
        for error, reason in (
            (aiohttp.ClientError("connection reset"), "connection reset"),
            (TimeoutError(), "TimeoutError"),
        ):
            with self.subTest(reason=reason):
                session, _calls = http(error=error)
                translator = Translator("key", "claude-test")
                with session, self.assertLogs("bot.translation", level="WARNING"):
                    self.assertIsNone(self.translate(translator))
                self.assertEqual(translator.last_error, reason)

    def test_name_is_translated_with_its_own_instruction(self):
        session, calls = http(text_answer("Beauty salon «Оксана»\n(the name in quotes is kept)"))
        translator = Translator("key-123", "claude-test")
        with session:
            translated = run(translator.translate_name, "Салон красоты «Оксана»", "ru", "en")
        self.assertEqual(translated, "Beauty salon «Оксана»")  # только первая строка ответа
        (call,) = calls
        self.assertIn("from Russian to English", call.json["system"])
        self.assertIn("Keep proper names", call.json["system"])
        self.assertIn("do not translate or transliterate", call.json["system"])
        self.assertEqual(call.json["messages"], [{"role": "user", "content": "Салон красоты «Оксана»"}])

    def test_answer_cut_off_before_any_text_is_told_apart_from_a_failed_request(self):
        # Модель, которая размышляет по умолчанию, может истратить лимит на размышление: текста в ответе нет.
        cut = Reply(data={"content": [{"type": "thinking", "thinking": ""}], "stop_reason": "max_tokens"})
        session, calls = http(cut)
        translator = Translator("key", "claude-test")
        with session:
            self.assertEqual(run(translator.translate_name, "Салон красоты", "ru", "en"), "")  # не None
            self.assertIsNone(run(translator.translate, "Стрижки", "ru", "en"))
        self.assertEqual(translator.last_error, "ответ оборван по лимиту max_tokens")
        # запас на ответ одинаковый для описаний и названий: с лимитом в 200 названия не переводились
        self.assertEqual([call.json["max_tokens"] for call in calls], [2000, 2000])

    def test_name_translation_fails_quietly_and_skips_idle_cases(self):
        session, _calls = http(Reply(status=500, text="oops"))
        translator = Translator("key", "claude-test")
        with session, self.assertLogs("bot.translation", level="WARNING"):
            self.assertIsNone(run(translator.translate_name, "Салон", "ru", "en"))
        self.assertEqual(translator.last_error, "HTTP 500: oops")

        session, calls = http(text_answer("Salon"))
        with session:
            self.assertIsNone(run(translator.translate_name, "Салон", "ru", "ru"))
            self.assertIsNone(run(translator.translate_name, "", "ru", "en"))
            self.assertIsNone(run(Translator("", "claude-test").translate_name, "Салон", "ru", "en"))
        self.assertEqual(calls, [])

    def test_empty_answer_is_a_failure_and_a_good_one_clears_it(self):
        translator = Translator("key", "claude-test")
        session, _calls = http(Reply(data={"content": []}))
        with session:
            self.assertIsNone(self.translate(translator))
        self.assertEqual(translator.last_error, "пустой ответ")
        session, _calls = http(text_answer("Haircuts ", "and styling\n"))
        with session:
            self.assertEqual(self.translate(translator), "Haircuts and styling")
        self.assertEqual(translator.last_error, "")


# --- доставка -----------------------------------------------------------------------------------------


class Bot:
    """Записывает, что бот отправил бы в Telegram. fail — ошибки по имени метода."""

    def __init__(self, fail=None):
        self.calls, self.fail = [], fail or {}

    def _call(self, name, **details):
        self.calls.append((name, details))
        if name in self.fail:
            raise self.fail[name]

    async def send_message(self, chat_id, text, reply_markup=None, **kwargs):
        self._call("send_message", chat_id=chat_id, text=text, reply_markup=reply_markup, **kwargs)
        return SimpleNamespace(photo=None, video=None)

    async def send_photo(self, chat_id, media, caption=None, reply_markup=None):
        self._call("send_photo", chat_id=chat_id, media=media, caption=caption, reply_markup=reply_markup)
        return SimpleNamespace(photo=[SimpleNamespace(file_id="PHOTO-SMALL"), SimpleNamespace(file_id="PHOTO-BIG")])

    async def send_video(self, chat_id, media, caption=None, reply_markup=None):
        self._call("send_video", chat_id=chat_id, media=media, caption=caption, reply_markup=reply_markup)
        return SimpleNamespace(photo=None, video=SimpleNamespace(file_id="VIDEO-ID"))

    async def send_media_group(self, chat_id, media):
        self._call("send_media_group", chat_id=chat_id, media=media)
        return [SimpleNamespace(photo=[SimpleNamespace(file_id=f"ALBUM-{n}")], video=None) for n in range(len(media))]

    def names(self):
        return [name for name, _details in self.calls]


def card(text="Салон «Оксана»", photos=(), videos=()):
    return SimpleNamespace(text=text, photos=list(photos), videos=list(videos))


class PostmanTest(SimpleTestCase):
    def test_telegram_chat_gets_the_message_as_it_is(self):
        bot = Bot()
        run(sender.Postman(bot).send_message, 77, "Новый отзыв", reply_markup="кнопки", parse_mode="HTML")
        self.assertEqual(
            bot.calls,
            [("send_message", {"chat_id": 77, "text": "Новый отзыв", "reply_markup": "кнопки", "parse_mode": "HTML"})],
        )

    def test_person_without_telegram_gets_an_email_with_link_buttons(self):
        bot, letters = Bot(), []
        markup = SimpleNamespace(
            inline_keyboard=[
                [SimpleNamespace(text="Открыть", url="https://example.test/b/7/")],
                [SimpleNamespace(text="Ответить", url=None)],  # кнопка-действие в письме не работает
            ]
        )
        with mock.patch("bot.sender.mail.send_chat_text", lambda to, text, links: letters.append((to, text, links))):
            self.assertIsNone(run(sender.Postman(bot).send_message, "mail:olena@example.com", "Новый отзыв", markup))
            run(sender.Postman(bot).send_message, "mail:olena@example.com", "Без кнопок")
        self.assertEqual(
            letters,
            [
                ("olena@example.com", "Новый отзыв", [("Открыть", "https://example.test/b/7/")]),
                ("olena@example.com", "Без кнопок", []),
            ],
        )
        self.assertEqual(bot.calls, [])

    def test_nobody_to_write_to(self):
        bot = Bot()
        self.assertIsNone(run(sender.Postman(bot).send_message, None, "Новый отзыв"))
        self.assertEqual(bot.calls, [])

    def test_everything_else_goes_to_the_bot(self):
        bot = Bot()
        self.assertEqual(sender.Postman(bot).send_photo, bot.send_photo)


class SendCardTest(SimpleTestCase):
    def setUp(self):
        self.remembered = mock.AsyncMock()
        patcher = mock.patch("bot.sender.db.save_media_file_ids", self.remembered)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.file = self.enterContext(tempfile.NamedTemporaryFile(suffix=".jpg"))  # файл «с сайта» на диске

    def test_card_without_media_is_one_message(self):
        bot = Bot()
        run(sender.send_card, bot, 77, card(), "кнопки")
        self.assertEqual(
            bot.calls, [("send_message", {"chat_id": 77, "text": "Салон «Оксана»", "reply_markup": "кнопки"})]
        )

    def test_one_photo_carries_the_text_as_its_caption(self):
        bot = Bot()
        run(sender.send_card, bot, 77, card(photos=["FILE-ID"]), "кнопки")
        self.assertEqual(
            bot.calls,
            [
                (
                    "send_photo",
                    {"chat_id": 77, "media": "FILE-ID", "caption": "Салон «Оксана»", "reply_markup": "кнопки"},
                )
            ],
        )
        self.remembered.assert_not_awaited()  # у файла из Telegram file_id уже есть

    def test_long_text_follows_the_video_and_the_new_file_id_is_remembered(self):
        bot, text = Bot(), "я" * (CAPTION_LIMIT + 1)
        run(sender.send_card, bot, 77, card(text=text, videos=[("file", 15, self.file.name)]), "кнопки")
        self.assertEqual(bot.names(), ["send_video", "send_message"])
        self.assertIsNone(bot.calls[0][1]["caption"])
        self.assertEqual(bot.calls[1][1], {"chat_id": 77, "text": text, "reply_markup": "кнопки"})
        self.remembered.assert_awaited_once_with({}, {15: "VIDEO-ID"})

    def test_several_files_go_as_an_album_and_the_text_follows(self):
        bot = Bot()
        photos = [("file", 3, self.file.name), "FILE-ID", ("file", 4, "/no/such/file.jpg"), ""]
        run(sender.send_card, bot, 77, card(photos=photos, videos=["VIDEO-FILE-ID"]), "кнопки")
        self.assertEqual(bot.names(), ["send_media_group", "send_message"])
        album = bot.calls[0][1]["media"]
        self.assertEqual(len(album), 3)  # пропавший с диска файл и пустая ссылка в альбом не попали
        self.assertEqual(
            [type(item).__name__ for item in album], ["InputMediaPhoto", "InputMediaPhoto", "InputMediaVideo"]
        )
        self.assertEqual(bot.calls[1][1]["reply_markup"], "кнопки")
        self.remembered.assert_awaited_once_with({3: "ALBUM-0"}, {})

    def test_album_holds_at_most_ten_files(self):
        bot = Bot()
        run(sender.send_card, bot, 77, card(photos=[f"FILE-{n}" for n in range(14)]))
        self.assertEqual(len(bot.calls[0][1]["media"]), 10)

    def test_card_goes_as_text_when_telegram_rejects_the_media(self):
        bot = Bot(fail={"send_photo": TelegramBadRequest(method=None, message="wrong file identifier")})
        with self.assertLogs("bot.sender", level="WARNING"):
            run(sender.send_card, bot, 77, card(photos=["BROKEN-ID"]), "кнопки")
        self.assertEqual(bot.names(), ["send_photo", "send_message"])
        self.assertEqual(bot.calls[1][1], {"chat_id": 77, "text": "Салон «Оксана»", "reply_markup": "кнопки"})


@override_settings(TELEGRAM_ADMIN_IDS=[1, 2], ADMIN_LANGUAGE="ru")
class NotifyAdminsTest(SimpleTestCase):
    """notify_admins отвечает False только когда стоит повторить позже: сбой временный и заявку не получил никто."""

    BLOCKED = TelegramForbiddenError(method=None, message="bot was blocked by the user")
    FLOOD = TelegramRetryAfter(method=None, message="Too Many Requests", retry_after=30)
    NO_NETWORK = TelegramNetworkError(method=None, message="Connection reset")

    def notify(self, outcomes, admin_card=True):
        """outcomes — что случилось при отправке каждому админу по очереди: None — доставлено, иначе ошибка."""
        found = SimpleNamespace(links=[("Сайт", "https://example.test/b/7/")], live=False) if admin_card else None
        self.send_card = mock.AsyncMock(side_effect=outcomes)
        with (
            mock.patch("bot.sender.db.admin_card", mock.AsyncMock(return_value=found)),
            mock.patch("bot.sender.send_card", self.send_card),
        ):
            return run(sender.notify_admins, Bot(), 7)

    def test_every_admin_gets_the_request(self):
        self.assertTrue(self.notify([None, None]))
        self.assertEqual([call.args[1] for call in self.send_card.await_args_list], [1, 2])

    def test_admin_who_blocked_the_bot_does_not_hide_it_from_the_other(self):
        with self.assertLogs("bot.sender", level="WARNING"):
            self.assertTrue(self.notify([self.BLOCKED, None]))
        self.assertEqual(self.send_card.await_count, 2)

    def test_temporary_failure_for_everyone_asks_for_a_retry(self):
        with self.assertLogs("bot.sender", level="WARNING"):
            self.assertFalse(self.notify([self.FLOOD, self.NO_NETWORK]))

    def test_one_delivery_is_enough(self):
        with self.assertLogs("bot.sender", level="WARNING"):
            self.assertTrue(self.notify([self.NO_NETWORK, None]))

    def test_permanent_failure_is_not_retried(self):
        with self.assertLogs("bot.sender", level="WARNING"):
            self.assertTrue(self.notify([self.BLOCKED, self.BLOCKED]))

    def test_vanished_listing_is_skipped(self):
        self.assertTrue(self.notify([], admin_card=False))
        self.send_card.assert_not_awaited()

    @override_settings(TELEGRAM_ADMIN_IDS=[])
    def test_without_admins_there_is_nobody_to_ask(self):
        with self.assertLogs("bot.sender", level="WARNING"):
            self.assertTrue(self.notify([]))
        self.send_card.assert_not_awaited()
