import contextlib

from aiogram.exceptions import TelegramBadRequest
from django.conf import settings

from catalog.i18n import LANGS

from .. import db
from .. import keyboards as kb
from ..texts import t
from ..utils import escape


def pick_lang(user, telegram_language=""):
    """Язык ответа: выбранный человеком (в боте или на сайте), иначе язык его Telegram,
    иначе язык сайта по умолчанию."""
    if user.lang_chosen:
        return user.lang
    code = (telegram_language or "")[:2].lower()
    if code in LANGS:
        return code
    return settings.SITE_DEFAULT_LANG if settings.SITE_DEFAULT_LANG in LANGS else "ru"


def privacy_text(lang):
    """Ссылка на политику и контакт по вопросам данных — для /privacy и шага согласия в анкете."""
    lines = [
        t(lang, "privacy_link", url=escape(settings.PRIVACY_URL))
        if settings.PRIVACY_URL
        else t(lang, "privacy_not_ready")
    ]
    if settings.SUPPORT_CONTACT:
        lines.append(t(lang, "privacy_contact", contact=escape(settings.SUPPORT_CONTACT)))
    return "\n".join(lines)


async def safe_edit(message, text, reply_markup=None):
    """Редактирует сообщение; если нельзя (фото, слишком старое) — отправляет новое."""
    try:
        await message.edit_text(text, reply_markup=reply_markup)
    except TelegramBadRequest as error:
        if "message is not modified" in str(error):
            return
        await message.answer(text, reply_markup=reply_markup)


async def remove_markup(message):
    await set_markup(message, None)


async def set_markup(message, reply_markup):
    """Меняет кнопки под сообщением; если уже нельзя (слишком старое, те же кнопки) — молча оставляет как есть."""
    with contextlib.suppress(TelegramBadRequest):
        await message.edit_reply_markup(reply_markup=reply_markup)


async def show_menu(message, user):
    await message.answer(t(user.lang, "menu_hint"), reply_markup=kb.main_menu(user.lang))


async def ask_country(message, user, ctx="user", edit=False):
    countries = await db.list_countries(user.lang)
    if not countries:
        await message.answer(t(user.lang, "no_countries"))
        return
    markup = kb.countries(countries, ctx)
    if edit:
        await safe_edit(message, t(user.lang, "country_prompt"), markup)
    else:
        await message.answer(t(user.lang, "country_prompt"), reply_markup=markup)


async def ask_city(message, user, ctx="user", country_id=None, edit=False):
    """Список городов страны. Без country_id берётся страна пользователя; если открыто несколько
    стран, а своя не выбрана, сначала спрашиваем страну."""
    if country_id is None:
        country_id, total = await db.resolve_country(user.id)
    else:
        total = len(await db.list_countries(user.lang))
    if country_id is None:
        if total == 0:
            await message.answer(t(user.lang, "no_countries"))
        else:
            await ask_country(message, user, ctx, edit=edit)
        return
    cities = await db.list_cities(country_id, user.lang)
    key = "city_prompt" if ctx == "user" else "ask_city"
    markup = kb.cities(cities, ctx, user.lang, can_change_country=total > 1)
    if edit:
        await safe_edit(message, t(user.lang, key), markup)
    else:
        await message.answer(t(user.lang, key), reply_markup=markup)
