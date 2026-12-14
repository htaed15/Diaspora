"""Кнопки «Одобрить» / «Отклонить» в заявках. Отклонение — с причиной: типовая кнопкой или своя текстом.
Уведомление владельцу, перевод и пост в каналы делает воркер — так одинаково работают решения из бота и из админки."""

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message
from django.conf import settings

from .. import db
from .. import keyboards as kb
from ..states import ModForm
from ..texts import t
from ..utils import clean_text, escape
from .common import remove_markup, set_markup

router = Router(name="moderation")


def _with_links(message: Message, markup: InlineKeyboardMarkup):
    """Новые кнопки решения под заявкой; ссылки объявления (Telegram, Instagram, сайт, маршрут) остаются на месте."""
    current = getattr(message, "reply_markup", None)
    rows = [row for row in (current.inline_keyboard if current else []) if all(button.url for button in row)]
    return InlineKeyboardMarkup(inline_keyboard=rows + markup.inline_keyboard)


async def _report(message: Message, bid: int, name, approve: bool, admin: str, reason: str = "", kept: bool = False):
    """Итог решения в ответ на заявку. name: None — заявки нет, "" — её уже рассмотрели.
    kept — объявление уже было на сайте (опубликовано без проверки), и админ его оставил."""
    lang = settings.ADMIN_LANGUAGE
    if name is None:
        await message.reply(t(lang, "business_unavailable"))
        return
    if not name:
        await message.reply(t(lang, "mod_already"))
        return
    status = t(lang, "mod_kept" if kept else "mod_approved" if approve else "mod_rejected", admin=escape(admin))
    reason_line = t(lang, "reason", reason=escape(reason)) if reason else ""
    await message.reply(f"{status}\n#{bid} {escape(name)}{reason_line}")


@router.callback_query(kb.ModCb.filter())
async def on_moderate(callback: CallbackQuery, callback_data: kb.ModCb, user: db.UserCtx, state: FSMContext):
    lang = settings.ADMIN_LANGUAGE
    if not user.is_admin:
        await callback.answer(t(lang, "mod_not_admin"), show_alert=True)
        return
    action, bid = callback_data.action, callback_data.id
    reason_key = action.removeprefix("r_") if action.startswith("r_") else ""
    # "pending" — ждёт решения; "live" — уже на сайте без проверки (можно оставить или снять); иначе решать нечего
    review = await db.review_state(bid)
    if action in {"reject", "custom", "back"}:
        # шаги выбора причины: решение по объявлению должно быть ещё возможно
        if not review:
            await callback.answer(t(lang, "mod_already"), show_alert=True)
            await remove_markup(callback.message)
            return
        if action == "reject":
            await callback.answer(t(lang, "mod_pick_reason"))
            await set_markup(callback.message, _with_links(callback.message, kb.reject_reasons(bid, lang)))
        elif action == "back":
            await state.clear()
            await callback.answer()
            await set_markup(
                callback.message, _with_links(callback.message, kb.moderation(bid, lang, live=review == "live"))
            )
        else:
            await state.set_state(ModForm.reason)
            await state.update_data(mod_business=bid)
            await callback.answer()
            await callback.message.reply(t(lang, "mod_ask_reason", id=bid))
        return
    if action != "approve" and action != "none" and reason_key not in kb.REJECT_REASONS:
        await callback.answer()
        return
    approve = action == "approve"
    name = await db.moderate(bid, approve, reason_key=reason_key)
    if name:
        await callback.answer()
    else:
        await callback.answer(t(lang, "mod_already" if name == "" else "business_unavailable"), show_alert=True)
    await state.clear()
    await remove_markup(callback.message)
    if name:
        reason = t(lang, "reject_" + reason_key) if reason_key else ""
        await _report(callback.message, bid, name, approve, user.display, reason, kept=approve and review == "live")


@router.message(ModForm.reason, F.text, ~F.text.startswith("/"))
async def on_custom_reason(message: Message, user: db.UserCtx, state: FSMContext):
    """Админ написал свою причину отказа."""
    data = await state.get_data()
    await state.clear()
    if not user.is_admin:
        return
    bid = data.get("mod_business")
    reason = " ".join(clean_text(message.text).split())[:255]
    name = await db.moderate(bid, False, reason_text=reason)
    await _report(message, bid, name, False, user.display, reason)
