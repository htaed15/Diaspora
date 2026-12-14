"""Поиск: по категориям и свободным текстом. Роутер подключается последним —
его обработчик текста ловит всё, что не перехватили меню и анкеты."""

from aiogram import Bot, F, Router
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from .. import db
from .. import keyboards as kb
from ..sender import send_card
from ..texts import t
from ..utils import clean_text, escape
from .common import ask_city, safe_edit

router = Router(name="search")

QUERY_MAX = 64


async def _require_city(message, user):
    if user.city_id:
        return True
    await message.answer(t(user.lang, "need_city"))
    await ask_city(message, user)
    return False


async def start_browse(message: Message, user: db.UserCtx):
    if not await _require_city(message, user):
        return
    items = await db.list_categories(0, user.lang)
    await message.answer(t(user.lang, "choose_category"), reply_markup=kb.categories(items, "s", user.lang))


@router.callback_query(kb.CatCb.filter(F.ctx == "s"))
async def on_browse(callback: CallbackQuery, callback_data: kb.CatCb, user: db.UserCtx):
    await callback.answer()
    lang = user.lang
    if callback_data.id == 0:
        items = await db.list_categories(0, lang)
        await safe_edit(callback.message, t(lang, "choose_category"), kb.categories(items, "s", lang))
        return
    info = await db.category_info(callback_data.id, lang)
    if info is None:
        return
    if info["has_children"]:
        items = await db.list_categories(info["id"], lang)
        await safe_edit(
            callback.message,
            t(lang, "choose_subcategory", category=escape(info["label"])),
            kb.categories(items, "s", lang, parent_id=info["id"], back_to=info["back_to"]),
        )
        return
    await show_category_list(callback.message, user, info["id"], 0)


@router.callback_query(kb.CatCb.filter(F.ctx == "sa"))
async def on_category_list(callback: CallbackQuery, callback_data: kb.CatCb, user: db.UserCtx):
    await callback.answer()
    await show_category_list(callback.message, user, callback_data.id, 0)


async def show_category_list(message: Message, user: db.UserCtx, cat_id: int, page: int):
    if not await _require_city(message, user):
        return
    result = await db.list_by_category(cat_id, user.city_id, page, user.lang)
    if result is None:
        return
    city = await db.city_name(user.city_id, user.lang)
    text = t(user.lang, "results_title", title=escape(result.title), city=escape(city), total=result.total)
    if not result.total:
        text += "\n\n" + t(user.lang, "nothing_found")
    if result.ad_text:
        text += "\n\n" + result.ad_text
    markup = kb.business_list(result, "c", cat_id, user.lang, back_to=result.back_to, ad=result.ad)
    await safe_edit(message, text, markup)


async def show_search(message: Message, user: db.UserCtx, query: str, page: int, edit=False):
    result = await db.search(query, user.city_id, page, user.lang)
    if not result.total:
        await message.answer(t(user.lang, "nothing_found"))
        return
    city = await db.city_name(user.city_id, user.lang)
    text = t(user.lang, "results_title", title=escape(result.title), city=escape(city), total=result.total)
    if result.ad_text:
        text += "\n\n" + result.ad_text
    markup = kb.business_list(result, "q", 0, user.lang, ad=result.ad)
    if edit:
        await safe_edit(message, text, markup)
    else:
        await message.answer(text, reply_markup=markup)


@router.callback_query(kb.ListCb.filter())
async def on_page(callback: CallbackQuery, callback_data: kb.ListCb, user: db.UserCtx, state: FSMContext):
    await callback.answer()
    if callback_data.mode == "c":
        await show_category_list(callback.message, user, callback_data.key, callback_data.page)
        return
    query = (await state.get_data()).get("last_query")
    if not query or not user.city_id:
        await callback.message.answer(t(user.lang, "nothing_found"))
        return
    await show_search(callback.message, user, query, callback_data.page, edit=True)


async def show_public_card(bot: Bot, chat_id: int, user: db.UserCtx, business_id: int):
    """Карточка для пользователя: контакты, отзывы, ссылка на сайт."""
    card = await db.public_card(business_id, user.lang, viewer_id=user.id)
    if card is None:
        await bot.send_message(chat_id, t(user.lang, "business_unavailable"))
        return
    rows = kb.public_rows(card, user.lang, site_url=db.site_url(f"b/{business_id}/"))
    await send_card(bot, chat_id, card, kb.card(card.links, extra_rows=rows))


@router.callback_query(kb.BizCb.filter())
async def on_business(callback: CallbackQuery, callback_data: kb.BizCb, user: db.UserCtx, bot: Bot):
    await callback.answer()
    await show_public_card(bot, callback.message.chat.id, user, callback_data.id)


@router.callback_query(F.data == "noop")
async def on_noop(callback: CallbackQuery):
    await callback.answer()


@router.message(StateFilter(None), F.text, ~F.text.startswith("/"))
async def on_text_search(message: Message, user: db.UserCtx, state: FSMContext):
    query = clean_text(message.text).replace("\n", " ")[:QUERY_MAX]
    if len(query) < 2:
        await message.answer(t(user.lang, "query_too_short"))
        return
    if not await _require_city(message, user):
        return
    await state.update_data(last_query=query)
    await show_search(message, user, query, 0)


@router.callback_query()
async def on_stale_button(callback: CallbackQuery):
    """Кнопки из старых сообщений, которые больше ни к чему не относятся."""
    await callback.answer()
