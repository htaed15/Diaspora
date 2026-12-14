"""Тесты связи сайта с Telegram без сети: имя бота, кэш фото и видео, данные Mini App.
Вместо запросов к Bot API — подготовленные ответы. Запуск: python manage.py test web.tests_telegram"""

import io
import json
import tempfile
import urllib.error
import urllib.parse
from pathlib import Path
from unittest import mock

from django.test import SimpleTestCase, override_settings

from . import telegram

TOKEN = "123456:test-token"


def answer(result=None, ok=True, description=""):
    """Ответ Bot API в том виде, в каком его отдаёт urlopen."""
    payload = {"ok": ok, "result": result} if ok else {"ok": False, "description": description}
    return io.BytesIO(json.dumps(payload).encode())


@override_settings(TELEGRAM_BOT_TOKEN=TOKEN, TELEGRAM_BOT_USERNAME="")
class BotUsernameTest(SimpleTestCase):
    def setUp(self):
        saved = dict(telegram._username)
        self.addCleanup(telegram._username.update, saved)
        telegram._username.update(value="", checked_at=None)  # как сразу после запуска сайта
        self.clock = 5000.0
        clock = mock.patch("web.telegram.time.monotonic", side_effect=lambda: self.clock)
        clock.start()
        self.addCleanup(clock.stop)

    @override_settings(TELEGRAM_BOT_USERNAME="diasporainbot")
    def test_name_from_settings_needs_no_network(self):
        with mock.patch("urllib.request.urlopen") as urlopen:
            self.assertEqual(telegram.bot_username(), "diasporainbot")
            self.assertEqual(telegram.bot_link(), "https://t.me/diasporainbot")
            self.assertEqual(telegram.bot_link("sub_3"), "https://t.me/diasporainbot?start=sub_3")
        urlopen.assert_not_called()

    def test_name_is_asked_once_and_remembered(self):
        with mock.patch("urllib.request.urlopen", return_value=answer({"username": "found_bot"})) as urlopen:
            self.assertEqual(telegram.bot_username(), "found_bot")
            self.assertEqual(telegram.bot_username(), "found_bot")
        self.assertEqual(urlopen.call_count, 1)
        self.assertIn(f"/bot{TOKEN}/getMe", urlopen.call_args[0][0])

    def test_name_is_asked_right_after_the_server_starts(self):
        # Счётчик time.monotonic идёт от включения машины: в первые минуты он меньше паузы между попытками.
        self.clock = 5.0
        with mock.patch("urllib.request.urlopen", return_value=answer({"username": "found_bot"})) as urlopen:
            self.assertEqual(telegram.bot_username(), "found_bot")
        urlopen.assert_called_once()

    def test_after_a_failure_the_api_is_left_alone_for_ten_minutes(self):
        replies = [urllib.error.URLError("timed out"), answer({"username": "found_bot"})]
        with mock.patch("urllib.request.urlopen", side_effect=replies) as urlopen:
            with self.assertLogs("web.telegram", level="WARNING") as logs:
                self.assertEqual(telegram.bot_username(), "")  # Telegram не ответил
            self.clock += 100
            self.assertEqual(telegram.bot_username(), "")  # рано: сеть не трогаем
            self.assertEqual(urlopen.call_count, 1)
            self.clock += 600
            self.assertEqual(telegram.bot_username(), "found_bot")  # прошло больше десяти минут
        self.assertEqual(telegram.bot_link(), "https://t.me/found_bot")
        self.assertNotIn(TOKEN, logs.output[0])

    @override_settings(TELEGRAM_BOT_TOKEN="")
    def test_without_a_token_there_is_no_link(self):
        with mock.patch("urllib.request.urlopen") as urlopen:
            self.assertEqual(telegram.bot_username(), "")
            self.assertEqual(telegram.bot_link("sub_3"), "")
        urlopen.assert_not_called()

    def test_api_error_is_raised_with_the_reason(self):
        with (
            mock.patch("urllib.request.urlopen", return_value=answer(ok=False, description="Unauthorized")),
            self.assertRaisesMessage(RuntimeError, "Unauthorized"),
        ):
            telegram._api("getMe")


@override_settings(TELEGRAM_BOT_TOKEN=TOKEN)
class MediaCacheTest(SimpleTestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.media = Path(folder.name)
        settings = override_settings(MEDIA_ROOT=self.media, MEDIA_URL="/media/")
        settings.enable()
        self.addCleanup(settings.disable)

    def test_cache_name_hides_the_file_id(self):
        name = telegram.cache_name("AgACAgIAAxkBAAIB", "photo")
        self.assertRegex(name, r"^tg/[0-9a-f]{40}\.jpg$")
        self.assertEqual(name, telegram.cache_name("AgACAgIAAxkBAAIB", "photo"))
        self.assertNotEqual(name, telegram.cache_name("AgACAgIAAxkBAAIC", "photo"))
        self.assertTrue(telegram.cache_name("BAACAgIAAxkBAAIB", "video").endswith(".mp4"))
        self.assertTrue(telegram.cache_name("BAACAgIAAxkBAAIB", "document").endswith(".bin"))

    def test_file_is_downloaded_once_and_then_served_directly(self):
        self.assertEqual(telegram.media_url("FILE-1", "photo"), "/tg/photo/FILE-1/")
        replies = [answer({"file_path": "photos/file_7.jpg", "file_size": 9}), io.BytesIO(b"jpeg-data")]
        with mock.patch("urllib.request.urlopen", side_effect=replies) as urlopen:
            name = telegram.fetch("FILE-1", "photo")
            self.assertEqual(telegram.fetch("FILE-1", "photo"), name)  # второй раз — из кэша
        self.assertEqual(urlopen.call_count, 2)
        self.assertIn("getFile?file_id=FILE-1", urlopen.call_args_list[0][0][0])
        self.assertTrue(urlopen.call_args_list[1][0][0].endswith(f"/file/bot{TOKEN}/photos/file_7.jpg"))
        self.assertEqual((self.media / name).read_bytes(), b"jpeg-data")
        self.assertEqual(telegram.media_url("FILE-1", "photo"), "/media/" + name)
        self.assertEqual([path.name for path in (self.media / "tg").iterdir()], [Path(name).name])

    def test_file_over_the_limit_is_not_requested(self):
        too_big = answer({"file_path": "videos/file_1.mp4", "file_size": telegram.MAX_BYTES + 1})
        with mock.patch("urllib.request.urlopen", return_value=too_big) as urlopen:
            self.assertIsNone(telegram.fetch("FILE-2", "video"))
        self.assertEqual(urlopen.call_count, 1)  # только getFile, сам файл не качаем
        self.assertFalse((self.media / "tg").exists())

    def test_stream_longer_than_promised_is_dropped(self):
        replies = [answer({"file_path": "videos/file_1.mp4", "file_size": 10}), io.BytesIO(b"x" * 200)]
        with (
            mock.patch.object(telegram, "MAX_BYTES", 100),
            mock.patch("urllib.request.urlopen", side_effect=replies),
            self.assertLogs("web.telegram", level="WARNING"),
        ):
            self.assertIsNone(telegram.fetch("FILE-3", "video"))
        self.assertEqual(list((self.media / "tg").iterdir()), [])  # недокачанный файл убран

    def test_network_failure_gives_no_file_and_keeps_the_token_out_of_the_log(self):
        with (
            mock.patch("urllib.request.urlopen", side_effect=urllib.error.URLError("timed out")),
            self.assertLogs("web.telegram", level="WARNING") as logs,
        ):
            self.assertIsNone(telegram.fetch("FILE-4", "photo"))
        self.assertNotIn(TOKEN, logs.output[0])

    @override_settings(TELEGRAM_BOT_TOKEN="")
    def test_without_a_token_nothing_is_requested(self):
        with mock.patch("urllib.request.urlopen") as urlopen:
            self.assertIsNone(telegram.fetch("FILE-5", "photo"))
        urlopen.assert_not_called()


@override_settings(TELEGRAM_BOT_TOKEN=TOKEN)
class InitDataTest(SimpleTestCase):
    """Крайние случаи проверки initData; обычный вход через Mini App проверяется в web.tests."""

    NOW = 1_800_000_000

    def signed(self, tamper=None, **fields):
        """Строка initData с верной подписью; tamper — поля, подменённые уже после подписи."""
        fields = {"auth_date": str(self.NOW), **fields}
        fields["hash"] = telegram.sign_init_data(fields, TOKEN)
        return urllib.parse.urlencode({**fields, **(tamper or {})})

    def test_valid_data_gives_the_person(self):
        data = self.signed(user='{"id": 77, "first_name": "Олена", "username": "olena", "language_code": "uk"}')
        self.assertEqual(
            telegram.check_init_data(data, now=self.NOW + 30),
            {"id": 77, "first_name": "Олена", "username": "olena", "language_code": "uk"},
        )

    def test_broken_query_string_is_rejected(self):
        self.assertIsNone(telegram.check_init_data("auth_date&hash", now=self.NOW))

    def test_signed_data_without_a_usable_person_is_rejected(self):
        for user in ("not json", "{}", '{"id": "abc"}', '{"id": 0}', '{"id": 77, "is_bot": true}', "[]"):
            with self.subTest(user=user):
                self.assertIsNone(telegram.check_init_data(self.signed(user=user), now=self.NOW))

    def test_old_and_future_data_are_rejected(self):
        data = self.signed(user='{"id": 77}')
        self.assertIsNone(telegram.check_init_data(data, now=self.NOW + telegram.INIT_DATA_MAX_AGE + 1))
        self.assertIsNone(telegram.check_init_data(data, now=self.NOW - 60))
        self.assertIsNotNone(telegram.check_init_data(data, now=self.NOW + telegram.INIT_DATA_MAX_AGE))

    def test_changed_field_breaks_the_signature(self):
        data = self.signed(user='{"id": 77}', tamper={"user": '{"id": 78}'})
        self.assertIsNone(telegram.check_init_data(data, now=self.NOW))
        self.assertIsNone(telegram.check_init_data(self.signed(user='{"id": 77}', tamper={"hash": ""}), now=self.NOW))

    def test_too_long_data_is_rejected_before_parsing(self):
        data = self.signed(user='{"id": 77}', padding="x" * telegram.INIT_DATA_MAX_LENGTH)
        self.assertIsNone(telegram.check_init_data(data, now=self.NOW))

    @override_settings(TELEGRAM_BOT_TOKEN="")
    def test_without_a_token_nobody_gets_in(self):
        self.assertIsNone(telegram.check_init_data(self.signed(user='{"id": 77}'), now=self.NOW))
