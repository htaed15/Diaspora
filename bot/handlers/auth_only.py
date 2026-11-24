"""Режим BOT_MODE=auth (по умолчанию): бот нужен только для входа на сайт.

Каталог, анкеты и отзывы живут на сайте. Бот подтверждает вход («Да, это я») и на всё остальное
отвечает одной фразой со ссылкой на сайт. Уведомления владельцам и заявки админам на модерацию
отправляет воркер — они работают как раньше. Полный бот возвращается строкой BOT_MODE=full в .env."""
from aiogram import F, Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message, ReplyKeyboardRemove
from django.conf import settings

from catalog.i18n import LANGS

from .. import db
from .. import keyboards as kb
from ..texts import t
from ..utils import escape
from .common import privacy_text, remove_markup

router = Router(name="auth_only")


def pick_lang(user, telegram_language=""):
    """Язык ответа: выбранный раньше в боте, иначе язык интерфейса Telegram, иначе язык сайта по умолчанию."""
    if user.lang_chosen:
        return user.lang
    code = (telegram_language or "")[:2].lower()
    if code in LANGS:
        return code
    return settings.SITE_DEFAULT_LANG if settings.SITE_DEFAULT_LANG in LANGS else "ru"


def site_button(lang):
    url = db.site_url()
    if not url:
        return None
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=t(lang, "btn_open_site"), url=url)]])


async def explain(message: Message, lang: str):
    """Бот только для входа: объясняем и даём кнопку на сайт."""
    markup = site_button(lang)
    text = t(lang, "auth_only", name=escape(settings.PROJECT_NAME))
    if markup is None:
        # сайта с https ещё нет (локальный запуск) — заодно убираем меню прежнего, полного бота
        await message.answer(text, reply_markup=ReplyKeyboardRemove())
    else:
        await message.answer(text, reply_markup=markup)


@router.message(CommandStart())
async def cmd_start(message: Message, user: db.UserCtx, state: FSMContext, command: CommandObject):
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
    await explain(message, lang)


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


@router.message(Command("privacy"))
async def cmd_privacy(message: Message, user: db.UserCtx):
    await message.answer(privacy_text(pick_lang(user, message.from_user.language_code)))


@router.message()
async def any_message(message: Message, user: db.UserCtx):
    await explain(message, pick_lang(user, message.from_user.language_code))


@router.callback_query()
async def any_button(callback: CallbackQuery, user: db.UserCtx):
    """Кнопки из старых сообщений полного бота (списки, анкеты) больше не работают."""
    await callback.answer(t(pick_lang(user, callback.from_user.language_code), "auth_only_short"), show_alert=True)
