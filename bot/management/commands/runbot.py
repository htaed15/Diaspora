import asyncio

from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Запускает Telegram-бота (long polling)"

    def handle(self, *args, **options):
        from bot.app import run_bot

        try:
            asyncio.run(run_bot())
        except KeyboardInterrupt:
            self.stdout.write("Бот остановлен")
