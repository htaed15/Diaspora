"""Отзывы: оценка 1–5, необязательный текст, уведомление владельцу, чтение последних отзывов."""

import logging

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from .. import db
from .. import keyboards as kb
from ..cards import stars
from ..sender import Postman
from ..states import ReviewForm
from ..texts import t
from ..utils import REVIEW_MAX, clean_text, escape, truncate
from .common import remove_markup

logger = logging.getLogger(__name__)
router = Router(name="reviews")


async def ask_stars(message: Message, user: db.UserCtx, state: FSMContext, business_id: int):
    await state.clear()
    target = await db.review_target(business_id, user.id)
    if target is None:
        await message.answer(t(user.lang, "business_unavailable"))
        return
    if target["own"]:
        await message.answer(t(user.lang, "review_own"))
        return
    text = t(user.lang, "review_ask_stars", name=escape(target["name"]))
    if target["existing"]:
        text += "\n" + t(user.lang, "review_replace_note")
    await message.answer(text, reply_markup=kb.review_stars(business_id))


@router.callback_query(kb.ReviewCb.filter(F.action == "new"))
async def on_new_review(callback: CallbackQuery, callback_data: kb.ReviewCb, user: db.UserCtx, state: FSMContext):
    await callback.answer()
    await ask_stars(callback.message, user, state, callback_data.id)


@router.callback_query(kb.StarCb.filter())
async def on_stars(callback: CallbackQuery, callback_data: kb.StarCb, user: db.UserCtx, state: FSMContext):
    await callback.answer()
    if not 1 <= callback_data.value <= 5:
        return
    await remove_markup(callback.message)
    await state.set_state(ReviewForm.text)
    await state.update_data(review_id=callback_data.id, review_stars=callback_data.value)
    await callback.message.answer(
        f"{stars(callback_data.value)}\n\n" + t(user.lang, "review_ask_text"), reply_markup=kb.review_skip(user.lang)
    )


async def _finish(message: Message, user: db.UserCtx, state: FSMContext, bot: Bot, text: str):
    data = await state.get_data()
    await state.clear()
    business_id, rating = data.get("review_id"), data.get("review_stars")
    if not business_id or not rating:
        await message.answer(t(user.lang, "err_session"), reply_markup=kb.main_menu(user.lang))
        return
    result = await db.save_review(business_id, user.id, rating, text, user.lang)
    if result is None:
        await message.answer(t(user.lang, "business_unavailable"), reply_markup=kb.main_menu(user.lang))
        return
    await message.answer(t(user.lang, "review_thanks"), reply_markup=kb.main_menu(user.lang))
    if result["owner_chat"]:
        lang = result["owner_lang"]
        quote = f"\n«{escape(truncate(text, 500))}»" if text else ""
        note = t(lang, "notify_review", name=escape(result["name"]), stars=stars(rating), text=quote)
        try:
            await Postman(bot).send_message(result["owner_chat"], note)
        except TelegramAPIError as error:  # владелец мог остановить бота
            logger.info("Владельцу заведения #%s не доставлено уведомление об отзыве: %s", business_id, error)


@router.message(ReviewForm.text, F.text)
async def on_review_text(message: Message, user: db.UserCtx, state: FSMContext, bot: Bot):
    text = clean_text(message.text)
    if len(text) > REVIEW_MAX:
        await message.answer(t(user.lang, "err_too_long", limit=REVIEW_MAX), reply_markup=kb.review_skip(user.lang))
        return
    await _finish(message, user, state, bot, text)


@router.callback_query(ReviewForm.text, F.data == kb.REVIEW_SKIP)
async def on_review_skip(callback: CallbackQuery, user: db.UserCtx, state: FSMContext, bot: Bot):
    await callback.answer()
    await remove_markup(callback.message)
    await _finish(callback.message, user, state, bot, "")


@router.message(ReviewForm.text)
async def on_review_not_text(message: Message, user: db.UserCtx):
    await message.answer(t(user.lang, "err_text"), reply_markup=kb.review_skip(user.lang))


@router.callback_query(kb.ReviewCb.filter(F.action == "list"))
async def on_list_reviews(callback: CallbackQuery, callback_data: kb.ReviewCb, user: db.UserCtx):
    await callback.answer()
    result = await db.list_reviews(callback_data.id)
    if result is None:
        await callback.message.answer(t(user.lang, "business_unavailable"))
        return
    name, reviews = result
    if not reviews:
        await callback.message.answer(t(user.lang, "reviews_empty"))
        return
    lines = [t(user.lang, "reviews_title", name=escape(name)), ""]
    for rating, author, text, date in reviews:
        lines.append(f"{rating} <b>{escape(author)}</b>, {date}")
        if text:
            lines.append(escape(truncate(text, 600)))
        lines.append("")
    markup = kb.card(
        [],
        extra_rows=[
            [
                kb.InlineKeyboardButton(
                    text=t(user.lang, "btn_review"), callback_data=kb.ReviewCb(id=callback_data.id, action="new").pack()
                )
            ]
        ],
    )
    await callback.message.answer("\n".join(lines).strip(), reply_markup=markup)
