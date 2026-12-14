"""«Мои заведения»: статус, правка полей (с повторной модерацией), скрыть/показать."""

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from .. import db
from .. import keyboards as kb
from ..sender import notify_admins, send_card
from ..states import EditForm
from ..texts import t
from ..utils import normalize_phone, parse_links, validate_description, validate_name, validate_short

router = Router(name="my_business")


async def show_list(message: Message, user: db.UserCtx):
    items = await db.my_businesses(user.id)
    if not items:
        await message.answer(t(user.lang, "my_empty"))
        return
    await message.answer(t(user.lang, "my_title"), reply_markup=kb.my_list(items, user.lang))


@router.callback_query(kb.MyCb.filter(F.action == "open"))
async def on_open(callback: CallbackQuery, callback_data: kb.MyCb, user: db.UserCtx, bot: Bot):
    await callback.answer()
    result = await db.owner_card(callback_data.id, user.id, user.lang)
    if result is None:
        await callback.message.answer(t(user.lang, "business_unavailable"))
        return
    card, status = result
    markup = kb.card(card.links, extra_rows=kb.owner_rows(callback_data.id, status, user.lang))
    await send_card(bot, callback.message.chat.id, card, markup)


@router.callback_query(kb.MyCb.filter(F.action == "edit"))
async def on_edit(callback: CallbackQuery, callback_data: kb.MyCb, user: db.UserCtx):
    await callback.answer()
    await callback.message.answer(
        t(user.lang, "choose_field"), reply_markup=kb.edit_fields(callback_data.id, user.lang)
    )


@router.callback_query(kb.MyCb.filter(F.action.in_({"hide", "show"})))
async def on_visibility(callback: CallbackQuery, callback_data: kb.MyCb, user: db.UserCtx):
    status = await db.set_visibility(callback_data.id, user.id, visible=callback_data.action == "show")
    await callback.answer()
    if status is None:
        await callback.message.answer(t(user.lang, "business_unavailable"))
    elif status == "hidden":
        await callback.message.answer(t(user.lang, "hidden_ok"))
    elif status == "approved":
        await callback.message.answer(t(user.lang, "shown_ok"))
    else:
        await callback.message.answer(t(user.lang, "status_line", status=t(user.lang, "status_" + status)))


@router.callback_query(kb.EditCb.filter())
async def on_field(callback: CallbackQuery, callback_data: kb.EditCb, user: db.UserCtx, state: FSMContext):
    await callback.answer()
    if callback_data.field not in kb.EDITABLE_FIELDS:
        return
    await state.set_state(EditForm.value)
    await state.update_data(edit_id=callback_data.id, edit_field=callback_data.field)
    hint = t(user.lang, "ask_new_value", field=t(user.lang, "field_" + callback_data.field))
    if callback_data.field == "links":
        hint += "\n\n" + t(user.lang, "ask_links")
    elif callback_data.field == "description":
        hint += "\n\n" + t(user.lang, "ask_description")
    await callback.message.answer(hint)


def _parse_value(field_name, text, lang):
    """Возвращает (значение, None) или (None, текст ошибки)."""
    if field_name == "name":
        value = validate_name(text)
        return (value, None) if value else (None, t(lang, "err_name"))
    if field_name == "description":
        value, length = validate_description(text)
        return (value, None) if value else (None, t(lang, "err_description", length=length))
    if field_name == "phone":
        value = normalize_phone(text)
        return (value, None) if value else (None, t(lang, "err_phone"))
    if field_name == "links":
        links, _unknown = parse_links(text)
        return (links, None) if any(links.values()) else (None, t(lang, "err_links"))
    if field_name in {"address", "hours"}:
        value = validate_short(text)
        return (value, None) if value else (None, t(lang, "err_too_long", limit=255))
    return None, t(lang, "err_session")


@router.message(EditForm.value, F.text)
async def on_value(message: Message, user: db.UserCtx, state: FSMContext, bot: Bot):
    data = await state.get_data()
    business_id, field_name = data.get("edit_id"), data.get("edit_field")
    if not business_id or field_name not in kb.EDITABLE_FIELDS:
        await state.clear()
        await message.answer(t(user.lang, "err_session"), reply_markup=kb.main_menu(user.lang))
        return
    value, error = _parse_value(field_name, message.text, user.lang)
    if error:
        await message.answer(error)
        return
    ok = await db.update_field(business_id, user.id, field_name, value, user.lang)
    await state.clear()
    if not ok:
        await message.answer(t(user.lang, "business_unavailable"), reply_markup=kb.main_menu(user.lang))
        return
    await message.answer(t(user.lang, "edited"), reply_markup=kb.main_menu(user.lang))
    if not await notify_admins(bot, business_id, edited=True):
        await db.retry_admin_notification(business_id)


@router.message(EditForm.value)
async def on_value_not_text(message: Message, user: db.UserCtx):
    await message.answer(t(user.lang, "err_text"))
