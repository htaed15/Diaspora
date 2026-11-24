"""Кнопки «Одобрить» / «Отклонить» в заявках. Уведомление владельцу, перевод и пост
в каналы делает воркер — так одинаково работают решения из бота и из админки."""
from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery
from django.conf import settings

from .. import db
from .. import keyboards as kb
from ..texts import t
from ..utils import escape

router = Router(name="moderation")


@router.callback_query(kb.ModCb.filter(F.action.in_({"approve", "reject"})))
async def on_moderate(callback: CallbackQuery, callback_data: kb.ModCb, user: db.UserCtx):
    lang = settings.ADMIN_LANGUAGE
    if not user.is_admin:
        await callback.answer(t(lang, "mod_not_admin"), show_alert=True)
        return
    approve = callback_data.action == "approve"
    name = await db.moderate(callback_data.id, approve)
    if name is None:
        await callback.answer(t(lang, "business_unavailable"), show_alert=True)
        return
    if not name:
        await callback.answer(t(lang, "mod_already"), show_alert=True)
        try:
            await callback.message.edit_reply_markup(reply_markup=None)
        except TelegramBadRequest:
            pass
        return
    await callback.answer()
    try:
        await callback.message.edit_reply_markup(reply_markup=None)
    except TelegramBadRequest:
        pass
    status = t(lang, "mod_approved" if approve else "mod_rejected", admin=escape(user.display))
    await callback.message.reply(f"{status}\n#{callback_data.id} {escape(name)}")
