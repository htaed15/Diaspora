"""Бот-помощник сайта: подписки на разделы, напоминания о событиях, оценки после обращения,
жалобы, заявки на продвижение и сводка для админа.

Здесь только работа с базой (синхронные функции). Ими пользуются бот и воркер (через bot/store.py) и сайт.
Тексты сообщений живут в bot/texts.py и web/texts.py — сюда они приходят уже готовыми."""

import contextlib
import re
from datetime import timedelta

from django.conf import settings
from django.db import IntegrityError
from django.db.models import F, Q
from django.utils import timezone

from . import kinds, queries, services
from .models import (
    BotState,
    Business,
    Category,
    CategoryGroup,
    City,
    Complaint,
    ContactClick,
    Country,
    EventReminder,
    PromoRequest,
    Review,
    SearchMiss,
    SiteLogin,
    Subscription,
    TelegramUser,
)

Status = Business.Status

REMIND_BEFORE = timedelta(hours=24)  # за сколько до события бот напоминает
REVIEW_ASK_AFTER = timedelta(days=7)  # через сколько после открытия контактов бот просит оценку
REVIEW_ASK_PAUSE = timedelta(hours=24)  # одному человеку — не больше одной просьбы в сутки
PARTNER_NOTICE_DAYS = 5  # за сколько дней до конца партнёрства напоминаем
COMPLAINTS_PER_DAY = 10
STATS_KEY = "admin_stats_week"
SUBSCRIPTION_SCAN = 200  # столько новых объявлений воркер просматривает за один круг в поисках подписчиков

_RELATED = ("category", "category__group", "category__parent", "category__parent__group", "city", "country")


def _lang(user):
    return (user.language if user else "") or "uk"


def brief(business, lang, limit=220):
    """Коротко об объявлении — для сообщений бота: название, раздел, город, главное (зарплата, дата, цена), начало
    описания."""
    text = " ".join(business.get_description(lang).split())
    if len(text) > limit:
        text = text[:limit].rsplit(" ", 1)[0] + "…"
    return {
        "id": business.id,
        "name": business.name,
        "kind": business.kind,
        "category": business.category.get_name(lang),
        "city": business.city.get_name(lang),
        "fact": kinds.card_fact(business, business.kind, lang),
        "description": text,
        "address": business.address,
        "path": f"/b/{business.id}/",
    }


# --- этап 1: «Мои объявления» ---------------------------------------------------------------


def owner_listings(user_id, lang, limit=30):
    qs = Business.objects.filter(owner_id=user_id).select_related(*_RELATED).order_by("-created_at")[:limit]
    return [listing_info(business, lang) for business in qs]


def owner_listing(user_id, business_id, lang):
    business = Business.objects.filter(id=business_id, owner_id=user_id).select_related(*_RELATED).first()
    return listing_info(business, lang) if business else None


def listing_info(business, lang):
    kind = business.kind
    expired = business.status == Status.APPROVED and business.is_expired()
    return {
        "id": business.id,
        "name": business.name,
        "status": "expired" if expired else business.status,
        "category": business.category.get_name(lang),
        "city": business.city.get_name(lang),
        "fact": kinds.card_fact(business, kind, lang),
        "expires": kinds.day_text(business.expires_at, lang) if business.expires_at and kind in kinds.EXPIRING else "",
        "can_renew": business.status == Status.APPROVED and kind in kinds.EXPIRING,
        "can_hide": business.status == Status.APPROVED and not expired,
        "can_show": business.status == Status.HIDDEN,
        "is_public": business.status == Status.APPROVED and not expired,
        "reason": business.reject_reason if business.status == Status.REJECTED else "",
        "views": business.views_count,
        "rating": f"{business.rating_avg:.1f}" if business.rating_count else "",
        "rating_count": business.rating_count,
    }


def renew(user_id, business_id):
    """Продлевает показ вакансии или жилья. Возвращает новую дату «показывать до» или None."""
    business = Business.objects.filter(id=business_id, owner_id=user_id).select_related(*_RELATED).first()
    if not business or business.status != Status.APPROVED or business.kind not in kinds.EXPIRING:
        return None
    business.refresh_expiry()
    business.save(update_fields=["expires_at", "expiry_notified", "updated_at"])
    return business.expires_at


def set_visibility(user_id, business_id, visible):
    """Скрыть опубликованное или вернуть скрытое. Возвращает новый статус или None."""
    business = Business.objects.filter(id=business_id, owner_id=user_id).first()
    if not business:
        return None
    if not visible and business.status == Status.APPROVED:
        business.status = Status.HIDDEN
    elif visible and business.status == Status.HIDDEN:
        business.status = Status.APPROVED
    else:
        return business.status
    business.save(update_fields=["status", "updated_at"])
    return business.status


# --- этап 2: подписки на новое ----------------------------------------------------------------

_SUB_PAYLOAD = re.compile(r"^sub_([gc])(\d{1,9})_(\d{1,9})_([A-Za-z]{2})$")


def subscribe_payload(target, target_id, city_id, country_code):
    """Параметр ссылки t.me/<бот>?start=…: sub_g3_0_HU — надраздел 3, вся Венгрия; sub_c12_5_HU — категория 12, город
    5."""
    return f"sub_{target}{target_id}_{city_id or 0}_{country_code}"


def parse_subscribe_payload(payload):
    match = _SUB_PAYLOAD.match(payload or "")
    if not match:
        return None
    return {
        "target": match.group(1),
        "target_id": int(match.group(2)),
        "city_id": int(match.group(3)),
        "country_code": match.group(4).upper(),
    }


def default_country(user_id=None):
    """Страна для подписки «без города»: страна человека, иначе единственная открытая."""
    if user_id:
        user = TelegramUser.objects.select_related("country").filter(id=user_id).first()
        if user and user.country_id and user.country.is_active:
            return user.country
    return Country.objects.filter(is_active=True).order_by("order", "code").first()


def subscribe(user_id, target, target_id, city_id=0, country_code=""):
    """Подписывает на надраздел (target='g') или категорию ('c'). Возвращает (итог, подписка):
    'ok' — создана, 'exists' — уже была, 'limit' — слишком много подписок, 'unknown' — нет такого раздела или города."""
    group = category = None
    if target == "g":
        group = CategoryGroup.objects.filter(id=target_id, is_active=True).first()
    elif target == "c":
        category = Category.objects.filter(id=target_id, is_active=True).first()
    if group is None and category is None:
        return "unknown", None
    city = None
    if city_id:
        city = City.objects.select_related("country").filter(id=city_id, is_active=True).first()
        if city is None:
            return "unknown", None
        country = city.country
    else:
        country = Country.objects.filter(code=country_code.upper(), is_active=True).first() if country_code else None
        country = country or default_country(user_id)
    if country is None or not country.is_active:
        return "unknown", None
    same = Subscription.objects.filter(user_id=user_id, country=country, group=group, category=category, city=city)
    existing = same.select_related("group", "category", "city", "country").first()
    if existing:
        return "exists", existing
    if Subscription.objects.filter(user_id=user_id).count() >= Subscription.LIMIT:
        return "limit", None
    subscription = Subscription.objects.create(
        user_id=user_id, country=country, group=group, category=category, city=city
    )
    return "ok", subscription


def list_subscriptions(user_id, lang):
    qs = Subscription.objects.filter(user_id=user_id).select_related("group", "category", "city", "country")
    return [(sub.id, sub.label(lang)) for sub in qs.order_by("created_at")]


def unsubscribe(user_id, subscription_id, lang):
    """Удаляет подписку. Возвращает её название или None, если такой подписки у человека нет."""
    sub = (
        Subscription.objects.filter(id=subscription_id, user_id=user_id)
        .select_related("group", "category", "city", "country")
        .first()
    )
    if not sub:
        return None
    label = sub.label(lang)
    sub.delete()
    return label


def subscription_groups(lang):
    """Надразделы для выбора подписки в боте."""
    return [
        (group.id, group.get_name(lang))
        for group in CategoryGroup.objects.filter(is_active=True).order_by("order", "name_uk")
    ]


def subscription_cities(user_id, lang):
    """Страна и её города для выбора подписки в боте: (id страны, название, [(id города, название)])."""
    country = default_country(user_id)
    if country is None:
        return None
    cities = [
        (city.id, city.get_name(lang))
        for city in services.listed_cities(City.objects.filter(country=country))
        if city.slug != services.OTHER_CITY_SLUG
    ]
    return country.id, country.get_name(lang), cities


def _subscribers(business):
    """Подписки, под которые подходит объявление и по которым оно ещё не отправлено. По одной записи на человека."""
    section = business.category.parent or business.category
    # подписчикам дополнительных подразделов («Брови» у мастера маникюра) — тоже
    extra = list(business.extra_categories.values_list("id", flat=True))
    target = Q(category_id__in=[business.category_id, section.id, *extra])
    if section.group_id:
        target |= Q(group_id=section.group_id)
    subs = (
        Subscription.objects.filter(target, country_id=business.country_id, created_at__lte=business.approved_at)
        .filter(Q(city__isnull=True) | Q(city_id=business.city_id))
        .filter(Q(last_sent_at__isnull=True) | Q(last_sent_at__lt=business.approved_at))
        .exclude(user__is_blocked=True)
        .select_related("user", "group", "category", "city", "country")
        .order_by("created_at")
    )
    if business.owner_id:
        subs = subs.exclude(user_id=business.owner_id)
    by_user = {}
    for sub in subs:
        entry = by_user.setdefault(sub.user_id, {"user": sub.user, "first": sub, "ids": []})
        entry["ids"].append(sub.id)
    return list(by_user.values())


def next_subscription_batch(limit=5):
    """Новые объявления по порядку публикации и их получатели.
    Останавливается на объявлении, перевод которого ещё не готов, — порядок публикации не нарушается.
    Объявления без получателей сразу помечаются разосланными."""
    unsent = Business.objects.filter(status=Status.APPROVED, subs_sent=False)
    if not Subscription.objects.exists():
        unsent.update(subs_sent=True)  # подписок нет вовсе — рассылать некому
        return []
    qs = unsent.select_related(*_RELATED).order_by(F("approved_at").asc(nulls_first=True), "id")[:SUBSCRIPTION_SCAN]
    batch = []
    for business in qs:
        if business.translation_status == Business.TranslationStatus.PENDING:
            break
        if business.approved_at is None or business.is_expired():
            mark_subscribers_done(business.id)
            continue
        recipients = _subscribers(business)
        if not recipients:
            mark_subscribers_done(business.id)
            continue
        batch.append(
            {
                "business_id": business.id,
                "approved_at": business.approved_at,
                "recipients": [
                    {
                        "chat_id": entry["user"].telegram_id,
                        "lang": _lang(entry["user"]),
                        "subscription_id": entry["first"].id,
                        "subscription_ids": entry["ids"],
                        "label": entry["first"].label(_lang(entry["user"])),
                        "card": brief(business, _lang(entry["user"])),
                    }
                    for entry in recipients
                ],
            }
        )
        if len(batch) >= limit:
            break
    return batch


def mark_subscription_delivered(subscription_ids, approved_at):
    Subscription.objects.filter(id__in=subscription_ids).update(last_sent_at=approved_at)


def mark_subscribers_done(business_id):
    Business.objects.filter(id=business_id).update(subs_sent=True)


# --- этап 2: напоминание о событии -------------------------------------------------------------


def add_event_reminder(user_id, business_id, lang):
    """Возвращает (итог, сведения о событии): 'ok' | 'exists' | 'soon' (до начала меньше суток) |
    'past' | 'nodate' (у события нет точной даты) | 'none' (это не событие или его нет в каталоге)."""
    business = queries.published().filter(id=business_id).select_related(*_RELATED).first()
    if not business or business.kind != kinds.EVENT:
        return "none", None
    info = {"name": business.get_name(lang), "when": kinds.when_text(business, lang), "path": f"/b/{business.id}/"}
    if not business.starts_at:
        return "nodate", info
    now = timezone.now()
    if business.starts_at <= now:
        return "past", info
    if business.starts_at - now <= REMIND_BEFORE:
        return "soon", info
    try:
        _, created = EventReminder.objects.get_or_create(user_id=user_id, business=business)
    except IntegrityError:  # двойное нажатие
        created = False
    return ("ok" if created else "exists"), info


def due_event_reminders(limit=30):
    now = timezone.now()
    qs = (
        EventReminder.objects.filter(
            sent_at__isnull=True,
            business__status=Status.APPROVED,
            business__starts_at__gt=now,
            business__starts_at__lte=now + REMIND_BEFORE,
        )
        .select_related("user", "business", *[f"business__{name}" for name in _RELATED])
        .order_by("business__starts_at")[:limit]
    )
    result = []
    for reminder in qs:
        lang = _lang(reminder.user)
        result.append(
            {
                "id": reminder.id,
                "chat_id": reminder.user.telegram_id,
                "lang": lang,
                "blocked": reminder.user.is_blocked,
                "name": reminder.business.get_name(lang),
                "when": kinds.when_text(reminder.business, lang),
                "address": reminder.business.address,
                "city": reminder.business.city.get_name(lang),
                "path": f"/b/{reminder.business_id}/",
            }
        )
    return result


def mark_reminder_sent(reminder_id):
    EventReminder.objects.filter(id=reminder_id).update(sent_at=timezone.now())


# --- этап 2: оценка после обращения ------------------------------------------------------------


def record_contact_click(user_id, business_id):
    """Человек открыл контакты объявления на сайте. True — запомнили (через неделю бот попросит оценку)."""
    business = queries.published().filter(id=business_id).select_related(*_RELATED).first()
    if not business or business.kind not in kinds.WITH_REVIEWS or business.owner_id == user_id:
        return False
    if Review.objects.filter(business=business, author_id=user_id).exists():
        return False
    with contextlib.suppress(IntegrityError):
        ContactClick.objects.get_or_create(user_id=user_id, business=business)
    return True


def due_review_requests(limit=20):
    """Кого пора спросить об оценке. Тех, кому спрашивать уже незачем (оставил отзыв сам, объявление снято),
    помечает спрошенными без сообщения."""
    now = timezone.now()
    asked_recently = set(
        ContactClick.objects.filter(asked_at__gte=now - REVIEW_ASK_PAUSE).values_list("user_id", flat=True)
    )
    qs = (
        ContactClick.objects.filter(asked_at__isnull=True, created_at__lte=now - REVIEW_ASK_AFTER)
        .select_related("user", "business", *[f"business__{name}" for name in _RELATED])
        # id — второй ключ: у обращений с одним временем порядок иначе случайный (PostgreSQL),
        # а от порядка зависит, о каком из двух мастеров человека спросят сегодня
        .order_by("created_at", "id")[:200]
    )
    result = []
    for click in qs:
        business, user = click.business, click.user
        reviewed = Review.objects.filter(business=business, author=user).exists()
        if business.status != Status.APPROVED or business.is_expired() or user.is_blocked or reviewed:
            mark_review_asked(click.id)
            continue
        if user.id in asked_recently:
            continue  # спросим завтра
        asked_recently.add(user.id)
        lang = _lang(user)
        result.append(
            {
                "id": click.id,
                "chat_id": user.telegram_id,
                "lang": lang,
                "business_id": business.id,
                "name": business.get_name(lang),
                "category": business.category.get_name(lang),
                "path": f"/b/{business.id}/",
            }
        )
        if len(result) >= limit:
            break
    return result


def mark_review_asked(click_id):
    ContactClick.objects.filter(id=click_id).update(asked_at=timezone.now())


def rate(user_id, business_id, rating, lang):
    """Оценка кнопкой в боте. Текст прежнего отзыва (если был) сохраняется. Владельца уведомит воркер."""
    existing = Review.objects.filter(business_id=business_id, author_id=user_id).first()
    text = existing.text if existing else ""
    result = services.submit_review(business_id, user_id, rating, text, lang, notify_owner_later=True)
    return result["name"] if result else None


def add_review_text(user_id, business_id, text, lang):
    """Дописывает слова к оценке, поставленной кнопкой."""
    existing = Review.objects.filter(business_id=business_id, author_id=user_id).first()
    if not existing:
        return None
    result = services.submit_review(business_id, user_id, existing.rating, text, lang, notify_owner_later=True)
    return result["name"] if result else None


# --- этап 4: жалобы ----------------------------------------------------------------------------


def add_complaint(reporter_id, business_id, reason, text="", review_id=None):
    """Жалоба на объявление или отзыв. Возвращает жалобу или None (нет объявления, слишком много жалоб за день).
    Повторная жалоба того же человека на то же самое новой записи не создаёт."""
    business = Business.objects.filter(id=business_id, status=Status.APPROVED).first()
    if not business:
        return None
    review = None
    if review_id:
        review = Review.objects.filter(id=review_id, business=business, is_visible=True).first()
        if review is None:
            return None
    if reason not in Complaint.Reason.values:
        reason = Complaint.Reason.OTHER
    existing = Complaint.objects.filter(
        reporter_id=reporter_id, business=business, review=review, status=Complaint.Status.NEW
    ).first()
    if existing:
        return existing
    day_ago = timezone.now() - timedelta(days=1)
    if Complaint.objects.filter(reporter_id=reporter_id, created_at__gte=day_ago).count() >= COMPLAINTS_PER_DAY:
        return None
    return Complaint.objects.create(
        reporter_id=reporter_id, business=business, review=review, reason=reason, text=" ".join(text.split())[:500]
    )


def _person(user):
    if user is None:
        return "—"
    return f"@{user.username}" if user.username else (user.first_name or f"id {user.telegram_id}")


def _complaint_info(complaint):
    review = complaint.review
    return {
        "id": complaint.id,
        "business_id": complaint.business_id,
        "name": complaint.business.name,
        "reason": complaint.reason,
        "text": complaint.text,
        "reporter": _person(complaint.reporter),
        "path": f"/b/{complaint.business_id}/",
        "review": {"rating": review.rating, "text": review.text, "author": review.author_name()} if review else None,
        "status": complaint.status,
    }


def pending_complaints(limit=10):
    qs = (
        Complaint.objects.filter(admin_notified=False, status=Complaint.Status.NEW)
        .select_related("business", "review", "review__author", "reporter")
        .order_by("created_at")[:limit]
    )
    return [_complaint_info(complaint) for complaint in qs]


def mark_complaint_notified(complaint_id):
    Complaint.objects.filter(id=complaint_id).update(admin_notified=True)


def decide_complaint(complaint_id, hide, reason_text=None):
    """Решение админа. reason_text(lang, код причины) — текст причины для владельца на его языке.
    Возвращает сведения о жалобе; None — жалобы нет; "" — её уже рассмотрели."""
    complaint = (
        Complaint.objects.filter(id=complaint_id)
        .select_related("business", "business__owner", "review", "review__author", "reporter")
        .first()
    )
    if complaint is None:
        return None
    if complaint.status != Complaint.Status.NEW:
        return ""
    text = ""
    if hide and not complaint.review_id and reason_text:
        text = reason_text(_lang(complaint.business.owner), complaint.reason)
    complaint.decide(hide, text)
    # остальные жалобы на то же самое закрываются тем же решением
    Complaint.objects.filter(
        business_id=complaint.business_id, review_id=complaint.review_id, status=Complaint.Status.NEW
    ).update(status=complaint.status, decided_at=complaint.decided_at)
    return _complaint_info(complaint)


# --- этап 4: заявки на продвижение и конец партнёрства -----------------------------------------


def add_promo_request(user_id, business_id, kind):
    """Заявка владельца: знак «Проверено» и партнёрство — для своего объявления, рекламу можно и без него.
    Возвращает (заявка, создана ли) или (None, False)."""
    if kind not in PromoRequest.Kind.values:
        return None, False
    business = None
    if business_id:
        business = Business.objects.filter(id=business_id, owner_id=user_id).first()
        if business is None:
            return None, False
    elif kind != PromoRequest.Kind.AD:
        return None, False
    existing = PromoRequest.objects.filter(user_id=user_id, business=business, kind=kind, is_done=False).first()
    if existing:
        return existing, False
    return PromoRequest.objects.create(user_id=user_id, business=business, kind=kind), True


def open_promo_requests(user_id):
    """Заявки владельца, на которые ещё не ответили: {id объявления: {виды заявок}}."""
    result = {}
    for business_id, kind in PromoRequest.objects.filter(user_id=user_id, is_done=False).values_list(
        "business_id", "kind"
    ):
        result.setdefault(business_id, set()).add(kind)
    return result


def pending_promo_requests(limit=10):
    qs = (
        PromoRequest.objects.filter(admin_notified=False)
        .select_related("user", "business", "business__city")
        .order_by("created_at")[:limit]
    )
    return [
        {
            "id": request.id,
            "kind": request.kind,
            "user": _person(request.user),
            "username": request.user.username,
            "business_id": request.business_id,
            "name": request.business.name if request.business_id else "",
            "city": request.business.city.get_name(settings.ADMIN_LANGUAGE) if request.business_id else "",
            "path": f"/b/{request.business_id}/" if request.business_id else "",
        }
        for request in qs
    ]


def mark_promo_notified(request_id):
    PromoRequest.objects.filter(id=request_id).update(admin_notified=True)


def partners_ending(limit=20):
    """Партнёры, у которых оплаченный срок кончается в ближайшие дни, — о них ещё не напоминали."""
    today = timezone.localdate()
    qs = (
        Business.objects.filter(
            is_partner=True,
            partner_until__isnull=False,
            partner_until__gte=today,
            partner_until__lte=today + timedelta(days=PARTNER_NOTICE_DAYS),
        )
        .filter(Q(partner_reminded_for__isnull=True) | ~Q(partner_reminded_for=F("partner_until")))
        .select_related("owner")
        .order_by("partner_until")[:limit]
    )
    return [
        {
            "id": business.id,
            "name": business.name,
            "until": business.partner_until,
            "owner_chat": business.owner.chat if business.owner and not business.owner.is_blocked else None,
            "owner_lang": _lang(business.owner),
            "owner": _person(business.owner),
        }
        for business in qs
    ]


def mark_partner_reminded(business_id, until):
    Business.objects.filter(id=business_id).update(partner_reminded_for=until)


VERIFIED_DAYS = 365  # знак «Проверено» действует год
VERIFIED_NOTICE_DAYS = 14  # за сколько дней до конца года напоминаем


def verified_ending(limit=20):
    """Знаки «Проверено», которым скоро год, — о них ещё не напоминали. Сам знак не снимается: решает админ."""
    border = timezone.localdate() - timedelta(days=VERIFIED_DAYS - VERIFIED_NOTICE_DAYS)
    qs = (
        Business.objects.filter(is_verified=True, verified_at__isnull=False, verified_at__lte=border)
        .filter(Q(verified_reminded_for__isnull=True) | ~Q(verified_reminded_for=F("verified_at")))
        .select_related("owner")
        .order_by("verified_at")[:limit]
    )
    return [
        {
            "id": business.id,
            "name": business.name,
            "verified_at": business.verified_at,
            "until": business.verified_at + timedelta(days=VERIFIED_DAYS),
            "owner_chat": business.owner.chat if business.owner and not business.owner.is_blocked else None,
            "owner_lang": _lang(business.owner),
            "owner": _person(business.owner),
        }
        for business in qs
    ]


def mark_verified_reminded(business_id, verified_at):
    Business.objects.filter(id=business_id).update(verified_reminded_for=verified_at)


# --- ответы владельцев на отзывы ------------------------------------------------------------------


def pending_reply_notifications(limit=20):
    qs = (
        Review.objects.filter(reply_notified=False, is_visible=True)
        .exclude(reply="")
        .select_related("author", "business")
        .order_by("reply_at")[:limit]
    )
    return [
        {
            "id": review.id,
            "chat_id": review.author.chat,
            "lang": _lang(review.author),
            "blocked": review.author.is_blocked,
            "name": review.business.name,
            "reply": review.reply,
            "path": f"/b/{review.business_id}/#review-{review.id}",
        }
        for review in qs
    ]


def mark_reply_notified(review_id):
    Review.objects.filter(id=review_id).update(reply_notified=True)


def cleanup_search_misses(days=90):
    """Единичные запросы без результатов старше трёх месяцев — шум; повторявшиеся храним."""
    SearchMiss.objects.filter(count=1, last_at__lt=timezone.now() - timedelta(days=days)).delete()


# --- этап 4: сводка за неделю ------------------------------------------------------------------


def weekly_stats(days=7, top=5):
    since = timezone.now() - timedelta(days=days)
    week_views = F("views_count") - F("views_week_base")
    popular = (
        Business.objects.filter(status=Status.APPROVED)
        .annotate(week_views=week_views)
        .filter(week_views__gt=0)
        .order_by("-week_views", "name")[:top]
    )
    return {
        "days": days,
        "new_listings": Business.objects.filter(created_at__gte=since).count(),
        "published": Business.objects.filter(status=Status.APPROVED, approved_at__gte=since).count(),
        "pending": Business.objects.filter(status=Status.PENDING).count(),
        "total": queries.published().count(),
        "reviews": Review.objects.filter(created_at__gte=since).count(),
        "logins": SiteLogin.objects.filter(used_at__gte=since).count(),
        "new_users": TelegramUser.objects.filter(created_at__gte=since).count(),
        "subscriptions": Subscription.objects.count(),
        "complaints": Complaint.objects.filter(created_at__gte=since).count(),
        "complaints_open": Complaint.objects.filter(status=Complaint.Status.NEW).count(),
        "promo": PromoRequest.objects.filter(created_at__gte=since).count(),
        "popular": [(business.id, business.name, business.week_views) for business in popular],
    }


def _week_key(now):
    year, week, _ = now.isocalendar()
    return f"{year}-W{week:02d}"


def stats_due(now=None):
    """Пора ли отправить сводку: в назначенный день недели после назначенного часа, один раз за неделю."""
    now = now or timezone.localtime()
    if now.weekday() != settings.ADMIN_STATS_WEEKDAY or now.hour < settings.ADMIN_STATS_HOUR:
        return False
    return BotState.get(STATS_KEY) != _week_key(now)


def mark_stats_sent(now=None):
    """Сводка ушла: новая неделя просмотров считается с этого момента."""
    BotState.set(STATS_KEY, _week_key(now or timezone.localtime()))
    Business.objects.update(views_week_base=F("views_count"))


def remember_login(user):
    """Вход на сайт из Telegram (кнопка «Открыть каталог») — в счёт входов за неделю."""
    now = timezone.now()
    login = SiteLogin.start()
    login.user, login.confirmed_at, login.used_at = user, now, now
    login.save(update_fields=["user", "confirmed_at", "used_at"])


# --- этап 3: поиск из любого чата ---------------------------------------------------------------

# В подсказках «@бот …» — только заведения и мастера (решение от 27.11.2026): это витрина рекламных
# предложений, а места, события, вакансии и жильё ищут на сайте.
INLINE_GROUPS = ("venues", "masters")


def inline_search(query, lang, limit=20):
    """Поиск для inline-режима. Каждое слово запроса должно найтись в названии, описании, разделе или городе:
    «парикмахер Будапешт» находит парикмахеров Будапешта. Пустой запрос — партнёры и свежие объявления.
    Ищет только в заведениях и мастерах (INLINE_GROUPS)."""
    qs = (
        queries.published()
        .filter(country__is_active=True)
        .filter(Q(category__group__slug__in=INLINE_GROUPS) | Q(category__parent__group__slug__in=INLINE_GROUPS))
    )
    words = [word for word in " ".join((query or "").split())[:64].split(" ") if len(word) >= 2][:5]
    for word in words:
        qs = queries.text_search(qs, word)
    order = ["-priority", "-rating_avg", "-approved_at", "-id"] if words else ["-priority", "-approved_at", "-id"]
    result = []
    if words and not qs.exists():
        SearchMiss.note(" ".join(words), SearchMiss.Source.BOT)  # кого не хватает в каталоге
    for business in qs.select_related(*_RELATED).prefetch_related("photos").order_by(*order)[:limit]:
        item = brief(business, lang, limit=160)
        photo = next(iter(business.photos.all()), None)
        item["photo_path"] = (photo.thumb or photo.image).url if photo and photo.image else ""
        item["photo_file_id"] = photo.file_id if photo and not photo.image else ""
        item["is_partner"] = business.partner_active()
        item["is_verified"] = business.is_verified
        item["rating"] = f"{business.rating_avg:.1f}" if business.rating_count else ""
        result.append(item)
    return result
