import asyncio

from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Запускает фоновый воркер: переводы, уведомления владельцам, посты в каналы"

    def handle(self, *args, **options):
        from bot.app import run_worker

        try:
            asyncio.run(run_worker())
        except KeyboardInterrupt:
            self.stdout.write("Воркер остановлен")
