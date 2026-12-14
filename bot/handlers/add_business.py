"""Анкета «Добавить заведение»: 11 шагов (фото и видео — на одном) → предпросмотр → заявка админам."""

import asyncio
import contextlib
from collections import defaultdict

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardButton, Message
from django.conf import settings

from catalog import services
from catalog.i18n import SERVED_LANGS, format_served_langs

from .. import db
from .. import keyboards as kb
from ..sender import notify_admins, send_card
from ..states import AddForm
from ..texts import t
from ..utils import (
    MAX_PHOTOS,
    MAX_VIDEOS,
    escape,
    normalize_phone,
    parse_links,
    validate_description,
    validate_name,
    validate_short,
)
from .common import ask_city, ask_country, privacy_text, remove_markup, safe_edit

router = Router(name="add_business")

# Фото из альбома приходят пачкой почти одновременно — без блокировки часть потеряется.
_photo_locks = defaultdict(asyncio.Lock)

REQUIRED_KEYS = ("name", "category_id", "city_id", "description")


async def start(message: Message, user: db.UserCtx, state: FSMContext):
    await state.clear()
    await state.set_state(AddForm.name)
    await state.update_data(languages=[user.lang], photos=[], videos=[])
    await message.answer(t(user.lang, "add_intro"), reply_markup=kb.main_menu(user.lang))
    await message.answer(t(user.lang, "ask_name"))


# --- шаги анкеты по порядку ---------------------------------------------------------


async def ask_phone(message, user, state):
    await state.set_state(AddForm.phone)
    await message.answer(t(user.lang, "ask_phone"), reply_markup=kb.skip(user.lang))


async def ask_links(message, user, state):
    await state.set_state(AddForm.links)
    await message.answer(t(user.lang, "ask_links"), reply_markup=kb.skip(user.lang))


async def ask_languages(message, user, state):
    await state.set_state(AddForm.languages)
    selected = (await state.get_data()).get("languages") or [user.lang]
    await message.answer(t(user.lang, "ask_languages"), reply_markup=kb.served_languages(selected, user.lang))


async def ask_hours(message, user, state):
    await state.set_state(AddForm.hours)
    await message.answer(t(user.lang, "ask_hours"), reply_markup=kb.skip(user.lang))


async def ask_description(message, user, state):
    await state.set_state(AddForm.description)
    await message.answer(t(user.lang, "ask_description"))


async def after_links(message, user, state):
    data = await state.get_data()
    if not (data.get("phone") or data.get("telegram") or data.get("instagram") or data.get("website")):
        await message.answer(t(user.lang, "err_no_contacts"))
        await ask_phone(message, user, state)
        return
    await ask_languages(message, user, state)


@router.message(AddForm.name, F.text)
async def on_name(message: Message, user: db.UserCtx, state: FSMContext):
    name = validate_name(message.text)
    if not name:
        await message.answer(t(user.lang, "err_name"))
        return
    await state.update_data(name=name)
    await state.set_state(AddForm.category)
    items = await db.list_categories(0, user.lang)
    await message.answer(t(user.lang, "ask_category"), reply_markup=kb.categories(items, "a", user.lang))


@router.callback_query(AddForm.category, kb.CatCb.filter(F.ctx == "a"))
async def on_category(callback: CallbackQuery, callback_data: kb.CatCb, user: db.UserCtx, state: FSMContext):
    await callback.answer()
    lang = user.lang
    if callback_data.id == 0:
        items = await db.list_categories(0, lang)
        await safe_edit(callback.message, t(lang, "ask_category"), kb.categories(items, "a", lang))
        return
    info = await db.category_info(callback_data.id, lang)
    if info is None:
        return
    if info["has_children"]:
        items = await db.list_categories(info["id"], lang)
        await safe_edit(
            callback.message,
            t(lang, "choose_subcategory", category=escape(info["label"])),
            kb.categories(items, "a", lang, back_to=info["back_to"]),
        )
        return
    await state.update_data(category_id=info["id"])
    await safe_edit(callback.message, escape(info["label"]))
    await state.set_state(AddForm.city)
    await ask_city(callback.message, user, ctx="add")


@router.callback_query(AddForm.city, kb.CountryCb.filter(F.ctx == "add"))
async def on_country(callback: CallbackQuery, callback_data: kb.CountryCb, user: db.UserCtx):
    """Заведение может быть в другой стране, чем пользователь: страна пользователя не меняется."""
    await callback.answer()
    if callback_data.id == 0:
        await ask_country(callback.message, user, "add", edit=True)
        return
    await ask_city(callback.message, user, "add", country_id=callback_data.id, edit=True)


@router.callback_query(AddForm.city, kb.CityCb.filter(F.ctx == "add"))
async def on_city(callback: CallbackQuery, callback_data: kb.CityCb, user: db.UserCtx, state: FSMContext):
    await callback.answer()
    name = await db.city_name(callback_data.id, user.lang)
    if not name:
        return
    await state.update_data(city_id=callback_data.id, city_name="")
    await safe_edit(callback.message, escape(name))
    if await db.is_other_city(callback_data.id):
        await state.set_state(AddForm.city_name)
        await callback.message.answer(t(user.lang, "ask_city_name"))
        return
    await state.set_state(AddForm.address)
    await callback.message.answer(t(user.lang, "ask_address"), reply_markup=kb.skip(user.lang))


@router.message(AddForm.city_name, F.text)
async def on_city_name(message: Message, user: db.UserCtx, state: FSMContext):
    name = services.clean_city_name(message.text)
    if not name:
        await message.answer(t(user.lang, "err_city_name"))
        return
    await state.update_data(city_name=name)
    await state.set_state(AddForm.address)
    await message.answer(t(user.lang, "ask_address"), reply_markup=kb.skip(user.lang))


@router.callback_query(
    kb.AddCb.filter(F.action == "skip"), StateFilter(AddForm.address, AddForm.phone, AddForm.links, AddForm.hours)
)
async def on_skip(callback: CallbackQuery, user: db.UserCtx, state: FSMContext):
    await callback.answer()
    await remove_markup(callback.message)
    current = await state.get_state()
    if current == AddForm.address.state:
        await ask_phone(callback.message, user, state)
    elif current == AddForm.phone.state:
        await ask_links(callback.message, user, state)
    elif current == AddForm.links.state:
        await after_links(callback.message, user, state)
    elif current == AddForm.hours.state:
        await ask_description(callback.message, user, state)


@router.message(AddForm.address, F.text)
async def on_address(message: Message, user: db.UserCtx, state: FSMContext):
    address = validate_short(message.text)
    if not address:
        await message.answer(t(user.lang, "err_too_long", limit=255))
        return
    await state.update_data(address=address)
    await ask_phone(message, user, state)


@router.message(AddForm.phone, F.text)
async def on_phone(message: Message, user: db.UserCtx, state: FSMContext):
    phone = normalize_phone(message.text)
    if not phone:
        await message.answer(t(user.lang, "err_phone"), reply_markup=kb.skip(user.lang))
        return
    await state.update_data(phone=phone)
    await ask_links(message, user, state)


@router.message(AddForm.links, F.text)
async def on_links(message: Message, user: db.UserCtx, state: FSMContext):
    links, _unknown = parse_links(message.text)
    if not any(links.values()):
        await message.answer(t(user.lang, "err_links"), reply_markup=kb.skip(user.lang))
        return
    await state.update_data(**links)
    await ask_languages(message, user, state)


@router.callback_query(AddForm.languages, kb.ServedCb.filter())
async def on_served_language(callback: CallbackQuery, callback_data: kb.ServedCb, user: db.UserCtx, state: FSMContext):
    selected = list((await state.get_data()).get("languages") or [])
    if callback_data.code == "done":
        if not selected:
            await callback.answer(t(user.lang, "err_languages"), show_alert=True)
            return
        await callback.answer()
        await safe_edit(callback.message, t(user.lang, "label_languages") + " " + format_served_langs(selected))
        await ask_hours(callback.message, user, state)
        return
    if callback_data.code in SERVED_LANGS:
        if callback_data.code in selected:
            selected.remove(callback_data.code)
        else:
            selected.append(callback_data.code)
        await state.update_data(languages=selected)
    await callback.answer()
    with contextlib.suppress(TelegramBadRequest):  # «message is not modified» при двойном нажатии
        await callback.message.edit_reply_markup(reply_markup=kb.served_languages(selected, user.lang))


@router.message(AddForm.hours, F.text)
async def on_hours(message: Message, user: db.UserCtx, state: FSMContext):
    hours = validate_short(message.text)
    if not hours:
        await message.answer(t(user.lang, "err_too_long", limit=255))
        return
    await state.update_data(hours=hours)
    await ask_description(message, user, state)


@router.message(AddForm.description, F.text)
async def on_description(message: Message, user: db.UserCtx, state: FSMContext):
    description, length = validate_description(message.text)
    if not description:
        await message.answer(t(user.lang, "err_description", length=length))
        return
    await state.update_data(description=description)
    await state.set_state(AddForm.photos)
    await message.answer(t(user.lang, "ask_photos"), reply_markup=kb.done(user.lang))


@router.message(AddForm.photos, F.photo)
async def on_photo(message: Message, user: db.UserCtx, state: FSMContext):
    async with _photo_locks[user.telegram_id]:
        photos = list((await state.get_data()).get("photos") or [])
        if len(photos) >= MAX_PHOTOS:
            if not message.media_group_id:
                await message.answer(t(user.lang, "photo_limit"), reply_markup=kb.done(user.lang))
            return
        photos.append(message.photo[-1].file_id)
        await state.update_data(photos=photos)
    await message.answer(t(user.lang, "photo_added", count=len(photos)), reply_markup=kb.done(user.lang))


@router.message(AddForm.photos, F.video)
async def on_video(message: Message, user: db.UserCtx, state: FSMContext):
    async with _photo_locks[user.telegram_id]:
        videos = list((await state.get_data()).get("videos") or [])
        if len(videos) >= MAX_VIDEOS:
            if not message.media_group_id:
                await message.answer(t(user.lang, "video_limit"), reply_markup=kb.done(user.lang))
            return
        videos.append(message.video.file_id)
        await state.update_data(videos=videos)
    await message.answer(t(user.lang, "video_added", count=len(videos)), reply_markup=kb.done(user.lang))


@router.callback_query(AddForm.photos, kb.AddCb.filter(F.action == "done"))
async def on_photos_done(callback: CallbackQuery, user: db.UserCtx, state: FSMContext):
    await callback.answer()
    await remove_markup(callback.message)
    await state.set_state(AddForm.consent)
    text = t(user.lang, "ask_consent")
    if settings.PRIVACY_URL:
        text += "\n\n" + privacy_text(user.lang)
    await callback.message.answer(text, reply_markup=kb.consent(user.lang))


@router.callback_query(AddForm.consent, kb.AddCb.filter(F.action == "agree"))
async def on_consent(callback: CallbackQuery, user: db.UserCtx, state: FSMContext, bot: Bot):
    await callback.answer()
    await remove_markup(callback.message)
    data = await state.get_data()
    if any(key not in data for key in REQUIRED_KEYS):
        await state.clear()
        await callback.message.answer(t(user.lang, "err_session"), reply_markup=kb.main_menu(user.lang))
        return
    await state.update_data(consent=True)
    await state.set_state(AddForm.preview)
    card = await db.preview_card(data, user.lang)
    rows = [
        [InlineKeyboardButton(text=t(user.lang, "btn_submit"), callback_data=kb.AddCb(action="submit").pack())],
        [InlineKeyboardButton(text=t(user.lang, "btn_restart"), callback_data=kb.AddCb(action="restart").pack())],
    ]
    await callback.message.answer(t(user.lang, "preview_title"))
    await send_card(bot, callback.message.chat.id, card, kb.card(card.links, extra_rows=rows))


@router.callback_query(AddForm.preview, kb.AddCb.filter(F.action == "submit"))
async def on_submit(callback: CallbackQuery, user: db.UserCtx, state: FSMContext, bot: Bot):
    await callback.answer()
    data = await state.get_data()
    if any(key not in data for key in REQUIRED_KEYS) or not data.get("consent"):
        await state.clear()
        await callback.message.answer(t(user.lang, "err_session"), reply_markup=kb.main_menu(user.lang))
        return
    business_id = await db.create_business(user.id, data, user.lang)
    await state.clear()
    await remove_markup(callback.message)
    await callback.message.answer(t(user.lang, "submitted"), reply_markup=kb.main_menu(user.lang))
    if not await notify_admins(bot, business_id):
        await db.retry_admin_notification(business_id)


@router.callback_query(AddForm.preview, kb.AddCb.filter(F.action == "restart"))
async def on_restart(callback: CallbackQuery, user: db.UserCtx, state: FSMContext):
    await callback.answer()
    await remove_markup(callback.message)
    await start(callback.message, user, state)


# --- неверный ввод на шагах анкеты -------------------------------------------------


@router.message(StateFilter(AddForm.category, AddForm.city, AddForm.languages, AddForm.consent, AddForm.preview))
async def on_expect_buttons(message: Message, user: db.UserCtx):
    await message.answer(t(user.lang, "err_buttons"))


@router.message(AddForm.photos)
async def on_expect_photo(message: Message, user: db.UserCtx):
    await message.answer(t(user.lang, "err_photo"), reply_markup=kb.done(user.lang))


@router.message(
    StateFilter(
        AddForm.name,
        AddForm.city_name,
        AddForm.address,
        AddForm.phone,
        AddForm.links,
        AddForm.hours,
        AddForm.description,
    )
)
async def on_expect_text(message: Message, user: db.UserCtx):
    await message.answer(t(user.lang, "err_text"))
