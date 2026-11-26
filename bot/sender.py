import logging
import os

from aiogram.exceptions import TelegramAPIError, TelegramBadRequest, TelegramNetworkError, TelegramRetryAfter
from aiogram.types import FSInputFile, InputMediaPhoto, InputMediaVideo
from django.conf import settings

from . import db
from . import keyboards as kb
from .cards import CAPTION_LIMIT

logger = logging.getLogger(__name__)


def _media_input(ref):
    """file_id — как есть; файл с сайта — загрузка с диска (pk нужен, чтобы запомнить file_id)."""
    if isinstance(ref, str) and ref:
        return ref, None
    if isinstance(ref, tuple) and len(ref) == 3 and ref[0] == "file" and os.path.exists(ref[2]):
        return FSInputFile(ref[2]), ref[1]
    return None, None


async def _remember_file_ids(items, messages):
    photos, videos = {}, {}
    for (kind, _media, pk), message in zip(items, messages, strict=False):
        if pk is None:
            continue
        if kind == "photo" and message.photo:
            photos[pk] = message.photo[-1].file_id
        elif kind == "video" and message.video:
            videos[pk] = message.video.file_id
    if photos or videos:
        await db.save_media_file_ids(photos, videos)


async def send_card(bot, chat_id, card, reply_markup=None):
    """Карточка: одно фото или видео — с подписью, если влезает; несколько — альбомом,
    а текст с кнопками — следом (у альбома не бывает кнопок). Если медиа не отправилось
    (файл слишком большой, неподдерживаемый формат) — карточка уходит текстом."""
    items = []
    for kind, refs in (("photo", card.photos), ("video", getattr(card, "videos", []))):
        for ref in refs:
            media, pk = _media_input(ref)
            if media is not None:
                items.append((kind, media, pk))
    items = items[:10]
    if not items:
        return await bot.send_message(chat_id, card.text, reply_markup=reply_markup)
    try:
        if len(items) == 1:
            kind, media, _pk = items[0]
            send = bot.send_photo if kind == "photo" else bot.send_video
            if len(card.text) <= CAPTION_LIMIT:
                message = await send(chat_id, media, caption=card.text, reply_markup=reply_markup)
                await _remember_file_ids(items, [message])
                return message
            message = await send(chat_id, media)
            await _remember_file_ids(items, [message])
        else:
            group = [
                InputMediaPhoto(media=media) if kind == "photo" else InputMediaVideo(media=media)
                for kind, media, _pk in items
            ]
            messages = await bot.send_media_group(chat_id, media=group)
            await _remember_file_ids(items, messages)
    except TelegramBadRequest as error:
        logger.warning("Медиа карточки не отправлены в %s: %s", chat_id, error)
    return await bot.send_message(chat_id, card.text, reply_markup=reply_markup)


async def notify_admins(bot, business_id, edited=False):
    """Заявка всем админам из TELEGRAM_ADMIN_IDS с кнопками «Одобрить» / «Отклонить»; если объявление уже на сайте
    (опубликовано без проверки) — «Оставить» / «Снять с сайта».
    False — временный сбой (нет связи, лимит Telegram) и заявку не получил никто: стоит повторить позже."""
    if not settings.TELEGRAM_ADMIN_IDS:
        logger.warning("TELEGRAM_ADMIN_IDS не задан — заявку #%s некому модерировать в боте", business_id)
        return True
    card = await db.admin_card(business_id, edited=edited)
    if card is None:
        return True
    markup = kb.card(card.links, extra_rows=[kb.moderation_row(business_id, settings.ADMIN_LANGUAGE, live=card.live)])
    delivered = temporary = 0
    for admin_id in settings.TELEGRAM_ADMIN_IDS:
        try:
            await send_card(bot, admin_id, card, markup)
            delivered += 1
        except (TelegramRetryAfter, TelegramNetworkError) as error:
            temporary += 1
            logger.warning("Заявка #%s пока не отправлена админу %s: %s", business_id, admin_id, error)
        except TelegramAPIError as error:
            # Чаще всего админ ещё не нажал /start у бота
            logger.warning("Не удалось отправить заявку #%s админу %s: %s", business_id, admin_id, error)
    return delivered > 0 or temporary == 0
