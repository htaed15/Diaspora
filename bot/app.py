import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand
from django.conf import settings
from django.core.management.base import CommandError

from catalog.i18n import LANGS

from .handlers import get_routers
from .middlewares import UserMiddleware
from .texts import t
from .translation import Translator
from .worker import run as run_worker_loop

logger = logging.getLogger(__name__)


def create_bot():
    if not settings.TELEGRAM_BOT_TOKEN:
        raise CommandError("Не задан TELEGRAM_BOT_TOKEN в .env (токен от @BotFather)")
    return Bot(
        token=settings.TELEGRAM_BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML, link_preview_is_disabled=True),
    )


def create_dispatcher():
    # MemoryStorage: незаконченные анкеты теряются при перезапуске бота. Для MVP достаточно,
    # позже можно заменить на RedisStorage.
    dp = Dispatcher(storage=MemoryStorage())
    dp.message.outer_middleware(UserMiddleware())
    dp.callback_query.outer_middleware(UserMiddleware())
    for router in get_routers():
        dp.include_router(router)
    return dp


def _commands(lang):
    return [
        BotCommand(command="start", description=t(lang, "cmd_start")),
        BotCommand(command="cancel", description=t(lang, "cmd_cancel")),
        BotCommand(command="privacy", description=t(lang, "cmd_privacy")),
    ]


async def set_commands(bot):
    for lang in LANGS:
        await bot.set_my_commands(_commands(lang), language_code=lang)
    await bot.set_my_commands(_commands("uk"))


async def run_bot():
    bot = create_bot()
    dp = create_dispatcher()
    await set_commands(bot)
    me = await bot.get_me()
    logger.info("Бот @%s запущен. Админы: %s", me.username, settings.TELEGRAM_ADMIN_IDS or "не заданы")
    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await bot.session.close()


async def run_worker():
    bot = create_bot()
    translator = Translator(settings.ANTHROPIC_API_KEY, settings.LLM_MODEL)
    try:
        await run_worker_loop(bot, translator, settings.WORKER_INTERVAL_SECONDS)
    finally:
        await bot.session.close()
