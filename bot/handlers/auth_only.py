"""Режим BOT_MODE=auth (по умолчанию): бот — помощник сайта, а не второй каталог.

Здесь меню, вход на сайт («Да, это я»), выбор языка и ответ на всё остальное. Рядом лежат:
owner.py — «Мои объявления», subs.py — подписки и напоминания о событиях, rating.py — оценка после обращения,
admin.py — жалобы и сводка для админа, inline.py — поиск из любого чата.
Уведомления и рассылки отправляет воркер. Полный бот с каталогом в чате возвращается строкой BOT_MODE=full в .env."""

import contextlib

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, MenuButtonWebApp, Message, WebAppInfo
from django.conf import settings

from catalog.i18n import LANGS

from .. import db
from .. import keyboards as kb
from ..texts import LANG_PROMPT, t
from ..utils import escape
from . import owner, subs
from .common import pick_lang, privacy_text, remove_markup

router = Router(name="auth_only")


# Ссылки для рассылки владельцам: t.me/<бот>?start=add — анкета сразу внутри Telegram, вход без пароля.
# add_job / add_housing / add_event открывают анкету нужного типа.
ADD_LINKS = {"add": "", "add_business": "business", "add_job": "job", "add_housing": "housing", "add_event": "event"}


def app_url():
    """Страница, которая открывает сайт внутри Telegram уже со входом. Пусто, пока у сайта нет адреса с https."""
    return db.app_url()


def add_path(kind=""):
    return "/my/new/" + (f"?kind={kind}" if kind else "")


def menu_markup(lang):
    return kb.companion_menu(lang, app_url=app_url(), site_url=db.site_url(), add_url=db.app_url(add_path()))


async def show_menu(message: Message, lang: str, key="companion_start"):
    await message.answer(t(lang, key, name=escape(settings.PROJECT_NAME)), reply_markup=menu_markup(lang))


async def set_menu_button(bot: Bot, chat_id: int, lang: str):
    """Кнопка «Каталог» рядом с полем ввода — на языке человека."""
    url = app_url()
    if not url:
        return
    with contextlib.suppress(TelegramAPIError):  # кнопка — удобство; без неё всё работает
        await bot.set_chat_menu_button(
            chat_id=chat_id, menu_button=MenuButtonWebApp(text=t(lang, "menu_button"), web_app=WebAppInfo(url=url))
        )


@router.message(CommandStart())
async def cmd_start(message: Message, user: db.UserCtx, state: FSMContext, command: CommandObject, bot: Bot):
    await state.clear()
    lang = pick_lang(user, message.from_user.language_code)
    args = (command.args or "").strip()
    if args.startswith("login_"):
        # Не подтверждаем сразу: ссылку мог прислать посторонний, чтобы войти на сайт от чужого имени.
        token = args.removeprefix("login_")[:48]
        await message.answer(
            t(lang, "login_confirm", name=escape(settings.PROJECT_NAME)), reply_markup=kb.login_confirm(token, lang)
        )
        return
    if args.startswith("sub_"):  # кнопка «Подписаться» в разделе сайта
        await subs.subscribe_from_link(message, user, lang, args)
        return
    if args.startswith("rem_"):  # кнопка «Напомнить» на странице события
        await subs.remind_from_link(message, user, lang, args)
        return
    if args == "my":
        await owner.show_list(message, user, lang)
        return
    if args in ADD_LINKS:  # ссылка из приглашения: сразу кнопка с анкетой нужного типа
        path = add_path(ADD_LINKS[args])
        await set_menu_button(bot, message.chat.id, lang)
        await message.answer(
            t(lang, "companion_add", name=escape(settings.PROJECT_NAME)),
            reply_markup=kb.add_listing(lang, db.app_url(path), db.site_url(path)),
        )
        return
    if args == "subs":
        await subs.show_list(message, user, lang)
        return
    await set_menu_button(bot, message.chat.id, lang)
    await show_menu(message, lang)


@router.callback_query(F.data.startswith("login:"))
async def on_login_confirm(callback: CallbackQuery, user: db.UserCtx):
    lang = pick_lang(user, callback.from_user.language_code)
    await callback.answer()
    await remove_markup(callback.message)
    token = callback.data.removeprefix("login:")
    if token == "no":
        await callback.message.answer(t(lang, "login_cancelled"))
        return
    result = await db.confirm_login(token, user.id)
    await callback.message.answer(t(lang, "login_ok" if result == "ok" else "login_expired"))


# --- язык ------------------------------------------------------------------------------


@router.message(Command("lang"))
async def cmd_lang(message: Message):
    await message.answer(LANG_PROMPT, reply_markup=kb.languages())


@router.callback_query(F.data == kb.MENU_LANG)
async def on_menu_lang(callback: CallbackQuery):
    await callback.answer()
    await callback.message.answer(LANG_PROMPT, reply_markup=kb.languages())


@router.callback_query(kb.LangCb.filter())
async def on_language(callback: CallbackQuery, callback_data: kb.LangCb, user: db.UserCtx, bot: Bot):
    await callback.answer()
    lang = callback_data.code
    if lang not in LANGS:
        return
    await db.set_language(user.id, lang)
    await remove_markup(callback.message)
    await callback.message.answer(t(lang, "lang_saved"))
    await set_menu_button(bot, callback.message.chat.id, lang)
    await show_menu(callback.message, lang)


@router.message(Command("privacy"))
async def cmd_privacy(message: Message, user: db.UserCtx):
    await message.answer(privacy_text(pick_lang(user, message.from_user.language_code)))


@router.message(Command("help"))
async def cmd_help(message: Message, user: db.UserCtx, state: FSMContext):
    """Что делает бот — подробно; приветствие по /start короткое и отсылает сюда."""
    await state.clear()
    await show_menu(message, pick_lang(user, message.from_user.language_code), key="companion_help")


# --- всё остальное: эти два обработчика должны идти последними --------------------------------


@router.message()
async def any_message(message: Message, user: db.UserCtx, state: FSMContext):
    await state.clear()
    await show_menu(message, pick_lang(user, message.from_user.language_code), key="companion_hint")


@router.callback_query()
async def any_button(callback: CallbackQuery, user: db.UserCtx):
    """Кнопки из старых сообщений полного бота (списки, анкеты) больше не работают."""
    await callback.answer(t(pick_lang(user, callback.from_user.language_code), "auth_only_short"), show_alert=True)
