"""Публичный сайт-каталог: списки, страница объявления, карта. Объявления добавляются в кабинете (views_account.py).
В режиме BOT_MODE=full у объявления есть ещё кнопка «Открыть в Telegram»."""
from urllib.parse import urlencode

from django.conf import settings
from django.core.paginator import Paginator
from django.db.models import F, Q
from django.http import Http404, HttpResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from catalog import companion, kinds, queries
from catalog.i18n import SERVED_LANG_LABELS, SERVED_LANGS, format_served_langs
from catalog.models import Ad, Business, BusinessPhoto, BusinessVideo, Category, CategoryGroup, Review

from . import telegram
from .location import get_place
from .texts import tr

PAGE_SIZE = 20
COMPLAIN_REASONS = ("spam", "wrong", "closed", "offensive", "other")  # порядок в форме жалобы
PARTNERS_ROW = 30  # столько партнёров в ряду на главной


# --- страна и город (см. web/location.py) ---------------------------------------------

def _base(request):
    """Общий контекст страниц, которые показывают заведения выбранного места."""
    place = get_place(request)
    if place.country is None:
        raise Http404("Каталог ещё не открыт")
    return {
        "lang": request.site_lang,
        "country": place.country,
        "country_name": place.country_name,
        "city": place.city,
        "city_name": place.city_name,
        # выбор места в шапке меняет город на этой же странице, сохраняя поиск и фильтры
        "loc_here": True,
    }


def _published(ctx):
    qs = queries.published().filter(country=ctx["country"])
    if ctx["city"]:
        qs = qs.filter(city=ctx["city"])
    # надраздел категории нужен, чтобы знать тип объявления (вакансия, событие…) без лишних запросов
    return qs.select_related(
        "category", "category__group", "category__parent", "category__parent__group", "city"
    ).prefetch_related("photos")


# --- представление заведений для шаблонов --------------------------------------------

def photo_url(photo):
    if photo.image:
        return photo.image.url
    return telegram.media_url(photo.file_id, "photo") if photo.file_id else ""


def video_url(video):
    if video.video:
        return video.video.url
    return telegram.media_url(video.file_id, "video") if video.file_id else ""


def _stars(rating):
    full = max(0, min(5, round(rating)))
    return "★" * full + "☆" * (5 - full)


def _item(business, lang):
    photos = list(business.photos.all())
    description = business.get_description(lang)
    return {
        "id": business.id,
        "url": f"/b/{business.id}/",
        "name": business.name,
        "category": business.category.get_name(lang),
        "city": business.city.get_name(lang),
        # главное про вакансию, событие, жильё или место: зарплата, дата, цена
        "fact": kinds.card_fact(business, business.kind, lang),
        "description": description[:160] + ("…" if len(description) > 160 else ""),
        "photo": photo_url(photos[0]) if photos else "",
        "is_partner": business.partner_active(),
        "partner_offer": business.partner_offer,
        "is_verified": business.is_verified,
        "rating_avg": f"{business.rating_avg:.1f}",
        "rating_count": business.rating_count,
        "stars": _stars(business.rating_avg),
        "languages": format_served_langs(business.languages),
    }


def _ad(ctx, category_id=None):
    ad = Ad.pick(Ad.Placement.SITE, ctx["country"].id, category_id)
    if not ad:
        return None
    return {
        "title": ad.title,
        "text": ad.text,
        "url": f"/go/ad/{ad.id}/" if ad.url else "",
        "image": ad.image.url if ad.image else "",
    }


def _filters(request, qs):
    """Фильтры списка: ?speaks=ru — язык обслуживания, ?verified=1, ?rating=4."""
    speaks = request.GET.get("speaks", "")
    verified = request.GET.get("verified") == "1"
    good = request.GET.get("rating") == "4"
    if speaks in SERVED_LANGS:
        # языки хранятся списком в JSON — ищем код в кавычках, это работает и в SQLite, и в PostgreSQL
        qs = qs.filter(languages__icontains=f'"{speaks}"')
    else:
        speaks = ""
    if verified:
        qs = qs.filter(is_verified=True)
    if good:
        qs = qs.filter(rating_avg__gte=4)
    reset_params = {k: v for k, v in request.GET.items() if k in {"q"}}
    return qs, {
        "speaks": speaks,
        "verified": verified,
        "rating": good,
        "active": bool(speaks or verified or good),
        "speaks_options": [{"code": c, "label": SERVED_LANG_LABELS[c], "selected": c == speaks} for c in SERVED_LANGS],
        "reset_url": "?" + urlencode(reset_params) if reset_params else "?",
    }


# Порядок в списке: заведения — партнёры и проверенные выше, дальше по рейтингу; вакансии и жильё — так же,
# но дальше свежие первыми; события — просто по дате, ближайшие первыми (без даты — в конце).
ORDER = {
    kinds.EVENT: [F("starts_at").asc(nulls_last=True), "-priority", "name", "id"],
    kinds.JOB: ["-priority", "-approved_at", "-id"],
    kinds.HOUSING: ["-priority", "-approved_at", "-id"],
}
DEFAULT_ORDER = ["-priority", "-rating_avg", "name", "id"]


def _paginate(request, qs, kind=kinds.BUSINESS):
    page = Paginator(qs.order_by(*ORDER.get(kind, DEFAULT_ORDER)), PAGE_SIZE).get_page(request.GET.get("page"))
    params = request.GET.copy()
    params.pop("page", None)
    params.pop("lang", None)
    base = ("?" + params.urlencode() + "&") if params else "?"
    return page, base


# --- страницы ---------------------------------------------------------------------------

def home(request):
    ctx = _base(request)
    lang = ctx["lang"]
    qs = _published(ctx)
    # партнёры — отдельным рядом, который листается вбок; остальные — по 20 на страницу, сначала новые
    page = Paginator(qs.exclude(priority=2).order_by("-approved_at", "-id"), PAGE_SIZE).get_page(request.GET.get("page"))
    ctx.update(
        partners=[_item(b, lang) for b in qs.filter(priority=2).order_by("-rating_avg", "name")[:PARTNERS_ROW]],
        newest=[_item(b, lang) for b in page.object_list],
        page=page,
        ad=_ad(ctx),
        total=qs.count(),
    )
    return render(request, "web/home.html", ctx)


def _crumbs(lang, group=None, section=None):
    crumbs = []
    if group is not None:
        crumbs.append({"url": f"/g/{group.slug}/", "label": group.get_name(lang)})
    if section is not None:
        crumbs.append({"url": f"/c/{section.slug}/", "label": section.get_name(lang)})
    return crumbs


def _list_page(request, ctx, qs, ad_category_id=None, kind=kinds.BUSINESS, **extra):
    """Общая часть страниц со списком заведений: фильтры, страницы, реклама."""
    lang = ctx["lang"]
    qs, filters = _filters(request, qs)
    # у вакансий, жилья и мест нет «языков обслуживания», у вакансий и жилья — отзывов
    filters["show_speaks"] = kind in kinds.WITH_SPEAKS_FILTER
    filters["show_rating"] = kind in kinds.WITH_REVIEWS
    page, page_base = _paginate(request, qs, kind)
    ctx.update(
        items=[_item(b, lang) for b in page.object_list],
        page=page,
        page_base=page_base,
        found=tr(lang, "found", count=page.paginator.count),
        ad=_ad(ctx, ad_category_id),
        filters=filters,
        **extra,
    )
    return render(request, "web/list.html", ctx)


def _companion_link(payload):
    """Ссылка, по которой бот-помощник оформляет подписку или напоминание. Полный бот (BOT_MODE=full)
    таких ссылок не понимает — там кнопок нет."""
    return telegram.bot_link(payload) if settings.BOT_MODE != "full" else ""


def _subscribe_url(ctx, target, target_id):
    """Кнопка «Подписаться»: ссылка открывает бота, и он оформляет подписку на раздел в выбранном городе."""
    payload = companion.subscribe_payload(target, target_id, ctx["city"].id if ctx["city"] else 0, ctx["country"].code)
    return _companion_link(payload)


def group(request, slug):
    """Надраздел: все заведения его разделов, разделы — чипами."""
    ctx = _base(request)
    lang = ctx["lang"]
    grp = get_object_or_404(CategoryGroup, slug=slug, is_active=True)
    sections = list(grp.sections.filter(is_active=True, parent__isnull=True).order_by("order", "name_uk"))
    chips = [{"url": f"/g/{grp.slug}/", "label": tr(lang, "all_in_section"), "active": True}]
    chips += [{"url": f"/c/{x.slug}/", "label": x.get_name(lang), "active": False} for x in sections]
    return _list_page(
        request,
        ctx,
        queries.in_group(_published(ctx), grp.id),
        title=grp.get_name(lang),
        crumbs=_crumbs(lang, grp),
        chips=chips if sections else [],
        cat_group=grp.slug,
        cat_group_page=True,
        kind=grp.kind,
        subscribe_url=_subscribe_url(ctx, "g", grp.id),
    )


def category(request, slug):
    ctx = _base(request)
    lang = ctx["lang"]
    cat = get_object_or_404(Category.objects.select_related("parent", "parent__group", "group"), slug=slug, is_active=True)
    section = cat.parent or cat
    children = list(section.children.filter(is_active=True).order_by("order", "name_uk"))
    chips = [{"url": f"/c/{section.slug}/", "label": tr(lang, "all_in_section"), "active": cat.id == section.id}]
    chips += [{"url": f"/c/{c.slug}/", "label": c.get_name(lang), "active": c.id == cat.id} for c in children]
    return _list_page(
        request,
        ctx,
        queries.in_category(_published(ctx), cat.id),
        ad_category_id=cat.id,
        title=cat.get_name(lang),
        crumbs=_crumbs(lang, section.group, section),
        chips=chips if children else [],
        cat_current=cat.slug,
        cat_group=section.group.slug if section.group else "",
        kind=section.group.kind if section.group else kinds.BUSINESS,
        subscribe_url=_subscribe_url(ctx, "c", cat.id),
    )


def search(request):
    ctx = _base(request)
    lang = ctx["lang"]
    query = " ".join(request.GET.get("q", "").split())[:64]
    if len(query) < 2:
        return redirect("web:home")
    return _list_page(
        request,
        ctx,
        queries.text_search(_published(ctx), query),
        title=tr(lang, "search_title", query=query),
        query=query,
    )


def business(request, pk):
    lang = request.site_lang
    obj = get_object_or_404(
        queries.published().select_related(
            "category", "category__parent", "category__group", "category__parent__group", "city", "country"
        ).prefetch_related(
            "photos", "videos"
        ),
        pk=pk,
    )
    Business.objects.filter(pk=pk).update(views_count=F("views_count") + 1)
    user = request.tg_user
    reviews = [
        {
            "id": r.id, "stars": _stars(r.rating), "author": r.author_name(), "text": r.text, "date": r.created_at,
            "mine": user is not None and r.author_id == user.id,  # на свой отзыв не жалуются
        }
        for r in obj.reviews.filter(is_visible=True).select_related("author")[:30]
    ]
    my_review = Review.objects.filter(business=obj, author=user).first() if user else None
    section = obj.category.parent or obj.category
    kind = obj.kind
    is_owner = user is not None and obj.owner_id == user.id
    # «Напомнить» — у события с точной датой, до которого больше суток (за сутки бот и напоминает)
    remind = kind == kinds.EVENT and obj.starts_at and obj.starts_at - timezone.now() > companion.REMIND_BEFORE
    hours_key = f"hours_label.{kind}"
    ctx = {
        "b": obj,
        "kind": kind,
        # поля анкеты по типу: зарплата и условия, дата и вход, цена и комнаты, как добраться
        "rows": kinds.detail_rows(obj, kind, lang),
        "show_reviews": kind in kinds.WITH_REVIEWS,
        # у события без точной даты расписание уже показано в строке «Когда»
        "hours_text": "" if kind == kinds.EVENT and not obj.starts_at else obj.hours,
        "hours_label": kinds.tx(lang, hours_key) if hours_key in kinds.TEXTS else tr(lang, "hours"),
        "item": _item(obj, lang),
        "description": obj.get_description(lang),
        "photos": [url for url in (photo_url(p) for p in obj.photos.all()) if url],
        "videos": [url for url in (video_url(v) for v in obj.videos.all()) if url],
        "crumbs": _crumbs(lang, section.group, section),
        "category_slug": obj.category.slug if obj.category_id != section.id else "",
        "cat_current": obj.category.slug,
        "cat_group": section.group.slug if section.group else "",
        "maps_url": obj.maps_url(),
        "website_url": obj.website if obj.website.lower().startswith(("http://", "https://")) else "",
        "telegram_url": f"https://t.me/{obj.telegram}" if obj.telegram else "",
        "instagram_url": f"https://instagram.com/{obj.instagram}" if obj.instagram else "",
        "phone_href": "tel:" + "".join(ch for ch in obj.phone if ch.isdigit() or ch == "+") if obj.phone else "",
        "reviews": reviews,
        # в боте карточку можно открыть, только когда он работает полностью (BOT_MODE=full)
        "open_in_bot_url": telegram.bot_link(f"biz_{obj.id}") if settings.BOT_MODE == "full" else "",
        "reviews_count": tr(lang, "reviews_count", count=obj.rating_count),
        "is_owner": is_owner,
        "my_review": my_review,
        "login_url": "/login/?" + urlencode({"next": f"/b/{obj.id}/#reviews"}),
        "remind_url": _companion_link(f"rem_{obj.id}") if remind else "",
        # вошедший посетитель открыл контакты — через неделю бот спросит, как всё прошло (см. site.js)
        "contact_ping": user is not None and not is_owner and my_review is None and kind in kinds.WITH_REVIEWS,
        "complain_reasons": [(code, tr(lang, f"complain_{code}")) for code in COMPLAIN_REASONS],
        "complain_login_url": "/login/?" + urlencode({"next": f"/b/{obj.id}/"}),
        "point": {"lat": obj.latitude, "lng": obj.longitude, "name": obj.name}
        if obj.latitude is not None and obj.longitude is not None
        else None,
    }
    return render(request, "web/business.html", ctx)


def tg_file(request, kind, file_id):
    """Скачивает фото/видео заведения из Telegram (один раз) и перенаправляет на файл."""
    model = {"photo": BusinessPhoto, "video": BusinessVideo}.get(kind)
    if model is None:
        raise Http404
    # опубликованные видят все; свои заведения (на модерации, скрытые) — только владелец в кабинете
    allowed = Q(business__status=Business.Status.APPROVED)
    if request.tg_user:
        allowed |= Q(business__owner=request.tg_user)
    if not model.objects.filter(allowed, file_id=file_id).exists():
        raise Http404
    name = telegram.fetch(file_id, kind)
    if not name:
        raise Http404
    response = HttpResponseRedirect(settings.MEDIA_URL + name)
    response["Cache-Control"] = "public, max-age=86400"
    return response


def ad_click(request, pk):
    ad = get_object_or_404(Ad, pk=pk, is_active=True)
    Ad.objects.filter(pk=pk).update(clicks=F("clicks") + 1)
    # ссылку рекламы задаёт админ; переходим только по http(s)
    target = ad.url if ad.url.lower().startswith(("http://", "https://")) else "/"
    return HttpResponseRedirect(target)


def not_found(request, exception=None):
    return render(request, "web/404.html", status=404)


# --- карта и страницы -------------------------------------------------------------------

def map_view(request):
    ctx = _base(request)
    lang = ctx["lang"]
    qs = _published(ctx).filter(latitude__isnull=False, longitude__isnull=False)
    # фильтр: надраздел /map/?g=venues, раздел /map/?c=food, подкатегория /map/?c=restaurants
    slug = request.GET.get("c", "")
    cat = (
        Category.objects.select_related("parent__group", "group").filter(slug=slug, is_active=True).first()
        if slug else None
    )
    group_slug = request.GET.get("g", "")
    grp = CategoryGroup.objects.filter(slug=group_slug, is_active=True).first() if group_slug and not cat else None
    if cat:
        qs = queries.in_category(qs, cat.id)
    elif grp:
        qs = queries.in_group(qs, grp.id)
    cat_group = (cat.parent or cat).group if cat else grp
    points = [
        {
            "lat": b.latitude,
            "lng": b.longitude,
            "name": b.name,
            "url": f"/b/{b.id}/",
            "category": b.category.get_name(lang),
            "partner": b.partner_active(),
            "verified": b.is_verified,
            "rating": f"{b.rating_avg:.1f}" if b.rating_count else "",
        }
        for b in qs.order_by("-priority", "name")[:1000]
    ]
    ctx.update(
        points=points,
        map_cat=cat.slug if cat else "",
        map_group=cat_group.slug if cat_group else "",
        map_group_page=grp is not None,
        map_label=(cat or grp).get_name(lang) if (cat or grp) else "",
    )
    return render(request, "web/map.html", ctx)


def page(request, name):
    templates = {"about": "web/about.html", "for-business": "web/for_business.html", "privacy": "web/privacy.html"}
    if name not in templates:
        raise Http404
    return render(
        request,
        templates[name],
        {
            "country_name": get_place(request).country_name,
            "operator": settings.OPERATOR_NAME,
            "contact": settings.SUPPORT_CONTACT,
        },
    )


# --- для поисковиков --------------------------------------------------------------------

def robots_txt(request):
    lines = ["User-agent: *", "Disallow: /my/", "Disallow: /login/", "Disallow: /go/", "Disallow: /search/", "Disallow: /tg/", "Disallow: /app/"]
    if settings.SITE_URL.startswith("https://"):
        lines.append(f"Sitemap: {settings.SITE_URL.rstrip('/')}/sitemap.xml")
    return HttpResponse("\n".join(lines) + "\n", content_type="text/plain; charset=utf-8")


def sitemap_xml(request):
    """Главная, страницы, надразделы, разделы и опубликованные заведения (до 5000 самых свежих)."""
    base = settings.SITE_URL.rstrip("/") if settings.SITE_URL else request.build_absolute_uri("/").rstrip("/")
    paths = ["/", "/map/", "/about/", "/for-business/"]
    paths += [f"/g/{slug}/" for slug in CategoryGroup.objects.filter(is_active=True).values_list("slug", flat=True)]
    paths += [f"/c/{slug}/" for slug in Category.objects.filter(is_active=True).values_list("slug", flat=True)]
    paths += [f"/b/{pk}/" for pk in queries.published().order_by("-approved_at").values_list("id", flat=True)[:5000]]
    body = "".join(f"<url><loc>{base}{path}</loc></url>" for path in paths)
    xml = f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{body}</urlset>'
    return HttpResponse(xml, content_type="application/xml; charset=utf-8")
