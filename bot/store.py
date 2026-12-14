"""Бот-помощник: доступ бота и воркера к логике из catalog/companion.py.
Функции там синхронные (ORM); здесь они обёрнуты для асинхронного кода и дополнены ссылками на сайт."""

from asgiref.sync import sync_to_async
from django.conf import settings

from catalog import companion
from web import og, telegram

from .db import site_url
from .texts import t

owner_listings = sync_to_async(companion.owner_listings)
owner_listing = sync_to_async(companion.owner_listing)
renew = sync_to_async(companion.renew)
set_visibility = sync_to_async(companion.set_visibility)

subscribe = sync_to_async(companion.subscribe)
list_subscriptions = sync_to_async(companion.list_subscriptions)
unsubscribe = sync_to_async(companion.unsubscribe)
subscription_groups = sync_to_async(companion.subscription_groups)
subscription_cities = sync_to_async(companion.subscription_cities)
next_subscription_batch = sync_to_async(companion.next_subscription_batch)
mark_subscription_delivered = sync_to_async(companion.mark_subscription_delivered)
mark_subscribers_done = sync_to_async(companion.mark_subscribers_done)

add_event_reminder = sync_to_async(companion.add_event_reminder)
due_event_reminders = sync_to_async(companion.due_event_reminders)
mark_reminder_sent = sync_to_async(companion.mark_reminder_sent)

due_review_requests = sync_to_async(companion.due_review_requests)
mark_review_asked = sync_to_async(companion.mark_review_asked)
rate = sync_to_async(companion.rate)
add_review_text = sync_to_async(companion.add_review_text)

pending_complaints = sync_to_async(companion.pending_complaints)
mark_complaint_notified = sync_to_async(companion.mark_complaint_notified)
pending_promo_requests = sync_to_async(companion.pending_promo_requests)
mark_promo_notified = sync_to_async(companion.mark_promo_notified)
partners_ending = sync_to_async(companion.partners_ending)
mark_partner_reminded = sync_to_async(companion.mark_partner_reminded)

verified_ending = sync_to_async(companion.verified_ending)
mark_verified_reminded = sync_to_async(companion.mark_verified_reminded)
pending_reply_notifications = sync_to_async(companion.pending_reply_notifications)
mark_reply_notified = sync_to_async(companion.mark_reply_notified)
cleanup_search_misses = sync_to_async(companion.cleanup_search_misses)

weekly_stats = sync_to_async(companion.weekly_stats)
stats_due = sync_to_async(companion.stats_due)
mark_stats_sent = sync_to_async(companion.mark_stats_sent)


@sync_to_async
def subscription_label(subscription, lang):
    return subscription.label(lang)


def _complaint_reason_for_owner(lang, reason):
    return t(lang, "hidden_by_complaint", reason=t(lang, "cmp_" + reason))


@sync_to_async
def decide_complaint(complaint_id, hide):
    """Решение по жалобе. Владелец скрытого объявления получит причину на своём языке."""
    return companion.decide_complaint(complaint_id, hide, reason_text=_complaint_reason_for_owner)


def _thumbnail(item):
    """Прямая ссылка на первое фото — для картинки в результатах поиска. Фото из Telegram годится,
    только если сайт уже скачал его к себе: ссылку с перенаправлением Telegram не покажет."""
    if item["photo_path"]:
        return site_url(item["photo_path"])
    if item["photo_file_id"]:
        name = telegram.cache_name(item["photo_file_id"], "photo")
        if (settings.MEDIA_ROOT / name).exists():
            return site_url(settings.MEDIA_URL + name)
    return ""


@sync_to_async
def inline_search(query, lang, limit=20):
    items = companion.inline_search(query, lang, limit)
    for item in items:
        item["url"] = site_url(item["path"])
        # у объявления без фото — картинка сайта с названием и разделом (её рисует сам сайт, web/og.py)
        item["thumb"] = _thumbnail(item) or (site_url(f"/b/{item['id']}/og.jpg?lang={lang}") if og.available() else "")
    return items
