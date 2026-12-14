"""Подписки на новые объявления раздела и напоминания о событиях.
Подписаться можно кнопкой на сайте (ссылка t.me/<бот>?start=sub_…) или здесь, в «Мои подписки»."""

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message

from catalog import companion
from catalog.models import Subscription

from .. import db, store
from .. import keyboards as kb
from ..texts import t
from ..utils import escape
from .common import pick_lang, safe_edit, set_markup

router = Router(name="subs")


async def show_list(message: Message, user: db.UserCtx, lang: str, edit=False):
    items = await store.list_subscriptions(user.id, lang)
    text = t(lang, "subs_title" if items else "subs_empty")
    markup = kb.subscriptions(items, lang)
    if edit:
        await safe_edit(message, text, markup)
    else:
        await message.answer(text, reply_markup=markup)


async def _subscribed_text(status, subscription, lang):
    if status in {"ok", "exists"}:
        label = await store.subscription_label(subscription, lang)
        return t(lang, "sub_" + status, label=escape(label))
    if status == "limit":
        return t(lang, "sub_limit", limit=Subscription.LIMIT)
    return t(lang, "sub_unknown")


async def subscribe_from_link(message: Message, user: db.UserCtx, lang: str, payload: str):
    """Кнопка «Подписаться» на сайте: /start sub_g3_0_HU."""
    target = companion.parse_subscribe_payload(payload)
    if target is None:
        await message.answer(t(lang, "sub_unknown"))
        return
    status, subscription = await store.subscribe(
        user.id, target["target"], target["target_id"], target["city_id"], target["country_code"]
    )
    await message.answer(await _subscribed_text(status, subscription, lang))
    if status != "unknown":
        await show_list(message, user, lang)


async def remind_from_link(message: Message, user: db.UserCtx, lang: str, payload: str):
    """Кнопка «Напомнить» на странице события: /start rem_<id>."""
    number = payload.removeprefix("rem_")
    status, info = ("none", None)
    if number.isdigit() and len(number) < 10:
        status, info = await store.add_event_reminder(user.id, int(number), lang)
    if info is None:
        await message.answer(t(lang, "rem_none"))
        return
    text = t(lang, "rem_" + status, name=escape(info["name"]), when=escape(info["when"]))
    await message.answer(text, reply_markup=kb.url_button(t(lang, "btn_view_site"), db.site_url(info["path"])))


@router.message(Command("subs"))
async def cmd_subs(message: Message, user: db.UserCtx):
    await show_list(message, user, pick_lang(user, message.from_user.language_code))


@router.callback_query(F.data == kb.MENU_SUBS)
async def on_menu_subs(callback: CallbackQuery, user: db.UserCtx):
    await callback.answer()
    await show_list(callback.message, user, pick_lang(user, callback.from_user.language_code))


@router.callback_query(kb.SubCb.filter())
async def on_subscription(callback: CallbackQuery, callback_data: kb.SubCb, user: db.UserCtx):
    lang = pick_lang(user, callback.from_user.language_code)
    action = callback_data.a
    if action == "list":
        await callback.answer()
        await show_list(callback.message, user, lang, edit=True)
    elif action == "add":
        await callback.answer()
        groups = await store.subscription_groups(lang)
        await safe_edit(callback.message, t(lang, "sub_pick_group"), kb.subscription_groups(groups, lang))
    elif action == "g":
        place = await store.subscription_cities(user.id, lang)
        groups = dict(await store.subscription_groups(lang))
        if place is None or callback_data.t not in groups:
            await callback.answer(t(lang, "sub_unknown"), show_alert=True)
            return
        await callback.answer()
        _country_id, country_name, cities = place
        await safe_edit(
            callback.message,
            t(lang, "sub_pick_city", group=escape(groups[callback_data.t])),
            kb.subscription_cities(callback_data.t, country_name, cities, lang),
        )
    elif action == "s":
        status, subscription = await store.subscribe(user.id, "g", callback_data.t, callback_data.c)
        await callback.answer()
        await callback.message.answer(await _subscribed_text(status, subscription, lang))
        await show_list(callback.message, user, lang, edit=True)
    elif action in {"off", "bye"}:
        # off — в списке подписок, bye — кнопка «Отписаться» под присланным объявлением
        label = await store.unsubscribe(user.id, callback_data.t, lang)
        await callback.answer(t(lang, "sub_removed", label=label) if label else t(lang, "sub_not_found"))
        if action == "off":
            await show_list(callback.message, user, lang, edit=True)
        else:
            await set_markup(callback.message, _without_callbacks(callback.message))
    else:
        await callback.answer()


def _without_callbacks(message: Message):
    """Кнопки-ссылки сообщения без кнопок действий: после отписки под объявлением остаётся только «Открыть»."""
    markup = getattr(message, "reply_markup", None)
    rows = [[button for button in row if button.url] for row in (markup.inline_keyboard if markup else [])]
    rows = [row for row in rows if row]
    return InlineKeyboardMarkup(inline_keyboard=rows) if rows else None
