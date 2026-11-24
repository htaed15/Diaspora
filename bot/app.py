import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage, SimpleEventIsolation
from aiogram.types import BotCommand, ErrorEvent
from django.conf import settings
from django.core.management.base import CommandError

from catalog.i18n import LANGS

from .handlers import get_routers, is_auth_only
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
    # SimpleEventIsolation: сообщения одного пользователя обрабатываются по очереди —
    # двойное нажатие «Отправить» не создаёт две заявки.
    dp = Dispatcher(storage=MemoryStorage(), events_isolation=SimpleEventIsolation())
    dp.errors.register(on_error)
    dp.message.outer_middleware(UserMiddleware())
    dp.callback_query.outer_middleware(UserMiddleware())
    for router in get_routers():
        dp.include_router(router)
    return dp


async def on_error(event: ErrorEvent):
    """Непойманная ошибка в обработчике: пишем в лог и отвечаем человеку, чтобы он не ждал молча."""
    logger.exception("Ошибка в обработчике бота", exc_info=event.exception)
    update = event.update
    try:
        if update.callback_query:
            await update.callback_query.answer("⚠️ Error. /start", show_alert=True)
        elif update.message:
            await update.message.answer("⚠️ Щось пішло не так · Что-то пошло не так · Something went wrong. /start")
    except Exception:  # noqa: BLE001 — ответить не удалось, ошибка уже в логе
        pass
    return True


def _commands(lang):
    if is_auth_only():
        # бот только для входа на сайт: меню команд не нужно, остаются «Старт» и политика
        return [
            BotCommand(command="start", description=t(lang, "cmd_start_auth")),
            BotCommand(command="privacy", description=t(lang, "cmd_privacy")),
        ]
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
    logger.info(
        "Бот @%s запущен, режим: %s. Админы: %s",
        me.username, "только вход на сайт" if is_auth_only() else "полный", settings.TELEGRAM_ADMIN_IDS or "не заданы",
    )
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
