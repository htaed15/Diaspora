"""Оценка после обращения. Человек открыл контакты мастера на сайте — через неделю воркер спрашивает,
как всё прошло. Оценка ставится кнопкой, слова к ней — следующим сообщением (по желанию)."""

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from catalog.services import REVIEW_MAX

from .. import db, store
from .. import keyboards as kb
from ..cards import stars
from ..states import RateForm
from ..texts import t
from ..utils import clean_text, escape
from .common import pick_lang, remove_markup

router = Router(name="rating")


@router.callback_query(kb.RateCb.filter())
async def on_rate(callback: CallbackQuery, callback_data: kb.RateCb, user: db.UserCtx, state: FSMContext):
    lang = pick_lang(user, callback.from_user.language_code)
    value, business_id = callback_data.v, callback_data.id
    await callback.answer()
    await remove_markup(callback.message)
    if value <= 0:  # «не обращался» или «без комментария»
        await state.clear()
        await callback.message.answer(t(lang, "rate_skipped" if value == 0 else "rate_done"))
        return
    if value > 5:
        return
    name = await store.rate(user.id, business_id, value, lang)
    if name is None:
        await callback.message.answer(t(lang, "rate_failed"))
        return
    await state.set_state(RateForm.text)
    await state.update_data(rate_business=business_id)
    await callback.message.answer(
        t(lang, "rate_saved", stars=stars(value), name=escape(name)), reply_markup=kb.rate_no_text(business_id, lang)
    )


@router.message(RateForm.text, F.text, ~F.text.startswith("/"))
async def on_rate_text(message: Message, user: db.UserCtx, state: FSMContext):
    lang = pick_lang(user, message.from_user.language_code)
    data = await state.get_data()
    await state.clear()
    text = clean_text(message.text)[:REVIEW_MAX]
    name = await store.add_review_text(user.id, data.get("rate_business"), text, lang) if text else None
    await message.answer(t(lang, "rate_text_saved" if name else "rate_failed"))
