"""Настройки проекта: что тесты берут из окружения, а что нет."""

import os
from unittest import mock

from django.conf import settings
from django.test import SimpleTestCase, TestCase

from core import settings as project_settings


class ServiceKeysStayOutOfTestsTest(SimpleTestCase):
    def test_keys_from_the_environment_are_not_in_the_settings(self):
        # в CI эти переменные заданы нарочно — как .env на рабочем ноутбуке, где лежат настоящие ключи
        for name in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_BOT_USERNAME", "ANTHROPIC_API_KEY", "EMAIL_API_KEY"):
            self.assertEqual(getattr(settings, name), "", name)
        self.assertEqual((settings.GOOGLE_CLIENT_ID, settings.GOOGLE_CLIENT_SECRET), ("", ""))
        self.assertFalse(settings.GOOGLE_LOGIN)
        self.assertEqual(settings.SENTRY_DSN, "")

    def test_only_service_keys_are_skipped_and_only_in_tests(self):
        with mock.patch.dict(os.environ, {"TELEGRAM_BOT_TOKEN": "1:token", "PROJECT_NAME": "Other"}):
            self.assertEqual(project_settings.env("TELEGRAM_BOT_TOKEN"), "")
            self.assertEqual(project_settings.env("PROJECT_NAME"), "Other")  # обычные настройки читаются
            with mock.patch.object(project_settings, "TESTING", False):
                # сайт, бот и воркер ключ получают: правило действует только на запуск тестов
                self.assertEqual(project_settings.env("TELEGRAM_BOT_TOKEN"), "1:token")


class PagesDoNotCallTelegramTest(TestCase):
    """Страница в тесте, который ничего не подменял, не должна спрашивать у Telegram имя бота.
    Так было на ноутбуке владельца: настоящее имя попадало в кэш и ломало тест страницы входа."""

    def test_page_rendered_without_overrides_stays_offline(self):
        with mock.patch("web.telegram._api") as telegram:
            response = self.client.get("/about/")
        self.assertEqual(response.status_code, 200)
        telegram.assert_not_called()
