"""Поиск из любого чата: «@бот парикмахер Будапешт» — и в чат отправляется карточка объявления со ссылкой на сайт.
Чтобы это работало, у бота в @BotFather должен быть включён inline-режим (/setinline)."""

from aiogram import Bot, Router
from aiogram.types import (
    InlineQuery,
    InlineQueryResultArticle,
    InlineQueryResultsButton,
    InputTextMessageContent,
    LinkPreviewOptions,
)
from django.conf import settings

from catalog.i18n import LANGS, normalize_lang

from .. import keyboards as kb
from .. import notices, store
from ..texts import t
from ..utils import escape

router = Router(name="inline")

RESULTS = 20


def _article(item, lang, bot_name=""):
    url = item["url"]
    # последняя строка карточки: ссылка на сайт и имя бота — оно остаётся в тексте и при пересылке сообщения
    footer = [f'<a href="{escape(url)}">{escape(settings.PROJECT_NAME)}</a>'] if url else []
    if bot_name:
        footer.append(f"@{escape(bot_name)}")
    summary = " · ".join(part for part in (item["category"], item["city"], item["fact"]) if part)
    return InlineQueryResultArticle(
        id=str(item["id"]),
        title=item["name"][:64],
        description=summary[:120],
        thumbnail_url=item["thumb"] or None,
        input_message_content=InputTextMessageContent(
            message_text=notices.listing_message(item, lang, link=" · ".join(footer)),
            parse_mode="HTML",
            # по ссылке Telegram сам показывает фото объявления со страницы сайта
            link_preview_options=LinkPreviewOptions(is_disabled=not url, url=url or None, prefer_large_media=True),
        ),
        reply_markup=kb.shared_listing(
            lang, url, f"https://t.me/{bot_name}" if bot_name else "", settings.PROJECT_NAME
        ),
    )


@router.inline_query()
async def on_inline_query(query: InlineQuery, bot: Bot):
    # тех, кто только ищет, в базу не записываем — язык берём из их Telegram
    lang = normalize_lang(query.from_user.language_code)
    if not lang:
        lang = settings.SITE_DEFAULT_LANG if settings.SITE_DEFAULT_LANG in LANGS else "ru"
    items = await store.inline_search(query.query, lang, RESULTS)
    if not items:
        button = InlineQueryResultsButton(text=t(lang, "inline_empty_title"), start_parameter="menu")
        await query.answer([], cache_time=30, is_personal=True, button=button)
        return
    bot_name = (await bot.me()).username or ""  # имя бота aiogram спрашивает у Telegram один раз и запоминает
    await query.answer([_article(item, lang, bot_name) for item in items], cache_time=60, is_personal=True)
