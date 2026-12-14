"""Админу в боте-помощнике: решение по жалобам («Скрыть» / «Оставить») и сводка по команде /stats.
Сами жалобы, заявки на продвижение и еженедельную сводку присылает воркер."""

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from django.conf import settings

from .. import db, notices, store
from .. import keyboards as kb
from ..texts import t
from ..utils import escape
from .common import remove_markup

router = Router(name="admin")


@router.message(Command("stats"))
async def cmd_stats(message: Message, user: db.UserCtx):
    lang = settings.ADMIN_LANGUAGE
    if not user.is_admin:
        await message.answer(t(lang, "mod_not_admin"))
        return
    await message.answer(notices.stats_text(await store.weekly_stats(), lang))


@router.callback_query(kb.CmpCb.filter())
async def on_complaint(callback: CallbackQuery, callback_data: kb.CmpCb, user: db.UserCtx):
    lang = settings.ADMIN_LANGUAGE
    if not user.is_admin:
        await callback.answer(t(lang, "mod_not_admin"), show_alert=True)
        return
    hide = callback_data.a == "hide"
    result = await store.decide_complaint(callback_data.id, hide)
    if result is None:
        await callback.answer(t(lang, "business_unavailable"), show_alert=True)
        return
    if result == "":
        await callback.answer(t(lang, "cmp_already"), show_alert=True)
        await remove_markup(callback.message)
        return
    await callback.answer()
    await remove_markup(callback.message)
    status = t(lang, "cmp_hidden" if hide else "cmp_kept", admin=escape(user.display))
    await callback.message.reply(f"{status}\n#{result['business_id']} {escape(result['name'])}")
