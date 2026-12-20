"""Вход через Telegram, отзывы на сайте и кабинет предпринимателя.
Вход по почте и через Google — в views_login."""

import contextlib
import logging
import re
import time
from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.db.models import Sum
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format
from django.views.decorators.clickjacking import xframe_options_exempt
from django.views.decorators.http import require_POST

from catalog import accounts, companion, kinds, mail, queries, services
from catalog import photos as photo_tools
from catalog.geo import geocode
from catalog.i18n import LANGS
from catalog.models import (
    LISTING_DAYS,
    Business,
    BusinessPhoto,
    BusinessVideo,
    Category,
    City,
    DailyStat,
    PromoRequest,
    Review,
    SavedListing,
    SiteLogin,
    TelegramUser,
)

from . import brand, google, telegram
from .auth import log_in, log_out, login_required, safe_next
from .forms import (
    MAX_PHOTOS,
    MAX_VIDEOS,
    PHOTO_MAX_BYTES,
    VIDEO_MAX_BYTES,
    BusinessForm,
    category_fields,
    check_photo,
    check_video,
    renamed,
)
from .location import get_place
from .pins import pin_in_country
from .texts import tr
from .views import is_bot_agent, photo_url, thumb_url, video_url

logger = logging.getLogger(__name__)

LOGIN_SESSION = "login_token"
NEXT_SESSION = "login_next"
LINK_SESSION = "link_token"  # код входа через бота, которым человек привязывает Telegram к своему аккаунту

# Встроенные браузеры приложений: Google в них вход не разрешает, кнопку заменяем подсказкой.
# Barcelona — так представляется Threads; «; wv)» — признак встроенного окна Android.
IN_APP_BROWSER = re.compile(r"Instagram|FBAN|FBAV|FB_IAB|Barcelona|musical_ly|TikTok|Line/|MicroMessenger|; wv\)", re.I)


# --- вход ----------------------------------------------------------------------------


def login_context(request):
    """Что показать на странице входа: кнопка бота (с новым одноразовым кодом), Google, почта."""
    context = {
        "google_enabled": google.enabled(),
        "mail_enabled": mail.enabled(),
        "in_app": bool(IN_APP_BROWSER.search(request.META.get("HTTP_USER_AGENT", ""))),
        "icons": brand.icons(),
        "noindex": True,
    }
    if telegram.bot_username():
        login = SiteLogin.start()
        request.session[LOGIN_SESSION] = login.token
        context["bot_url"] = telegram.bot_link(f"login_{login.token}")
    context["unavailable"] = not (context.get("bot_url") or context["google_enabled"] or context["mail_enabled"])
    return context


def login_view(request):
    next_url = safe_next(request, request.GET.get("next"))
    if next_url.startswith("/login"):
        # Возврат на саму страницу входа смысла не имеет. Такие адреса набирают роботы; отвечаем
        # переходом на обычный адрес входа: ни страницы, ни одноразового кода для них не создаём.
        params = request.GET.copy()
        del params["next"]
        return redirect("/login/" + ("?" + params.urlencode() if params else ""))
    if request.tg_user:
        return redirect(next_url)
    request.session[NEXT_SESSION] = next_url
    request.session.pop(LINK_SESSION, None)
    return render(request, "web/login.html", login_context(request))


def link_note(request, status):
    """Сообщение в кабинете после привязки способа входа (итог — из accounts.link)."""
    lang = request.site_lang
    if status in ("ok", "merged"):
        messages.success(request, tr(lang, f"link_{status}"))
    else:
        contact = f" {settings.SUPPORT_CONTACT}" if status == "taken" and settings.SUPPORT_CONTACT else ""
        messages.error(request, tr(lang, f"link_{status}") + contact)


def login_check(request):
    """Страница входа опрашивает этот адрес раз в 2 секунды, пока бот не подтвердит вход."""
    token = request.session.get(LOGIN_SESSION)
    login = SiteLogin.objects.select_related("user").filter(token=token).first() if token else None
    if login is None or login.used_at:
        return JsonResponse({"status": "expired"})
    if login.confirmed_at and login.user and not login.user.is_blocked:
        next_url = request.session.get(NEXT_SESSION, "/")
        login.used_at = login.confirmed_at
        login.save(update_fields=["used_at"])
        current = request.tg_user
        if current is not None and request.session.pop(LINK_SESSION, None) == token:
            # человек вошёл по почте или через Google и привязывает Telegram: аккаунты становятся одним
            if current.id != login.user_id:
                status, user = accounts.link(current, telegram_id=login.user.telegram_id)
                link_note(request, status)
                if user.id != current.id:
                    log_in(request, user)
            return JsonResponse({"status": "ok", "next": "/my/"})
        log_in(request, login.user)
        _remember_language(request, login.user)
        return JsonResponse({"status": "ok", "next": next_url})
    if login.is_expired():
        return JsonResponse({"status": "expired"})
    return JsonResponse({"status": "wait"})


def _remember_language(request, user):
    """Пока человек не выбрал язык в боте (/lang), берём язык сайта,
    чтобы уведомления («опубликовано», «новый отзыв») приходили на нём же."""
    lang = getattr(request, "site_lang", "")
    if settings.BOT_MODE != "full" and lang and not user.language:
        user.language = lang
        user.save(update_fields=["language"])


@require_POST
def logout_view(request):
    log_out(request)
    return redirect("/")


# --- сайт внутри Telegram: кнопка бота «Открыть каталог» ---------------------------------------

APP_FRAME_ANCESTORS = ["https://web.telegram.org", "https://*.telegram.org"]


@xframe_options_exempt
def app_view(request):
    """Страница, которую открывает кнопка бота. Telegram передаёт ей подписанные данные человека,
    страница отправляет их на /app/login/ — и сайт открывается уже со входом.
    В веб-версии Telegram страница открывается во фрейме: там вход не делаем, а даём ссылку на сайт."""
    next_url = safe_next(request, request.GET.get("next"))
    if request.tg_user:
        return redirect(next_url)
    response = render(request, "web/app.html", {"next_url": next_url})
    # та же строгая политика, но страницу можно показать внутри веб-версии Telegram
    response._csp_config = {**settings.SECURE_CSP, "frame-ancestors": APP_FRAME_ANCESTORS}
    return response


@require_POST
def app_login(request):
    info = telegram.check_init_data(request.POST.get("init_data", ""))
    if info is None:
        return JsonResponse({"status": "denied"}, status=403)
    user, _created = TelegramUser.objects.get_or_create(
        telegram_id=info["id"], defaults={"username": info["username"], "first_name": info["first_name"]}
    )
    if user.is_blocked:
        return JsonResponse({"status": "denied"}, status=403)
    log_in(request, user)
    _remember_language(request, user)
    companion.remember_login(user)
    next_url = safe_next(request, request.POST.get("next"))
    if next_url == "/" and user.language in LANGS and user.language != request.site_lang:
        next_url = f"/?lang={user.language}"  # человек выбрал язык в боте — сайт откроется на нём же
    return JsonResponse({"status": "ok", "next": next_url})


# --- связь с ботом-помощником: контакты, жалобы, заявки на продвижение ---------------------------


@require_POST
def contact_ping(request, pk):
    """Посетитель нажал на контакт объявления (см. site.js): +1 в статистике владельца.
    Вошедшего через неделю бот спросит, как всё прошло. Повторные нажатия в той же вкладке site.js не шлёт."""
    if is_bot_agent(request):
        return HttpResponse(status=204)
    business = Business.objects.filter(pk=pk, status=Business.Status.APPROVED).values("owner_id").first()
    user = request.tg_user
    if business and (user is None or business["owner_id"] != user.id):
        DailyStat.bump(pk, "contacts")
        if user is not None:
            companion.record_contact_click(user.id, pk)
    return HttpResponse(status=204)


@require_POST
@login_required
def complain(request, pk):
    """Жалоба на объявление или на отзыв к нему — уходит админам в бот."""
    lang = request.site_lang
    review_id = request.POST.get("review", "")
    complaint = companion.add_complaint(
        request.tg_user.id,
        pk,
        request.POST.get("reason", ""),
        request.POST.get("text", ""),
        review_id=int(review_id) if review_id.isdigit() and len(review_id) < 10 else None,
    )
    if complaint is None:
        messages.error(request, tr(lang, "complain_error"))
    else:
        messages.success(request, tr(lang, "complain_sent"))
    return redirect(f"/b/{pk}/")


@require_POST
@login_required
def promo_request(request, pk):
    """«Хочу знак „Проверено“» или «Хочу партнёрство» из кабинета — заявка уходит админам в бот."""
    lang = request.site_lang
    request_obj, _created = companion.add_promo_request(request.tg_user.id, pk, request.POST.get("kind", ""))
    if request_obj is None:
        raise Http404
    messages.success(request, tr(lang, "promo_sent"))
    return redirect("web:cabinet")


@require_POST
@login_required
def promo_from_page(request):
    """Заявка со страницы «Для бизнеса»: объявление из списка и что нужно. Рекламу можно заказать и без объявления."""
    lang = request.site_lang
    kind = request.POST.get("kind", "")
    raw = request.POST.get("business", "")
    business_id = int(raw) if raw.isdigit() and len(raw) < 10 else None
    request_obj, _created = companion.add_promo_request(request.tg_user.id, business_id, kind)
    if request_obj is None:
        messages.error(request, tr(lang, "promo_need_listing"))
    else:
        messages.success(request, tr(lang, "promo_sent"))
    return redirect("/for-business/#request")


# --- отзывы --------------------------------------------------------------------------


@require_POST
@login_required
def review_submit(request, pk):
    lang = request.site_lang
    business = get_object_or_404(
        Business.objects.select_related("category__group", "category__parent__group"),
        pk=pk,
        status=Business.Status.APPROVED,
    )
    if business.kind not in kinds.WITH_REVIEWS:  # у вакансий и жилья отзывов нет
        return redirect(f"/b/{pk}/")
    if business.owner_id == request.tg_user.id:
        messages.error(request, tr(lang, "review_own"))
        return redirect(f"/b/{pk}/#reviews")
    result = services.submit_review(
        pk, request.tg_user.id, request.POST.get("rating"), request.POST.get("text", ""), lang, notify_owner_later=True
    )
    if result is None:
        messages.error(request, tr(lang, "review_error"))
    else:
        messages.success(request, tr(lang, "review_saved"))
    return redirect(f"/b/{pk}/#reviews")


# --- кабинет -------------------------------------------------------------------------


SHORT_DESCRIPTION = 120  # знаков: описание короче — просим рассказать подробнее


def _improve_hints(business, photos, lang):
    """Чем владелец может улучшить объявление, которое показывается или ждёт проверки: фото и описание."""
    if business.status not in (Business.Status.APPROVED, Business.Status.PENDING):
        return []
    hints = []
    if not photos:
        hints.append(tr(lang, "hint_add_photo"))
    if len(business.source_description().strip()) < SHORT_DESCRIPTION:
        hints.append(tr(lang, "hint_describe"))
    return hints


@login_required
def cabinet(request):
    lang = request.site_lang
    items = []
    asked = companion.open_promo_requests(request.tg_user.id)  # заявки на продвижение, на которые ещё не ответили
    for business in (
        Business.objects.filter(owner=request.tg_user)
        .select_related("category__group", "category__parent__group", "city")
        .prefetch_related("photos")
        .order_by("-created_at")
    ):
        photos = list(business.photos.all())
        items.append(
            {
                "b": business,
                "photo": thumb_url(photos[0]) if photos else "",
                "status": tr(lang, f"status_{business.status}"),
                "category": business.category.get_name(lang),
                "city": business.city.get_name(lang),
                "views": tr(lang, "cabinet_views", count=business.views_count),
                "hints": _improve_hints(business, photos, lang),
                **_expiry_info(business, lang),
                "reason": tr(lang, "cabinet_reason", reason=business.reject_reason)
                if business.status == Business.Status.REJECTED and business.reject_reason
                else "",
                **_promo_info(business, asked.get(business.id, set())),
            }
        )
    user = request.tg_user
    _add_month_stats(items)
    saved = saved_items(user, lang)
    bot_enabled = bool(telegram.bot_username())
    return render(
        request,
        "web/cabinet.html",
        {
            "items": items,
            "logged_in_as": tr(lang, "logged_in_as", name=user.display_name()),
            # способы входа: что уже привязано и что можно добавить
            "account": user,
            "can_add_telegram": bot_enabled and not user.telegram_id,
            "can_add_google": google.enabled() and not user.google_sub,
            "can_add_email": mail.enabled() and not user.email,
            "other_account_hint": not items and bot_enabled and not user.telegram_id,
            # писем сайт не шлёт (почта не настроена) — уведомления придут только в Telegram, просим его привязать
            "need_telegram": bot_enabled and not user.telegram_id and not mail.enabled(),
            "saved": saved[:SAVED_IN_CABINET],
            "saved_more": len(saved) > SAVED_IN_CABINET,
            "noindex": True,
        },
    )


SAVED_IN_CABINET = 8


def _add_month_stats(items):
    """Просмотры и открытия контактов за 30 дней — под каждым объявлением в кабинете."""
    if not items:
        return
    since = timezone.localdate() - timedelta(days=29)
    sums = {
        row["business_id"]: row
        for row in DailyStat.objects.filter(business_id__in=[it["b"].id for it in items], day__gte=since)
        .values("business_id")
        .annotate(views=Sum("views"), contacts=Sum("contacts"))
    }
    for it in items:
        row = sums.get(it["b"].id, {})
        it["month_views"], it["month_contacts"] = row.get("views") or 0, row.get("contacts") or 0
        it["can_close"] = it["b"].status == Business.Status.APPROVED and it["b"].kind in kinds.EXPIRING
        it["can_reopen"] = it["b"].status == Business.Status.CLOSED


def saved_items(user, lang):
    """Сохранённые объявления, которые сейчас в каталоге, — новые сохранения первыми."""
    from .views import LIST_RELATED, _item

    ids = list(SavedListing.objects.filter(user=user).order_by("-created_at").values_list("business_id", flat=True))
    found = queries.published().filter(pk__in=ids).select_related(*LIST_RELATED).prefetch_related("photos").in_bulk()
    return [_item(found[pk], lang) for pk in ids if pk in found]


@login_required
def saved_view(request):
    return render(
        request, "web/saved.html", {"items": saved_items(request.tg_user, request.site_lang), "noindex": True}
    )


@require_POST
@login_required
def save_toggle(request, pk):
    """«☆ Сохранить» / «★ Сохранено» на странице объявления."""
    lang = request.site_lang
    business = get_object_or_404(queries.published(), pk=pk)
    deleted, _ = SavedListing.objects.filter(user=request.tg_user, business=business).delete()
    if not deleted:
        with contextlib.suppress(IntegrityError):  # двойное нажатие
            SavedListing.objects.create(user=request.tg_user, business=business)
        messages.success(request, tr(lang, "saved_ok"))
    return redirect(f"/b/{pk}/")


# --- статистика объявления --------------------------------------------------------------

STATS_WEEKS = 12


@login_required
def business_stats(request, pk):
    """Просмотры и открытия контактов по неделям — довод для партнёрства и знака «Проверено»."""
    lang = request.site_lang
    business = get_object_or_404(Business, pk=pk, owner=request.tg_user)
    today = timezone.localdate()
    first_monday = today - timedelta(days=today.weekday() + 7 * (STATS_WEEKS - 1))
    weeks = {first_monday + timedelta(weeks=i): {"views": 0, "contacts": 0} for i in range(STATS_WEEKS)}
    for row in DailyStat.objects.filter(business=business, day__gte=first_monday).values("day", "views", "contacts"):
        week = weeks[row["day"] - timedelta(days=row["day"].weekday())]
        week["views"] += row["views"]
        week["contacts"] += row["contacts"]
    top = max([w["views"] for w in weeks.values()] + [1])
    rows = [
        {
            "label": date_format(monday, "j E"),
            "views": data["views"],
            "contacts": data["contacts"],
            "width": round(100 * data["views"] / top),
            "contacts_width": round(100 * data["contacts"] / top),
        }
        for monday, data in sorted(weeks.items(), reverse=True)
    ]
    return render(
        request,
        "web/stats.html",
        {
            "b": business,
            "rows": rows,
            "total_views": sum(r["views"] for r in rows),
            "total_contacts": sum(r["contacts"] for r in rows),
            "all_views": business.views_count,
            "noindex": True,
            "lang": lang,
        },
    )


# --- «Вакансия закрыта» / «Сдано» ---------------------------------------------------------


@require_POST
@login_required
def business_close(request, pk):
    """Вакансия занята или жильё сдано: объявление уходит из каталога, по старой ссылке видно «закрыто».
    «Открыть снова» возвращает его без повторной модерации и даёт новые 30 дней показа."""
    lang = request.site_lang
    business = get_object_or_404(
        Business.objects.select_related("category__group", "category__parent__group"), pk=pk, owner=request.tg_user
    )
    if request.POST.get("action") == "reopen" and business.status == Business.Status.CLOSED:
        business.status = Business.Status.APPROVED
        business.refresh_expiry()
        business.save(update_fields=["status", "expires_at", "expiry_notified", "updated_at"])
        messages.success(request, tr(lang, "reopened", days=LISTING_DAYS))
    elif business.status == Business.Status.APPROVED and business.kind in kinds.EXPIRING:
        business.status = Business.Status.CLOSED
        business.save(update_fields=["status", "updated_at"])
        messages.success(request, tr(lang, f"closed_{business.kind}"))
    return redirect("web:cabinet")


# --- ответ владельца на отзыв ---------------------------------------------------------------


@require_POST
@login_required
def review_reply(request, pk, review_id):
    """Владелец отвечает на отзыв о своём объявлении; пустой ответ убирает прежний. Автору бот сообщит об ответе."""
    lang = request.site_lang
    review = get_object_or_404(Review, pk=review_id, business_id=pk, business__owner=request.tg_user, is_visible=True)
    raw = request.POST.get("reply", "")
    text = "\n".join(" ".join(line.split()) for line in raw.strip().splitlines())[:REPLY_MAX].strip()
    review.reply = text
    review.reply_at = timezone.now() if text else None
    review.reply_notified = not text
    # update(), а не save(): ответ не меняет «Изменён» у отзыва и не пересчитывает рейтинг
    Review.objects.filter(pk=review.pk).update(
        reply=review.reply, reply_at=review.reply_at, reply_notified=review.reply_notified
    )
    messages.success(request, tr(lang, "reply_saved" if text else "reply_removed"))
    return redirect(f"/b/{pk}/#review-{review.pk}")


REPLY_MAX = 1000


def _promo_info(business, asked):
    """Кнопки «Хочу знак „Проверено“» и «Хочу партнёрство» — у опубликованных заведений и услуг,
    у которых этого ещё нет. После нажатия вместо кнопки — пометка, что заявка отправлена."""
    Kind = PromoRequest.Kind
    offer = business.status == Business.Status.APPROVED and business.kind == kinds.BUSINESS
    return {
        "promo_verified": offer and not business.is_verified and Kind.VERIFIED not in asked,
        "promo_partner": offer and not business.partner_active() and Kind.PARTNER not in asked,
        "promo_waiting": bool(asked),
    }


def _expiry_info(business, lang):
    """Срок показа для кабинета: вакансии и жильё показываются 30 дней, потом их продлевает владелец."""
    kind = business.kind
    info = {"expiry": "", "expired": False, "can_renew": False}
    if business.status != Business.Status.APPROVED or business.expires_at is None:
        return info
    info["expired"] = business.is_expired()
    day = date_format(timezone.localtime(business.expires_at), "j E")
    info["can_renew"] = kind in kinds.EXPIRING
    if not info["expired"]:  # noqa: SIM108 — три исхода читаются лучше веткой, чем вложенным условным выражением
        key = "cabinet_expires"
    else:  # событие продлить нельзя — у него меняют дату
        key = "cabinet_expired" if info["can_renew"] else "cabinet_event_over"
    info["expiry"] = tr(lang, key, date=day)
    return info


def _initial(business):
    return {
        **(business.details or {}),
        "starts_at": timezone.localtime(business.starts_at) if business.starts_at else None,
        "name": business.name,
        **category_fields(business),  # раздел и отмеченные подразделы
        "city": business.city_id,
        "address": business.address,
        "phone": business.phone,
        "messengers": business.messengers,
        "telegram": business.telegram,
        "instagram": business.instagram,
        "website": business.website,
        "languages": business.languages,
        "hours": business.hours,
        "description": business.source_description(),
        "no_language_note": business.no_language_note,
        "latitude": business.latitude,
        "longitude": business.longitude,
        "location_ok": business.latitude is not None and business.longitude is not None,
    }


def _check_uploads(request, form, keep_photos, keep_videos):
    lang = request.site_lang
    photos = request.FILES.getlist("photos")
    videos = request.FILES.getlist("videos")
    for upload in photos:
        if not check_photo(upload):
            form.add_error(None, tr(lang, "f_bad_photo", name=upload.name))
    for upload in videos:
        if not check_video(upload):
            form.add_error(None, tr(lang, "f_bad_video", name=upload.name))
    if keep_photos + len(photos) > MAX_PHOTOS:
        form.add_error(None, tr(lang, "f_too_many_photos"))
    if keep_videos + len(videos) > MAX_VIDEOS:
        form.add_error(None, tr(lang, "f_too_many_videos"))
    return photos, videos


def available_kinds():
    """Типы анкет, для которых в каталоге есть хотя бы один включённый раздел."""
    found = set()
    for section in Category.objects.filter(is_active=True, parent__isnull=True).select_related("group"):
        if section.group_id is None or section.group.is_active:
            found.add(section.group.kind if section.group_id else kinds.BUSINESS)
    return [kind for kind in kinds.KINDS if kind in found]


def over_daily_limit(user):
    """Новых объявлений за сутки — не больше LISTINGS_PER_DAY (защита от спама). Админам можно сколько угодно."""
    if user.telegram_id in settings.TELEGRAM_ADMIN_IDS:
        return False
    since = timezone.now() - timedelta(days=1)
    return Business.objects.filter(owner=user, created_at__gte=since).count() >= settings.LISTINGS_PER_DAY


SENT_FORMS_KEY = "sent_forms"  # в сессии: номера уже принятых отправок анкеты
SENT_FORMS_KEPT = 8


REPEAT_SECONDS = 120


def _just_saved(user, data):
    """Точно такое же объявление (название, раздел, адрес) этот человек создал только что."""
    since = timezone.now() - timedelta(seconds=REPEAT_SECONDS)
    return Business.objects.filter(
        owner=user,
        name=data["name"],
        category_id=data["category"],
        address=data.get("address", ""),
        created_at__gte=since,
    ).exists()


# Замечания к этим полям — полные фразы («Найдите адрес на карте…», «Описание должно быть…»): подпись поля
# перед ними не нужна. У остальных подпись нужна: «Телефон: Обязательное поле».
SELF_EXPLAINED = {"location_ok", "consent", "description", "city_name", "address", "starts_at", "salary_to"}


def _form_errors(form):
    """Замечания к анкете списком для страницы: [{field, label, text}]; field пустой — замечание ко всей анкете."""
    rows = []
    for name, texts in form.errors.items():
        field = form.fields.get(name)
        labelled = field is not None and name not in SELF_EXPLAINED
        for text in texts:
            rows.append(
                {
                    "field": "" if name == "__all__" else name,
                    "label": str(field.label or "") if labelled else "",
                    "text": str(text),
                }
            )
    return rows


@login_required
def business_form(request, pk=None):
    lang = request.site_lang
    business = None
    if pk is not None:
        business = get_object_or_404(
            Business.objects.select_related("category__group", "category__parent__group"), pk=pk
        )
        if business.owner_id != request.tg_user.id:
            raise Http404
    # Лимит новых объявлений в сутки — сразу, а не после того, как человек заполнил всю анкету
    if business is None and request.method == "GET" and over_daily_limit(request.tg_user):
        messages.error(request, tr(lang, "limit_per_day", count=settings.LISTINGS_PER_DAY))
        return redirect("web:cabinet")
    # Тип анкеты: у существующего объявления он задан разделом, у нового — выбирается первым шагом (?kind=job)
    if business is not None:
        kind = business.kind
    else:
        kind = request.GET.get("kind", "")
        allowed = available_kinds()
        if kind not in allowed:
            if request.method == "POST" or len(allowed) <= 1:
                kind = allowed[0] if len(allowed) == 1 else kinds.BUSINESS
            else:
                return render(
                    request,
                    "web/kind_choose.html",
                    {
                        "kinds": [
                            {
                                "code": k,
                                "title": kinds.tx(lang, f"kind.{k}"),
                                "hint": kinds.tx(lang, f"kind.{k}.hint", days=LISTING_DAYS),
                            }
                            for k in allowed
                        ],
                    },
                )
    existing_photos = list(business.photos.all()) if business else []
    existing_videos = list(business.videos.all()) if business else []
    catalog_country = get_place(request).country
    options = {
        "lang": lang,
        "kind": kind,
        "require_consent": business is None,
        "keep_city": business.city_id if business else None,
        "keep_category": business.category_id if business else None,
        # новая анкета открывается со страной, которую человек смотрит в каталоге
        "default_country": catalog_country.code if catalog_country else "",
    }

    # Страница отправляет анкету сама (form.js) и ждёт короткий ответ: «готово, перейти туда-то» или список
    # замечаний. Так при обрыве связи отправку можно повторить, а введённое и выбранные файлы не пропадают.
    # Без JavaScript всё работает по-старому: обычная отправка формы и новая страница в ответ.
    wants_json = request.headers.get("X-Requested-With") == "XMLHttpRequest"
    done_url = reverse("web:cabinet")

    def finished(ok=True):
        return JsonResponse({"ok": ok, "redirect": done_url}) if wants_json else redirect(done_url)

    # Повтор той же отправки (ответ потерялся по дороге, страница послала анкету ещё раз) второй раз не сохраняем.
    submit_id = request.POST.get("submit_id", "")[:40] if request.method == "POST" else ""
    if submit_id and submit_id in request.session.get(SENT_FORMS_KEY, []):
        return finished()

    if request.method == "POST" and business is None and over_daily_limit(request.tg_user):
        messages.error(request, tr(lang, "limit_per_day", count=settings.LISTINGS_PER_DAY))
        return finished(ok=False)
    if request.method == "POST":
        form = BusinessForm(request.POST, **options)
        remove_photos = {int(x) for x in request.POST.getlist("remove_photo") if x.isdigit()}
        remove_videos = {int(x) for x in request.POST.getlist("remove_video") if x.isdigit()}
        keep_photos = len([p for p in existing_photos if p.pk not in remove_photos])
        keep_videos = len([v for v in existing_videos if v.pk not in remove_videos])
        photos, videos = _check_uploads(request, form, keep_photos, keep_videos)
        if form.is_valid():
            if business is None and _just_saved(request.tg_user, form.cleaned_data):
                return finished()  # двойное нажатие или повтор после обрыва: такая анкета только что сохранена
            saved = _save(request, form, business, photos, videos, remove_photos, remove_videos)
            waits = saved.status == Business.Status.PENDING  # ждёт проверки или уже на сайте
            key = (
                ("saved_new" if waits else "published_new")
                if business is None
                else ("saved_edit" if waits else "published_edit")
            )
            messages.success(request, tr(lang, key))
            if submit_id:
                request.session[SENT_FORMS_KEY] = (request.session.get(SENT_FORMS_KEY, []) + [submit_id])[
                    -SENT_FORMS_KEPT:
                ]
            return finished()
        if wants_json:
            return JsonResponse({"ok": False, "errors": _form_errors(form)})
    else:
        initial = _initial(business) if business else ({"languages": [lang]} if kind in kinds.WITH_LANGUAGES else {})
        form = BusinessForm(initial=initial, **options)

    return render(
        request,
        "web/business_form.html",
        {
            "form": form,
            "business": business,
            "kind": kind,
            "contacts_required": kind in kinds.CONTACT_REQUIRED,
            "title": tr(lang, "form_edit_title", name=business.name) if business else kinds.tx(lang, f"new.{kind}"),
            "photos": [{"id": p.pk, "url": photo_url(p)} for p in existing_photos],
            "videos": [{"id": v.pk, "url": video_url(v)} for v in existing_videos],
            # что написать на кнопке и под заголовком: объявление уйдёт на проверку или появится на сайте сразу
            "review_first": settings.PREMODERATION
            or (business is not None and business.status == Business.Status.REJECTED),
            # пределы для проверки файлов в браузере, до отправки
            "limits": {
                "photos": MAX_PHOTOS,
                "videos": MAX_VIDEOS,
                "photo_mb": PHOTO_MAX_BYTES // (1024 * 1024),
                "video_mb": VIDEO_MAX_BYTES // (1024 * 1024),
            },
        },
    )


# центр карты, пока адрес не найден: страна целиком


def address_variants(address):
    """Адрес и его упрощения: «Fáskerti út 195/61» → он сам, «Fáskerti út 195», «Fáskerti út».
    Карта знает не каждый дом, поэтому после точного адреса пробуем дом без дроби и улицу."""
    variants = [(address, "house")]
    simpler = re.sub(r"(\d+)\s*[/\\-]\s*[\w.]+\s*$", r"\1", address)  # 195/61, 12-14, 7/B → 195, 12, 7
    if simpler != address:
        variants.append((simpler, "house"))
    street = re.sub(r"[\s,]+\d[\w./\\-]*\.?\s*$", "", simpler).strip(" ,")
    if street and street != simpler and not street.isdigit():
        variants.append((street, "street"))
    return variants


@login_required
def geocode_view(request):
    """Ищет адрес на карте для анкеты. Ответ: {found, lat, lng, zoom}; found — "house" (нашёлся дом),
    "street" (только улица), "city" (только город — метку надо подвинуть) или "" (карта страны, точку ставит автор)."""
    city = City.objects.select_related("country").filter(pk=request.GET.get("city") or 0, is_active=True).first()
    address = " ".join(request.GET.get("address", "").split())[:255]
    if city is None or not address:
        return JsonResponse({"error": "bad request"}, status=400)
    if city.slug == services.OTHER_CITY_SLUG:
        city_name = services.clean_city_name(request.GET.get("city_name", ""))
    else:
        city_name = city.name_en or city.name_uk
    country_name = city.country.name_en or city.country.name_uk
    lat, lng, zoom = city.country.map_view()  # ничего не нашлось — карта страны
    found = ""
    if settings.GEOCODING_ENABLED:
        # сервис карт разрешает не больше запроса в секунду
        last = request.session.get("geocode_at", 0)
        if time.time() - last < 1:
            return JsonResponse({"error": "too fast"}, status=429)
        request.session["geocode_at"] = time.time()
        code = city.country.code
        # Сначала город (почти всегда находится и запоминается на сутки): даже если адрес не найдётся
        # или сервис перестанет отвечать, автор увидит карту своего города, а не всей страны.
        queries = [(f"{city_name}, {country_name}", "", 13)] if city_name else []
        queries += [
            (", ".join(filter(None, [text, city_name, country_name])), kind, 17 if kind == "house" else 16)
            for text, kind in address_variants(address)
        ]
        asked = False
        for query, kind, query_zoom in queries:
            if not _is_cached(query):
                if asked:
                    time.sleep(1)  # следующий запрос к сервису карт — не раньше чем через секунду
                asked = True
            try:
                point = _geocode_cached(query, code)
            except GeocoderUnavailable:
                break  # сервис не отвечает — не ждём остальных запросов
            if point:
                # "city" — нашёлся только город: метка встанет в его центр, автор её подвинет
                (lat, lng), zoom, found = point, query_zoom, kind or "city"
                if kind:
                    break  # нашли дом или улицу
    return JsonResponse({"found": found, "lat": lat, "lng": lng, "zoom": zoom})


@login_required
def pin_view(request):
    """Проверяет для анкеты, стоит ли метка в стране выбранного города. Ответ: {ok, country}; country —
    название страны объявления. Страну точки называет сервис карт, поэтому не чаще запроса в секунду."""
    city = City.objects.select_related("country").filter(pk=request.GET.get("city") or 0, is_active=True).first()
    try:
        lat, lng = float(request.GET.get("lat", "")), float(request.GET.get("lng", ""))
    except ValueError:
        return JsonResponse({"error": "bad request"}, status=400)
    if city is None or not (-90 <= lat <= 90 and -180 <= lng <= 180):
        return JsonResponse({"error": "bad request"}, status=400)
    if settings.PIN_COUNTRY_LOOKUP:
        last = request.session.get("pin_at", 0)
        if time.time() - last < 1:
            return JsonResponse({"error": "too fast"}, status=429)
        request.session["pin_at"] = time.time()
    ok, _code = pin_in_country(city.country, lat, lng)
    return JsonResponse({"ok": ok, "country": city.country.get_name(request.site_lang)})


class GeocoderUnavailable(Exception):
    pass


def _cache_key(query):
    return "geo:" + str(abs(hash(query.casefold())))


def _is_cached(query):
    return cache.get(_cache_key(query)) is not None


def _geocode_cached(query, country_code=""):
    """Точка, None (не найдено) или GeocoderUnavailable, если сервис карт не ответил."""
    key = _cache_key(query)
    cached = cache.get(key)
    if cached is not None:
        return cached or None
    try:
        point = geocode(query, country_code)
    except Exception as error:  # noqa: BLE001 — сеть, таймаут, лимит запросов, неожиданный ответ
        logger.warning("Сервис карт не ответил на запрос «%s»: %s", query, error)
        raise GeocoderUnavailable from error
    if not point:
        logger.info("Адрес не найден на карте: «%s»", query)
    # найденное помним сутки, ненайденное — 5 минут: автор мог исправить опечатку в адресе
    cache.set(key, point or False, 60 * 60 * 24 if point else 300)
    return point


def _save(request, form, business, photos, videos, remove_photos, remove_videos):
    lang = request.site_lang
    data = form.cleaned_data
    with transaction.atomic():
        if business is None:
            business = Business(owner=request.tg_user)
        business.set_name(data["name"])  # новое название — прежние переводы сбрасываются
        business.category_id = data["category"]
        city = City.objects.select_related("country").get(pk=data["city"])
        if data["city_name"]:  # выбран «Другой город» и вписано название
            city = services.find_or_create_city(city.country, data["city_name"])
        business.city = city
        business.country_id = city.country_id
        # точку автор подтвердил на карте сам, поэтому воркер её не пересчитывает (geocoded_address пустой)
        business.latitude, business.longitude = data["latitude"], data["longitude"]
        business.geocoded_address = ""
        for field in ("address", "phone", "telegram", "instagram", "website", "hours", "no_language_note"):
            setattr(business, field, data.get(field, ""))  # у части типов нет часов и заметки про язык
        business.languages = data.get("languages", [])
        business.messengers = data.get("messengers", [])
        # поля типа анкеты: зарплата, цена, комнаты…; дата события; срок показа считается при публикации
        business.details = form.details()
        business.starts_at = data.get("starts_at")
        if data["description"] != business.source_description():
            business.set_description(data["description"], lang)
        # На проверку или сразу на сайт (настройка PREMODERATION); карточку админам в бот отправит воркер
        business.submit()
        business.save()
        business.extra_categories.set(data.get("extra_categories", []))

        for photo in BusinessPhoto.objects.filter(business=business, pk__in=remove_photos):
            photo_tools.remove_files(photo)
            photo.delete()
        for video in BusinessVideo.objects.filter(business=business, pk__in=remove_videos):
            if video.video:
                video.video.delete(save=False)
            video.delete()
        order = business.photos.count()
        for i, upload in enumerate(photos):
            # уменьшаем до 1600 точек, делаем миниатюру для карточек и убираем EXIF (в нём бывает место съёмки)
            prepared = photo_tools.prepare(photo_tools.read_upload(upload))
            if prepared:
                main, thumb = prepared
                BusinessPhoto.objects.create(
                    business=business, image=main, thumb=thumb, optimized=True, order=order + i
                )
            else:  # без Pillow или битый файл — как раньше; без Pillow воркер уменьшит фото, когда она появится
                BusinessPhoto.objects.create(
                    business=business, image=renamed(upload), optimized=photo_tools.available(), order=order + i
                )
        order = business.videos.count()
        for i, upload in enumerate(videos):
            BusinessVideo.objects.create(business=business, video=renamed(upload), order=order + i)
    return business


@require_POST
@login_required
def business_renew(request, pk):
    """Продлевает показ вакансии или жилья ещё на 30 дней."""
    lang = request.site_lang
    business = get_object_or_404(
        Business.objects.select_related("category__group", "category__parent__group"), pk=pk, owner=request.tg_user
    )
    if business.status == Business.Status.APPROVED and business.kind in kinds.EXPIRING:
        business.refresh_expiry()
        business.save(update_fields=["expires_at", "expiry_notified", "updated_at"])
        messages.success(request, tr(lang, "renewed", days=LISTING_DAYS))
    return redirect("web:cabinet")


@require_POST
@login_required
def business_visibility(request, pk):
    lang = request.site_lang
    business = get_object_or_404(Business, pk=pk, owner=request.tg_user)
    if business.status == Business.Status.APPROVED:
        business.status = Business.Status.HIDDEN
        business.save(update_fields=["status", "updated_at"])
        messages.success(request, tr(lang, "visibility_hidden"))
    elif business.status == Business.Status.HIDDEN:
        business.status = Business.Status.APPROVED
        business.save(update_fields=["status", "updated_at"])
        messages.success(request, tr(lang, "visibility_shown"))
    return redirect("web:cabinet")
