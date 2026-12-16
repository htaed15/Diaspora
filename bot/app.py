import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramAPIError
from aiogram.fsm.storage.memory import MemoryStorage, SimpleEventIsolation
from aiogram.types import BotCommand, ErrorEvent, MenuButtonWebApp, WebAppInfo
from django.conf import settings
from django.core.management.base import CommandError

from catalog.i18n import LANGS

from .db import site_url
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
    # inline-запросы (поиск из любого чата) идут без UserMiddleware: тех, кто только ищет, в базу не записываем
    for router in get_routers():
        dp.include_router(router)
    return dp


async def on_error(event: ErrorEvent):
    """Непойманная ошибка в обработчике: пишем в лог и отвечаем человеку, чтобы он не ждал молча."""
    logger.exception("Ошибка в обработчике бота", exc_info=event.exception)
    update = event.update
    try:
        if update.callback_query:
            await update.callback_query.answer("Error. /start", show_alert=True)
        elif update.message:
            await update.message.answer("Щось пішло не так · Что-то пошло не так · Something went wrong. /start")
    except TelegramAPIError:  # ответить не удалось (сеть, бот заблокирован); сама ошибка уже в логе
        pass
    return True


def _commands(lang):
    if is_auth_only():
        # бот-помощник сайта: вход, свои объявления, подписки, язык
        return [
            BotCommand(command="start", description=t(lang, "cmd_start_auth")),
            BotCommand(command="my", description=t(lang, "cmd_my")),
            BotCommand(command="subs", description=t(lang, "cmd_subs")),
            BotCommand(command="lang", description=t(lang, "cmd_lang")),
            BotCommand(command="help", description=t(lang, "cmd_help")),
            BotCommand(command="privacy", description=t(lang, "cmd_privacy")),
        ]
    return [
        BotCommand(command="start", description=t(lang, "cmd_start")),
        BotCommand(command="cancel", description=t(lang, "cmd_cancel")),
        BotCommand(command="help", description=t(lang, "cmd_help")),
        BotCommand(command="privacy", description=t(lang, "cmd_privacy")),
    ]


async def set_commands(bot):
    for lang in LANGS:
        await bot.set_my_commands(_commands(lang), language_code=lang)
    await bot.set_my_commands(_commands("uk"))


async def set_descriptions(bot):
    """Текст в пустом чате до кнопки «Старт» и строка в профиле бота — на трёх языках; без кода языка
    Telegram показывает украинский, как и список команд. Отказ Telegram запуску не мешает:
    описание — витрина, а не работа бота."""
    try:
        for code in [*LANGS, None]:
            lang = code or "uk"
            await bot.set_my_description(
                description=t(lang, "bot_description", name=settings.PROJECT_NAME), language_code=code
            )
            await bot.set_my_short_description(
                short_description=t(lang, "bot_short_description", name=settings.PROJECT_NAME), language_code=code
            )
    except TelegramAPIError as error:
        logger.warning("Описание бота не обновлено: %s", error)


async def set_menu_button(bot):
    """Кнопка «Каталог» рядом с полем ввода открывает сайт внутри Telegram уже со входом (страница /app/).
    Нужен адрес сайта с https; у каждого человека кнопка потом переводится на его язык (см. handlers/auth_only.py)."""
    url = site_url("/app/")
    if not is_auth_only() or not url:
        return
    lang = settings.SITE_DEFAULT_LANG if settings.SITE_DEFAULT_LANG in LANGS else "ru"
    try:
        await bot.set_chat_menu_button(
            menu_button=MenuButtonWebApp(text=t(lang, "menu_button"), web_app=WebAppInfo(url=url))
        )
    except TelegramAPIError as error:
        logger.warning("Кнопка «Каталог» не установлена: %s", error)


async def run_bot():
    bot = create_bot()
    dp = create_dispatcher()
    await set_commands(bot)
    await set_descriptions(bot)
    await set_menu_button(bot)
    me = await bot.get_me()
    logger.info(
        "Бот @%s запущен, режим: %s. Админы: %s",
        me.username,
        "помощник сайта" if is_auth_only() else "полный",
        settings.TELEGRAM_ADMIN_IDS or "не заданы",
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
