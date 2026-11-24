"""Фоновый воркер (команда runworker). Раз в WORKER_INTERVAL_SECONDS:
1) переводит описания одобренных заведений;
2) сообщает владельцам о решении модерации;
3) ставит в очередь посты о новых заведениях и еженедельный дайджест;
4) отправляет очередь постов в каналы.
Всё состояние хранится в базе, поэтому воркер можно перезапускать в любой момент."""
import asyncio
import logging
import time
from datetime import timedelta

from aiogram.exceptions import TelegramAPIError, TelegramNetworkError, TelegramRetryAfter
from asgiref.sync import sync_to_async
from django.conf import settings
from django.db import close_old_connections, models
from django.utils import timezone

from catalog import kinds
from catalog.geo import geocode
from catalog.models import LISTING_DAYS, Business, ChannelPost, Country, Review, SiteLogin

from .cards import CAPTION_LIMIT, MESSAGE_LIMIT, fit_card_text, stars
from .db import card_fields, site_url
from .sender import notify_admins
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


@sync_to_async
def _pending_owner_notifications(limit=20):
    qs = (
        Business.objects.filter(owner_notified=False, owner__isnull=False, status__in=[Status.APPROVED, Status.REJECTED])
        .select_related("owner")
        .order_by("updated_at")[:limit]
    )
    return [(b.id, b.owner.telegram_id, b.owner.language or "uk", b.name, b.status, b.reject_reason) for b in qs]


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
                    f"• <b>{escape(business.name)}</b> — {escape(business.category.get_name(lang))}, "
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
        logger.info("Перевод заведения #%s: %s", business_id, "готов" if complete else "не полностью")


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
    qs = Business.objects.filter(admin_notified=False, status=Status.PENDING).order_by("updated_at")[:limit]
    return [(b.id, b.approved_at is not None) for b in qs]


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
        (r.id, r.business.owner.telegram_id, r.business.owner.language or "uk", r.business.name, r.rating, r.text,
         r.business.owner.is_blocked)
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
                await bot.send_message(chat_id, t(lang, "notify_review", name=escape(name), stars=stars(rating), text=quote))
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
            status=Status.APPROVED, expiry_notified=False, owner__isnull=False,
            expires_at__isnull=False, expires_at__lte=timezone.now() + EXPIRY_NOTICE,
        )
        .filter(
            models.Q(category__group__kind__in=kinds.EXPIRING) | models.Q(category__parent__group__kind__in=kinds.EXPIRING)
        )
        .select_related("owner")
        .order_by("expires_at")[:limit]
    )
    return [
        (b.id, b.owner.telegram_id, b.owner.language or "uk", b.name, b.expires_at, b.owner.is_blocked) for b in qs
    ]


@sync_to_async
def _mark_expiry_notified(business_id):
    Business.objects.filter(id=business_id).update(expiry_notified=True)


async def notify_owners_about_expiry(bot):
    cabinet = site_url("/my/")
    for business_id, chat_id, lang, name, expires_at, blocked in await _expiring_listings():
        if not blocked:
            text = t(
                lang, "notify_expiring", name=escape(name), date=kinds.day_text(expires_at, lang), days=LISTING_DAYS,
                link=f"\n{cabinet}" if cabinet else "",
            )
            try:
                await bot.send_message(chat_id, text)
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


@sync_to_async
def _cleanup_logins():
    SiteLogin.objects.filter(created_at__lt=timezone.now() - timedelta(days=1)).delete()


async def tick(bot, translator, bot_link):
    await sync_to_async(close_old_connections)()
    await _expire_partners()
    await _cleanup_logins()
    await notify_admins_about_site_listings(bot)
    await notify_owners_about_reviews(bot)
    if translator.enabled:
        await process_translations(translator)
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
    await _geocode_pending()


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
        (b.id, b.owner.telegram_id, b.owner.language or "uk", b.name, b.views_count, b.views_count - b.views_at_last_report)
        for b in qs
    ]


@sync_to_async
def _mark_reported(business_id, total):
    Business.objects.filter(id=business_id).update(last_report_at=timezone.now(), views_at_last_report=total)


async def send_owner_reports(bot):
    for business_id, chat_id, lang, name, total, views in await _owner_reports_due():
        text = t(lang, "owner_report", days=settings.OWNER_REPORT_DAYS, name=escape(name), views=max(views, 0), total=total)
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
    """Без ключа API: оставляем оригинал, помечаем «не удалось» — перевод можно вписать в админке."""
    Business.objects.filter(status=Status.APPROVED, translation_status=TranslationStatus.PENDING).update(
        translation_status=TranslationStatus.FAILED
    )


async def run(bot, translator, interval):
    me = await bot.get_me()
    bot_link = f"https://t.me/{me.username}"
    if settings.BOT_MODE != "full" and site_url():
        bot_link = site_url()  # бот только для входа: посты в каналах ведут на сайт
    logger.info("Воркер запущен (@%s), интервал %s с, перевод: %s", me.username, interval, translator.enabled)
    while True:
        try:
            await tick(bot, translator, bot_link)
        except Exception:  # воркер не должен падать из-за одной ошибки
            logger.exception("Ошибка в цикле воркера")
        await asyncio.sleep(interval)
