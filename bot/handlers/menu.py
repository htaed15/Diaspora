"""Старт, язык, город и кнопки главного меню. Этот роутер подключается раньше анкет:
нажатие кнопки меню посреди анкеты завершает её и открывает нужный раздел."""

from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from django.conf import settings

from catalog.i18n import LANGS

from .. import db
from .. import keyboards as kb
from ..texts import LANG_PROMPT, t, variants
from ..utils import escape
from . import add_business, my_business, reviews, search
from .common import ask_city, ask_country, privacy_text, remove_markup, safe_edit, show_menu

router = Router(name="menu")


def welcome_text(lang):
    return t(lang, "welcome", name=escape(settings.PROJECT_NAME))


async def send_welcome(message: Message, lang: str):
    """Приветствие в две строки; под ним первая кнопка — каталог внутри Telegram."""
    await message.answer(welcome_text(lang), reply_markup=kb.open_catalog(lang, db.app_url(), db.site_url()))


def help_text(lang):
    """Названия кнопок берутся из самих кнопок меню."""
    return t(
        lang,
        "help_full",
        name=escape(settings.PROJECT_NAME),
        search=t(lang, "btn_search"),
        add=t(lang, "btn_add"),
        my=t(lang, "btn_my"),
        city=t(lang, "btn_city"),
        language=t(lang, "btn_lang"),
    )


def parse_payload(payload):
    """Ссылки с сайта: t.me/<бот>?start=biz_12 | review_12 | add → (действие, id)."""
    payload = (payload or "").strip()
    if payload == "add":
        return "add", 0
    kind, _, raw_id = payload.partition("_")
    if kind in {"biz", "review"} and raw_id.isdigit():
        return kind, int(raw_id)
    return None, 0


async def run_payload(message: Message, user: db.UserCtx, state: FSMContext, bot: Bot, payload: str):
    """Выполняет действие из ссылки. False — ссылки не было или она непонятна."""
    action, business_id = parse_payload(payload)
    if action == "biz":
        await show_menu(message, user)
        await search.show_public_card(bot, message.chat.id, user, business_id)
    elif action == "review":
        await reviews.ask_stars(message, user, state, business_id)
    elif action == "add":
        await add_business.start(message, user, state)
    else:
        return False
    return True


async def confirm_site_login(message: Message, user: db.UserCtx, token: str):
    result = await db.confirm_login(token, user.id)
    await message.answer(t(user.lang, "login_ok" if result == "ok" else "login_expired"))


@router.message(CommandStart())
async def cmd_start(message: Message, user: db.UserCtx, state: FSMContext, bot: Bot, command: CommandObject):
    await state.clear()
    args = (command.args or "").strip()
    if args.startswith("login_"):  # вход на сайт — язык и город для этого не нужны
        # Не подтверждаем сразу: ссылку мог прислать посторонний, чтобы войти на сайт от чужого имени.
        token = args.removeprefix("login_")[:48]
        await message.answer(
            t(user.lang, "login_confirm", name=escape(settings.PROJECT_NAME)),
            reply_markup=kb.login_confirm(token, user.lang),
        )
        return
    if not user.lang_chosen:
        # Сначала язык; действие из ссылки выполним сразу после выбора
        if command.args:
            await state.update_data(start_payload=command.args)
        await message.answer(LANG_PROMPT, reply_markup=kb.languages())
        return
    if command.args and await run_payload(message, user, state, bot, command.args):
        return
    await send_welcome(message, user.lang)
    if not user.city_id:
        await ask_city(message, user)
        return
    await show_menu(message, user)


@router.callback_query(F.data.startswith("login:"))
async def on_login_confirm(callback: CallbackQuery, user: db.UserCtx):
    await callback.answer()
    await remove_markup(callback.message)
    token = callback.data.removeprefix("login:")
    if token == "no":
        await callback.message.answer(t(user.lang, "login_cancelled"))
        return
    await confirm_site_login(callback.message, user, token)


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, user: db.UserCtx, state: FSMContext):
    await state.clear()
    await message.answer(t(user.lang, "cancelled"), reply_markup=kb.main_menu(user.lang))


@router.message(Command("privacy"))
async def cmd_privacy(message: Message, user: db.UserCtx):
    await message.answer(privacy_text(user.lang))


@router.message(Command("help"))
async def cmd_help(message: Message, user: db.UserCtx, state: FSMContext):
    await state.clear()
    await message.answer(help_text(user.lang), reply_markup=kb.main_menu(user.lang))


@router.message(Command("lang"))
@router.message(F.text.in_(variants("btn_lang")))
async def ask_language(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(LANG_PROMPT, reply_markup=kb.languages())


@router.callback_query(kb.LangCb.filter())
async def on_language(callback: CallbackQuery, callback_data: kb.LangCb, user: db.UserCtx, state: FSMContext, bot: Bot):
    lang = callback_data.code if callback_data.code in LANGS else "uk"
    await db.set_language(user.id, lang)
    user = user.with_lang(lang)
    await callback.answer()
    await safe_edit(callback.message, t(lang, "lang_saved"))
    payload = (await state.get_data()).get("start_payload")
    if payload:
        await state.update_data(start_payload=None)
        if await run_payload(callback.message, user, state, bot, payload):
            return
    if not user.city_id:
        await send_welcome(callback.message, lang)
        await ask_city(callback.message, user)
        return
    await show_menu(callback.message, user)


@router.message(Command("city"))
@router.message(F.text.in_(variants("btn_city")))
async def change_city(message: Message, user: db.UserCtx, state: FSMContext):
    await state.clear()
    await ask_city(message, user)


@router.callback_query(kb.CountryCb.filter(F.ctx == "user"))
async def on_country(callback: CallbackQuery, callback_data: kb.CountryCb, user: db.UserCtx):
    await callback.answer()
    if callback_data.id == 0:  # «Другая страна» под списком городов
        await ask_country(callback.message, user, "user", edit=True)
        return
    name = await db.set_country(user.id, callback_data.id, user.lang)
    if name is None:
        return
    await safe_edit(callback.message, t(user.lang, "country_saved", country=escape(name)))
    await ask_city(callback.message, user, "user", country_id=callback_data.id)


@router.callback_query(kb.CityCb.filter(F.ctx == "user"))
async def on_city(callback: CallbackQuery, callback_data: kb.CityCb, user: db.UserCtx):
    name = await db.set_city(user.id, callback_data.id, user.lang)
    await callback.answer()
    if name is None:
        return
    await safe_edit(callback.message, t(user.lang, "city_saved", city=escape(name)))
    await show_menu(callback.message, user.with_city(callback_data.id))


@router.message(F.text.in_(variants("btn_search")))
async def menu_search(message: Message, user: db.UserCtx, state: FSMContext):
    await state.clear()
    await search.start_browse(message, user)


@router.message(F.text.in_(variants("btn_add")))
async def menu_add(message: Message, user: db.UserCtx, state: FSMContext):
    await add_business.start(message, user, state)


@router.message(F.text.in_(variants("btn_my")))
async def menu_my(message: Message, user: db.UserCtx, state: FSMContext):
    await state.clear()
    await my_business.show_list(message, user)
