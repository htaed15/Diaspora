import logging

from aiogram.exceptions import TelegramAPIError
from aiogram.types import InputMediaPhoto, InputMediaVideo
from django.conf import settings

from . import db
from . import keyboards as kb
from .cards import CAPTION_LIMIT

logger = logging.getLogger(__name__)


async def send_card(bot, chat_id, card, reply_markup=None):
    """Карточка: одно фото или видео — с подписью, если влезает; несколько — альбомом,
    а текст с кнопками — следом (у альбома не бывает кнопок)."""
    media = [InputMediaPhoto(media=file_id) for file_id in card.photos]
    media += [InputMediaVideo(media=file_id) for file_id in getattr(card, "videos", [])]
    media = media[:10]
    if not media:
        return await bot.send_message(chat_id, card.text, reply_markup=reply_markup)
    if len(media) == 1:
        item = media[0]
        send = bot.send_photo if isinstance(item, InputMediaPhoto) else bot.send_video
        if len(card.text) <= CAPTION_LIMIT:
            return await send(chat_id, item.media, caption=card.text, reply_markup=reply_markup)
        await send(chat_id, item.media)
    else:
        await bot.send_media_group(chat_id, media=media)
    return await bot.send_message(chat_id, card.text, reply_markup=reply_markup)


async def notify_admins(bot, business_id, edited=False):
    """Заявка всем админам из TELEGRAM_ADMIN_IDS с кнопками «Одобрить» / «Отклонить»."""
    if not settings.TELEGRAM_ADMIN_IDS:
        logger.warning("TELEGRAM_ADMIN_IDS не задан — заявку #%s некому модерировать в боте", business_id)
        return
    card = await db.admin_card(business_id, edited=edited)
    if card is None:
        return
    markup = kb.card(card.links, extra_rows=[kb.moderation_row(business_id, settings.ADMIN_LANGUAGE)])
    for admin_id in settings.TELEGRAM_ADMIN_IDS:
        try:
            await send_card(bot, admin_id, card, markup)
        except TelegramAPIError as error:
            # Чаще всего админ ещё не нажал /start у бота
            logger.warning("Не удалось отправить заявку #%s админу %s: %s", business_id, admin_id, error)
