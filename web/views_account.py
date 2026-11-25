"""Вход через Telegram, отзывы на сайте и кабинет предпринимателя."""
import logging
import re
import time

from django.conf import settings
from django.contrib import messages
from django.core.cache import cache
from django.db import transaction
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.formats import date_format
from django.views.decorators.clickjacking import xframe_options_exempt
from django.views.decorators.http import require_POST

from catalog import companion, kinds, services
from catalog.geo import geocode
from catalog.i18n import LANGS
from catalog.models import (
    LISTING_DAYS,
    Business,
    BusinessPhoto,
    BusinessVideo,
    Category,
    City,
    PromoRequest,
    SiteLogin,
    TelegramUser,
)

from . import telegram
from .auth import log_in, log_out, login_required, safe_next
from .forms import MAX_PHOTOS, MAX_VIDEOS, BusinessForm, check_photo, check_video, renamed
from .texts import tr
from .views import photo_url, video_url

logger = logging.getLogger(__name__)

LOGIN_SESSION = "login_token"
NEXT_SESSION = "login_next"


# --- вход ----------------------------------------------------------------------------

def login_view(request):
    next_url = safe_next(request, request.GET.get("next"))
    if next_url.startswith("/login"):
        next_url = "/"
    if request.tg_user:
        return redirect(next_url)
    if not telegram.bot_username():
        return render(request, "web/login.html", {"unavailable": True})
    login = SiteLogin.start()
    request.session[LOGIN_SESSION] = login.token
    request.session[NEXT_SESSION] = next_url
    return render(request, "web/login.html", {"bot_url": telegram.bot_link(f"login_{login.token}")})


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

APP_FRAME_POLICY = "frame-ancestors https://web.telegram.org https://*.telegram.org"


@xframe_options_exempt
def app_view(request):
    """Страница, которую открывает кнопка бота. Telegram передаёт ей подписанные данные человека,
    страница отправляет их на /app/login/ — и сайт открывается уже со входом.
    В веб-версии Telegram страница открывается во фрейме: там вход не делаем, а даём ссылку на сайт."""
    next_url = safe_next(request, request.GET.get("next"))
    if request.tg_user:
        return redirect(next_url)
    response = render(request, "web/app.html", {"next_url": next_url})
    response.headers["Content-Security-Policy"] = APP_FRAME_POLICY + "; base-uri 'self'; form-action 'self'; object-src 'none'"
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
    """Вошедший посетитель открыл контакты объявления (см. site.js). Через неделю бот спросит, как всё прошло."""
    if request.tg_user is not None:
        companion.record_contact_click(request.tg_user.id, pk)
    return HttpResponse(status=204)


@require_POST
@login_required
def complain(request, pk):
    """Жалоба на объявление или на отзыв к нему — уходит админам в бот."""
    lang = request.site_lang
    review_id = request.POST.get("review", "")
    complaint = companion.add_complaint(
        request.tg_user.id, pk, request.POST.get("reason", ""), request.POST.get("text", ""),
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


# --- отзывы --------------------------------------------------------------------------

@require_POST
@login_required
def review_submit(request, pk):
    lang = request.site_lang
    business = get_object_or_404(
        Business.objects.select_related("category__group", "category__parent__group"),
        pk=pk, status=Business.Status.APPROVED,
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

@login_required
def cabinet(request):
    lang = request.site_lang
    items = []
    asked = companion.open_promo_requests(request.tg_user.id)  # заявки на продвижение, на которые ещё не ответили
    for business in Business.objects.filter(owner=request.tg_user).select_related(
        "category__group", "category__parent__group", "city"
    ).prefetch_related(
        "photos"
    ).order_by("-created_at"):
        photos = list(business.photos.all())
        items.append({
            "b": business,
            "photo": photo_url(photos[0]) if photos else "",
            "status": tr(lang, f"status_{business.status}"),
            "category": business.category.get_name(lang),
            "city": business.city.get_name(lang),
            "views": tr(lang, "cabinet_views", count=business.views_count),
            **_expiry_info(business, lang),
            "reason": tr(lang, "cabinet_reason", reason=business.reject_reason)
            if business.status == Business.Status.REJECTED and business.reject_reason
            else "",
            **_promo_info(business, asked.get(business.id, set())),
        })
    user = request.tg_user
    name = user.first_name or (f"@{user.username}" if user.username else str(user.telegram_id))
    return render(request, "web/cabinet.html", {"items": items, "logged_in_as": tr(lang, "logged_in_as", name=name)})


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
    if not info["expired"]:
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
        "category": business.category_id,
        "city": business.city_id,
        "address": business.address,
        "phone": business.phone,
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


@login_required
def business_form(request, pk=None):
    lang = request.site_lang
    business = None
    if pk is not None:
        business = get_object_or_404(Business.objects.select_related("category__group", "category__parent__group"), pk=pk)
        if business.owner_id != request.tg_user.id:
            raise Http404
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
                return render(request, "web/kind_choose.html", {
                    "kinds": [
                        {
                            "code": k,
                            "title": kinds.tx(lang, f"kind.{k}"),
                            "hint": kinds.tx(lang, f"kind.{k}.hint", days=LISTING_DAYS),
                        }
                        for k in allowed
                    ],
                })
    existing_photos = list(business.photos.all()) if business else []
    existing_videos = list(business.videos.all()) if business else []
    options = {
        "lang": lang, "kind": kind, "require_consent": business is None,
        "keep_city": business.city_id if business else None,
    }

    if request.method == "POST":
        form = BusinessForm(request.POST, **options)
        remove_photos = {int(x) for x in request.POST.getlist("remove_photo") if x.isdigit()}
        remove_videos = {int(x) for x in request.POST.getlist("remove_video") if x.isdigit()}
        keep_photos = len([p for p in existing_photos if p.pk not in remove_photos])
        keep_videos = len([v for v in existing_videos if v.pk not in remove_videos])
        photos, videos = _check_uploads(request, form, keep_photos, keep_videos)
        if form.is_valid():
            _save(request, form, business, photos, videos, remove_photos, remove_videos)
            messages.success(request, tr(lang, "saved_new" if business is None else "saved_edit"))
            return redirect("web:cabinet")
    else:
        initial = _initial(business) if business else ({"languages": [lang]} if kind in kinds.WITH_LANGUAGES else {})
        form = BusinessForm(initial=initial, **options)

    return render(request, "web/business_form.html", {
        "form": form,
        "business": business,
        "kind": kind,
        "contacts_required": kind in kinds.CONTACT_REQUIRED,
        "title": tr(lang, "form_edit_title", name=business.name) if business else kinds.tx(lang, f"new.{kind}"),
        "photos": [{"id": p.pk, "url": photo_url(p)} for p in existing_photos],
        "videos": [{"id": v.pk, "url": video_url(v)} for v in existing_videos],
    })


# центр карты, пока адрес не найден: страна целиком
COUNTRY_CENTERS = {"HU": (47.16, 19.5, 7)}
DEFAULT_CENTER = (48.5, 19.0, 5)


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
    lat, lng, zoom = COUNTRY_CENTERS.get(city.country.code, DEFAULT_CENTER)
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
        queries += [(", ".join(filter(None, [text, city_name, country_name])), kind, 17 if kind == "house" else 16)
                    for text, kind in address_variants(address)]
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
        business.name = data["name"]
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
        # поля типа анкеты: зарплата, цена, комнаты…; дата события; срок показа считается при публикации
        business.details = form.details()
        business.starts_at = data.get("starts_at")
        if data["description"] != business.source_description():
            business.set_description(data["description"], lang)
        # Любая правка — снова на модерацию; заявку админам в бот отправит воркер
        business.status = Business.Status.PENDING
        business.admin_notified = False
        business.save()

        for photo in BusinessPhoto.objects.filter(business=business, pk__in=remove_photos):
            if photo.image:
                photo.image.delete(save=False)
            photo.delete()
        for video in BusinessVideo.objects.filter(business=business, pk__in=remove_videos):
            if video.video:
                video.video.delete(save=False)
            video.delete()
        order = business.photos.count()
        for i, upload in enumerate(photos):
            BusinessPhoto.objects.create(business=business, image=renamed(upload), order=order + i)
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
