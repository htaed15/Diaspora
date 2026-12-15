"""Фоновый воркер (команда runworker). Раз в WORKER_INTERVAL_SECONDS:
1) переводит описания и названия одобренных объявлений;
2) сообщает владельцам о решении модерации, новых отзывах и конце срока показа;
3) ставит в очередь посты о новых заведениях и еженедельный дайджест;
4) отправляет очередь постов в каналы;
5) в режиме бота-помощника (BOT_MODE=auth): рассылает новые объявления подписчикам разделов, напоминает о событиях,
   просит оценку после обращения, присылает админам жалобы, заявки на продвижение и сводку за неделю.
Всё состояние хранится в базе, поэтому воркер можно перезапускать в любой момент."""

import asyncio
import logging
import time
from datetime import datetime, timedelta

from aiogram.exceptions import TelegramAPIError, TelegramNetworkError, TelegramRetryAfter
from asgiref.sync import sync_to_async
from django.conf import settings
from django.db import models
from django.utils import timezone

from catalog import kinds
from catalog import photos as photo_tools
from catalog.geo import geocode
from catalog.models import (
    LISTING_DAYS,
    BotState,
    Business,
    BusinessPhoto,
    ChannelPost,
    Country,
    EmailLogin,
    Review,
    SiteLogin,
)

from . import keyboards as kb
from . import notices, store
from .cards import CAPTION_LIMIT, MESSAGE_LIMIT, fit_card_text, stars
from .db import card_fields, close_stale_connections, site_url
from .sender import Postman, notify_admins
from .texts import t
from .utils import escape

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 3
PAUSE_BETWEEN_POSTS = 3  # секунды; держимся ниже лимитов Telegram для каналов
Status = Business.Status
TranslationStatus = Business.TranslationStatus


# --- синхронная часть (ORM) ---------------------------------------------------------


@sync_to_async
def _pending_translations(limit=10):
    qs = Business.objects.filter(status=Status.APPROVED, translation_status=TranslationStatus.PENDING)
    return [
        (b.id, b.source_language, b.source_description(), b.missing_languages())
        for b in qs.order_by("approved_at")[:limit]
    ]


@sync_to_async
def _save_translations(business_id, translations, complete):
    business = Business.objects.filter(id=business_id).first()
    if not business:
        return
    for lang, text in translations.items():
        setattr(business, f"description_{lang}", text)
    business.translation_status = TranslationStatus.DONE if complete else TranslationStatus.FAILED
    business.save()


# отметки в BotState: причина последней неудачи перевода (её показывает админка) и день последней повторной попытки
TRANSLATE_ERROR_KEY = "translate_error"
TRANSLATE_RETRY_KEY = "translate_retry_day"


@sync_to_async
def _requeue_failed_translations(force=False):
    """Описания, которые не удалось перевести (ключ API добавили позже, сбой сети, кончился баланс),
    снова ставим в очередь: при запуске воркера и раз в сутки. Возвращает число объявлений."""
    today = timezone.localdate().isoformat()
    if not force and BotState.get(TRANSLATE_RETRY_KEY) == today:
        return 0
    BotState.set(TRANSLATE_RETRY_KEY, today)
    failed = Business.objects.filter(status=Status.APPROVED, translation_status=TranslationStatus.FAILED)
    ids = [b.id for b in failed if b.source_description() and b.missing_languages()]
    return Business.objects.filter(id__in=ids).update(translation_status=TranslationStatus.PENDING)


# отметка в BotState: до какого времени не переводим названия после неудачи
NAME_RETRY_KEY = "name_translation_retry_at"
NAME_RETRY_PAUSE = timedelta(hours=1)
_IS_PLACE = models.Q(category__group__kind=kinds.PLACE) | models.Q(category__parent__group__kind=kinds.PLACE)


@sync_to_async
def _pending_names(limit=10):
    """Опубликованные объявления, у которых название ещё не на всех языках сайта.
    Пусто, пока после неудачи идёт пауза."""
    retry_at = BotState.get(NAME_RETRY_KEY)
    if retry_at and timezone.now() < datetime.fromisoformat(retry_at):
        return []
    qs = (
        Business.objects.filter(status=Status.APPROVED)
        .filter(models.Q(name_uk="") | models.Q(name_ru="") | models.Q(name_en=""))
        # Туристические места переводчику не даём: правило «имена собственные не трогать» превращает
        # названия достопримечательностей в смесь языков. У мест из списка названия на трёх языках заданы
        # в catalog/places_hu.py (их ставит import_places), у добавленных вручную их вписывает админ.
        .exclude(_IS_PLACE)
    )
    return [
        (b.id, b.source_language, b.name, b.missing_name_languages()) for b in qs.order_by("approved_at", "id")[:limit]
    ]


@sync_to_async
def _save_names(business_id, source_name, names):
    """Записывает названия по языкам. update, а не save: остальные поля не трогаем; условие по названию —
    если владелец успел его изменить, старый перевод не пишем."""
    Business.objects.filter(id=business_id, name=source_name).update(
        **{f"name_{lang}": text for lang, text in names.items()}
    )


@sync_to_async
def _pause_names():
    BotState.set(NAME_RETRY_KEY, (timezone.now() + NAME_RETRY_PAUSE).isoformat())


@sync_to_async
def _resume_names():
    """Воркер запустили заново — обычно после исправления (ключ, деньги на счёте, новая версия):
    паузу после неудачи снимаем, чтобы не ждать её конца."""
    if BotState.get(NAME_RETRY_KEY):
        BotState.set(NAME_RETRY_KEY, "")


@sync_to_async
def _note_translation_result(error):
    """Причина неудачи с датой — для подсказки в админке; после удачного перевода отметка стирается."""
    value = f"{timezone.localtime():%d.%m %H:%M} — {error}"[:255] if error else ""
    if BotState.get(TRANSLATE_ERROR_KEY) != value:
        BotState.set(TRANSLATE_ERROR_KEY, value)


@sync_to_async
def _pending_owner_notifications(limit=20):
    qs = (
        Business.objects.filter(
            owner_notified=False, owner__isnull=False, status__in=[Status.APPROVED, Status.REJECTED]
        )
        .select_related("owner")
        .order_by("updated_at")[:limit]
    )
    return [(b.id, b.owner.chat, b.owner.language or "uk", b.name, b.status, b.reject_reason) for b in qs]


@sync_to_async
def _mark_owner_notified(business_id):
    Business.objects.filter(id=business_id).update(owner_notified=True)


def _post_card(business, lang, reserved):
    limit = CAPTION_LIMIT if business.photos.exists() else MESSAGE_LIMIT
    return fit_card_text(limit, reserved=reserved, **card_fields(business, lang))


@sync_to_async
def _expire_partners():
    """Срок партнёрства вышел — снимаем флаг, заведение опускается в общем списке."""
    expired = Business.objects.filter(is_partner=True, partner_until__lt=timezone.localdate())
    for business in expired:
        business.is_partner = False
        business.save(update_fields=["is_partner", "updated_at"])
        logger.info("Партнёрство заведения #%s закончилось", business.id)


@sync_to_async
def _queue_announcements(bot_link, limit=10):
    """Пост о каждом новом одобренном заведении — в каналы его страны, по одному на язык.
    Страна без каналов или ещё закрытая: заведение помечается анонсированным без поста,
    чтобы при подключении каналов в них не вывалился весь накопленный каталог."""
    qs = (
        Business.objects.filter(status=Status.APPROVED, announced=False)
        .exclude(translation_status=TranslationStatus.PENDING)
        .select_related("category", "city", "country")
        .prefetch_related("photos")
        .order_by("approved_at")[:limit]
    )
    queued = 0
    for business in qs:
        photo = business.photos.first()
        channels = business.country.channels() if business.country.is_active else {}
        for lang, channel in channels.items():
            frame = t(lang, "post_new_business", card="", bot_link=bot_link)
            text = t(lang, "post_new_business", card=_post_card(business, lang, reserved=len(frame)), bot_link=bot_link)
            ChannelPost.objects.create(
                business=business,
                country=business.country,
                kind=ChannelPost.Kind.NEW_BUSINESS,
                language=lang,
                channel=channel,
                text=text,
                # подпись к фото в Telegram — до 1024 символов; длинный пост уходит текстом без фото
                photo_file_id=photo.file_id if photo and len(text) <= CAPTION_LIMIT else "",
            )
            queued += 1
        business.announced = True
        business.save(update_fields=["announced"])
    return queued


@sync_to_async
def _queue_digest_if_due(bot_link):
    """Раз в неделю (DIGEST_WEEKDAY, после DIGEST_HOUR) — в каналы каждой открытой страны
    список её заведений, появившихся за 7 дней."""
    now = timezone.localtime()
    if now.weekday() != settings.DIGEST_WEEKDAY or now.hour < settings.DIGEST_HOUR:
        return 0
    queued = 0
    for country in Country.objects.filter(is_active=True):
        channels = country.channels()
        if not channels:
            continue
        recent = ChannelPost.objects.filter(
            kind=ChannelPost.Kind.DIGEST, country=country, created_at__gte=now - timedelta(days=6)
        )
        if recent.exists():
            continue
        week = list(
            Business.objects.filter(status=Status.APPROVED, country=country, approved_at__gte=now - timedelta(days=7))
            .select_related("category", "city")
            .order_by("city__order", "name")[:40]
        )
        if not week:
            continue
        for lang, channel in channels.items():
            lines = [t(lang, "digest_title"), ""]
            for business in week:
                lines.append(
                    f"• <b>{escape(business.get_name(lang))}</b> — {escape(business.category.get_name(lang))}, "
                    f"{escape(business.city.get_name(lang))}"
                )
            footer = t(lang, "digest_footer", bot_link=bot_link)
            text = "\n".join(lines + ["", footer])
            if len(text) > MESSAGE_LIMIT:
                text = text[: MESSAGE_LIMIT - 200].rsplit("\n", 1)[0] + "\n…\n\n" + footer
            ChannelPost.objects.create(
                kind=ChannelPost.Kind.DIGEST, country=country, language=lang, channel=channel, text=text
            )
            queued += 1
    return queued


@sync_to_async
def _pending_posts(limit=10):
    qs = (
        ChannelPost.objects.filter(status=ChannelPost.PostStatus.PENDING)
        .select_related("country")
        .order_by("created_at")[:limit]
    )
    result = []
    for post in qs:
        channel = post.channel or (post.country.channels().get(post.language, "") if post.country_id else "")
        result.append((post.id, channel, post.text, post.photo_file_id))
    return result


@sync_to_async
def _post_result(post_id, message_id=None, error=None):
    post = ChannelPost.objects.filter(id=post_id).first()
    if not post:
        return
    if error is None:
        post.status = ChannelPost.PostStatus.SENT
        post.message_id = message_id
        post.sent_at = timezone.now()
        post.error = ""
    else:
        post.attempts += 1
        post.error = str(error)[:2000]
        if post.attempts >= MAX_ATTEMPTS:
            post.status = ChannelPost.PostStatus.FAILED
    post.save()


# --- асинхронная часть ---------------------------------------------------------------


async def process_translations(translator):
    for business_id, source, text, missing in await _pending_translations():
        translations = {}
        for target in missing:
            if target == source:
                continue
            result = await translator.translate(text, source, target)
            if result:
                translations[target] = result
        complete = all(lang in translations for lang in missing if lang != source)
        await _save_translations(business_id, translations, complete)
        await _note_translation_result("" if complete else translator.last_error or "перевод не получен")
        logger.info("Перевод заведения #%s: %s", business_id, "готов" if complete else "не полностью")


async def process_name_translations(translator):
    """Названия объявлений на языках сайта. Язык оригинала получает название как есть, остальные — перевод
    описательной части («Салон красоты» → «Beauty salon»); имена собственные переводчик не трогает.
    Запрос не удался (ключ, сеть, деньги на счёте) — пауза на час: это касается всех объявлений, и стучаться
    в API на каждом проходе незачем. Модель ответила без текста — название остаётся как написано, идём дальше:
    одно объявление не должно держать очередь."""
    for business_id, source, name, missing in await _pending_names():
        names = {}
        for target in missing:
            if target == source:
                names[target] = name
                continue
            translated = await translator.translate_name(name, source, target)
            if translated is None:
                await _pause_names()
                reason = translator.last_error or "перевод не получен"
                logger.warning("Название объявления #%s не переведено (%s): %s", business_id, target, reason)
                return
            if not translated:
                logger.warning(
                    "Название объявления #%s (%s): %s — оставлено как написано",
                    business_id,
                    target,
                    translator.last_error or "нет текста",
                )
            names[target] = translated or name
        await _save_names(business_id, name, names)
        logger.info("Название объявления #%s переведено", business_id)


async def notify_owners(bot):
    for business_id, chat_id, lang, name, status, reason in await _pending_owner_notifications():
        if status == Status.APPROVED:
            page = site_url(f"/b/{business_id}/")
            text = t(lang, "notify_approved", name=escape(name), link=f"\n{page}" if page else "")
        else:
            reason_text = t(lang, "reason", reason=escape(reason)) if reason else ""
            # где исправлять: в полном боте — в «Моих заведениях», иначе — в кабинете на сайте
            cabinet = site_url("/my/")
            if settings.BOT_MODE == "full":
                where = t(lang, "fix_in_bot")
            elif cabinet:
                where = t(lang, "fix_on_site", url=cabinet)
            else:
                where = ""
            text = t(lang, "notify_rejected", name=escape(name), reason=reason_text, where=where).rstrip()
        try:
            await bot.send_message(chat_id, text)
        except TelegramRetryAfter as error:
            await asyncio.sleep(error.retry_after)
            return  # отправим на следующем круге
        except TelegramNetworkError:
            return  # нет связи с Telegram — повторим на следующем круге
        except TelegramAPIError as error:
            logger.warning("Не удалось уведомить владельца заведения #%s: %s", business_id, error)
        await _mark_owner_notified(business_id)


async def send_posts(bot):
    for post_id, channel, text, photo in await _pending_posts():
        if not channel:
            await _post_result(post_id, error="Не задан канал: заполни каналы страны в админке (Страны)")
            continue
        try:
            if photo:
                message = await bot.send_photo(channel, photo, caption=text)
            else:
                message = await bot.send_message(channel, text)
        except TelegramRetryAfter as error:
            await asyncio.sleep(error.retry_after)
            return
        except TelegramNetworkError:
            return
        except TelegramAPIError as error:
            logger.warning("Пост #%s в %s не отправлен: %s", post_id, channel, error)
            await _post_result(post_id, error=error)
            continue
        await _post_result(post_id, message_id=message.message_id)
        await asyncio.sleep(PAUSE_BETWEEN_POSTS)


# --- заявки и отзывы с сайта -----------------------------------------------------------


@sync_to_async
def _pending_admin_notifications(limit=10):
    # ждут решения или уже опубликованы без проверки (PREMODERATION=0) — карточка админам нужна и тем, и другим
    qs = Business.objects.filter(admin_notified=False, status__in=[Status.PENDING, Status.APPROVED]).order_by(
        "updated_at"
    )[:limit]
    return [(b.id, _is_edit(b)) for b in qs]


def _is_edit(business):
    """Правка уже известного объявления, а не новое. Ждущее решения: его раньше публиковали. Опубликованное без
    проверки: у нового дата публикации ставится при создании, поэтому смотрим, меняли ли его после создания."""
    if business.approved_at is None:
        return False
    if business.status == Status.PENDING:
        return True
    return (business.updated_at - business.created_at).total_seconds() > 60


@sync_to_async
def _mark_admin_notified(business_id):
    Business.objects.filter(id=business_id).update(admin_notified=True)


async def notify_admins_about_site_listings(bot):
    for business_id, edited in await _pending_admin_notifications():
        if not await notify_admins(bot, business_id, edited=edited):
            return  # Telegram недоступен или просит подождать — повторим на следующем круге
        await _mark_admin_notified(business_id)


@sync_to_async
def _pending_review_notifications(limit=20):
    qs = (
        Review.objects.filter(owner_notified=False, is_visible=True, business__owner__isnull=False)
        .select_related("business", "business__owner")
        .order_by("updated_at")[:limit]
    )
    return [
        (
            r.id,
            r.business.owner.chat,
            r.business.owner.language or "uk",
            r.business.name,
            r.rating,
            r.text,
            r.business.owner.is_blocked,
        )
        for r in qs
    ]


@sync_to_async
def _mark_review_notified(review_id):
    Review.objects.filter(id=review_id).update(owner_notified=True)


async def notify_owners_about_reviews(bot):
    for review_id, chat_id, lang, name, rating, text, blocked in await _pending_review_notifications():
        if not blocked:
            quote = f"\n«{escape(text[:500])}»" if text else ""
            try:
                await bot.send_message(
                    chat_id, t(lang, "notify_review", name=escape(name), stars=stars(rating), text=quote)
                )
            except TelegramRetryAfter as error:
                await asyncio.sleep(error.retry_after)
                return
            except TelegramNetworkError:
                return
            except TelegramAPIError as error:
                logger.info("Уведомление об отзыве #%s не доставлено: %s", review_id, error)
        await _mark_review_notified(review_id)


# --- срок показа вакансий и жилья подходит к концу ------------------------------------------

EXPIRY_NOTICE = timedelta(days=2)  # за сколько до конца срока предупреждаем владельца


@sync_to_async
def _expiring_listings(limit=20):
    """Вакансии и жильё, которые через два дня (или уже) перестанут показываться, — владелец ещё не предупреждён."""
    qs = (
        Business.objects.filter(
            status=Status.APPROVED,
            expiry_notified=False,
            owner__isnull=False,
            expires_at__isnull=False,
            expires_at__lte=timezone.now() + EXPIRY_NOTICE,
        )
        .filter(
            models.Q(category__group__kind__in=kinds.EXPIRING)
            | models.Q(category__parent__group__kind__in=kinds.EXPIRING)
        )
        .select_related("owner")
        .order_by("expires_at")[:limit]
    )
    return [(b.id, b.owner.chat, b.owner.language or "uk", b.name, b.expires_at, b.owner.is_blocked) for b in qs]


@sync_to_async
def _mark_expiry_notified(business_id):
    Business.objects.filter(id=business_id).update(expiry_notified=True)


async def notify_owners_about_expiry(bot):
    cabinet = site_url("/my/")
    for business_id, chat_id, lang, name, expires_at, blocked in await _expiring_listings():
        if not blocked:
            date = kinds.day_text(expires_at, lang)
            if settings.BOT_MODE == "full" or isinstance(chat_id, str):  # в письме кнопки «Продлить» нет — даём ссылку
                markup = None
                text = t(
                    lang,
                    "notify_expiring",
                    name=escape(name),
                    date=date,
                    days=LISTING_DAYS,
                    link=f"\n{cabinet}" if cabinet else "",
                )
            else:
                # бот-помощник: продлить можно прямо под сообщением
                markup = kb.renew_reminder(business_id, lang, LISTING_DAYS, cabinet)
                text = t(lang, "notify_expiring_btn", name=escape(name), date=date, days=LISTING_DAYS)
            try:
                await bot.send_message(chat_id, text, reply_markup=markup)
            except TelegramRetryAfter as error:
                await asyncio.sleep(error.retry_after)
                return
            except TelegramNetworkError:
                return
            except TelegramAPIError as error:
                logger.info("Напоминание о сроке показа #%s не доставлено: %s", business_id, error)
        await _mark_expiry_notified(business_id)


# --- координаты для карты (OpenStreetMap Nominatim: не чаще 1 запроса в секунду) ----------

GEOCODE_PER_TICK = 2


@sync_to_async
def _geocode_pending():
    """Ищет координаты по адресу. Координаты, вписанные вручную в админке, не трогает."""
    if not settings.GEOCODING_ENABLED:
        return 0
    done = 0
    qs = (
        Business.objects.filter(status=Status.APPROVED)
        .exclude(address="")
        .select_related("city", "country")
        .order_by("-updated_at")[:300]
    )
    for business in qs:
        if done >= GEOCODE_PER_TICK:
            break
        if business.latitude is not None and not business.geocoded_address:
            continue  # вписано вручную
        query = f"{business.full_address()}, {business.country.name_en or business.country.code}"
        if business.geocoded_address == query:
            continue
        try:
            point = geocode(query, business.country.code)
        except Exception as error:  # сеть, лимиты — попробуем на следующем круге
            logger.info("Геокодинг заведения #%s не удался: %s", business.id, error)
            return done
        latitude, longitude = point if point else (None, None)
        Business.objects.filter(id=business.id).update(latitude=latitude, longitude=longitude, geocoded_address=query)
        done += 1
        time.sleep(1.1)
    return done


PHOTOS_PER_TICK = 3  # фото, загруженные до появления обработки, уменьшаем понемногу


@sync_to_async
def _optimize_old_photos():
    """Уменьшает фото, сохранённые без обработки (до обновления или без Pillow): 1600 точек и миниатюра 640."""
    if not photo_tools.available():
        return 0
    done = 0
    for photo in BusinessPhoto.objects.filter(optimized=False).exclude(image="").order_by("id")[:PHOTOS_PER_TICK]:
        done += photo_tools.optimize(photo)
    return done


@sync_to_async
def _cleanup_logins():
    """Одноразовые коды входа живут 10 минут; записи храним 8 дней — по ним считаются входы в недельной сводке."""
    SiteLogin.objects.filter(created_at__lt=timezone.now() - timedelta(days=8)).delete()
    EmailLogin.objects.filter(created_at__lt=timezone.now() - timedelta(days=8)).delete()  # вместе с адресами в сети


# --- бот-помощник: подписки, напоминания, оценки, жалобы, заявки, сводка -----------------------------

PAUSE_BETWEEN_MESSAGES = 0.05  # секунды; Telegram разрешает боту около 30 сообщений в секунду


async def _deliver(bot, chat_id, text, reply_markup=None, note="Сообщение"):
    """True — сообщение ушло или отправить его нельзя вовсе (человек остановил бота): идём дальше.
    False — Telegram недоступен или просит подождать: заканчиваем круг, повторим на следующем."""
    try:
        await bot.send_message(chat_id, text, reply_markup=reply_markup)
    except TelegramRetryAfter as error:
        await asyncio.sleep(error.retry_after)
        return False
    except TelegramNetworkError:
        return False
    except TelegramAPIError as error:
        # человек остановил бота; админ ещё не нажал у бота «Старт»
        level = logging.WARNING if chat_id in settings.TELEGRAM_ADMIN_IDS else logging.INFO
        logger.log(level, "%s не доставлено (%s): %s", note, chat_id, error)
    return True


async def _deliver_to_admins(bot, text, reply_markup=None, note="Сообщение админам"):
    """Всем админам из TELEGRAM_ADMIN_IDS. False — временный сбой, стоит повторить позже."""
    for admin_id in settings.TELEGRAM_ADMIN_IDS:
        if not await _deliver(bot, admin_id, text, reply_markup, note):
            return False
    return True


async def send_subscription_news(bot):
    """Новое объявление — подписчикам его раздела и города, один раз, после перевода описания."""
    for item in await store.next_subscription_batch():
        for recipient in item["recipients"]:
            lang, card = recipient["lang"], recipient["card"]
            text = notices.listing_message(card, lang, header=t(lang, "sub_new_item", label=escape(recipient["label"])))
            markup = kb.new_listing(lang, site_url(card["path"]), recipient["subscription_id"])
            if not await _deliver(bot, recipient["chat_id"], text, markup, "Объявление по подписке"):
                return  # отправленным оно повторно не уйдёт: у их подписок уже стоит отметка
            await store.mark_subscription_delivered(recipient["subscription_ids"], item["approved_at"])
            await asyncio.sleep(PAUSE_BETWEEN_MESSAGES)
        await store.mark_subscribers_done(item["business_id"])


async def send_event_reminders(bot):
    for reminder in await store.due_event_reminders():
        if not reminder["blocked"]:
            lang = reminder["lang"]
            place = ", ".join(part for part in (reminder["address"], reminder["city"]) if part)
            text = t(
                lang,
                "rem_notice",
                name=escape(reminder["name"]),
                when=escape(reminder["when"]),
                place=f"\n{t(lang, 'label_place')} {escape(place)}" if place else "",
            )
            markup = kb.url_button(t(lang, "btn_view_site"), site_url(reminder["path"]))
            if not await _deliver(bot, reminder["chat_id"], text, markup, "Напоминание о событии"):
                return
        await store.mark_reminder_sent(reminder["id"])


async def ask_for_reviews(bot):
    """Через неделю после того, как человек открыл контакты на сайте: «как всё прошло?» с кнопками оценки."""
    for request in await store.due_review_requests():
        lang = request["lang"]
        text = t(lang, "rate_ask", name=escape(request["name"]), category=escape(request["category"]))
        markup = kb.rate_stars(request["business_id"], lang)
        if not await _deliver(bot, request["chat_id"], text, markup, "Просьба об оценке"):
            return
        await store.mark_review_asked(request["id"])


async def notify_admins_about_complaints(bot):
    lang = settings.ADMIN_LANGUAGE
    if not settings.TELEGRAM_ADMIN_IDS:
        return  # админов в боте нет — жалобы остаются в админке, в разделе «Жалобы»
    for complaint in await store.pending_complaints():
        markup = kb.complaint(complaint["id"], lang, site_url(complaint["path"]))
        if not await _deliver_to_admins(bot, notices.complaint_text(complaint, lang), markup, "Жалоба"):
            return
        await store.mark_complaint_notified(complaint["id"])


async def notify_admins_about_promo(bot):
    lang = settings.ADMIN_LANGUAGE
    if not settings.TELEGRAM_ADMIN_IDS:
        return  # заявки остаются в админке, в разделе «Заявки на продвижение»
    for request in await store.pending_promo_requests():
        markup = kb.promo_request(lang, request["username"], site_url(request["path"]) if request["path"] else "")
        if not await _deliver_to_admins(bot, notices.promo_text(request, lang), markup, "Заявка на продвижение"):
            return
        await store.mark_promo_notified(request["id"])


async def remind_partners(bot):
    """За несколько дней до конца оплаченного партнёрства — владельцу и админам."""
    admin_lang = settings.ADMIN_LANGUAGE
    contact = f": {escape(settings.SUPPORT_CONTACT)}" if settings.SUPPORT_CONTACT else ""
    for partner in await store.partners_ending():
        if partner["owner_chat"]:
            lang = partner["owner_lang"]
            text = t(
                lang,
                "partner_ending_owner",
                name=escape(partner["name"]),
                date=kinds.day_text(_as_moment(partner["until"]), lang),
                contact=contact,
            )
            if not await _deliver(bot, partner["owner_chat"], text, note="Напоминание о партнёрстве"):
                return
        text = t(
            admin_lang,
            "partner_ending_admin",
            id=partner["id"],
            name=escape(partner["name"]),
            date=kinds.day_text(_as_moment(partner["until"]), admin_lang),
            owner=escape(partner["owner"]),
        )
        if not await _deliver_to_admins(bot, text, note="Напоминание о партнёрстве"):
            return
        await store.mark_partner_reminded(partner["id"], partner["until"])


def _as_moment(day):
    """Дата (без времени) → момент в полдень по местному времени: так её печатает kinds.day_text."""
    return timezone.make_aware(datetime(day.year, day.month, day.day, 12))


async def remind_verified(bot):
    """Знаку «Проверено» скоро год: владельцу — что можно пройти повторную проверку, админу — что пора решить."""
    admin_lang = settings.ADMIN_LANGUAGE
    contact = f": {escape(settings.SUPPORT_CONTACT)}" if settings.SUPPORT_CONTACT else ""
    for item in await store.verified_ending():
        if item["owner_chat"]:
            lang = item["owner_lang"]
            text = t(
                lang,
                "verified_ending_owner",
                name=escape(item["name"]),
                date=kinds.day_text(_as_moment(item["until"]), lang),
                contact=contact,
            )
            if not await _deliver(bot, item["owner_chat"], text, note="Напоминание о знаке «Проверено»"):
                return
        text = t(
            admin_lang,
            "verified_ending_admin",
            id=item["id"],
            name=escape(item["name"]),
            date=kinds.day_text(_as_moment(item["until"]), admin_lang),
            owner=escape(item["owner"]),
        )
        if not await _deliver_to_admins(bot, text, note="Напоминание о знаке «Проверено»"):
            return
        await store.mark_verified_reminded(item["id"], item["verified_at"])


async def notify_review_replies(bot):
    """Владелец ответил на отзыв — автору отзыва в бот, с кнопкой на страницу."""
    for item in await store.pending_reply_notifications():
        if not item["blocked"]:
            lang = item["lang"]
            text = t(lang, "notify_reply", name=escape(item["name"]), reply=escape(item["reply"][:600]))
            markup = kb.url_button(t(lang, "btn_view_site"), site_url(item["path"]))
            if not await _deliver(bot, item["chat_id"], text, markup, "Ответ на отзыв"):
                return
        await store.mark_reply_notified(item["id"])


async def send_admin_stats(bot):
    """Сводка за неделю — раз в неделю, в день и час из настроек ADMIN_STATS_WEEKDAY / ADMIN_STATS_HOUR."""
    if not settings.TELEGRAM_ADMIN_IDS or not await store.stats_due():
        return
    text = notices.stats_text(await store.weekly_stats(), settings.ADMIN_LANGUAGE)
    if await _deliver_to_admins(bot, text, note="Сводка за неделю"):
        await store.mark_stats_sent()


async def companion_tick(bot):
    await send_subscription_news(bot)
    await send_event_reminders(bot)
    await ask_for_reviews(bot)
    await notify_admins_about_complaints(bot)
    await notify_admins_about_promo(bot)
    await remind_partners(bot)
    await remind_verified(bot)
    await notify_review_replies(bot)
    await send_admin_stats(bot)
    await store.cleanup_search_misses()


async def tick(bot, translator, bot_link):
    bot = Postman(bot)  # владельцам без Telegram уведомления уходят письмом
    await sync_to_async(close_stale_connections)()
    await _expire_partners()
    await _cleanup_logins()
    await notify_admins_about_site_listings(bot)
    await notify_owners_about_reviews(bot)
    if translator.enabled:
        await _requeue_failed_translations()
        await process_translations(translator)
        await process_name_translations(translator)
    else:
        await _skip_translations()
    await notify_owners(bot)
    await notify_owners_about_expiry(bot)
    await send_owner_reports(bot)
    queued = await _queue_announcements(bot_link)
    queued += await _queue_digest_if_due(bot_link)
    if queued:
        logger.info("В очередь постов добавлено: %s", queued)
    await send_posts(bot)
    if settings.BOT_MODE != "full":
        await companion_tick(bot)
    await _geocode_pending()
    await _optimize_old_photos()


REPORT_HOURS = range(10, 20)  # отчёты владельцам — только днём по местному времени


@sync_to_async
def _owner_reports_due(limit=20):
    """Заведения, чьим владельцам пора прислать отчёт о просмотрах: раз в OWNER_REPORT_DAYS дней
    после публикации. Отчёт — повод предложить знак «Проверено» или партнёрство."""
    now = timezone.localtime()
    if now.hour not in REPORT_HOURS:
        return []
    border = now - timedelta(days=settings.OWNER_REPORT_DAYS)
    qs = (
        Business.objects.filter(status=Status.APPROVED, owner__isnull=False, owner__is_blocked=False)
        .filter(models.Q(last_report_at__lte=border) | models.Q(last_report_at__isnull=True, approved_at__lte=border))
        .select_related("owner")
        .order_by("approved_at")[:limit]
    )
    return [
        (
            b.id,
            b.owner.telegram_id,
            b.owner.language or "uk",
            b.name,
            b.views_count,
            b.views_count - b.views_at_last_report,
        )
        for b in qs
    ]


@sync_to_async
def _mark_reported(business_id, total):
    Business.objects.filter(id=business_id).update(last_report_at=timezone.now(), views_at_last_report=total)


async def send_owner_reports(bot):
    for business_id, chat_id, lang, name, total, views in await _owner_reports_due():
        text = t(
            lang, "owner_report", days=settings.OWNER_REPORT_DAYS, name=escape(name), views=max(views, 0), total=total
        )
        if settings.SUPPORT_CONTACT:
            text += "\n" + t(lang, "owner_report_upsell", contact=escape(settings.SUPPORT_CONTACT))
        try:
            await bot.send_message(chat_id, text)
        except TelegramRetryAfter as error:
            await asyncio.sleep(error.retry_after)
            return
        except TelegramNetworkError:
            return
        except TelegramAPIError as error:
            logger.warning("Отчёт владельцу заведения #%s не отправлен: %s", business_id, error)
        await _mark_reported(business_id, total)


@sync_to_async
def _skip_translations():
    """Без ключа API: оставляем оригинал, помечаем «не удалось» — перевод можно вписать в админке.
    Когда ключ появится, воркер сам переведёт такие объявления (см. _requeue_failed_translations)."""
    Business.objects.filter(status=Status.APPROVED, translation_status=TranslationStatus.PENDING).update(
        translation_status=TranslationStatus.FAILED
    )


async def run(bot, translator, interval):
    me = await bot.get_me()
    bot_link = f"https://t.me/{me.username}"
    if settings.BOT_MODE != "full" and site_url():
        bot_link = site_url()  # каталог живёт на сайте: посты в каналах ведут туда
    logger.info("Воркер запущен (@%s), интервал %s с, перевод: %s", me.username, interval, translator.enabled)
    if translator.enabled:
        # ключ могли добавить уже после публикации объявлений — переводим то, что осталось без перевода
        requeued = await _requeue_failed_translations(force=True)
        if requeued:
            logger.info("Повторный перевод: в очереди объявлений — %s", requeued)
        await _resume_names()
    while True:
        try:
            await tick(bot, translator, bot_link)
        except Exception:  # воркер не должен падать из-за одной ошибки
            logger.exception("Ошибка в цикле воркера")
        await asyncio.sleep(interval)
