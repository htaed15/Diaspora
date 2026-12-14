"""«Мои объявления» в боте-помощнике: список со статусами, продление, скрыть / показать, ссылки на сайт.
Сама анкета и её правка — на сайте, в кабинете."""

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from catalog import kinds
from catalog.models import LISTING_DAYS

from .. import db, notices, store
from .. import keyboards as kb
from ..texts import t
from ..utils import escape
from .common import pick_lang, remove_markup, safe_edit

router = Router(name="owner")


async def show_list(message: Message, user: db.UserCtx, lang: str, edit=False):
    items = await store.owner_listings(user.id, lang)
    # «Добавить объявление» открывает анкету прямо в Telegram (вход сам), без https — ссылку на сайт
    app_add, site_add = db.app_url("/my/new/"), db.site_url("/my/new/")
    if items:
        text, markup = t(lang, "my_list_title"), kb.my_listings(items, lang, app_add, site_add)
    else:
        text, markup = t(lang, "my_none"), kb.add_listing(lang, app_add, site_add)
    if edit:
        await safe_edit(message, text, markup)
    else:
        await message.answer(text, reply_markup=markup)


async def _show_card(message: Message, user: db.UserCtx, lang: str, business_id: int):
    item = await store.owner_listing(user.id, business_id, lang)
    if item is None:
        await safe_edit(message, t(lang, "listing_gone"))
        return
    markup = kb.my_listing(
        item,
        lang,
        LISTING_DAYS,
        view_url=db.site_url(f"/b/{business_id}/"),
        edit_url=db.site_url(f"/my/{business_id}/edit/"),
    )
    await safe_edit(message, notices.my_listing_text(item, lang), markup)


@router.message(Command("my"))
async def cmd_my(message: Message, user: db.UserCtx):
    await show_list(message, user, pick_lang(user, message.from_user.language_code))


@router.callback_query(F.data == kb.MENU_MY)
async def on_menu_my(callback: CallbackQuery, user: db.UserCtx):
    await callback.answer()
    await show_list(callback.message, user, pick_lang(user, callback.from_user.language_code))


@router.callback_query(kb.MyCb.filter())
async def on_listing(callback: CallbackQuery, callback_data: kb.MyCb, user: db.UserCtx):
    lang = pick_lang(user, callback.from_user.language_code)
    action, business_id = callback_data.action, callback_data.id
    if action == "list":
        await callback.answer()
        await show_list(callback.message, user, lang, edit=True)
    elif action == "open":
        await callback.answer()
        await _show_card(callback.message, user, lang, business_id)
    elif action in {"renew", "rr"}:
        # renew — кнопка в карточке объявления, rr — под напоминанием воркера о сроке показа
        until = await store.renew(user.id, business_id)
        if until is None:
            await callback.answer(t(lang, "renew_unavailable"), show_alert=True)
            return
        await callback.answer()
        item = await store.owner_listing(user.id, business_id, lang)
        await callback.message.answer(
            t(lang, "renewed_ok", name=escape(item["name"]), date=kinds.day_text(until, lang))
        )
        if action == "rr":
            await remove_markup(callback.message)
        else:
            await _show_card(callback.message, user, lang, business_id)
    elif action in {"hide", "show"}:
        status = await store.set_visibility(user.id, business_id, visible=action == "show")
        if status is None:
            await callback.answer(t(lang, "listing_gone"), show_alert=True)
            return
        await callback.answer(t(lang, "listing_shown" if action == "show" else "listing_hidden"))
        await _show_card(callback.message, user, lang, business_id)
    else:
        await callback.answer()
