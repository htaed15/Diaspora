from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder

from catalog.i18n import LANG_FLAGS, LANG_NAMES, LANGS, SERVED_LANG_LABELS, SERVED_LANGS

from .texts import t


# --- callback data ----------------------------------------------------------

class LangCb(CallbackData, prefix="lang"):
    code: str


class CountryCb(CallbackData, prefix="country"):
    id: int  # 0 = показать список стран
    ctx: str  # "user" — страна пользователя, "add" — страна заведения в анкете


class CityCb(CallbackData, prefix="city"):
    id: int
    ctx: str  # "user" — город пользователя, "add" — город заведения в анкете


class CatCb(CallbackData, prefix="cat"):
    id: int  # 0 — корень, <0 — надраздел (-id), >0 — раздел или подкатегория
    ctx: str  # "s" — просмотр, "sa" — список заведений, "a" — выбор в анкете


class ListCb(CallbackData, prefix="list"):
    mode: str  # "c" — категория, "q" — текстовый поиск
    key: int  # id категории (для "q" — 0)
    page: int


class BizCb(CallbackData, prefix="biz"):
    id: int


class AddCb(CallbackData, prefix="add"):
    action: str  # skip, done, agree, submit, restart


class ServedCb(CallbackData, prefix="sl"):
    code: str  # uk/ru/en/hu или done


class ModCb(CallbackData, prefix="mod"):
    id: int
    action: str  # approve, reject


class MyCb(CallbackData, prefix="my"):
    id: int
    action: str  # open, edit, hide, show


class EditCb(CallbackData, prefix="ed"):
    id: int
    field: str


class ReviewCb(CallbackData, prefix="rv"):
    id: int
    action: str  # new — оставить отзыв, list — прочитать отзывы


class StarCb(CallbackData, prefix="rs"):
    id: int
    value: int


REVIEW_SKIP = "rvskip"


EDITABLE_FIELDS = ("name", "address", "phone", "links", "hours", "description")


# --- клавиатуры ---------------------------------------------------------------

def main_menu(lang):
    builder = ReplyKeyboardBuilder()
    builder.button(text=t(lang, "btn_search"))
    builder.button(text=t(lang, "btn_add"))
    builder.button(text=t(lang, "btn_my"))
    builder.button(text=t(lang, "btn_city"))
    builder.button(text=t(lang, "btn_lang"))
    builder.adjust(2, 1, 2)
    return builder.as_markup(resize_keyboard=True)


def languages():
    builder = InlineKeyboardBuilder()
    for code in LANGS:
        builder.button(text=f"{LANG_FLAGS[code]} {LANG_NAMES[code]}", callback_data=LangCb(code=code))
    builder.adjust(1)
    return builder.as_markup()


def countries(items, ctx):
    builder = InlineKeyboardBuilder()
    for country_id, name in items:
        builder.button(text=name, callback_data=CountryCb(id=country_id, ctx=ctx))
    builder.adjust(2)
    return builder.as_markup()


def cities(items, ctx, lang="uk", can_change_country=False):
    """Города одной страны. «Другая страна» — только когда открыто больше одной страны."""
    builder = InlineKeyboardBuilder()
    for city_id, name in items:
        builder.button(text=name, callback_data=CityCb(id=city_id, ctx=ctx))
    builder.adjust(2)
    if can_change_country:
        builder.row(InlineKeyboardButton(
            text=t(lang, "btn_other_country"), callback_data=CountryCb(id=0, ctx=ctx).pack()
        ))
    return builder.as_markup()


def categories(items, ctx, lang, *, parent_id=0, back_to=None):
    """items: [(id, label)]. В режиме просмотра у раздела есть кнопка «Всё в разделе»."""
    builder = InlineKeyboardBuilder()
    for cat_id, label in items:
        # в подкатегориях — сразу список заведений; надразделы и разделы раскрываются дальше
        target_ctx = ctx if ctx == "a" else ("sa" if parent_id > 0 else "s")
        builder.button(text=label, callback_data=CatCb(id=cat_id, ctx=target_ctx))
    builder.adjust(2)
    if parent_id and ctx != "a":
        builder.row(InlineKeyboardButton(
            text=t(lang, "all_in_category"), callback_data=CatCb(id=parent_id, ctx="sa").pack()
        ))
    if back_to is not None:
        builder.row(InlineKeyboardButton(text=t(lang, "btn_back"), callback_data=CatCb(id=back_to, ctx=ctx).pack()))
    return builder.as_markup()


def business_list(page_data, mode, key, lang, back_to=None, ad=None):
    """ad: (текст кнопки, url) — рекламная строка под списком."""
    builder = InlineKeyboardBuilder()
    for business_id, label in page_data.items:
        builder.row(InlineKeyboardButton(text=label, callback_data=BizCb(id=business_id).pack()))
    nav = []
    if page_data.page > 0:
        nav.append(InlineKeyboardButton(text="◀️", callback_data=ListCb(mode=mode, key=key, page=page_data.page - 1).pack()))
    if page_data.pages > 1:
        nav.append(InlineKeyboardButton(text=f"{page_data.page + 1}/{page_data.pages}", callback_data="noop"))
    if page_data.page < page_data.pages - 1:
        nav.append(InlineKeyboardButton(text="▶️", callback_data=ListCb(mode=mode, key=key, page=page_data.page + 1).pack()))
    if nav:
        builder.row(*nav)
    if ad:
        builder.row(InlineKeyboardButton(text=ad[0], url=ad[1]))
    if back_to is not None:
        builder.row(InlineKeyboardButton(text=t(lang, "btn_back"), callback_data=CatCb(id=back_to, ctx="s").pack()))
    return builder.as_markup()


def public_rows(card, lang, site_url=""):
    """Кнопки под карточкой для пользователей: отзывы и ссылка на сайт."""
    rows = []
    review_buttons = []
    if not card.is_own:
        review_buttons.append(InlineKeyboardButton(
            text=t(lang, "btn_review"), callback_data=ReviewCb(id=card.business_id, action="new").pack()
        ))
    if card.review_count:
        review_buttons.append(InlineKeyboardButton(
            text=t(lang, "btn_reviews", count=card.review_count),
            callback_data=ReviewCb(id=card.business_id, action="list").pack(),
        ))
    if review_buttons:
        rows.append(review_buttons)
    if site_url:
        rows.append([InlineKeyboardButton(text=t(lang, "btn_on_site"), url=site_url)])
    return rows


def review_stars(business_id):
    builder = InlineKeyboardBuilder()
    for value in range(1, 6):
        builder.button(text="⭐" * value, callback_data=StarCb(id=business_id, value=value))
    builder.adjust(1)
    return builder.as_markup()


def review_skip(lang):
    builder = InlineKeyboardBuilder()
    builder.button(text=t(lang, "btn_skip"), callback_data=REVIEW_SKIP)
    return builder.as_markup()


def card(links, extra_rows=None):
    builder = InlineKeyboardBuilder()
    for label, url in links:
        builder.button(text=label, url=url)
    builder.adjust(2)
    for row in extra_rows or []:
        builder.row(*row)
    return builder.as_markup() if (links or extra_rows) else None


def skip(lang):
    builder = InlineKeyboardBuilder()
    builder.button(text=t(lang, "btn_skip"), callback_data=AddCb(action="skip"))
    return builder.as_markup()


def done(lang):
    builder = InlineKeyboardBuilder()
    builder.button(text=t(lang, "btn_done"), callback_data=AddCb(action="done"))
    return builder.as_markup()


def served_languages(selected, lang):
    builder = InlineKeyboardBuilder()
    for code in SERVED_LANGS:
        mark = "✅ " if code in selected else "▫️ "
        builder.button(text=mark + SERVED_LANG_LABELS[code], callback_data=ServedCb(code=code))
    builder.adjust(4)
    builder.row(InlineKeyboardButton(text=t(lang, "btn_done"), callback_data=ServedCb(code="done").pack()))
    return builder.as_markup()


def consent(lang):
    builder = InlineKeyboardBuilder()
    builder.button(text=t(lang, "btn_agree"), callback_data=AddCb(action="agree"))
    return builder.as_markup()


def preview(lang):
    builder = InlineKeyboardBuilder()
    builder.button(text=t(lang, "btn_submit"), callback_data=AddCb(action="submit"))
    builder.button(text=t(lang, "btn_restart"), callback_data=AddCb(action="restart"))
    builder.adjust(1)
    return builder.as_markup()


def moderation_row(business_id, lang):
    return [
        InlineKeyboardButton(text=t(lang, "mod_approve"), callback_data=ModCb(id=business_id, action="approve").pack()),
        InlineKeyboardButton(text=t(lang, "mod_reject"), callback_data=ModCb(id=business_id, action="reject").pack()),
    ]


def my_list(items, lang):
    builder = InlineKeyboardBuilder()
    for business_id, name, status in items:
        builder.row(InlineKeyboardButton(
            text=f"{name} — {t(lang, 'status_' + status)}", callback_data=MyCb(id=business_id, action="open").pack()
        ))
    return builder.as_markup()


def owner_rows(business_id, status, lang):
    rows = [[InlineKeyboardButton(text=t(lang, "btn_edit"), callback_data=MyCb(id=business_id, action="edit").pack())]]
    if status == "approved":
        rows.append([InlineKeyboardButton(text=t(lang, "btn_hide"), callback_data=MyCb(id=business_id, action="hide").pack())])
    elif status == "hidden":
        rows.append([InlineKeyboardButton(text=t(lang, "btn_show"), callback_data=MyCb(id=business_id, action="show").pack())])
    return rows


def edit_fields(business_id, lang):
    builder = InlineKeyboardBuilder()
    for field_name in EDITABLE_FIELDS:
        builder.button(text=t(lang, f"field_{field_name}"), callback_data=EditCb(id=business_id, field=field_name))
    builder.adjust(2)
    return builder.as_markup()


def login_confirm(token, lang):
    """Подтверждение входа на сайт. Токен 32 символа: вместе с префиксом укладывается в 64 байта."""
    builder = InlineKeyboardBuilder()
    builder.button(text=t(lang, "btn_login_yes"), callback_data=f"login:{token}")
    builder.button(text=t(lang, "btn_login_no"), callback_data="login:no")
    builder.adjust(1)
    return builder.as_markup()
