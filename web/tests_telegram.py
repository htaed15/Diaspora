"""Тесты связи сайта с Telegram без сети: имя бота.
Вместо запросов к Bot API — подготовленные ответы. Запуск: python manage.py test web.tests_telegram"""

import io
import json
import urllib.error
import urllib.parse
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
