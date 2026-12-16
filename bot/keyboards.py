from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardButton, WebAppInfo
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
    action: str  # approve, reject (показать причины), back, custom (своя причина), none и r_<причина>


class SubCb(CallbackData, prefix="sub"):
    a: str  # list — мои подписки, add — выбрать раздел, g — раздел выбран, s — подписаться, off и bye — отписаться
    t: int = 0  # id надраздела (для off и bye — id подписки)
    c: int = 0  # id города, 0 — вся страна


class RateCb(CallbackData, prefix="rate"):
    id: int  # объявление
    v: int  # 1–5 — оценка, 0 — «не обращался», -1 — «без комментария»


class CmpCb(CallbackData, prefix="cmp"):
    id: int  # жалоба
    a: str  # hide, keep


class MyCb(CallbackData, prefix="my"):
    id: int
    action: str  # open, edit, hide, show; в боте-помощнике ещё renew и rr (продлить), list (к списку)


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
        builder.row(
            InlineKeyboardButton(text=t(lang, "btn_other_country"), callback_data=CountryCb(id=0, ctx=ctx).pack())
        )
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
        builder.row(
            InlineKeyboardButton(text=t(lang, "all_in_category"), callback_data=CatCb(id=parent_id, ctx="sa").pack())
        )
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
        nav.append(
            InlineKeyboardButton(text="«", callback_data=ListCb(mode=mode, key=key, page=page_data.page - 1).pack())
        )
    if page_data.pages > 1:
        nav.append(InlineKeyboardButton(text=f"{page_data.page + 1}/{page_data.pages}", callback_data="noop"))
    if page_data.page < page_data.pages - 1:
        nav.append(
            InlineKeyboardButton(text="»", callback_data=ListCb(mode=mode, key=key, page=page_data.page + 1).pack())
        )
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
        review_buttons.append(
            InlineKeyboardButton(
                text=t(lang, "btn_review"), callback_data=ReviewCb(id=card.business_id, action="new").pack()
            )
        )
    if card.review_count:
        review_buttons.append(
            InlineKeyboardButton(
                text=t(lang, "btn_reviews", count=card.review_count),
                callback_data=ReviewCb(id=card.business_id, action="list").pack(),
            )
        )
    if review_buttons:
        rows.append(review_buttons)
    if site_url:
        rows.append([InlineKeyboardButton(text=t(lang, "btn_on_site"), url=site_url)])
    return rows


def review_stars(business_id):
    builder = InlineKeyboardBuilder()
    for value in range(1, 6):
        builder.button(text="★" * value, callback_data=StarCb(id=business_id, value=value))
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
        mark = "✓ " if code in selected else ""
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


def moderation_row(business_id, lang, live=False):
    """Кнопки решения под карточкой админа. live — объявление уже на сайте: его оставляют или снимают."""
    yes, no = ("mod_keep", "mod_take_down") if live else ("mod_approve", "mod_reject")
    return [
        InlineKeyboardButton(text=t(lang, yes), callback_data=ModCb(id=business_id, action="approve").pack()),
        InlineKeyboardButton(text=t(lang, no), callback_data=ModCb(id=business_id, action="reject").pack()),
    ]


def my_list(items, lang):
    builder = InlineKeyboardBuilder()
    for business_id, name, status in items:
        builder.row(
            InlineKeyboardButton(
                text=f"{name} — {t(lang, 'status_' + status)}", callback_data=MyCb(id=business_id, action="open").pack()
            )
        )
    return builder.as_markup()


def owner_rows(business_id, status, lang):
    rows = [[InlineKeyboardButton(text=t(lang, "btn_edit"), callback_data=MyCb(id=business_id, action="edit").pack())]]
    if status == "approved":
        rows.append(
            [InlineKeyboardButton(text=t(lang, "btn_hide"), callback_data=MyCb(id=business_id, action="hide").pack())]
        )
    elif status == "hidden":
        rows.append(
            [InlineKeyboardButton(text=t(lang, "btn_show"), callback_data=MyCb(id=business_id, action="show").pack())]
        )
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


# --- бот-помощник сайта (BOT_MODE=auth) ---------------------------------------------------------

MENU_MY = "menu:my"
MENU_SUBS = "menu:subs"
MENU_LANG = "menu:lang"
REJECT_REASONS = ("contacts", "details", "duplicate", "category", "rules")


def companion_menu(lang, app_url="", site_url="", add_url=""):
    """Меню под приветствием. «Открыть каталог» открывает сайт внутри Telegram (нужен адрес с https),
    «Добавить объявление» — сразу анкету там же: вход на сайт происходит сам, без пароля."""
    builder = InlineKeyboardBuilder()
    if app_url:
        builder.button(text=t(lang, "btn_catalog"), web_app=WebAppInfo(url=app_url))
    elif site_url:
        builder.button(text=t(lang, "btn_open_site"), url=site_url)
    if add_url:
        builder.button(text=t(lang, "btn_add_site"), web_app=WebAppInfo(url=add_url))
    builder.button(text=t(lang, "btn_my_listings"), callback_data=MENU_MY)
    builder.button(text=t(lang, "btn_my_subs"), callback_data=MENU_SUBS)
    builder.button(text=t(lang, "btn_language"), callback_data=MENU_LANG)
    builder.adjust(1)
    return builder.as_markup()


def open_catalog(lang, app_url="", site_url=""):
    """Одна кнопка под приветствием: каталог внутри Telegram (нужен адрес с https), иначе ссылка на сайт.
    Пока у сайта нет адреса, кнопки нет."""
    builder = InlineKeyboardBuilder()
    if app_url:
        builder.button(text=t(lang, "btn_catalog"), web_app=WebAppInfo(url=app_url))
    elif site_url:
        builder.button(text=t(lang, "btn_open_site"), url=site_url)
    else:
        return None
    return builder.as_markup()


def url_button(text, url):
    if not url:
        return None
    builder = InlineKeyboardBuilder()
    builder.button(text=text, url=url)
    return builder.as_markup()


def shared_listing(lang, url="", bot_url="", brand=""):
    """Под карточкой, отправленной в чат через поиск: открыть объявление на сайте и открыть самого бота —
    так люди в чате видят, как им пользоваться."""
    builder = InlineKeyboardBuilder()
    if url:
        builder.button(text=t(lang, "btn_open_listing"), url=url)
    if bot_url:
        builder.button(text=t(lang, "btn_open_bot", name=brand), url=bot_url)
    builder.adjust(1)
    return builder.as_markup() if (url or bot_url) else None


def add_listing(lang, app_add_url="", site_add_url=""):
    """Кнопка «Добавить объявление»: анкета внутри Telegram, а без https-адреса — обычная ссылка на сайт."""
    builder = InlineKeyboardBuilder()
    _add_button(builder, lang, app_add_url, site_add_url)
    return builder.as_markup() if (app_add_url or site_add_url) else None


def _add_button(builder, lang, app_add_url="", site_add_url=""):
    if app_add_url:
        builder.button(text=t(lang, "btn_add_site"), web_app=WebAppInfo(url=app_add_url))
    elif site_add_url:
        builder.button(text=t(lang, "btn_add_site"), url=site_add_url)


def my_listings(items, lang, app_add_url="", site_add_url=""):
    builder = InlineKeyboardBuilder()
    for item in items:
        label = f"{item['name'][:40]} — {t(lang, 'status_' + item['status'])}"
        builder.button(text=label, callback_data=MyCb(id=item["id"], action="open"))
    _add_button(builder, lang, app_add_url, site_add_url)
    builder.adjust(1)
    return builder.as_markup()


def my_listing(item, lang, days, view_url="", edit_url=""):
    builder = InlineKeyboardBuilder()
    if item["can_renew"]:
        builder.button(text=t(lang, "btn_renew", days=days), callback_data=MyCb(id=item["id"], action="renew"))
    if item["can_hide"]:
        builder.button(text=t(lang, "btn_hide"), callback_data=MyCb(id=item["id"], action="hide"))
    elif item["can_show"]:
        builder.button(text=t(lang, "btn_show"), callback_data=MyCb(id=item["id"], action="show"))
    if view_url and item["is_public"]:
        builder.button(text=t(lang, "btn_view_site"), url=view_url)
    if edit_url:
        builder.button(text=t(lang, "btn_edit_site"), url=edit_url)
    builder.button(text=t(lang, "btn_back_list"), callback_data=MyCb(id=0, action="list"))
    builder.adjust(1)
    return builder.as_markup()


def renew_reminder(business_id, lang, days, cabinet_url=""):
    """Кнопка «Продлить» под напоминанием о сроке показа."""
    builder = InlineKeyboardBuilder()
    builder.button(text=t(lang, "btn_renew", days=days), callback_data=MyCb(id=business_id, action="rr"))
    if cabinet_url:
        builder.button(text=t(lang, "btn_edit_site"), url=cabinet_url)
    builder.adjust(1)
    return builder.as_markup()


def reject_reasons(business_id, lang):
    """Причины отказа: типовые кнопками, своя — текстом."""
    builder = InlineKeyboardBuilder()
    for reason in REJECT_REASONS:
        builder.button(text=t(lang, "mod_r_" + reason), callback_data=ModCb(id=business_id, action="r_" + reason))
    builder.button(text=t(lang, "mod_r_custom"), callback_data=ModCb(id=business_id, action="custom"))
    builder.button(text=t(lang, "mod_r_none"), callback_data=ModCb(id=business_id, action="none"))
    builder.button(text=t(lang, "btn_back"), callback_data=ModCb(id=business_id, action="back"))
    builder.adjust(2, 2, 1, 2, 1)
    return builder.as_markup()


def moderation(business_id, lang, live=False):
    builder = InlineKeyboardBuilder()
    builder.row(*moderation_row(business_id, lang, live=live))
    return builder.as_markup()


def subscriptions(items, lang):
    builder = InlineKeyboardBuilder()
    for subscription_id, label in items:
        builder.button(
            text=t(lang, "btn_unsub_item", label=label)[:60], callback_data=SubCb(a="off", t=subscription_id)
        )
    builder.button(text=t(lang, "btn_sub_add"), callback_data=SubCb(a="add"))
    builder.adjust(1)
    return builder.as_markup()


def subscription_groups(groups, lang):
    builder = InlineKeyboardBuilder()
    for group_id, label in groups:
        builder.button(text=label, callback_data=SubCb(a="g", t=group_id))
    builder.adjust(2)
    builder.row(InlineKeyboardButton(text=t(lang, "btn_back"), callback_data=SubCb(a="list").pack()))
    return builder.as_markup()


def subscription_cities(group_id, country_name, cities, lang):
    builder = InlineKeyboardBuilder()
    builder.button(text=t(lang, "btn_all_cities", country=country_name), callback_data=SubCb(a="s", t=group_id, c=0))
    for city_id, label in cities:
        builder.button(text=label, callback_data=SubCb(a="s", t=group_id, c=city_id))
    builder.adjust(1, 2)
    builder.row(InlineKeyboardButton(text=t(lang, "btn_back"), callback_data=SubCb(a="add").pack()))
    return builder.as_markup()


def new_listing(lang, url, subscription_id):
    """Под новым объявлением из подписки: открыть на сайте и отписаться."""
    builder = InlineKeyboardBuilder()
    if url:
        builder.button(text=t(lang, "btn_open_listing"), url=url)
    builder.button(text=t(lang, "btn_unsubscribe"), callback_data=SubCb(a="bye", t=subscription_id))
    builder.adjust(1)
    return builder.as_markup()


def rate_stars(business_id, lang):
    builder = InlineKeyboardBuilder()
    for value in range(1, 6):
        builder.button(text=f"{value} ★", callback_data=RateCb(id=business_id, v=value))
    builder.button(text=t(lang, "btn_rate_skip"), callback_data=RateCb(id=business_id, v=0))
    builder.adjust(5, 1)
    return builder.as_markup()


def rate_no_text(business_id, lang):
    builder = InlineKeyboardBuilder()
    builder.button(text=t(lang, "btn_rate_no_text"), callback_data=RateCb(id=business_id, v=-1))
    return builder.as_markup()


def complaint(complaint_id, lang, url=""):
    builder = InlineKeyboardBuilder()
    builder.button(text=t(lang, "btn_cmp_hide"), callback_data=CmpCb(id=complaint_id, a="hide"))
    builder.button(text=t(lang, "btn_cmp_keep"), callback_data=CmpCb(id=complaint_id, a="keep"))
    if url:
        builder.button(text=t(lang, "btn_view_site"), url=url)
    builder.adjust(2, 1)
    return builder.as_markup()


def promo_request(lang, username="", url=""):
    builder = InlineKeyboardBuilder()
    if username:
        builder.button(text=t(lang, "btn_write_owner"), url=f"https://t.me/{username}")
    if url:
        builder.button(text=t(lang, "btn_view_site"), url=url)
    builder.adjust(1)
    return builder.as_markup() if (username or url) else None
