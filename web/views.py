"""Публичный сайт-каталог. Заведения добавляются и оцениваются через бота;
сайт показывает каталог и ведёт в бота кнопками со ссылками t.me/<бот>?start=…"""
from django.conf import settings
from django.core.paginator import Paginator
from django.db.models import F
from django.http import Http404, HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect, render

from catalog import queries
from catalog.i18n import format_served_langs
from catalog.models import Ad, Business, BusinessPhoto, BusinessVideo, Category, City, Country

from . import telegram
from .texts import tr

PAGE_SIZE = 20
CITY_COOKIE = "site_city"
COUNTRY_COOKIE = "site_country"
YEAR = 60 * 60 * 24 * 365


# --- страна и город -----------------------------------------------------------------

def _country(request):
    countries = list(Country.objects.filter(is_active=True).order_by("order", "code"))
    if not countries:
        raise Http404("Каталог ещё не открыт")
    code = (request.GET.get("country") or request.COOKIES.get(COUNTRY_COOKIE) or "").upper()
    return next((c for c in countries if c.code == code), countries[0]), countries


def _city(request, country):
    """Город из ?city=slug (запоминается) или из cookie; «all» — все города."""
    slug = request.GET.get("city")
    if slug is None:
        slug = request.COOKIES.get(CITY_COOKIE, "")
    if not slug or slug == "all":
        return None
    return City.objects.filter(country=country, slug=slug, is_active=True).first()


def _remember(request, response, country, city):
    if "country" in request.GET:
        response.set_cookie(COUNTRY_COOKIE, country.code, max_age=YEAR, samesite="Lax")
    if "city" in request.GET:
        response.set_cookie(CITY_COOKIE, city.slug if city else "all", max_age=YEAR, samesite="Lax")
    return response


def _base(request):
    lang = request.site_lang
    country, countries = _country(request)
    city = _city(request, country)
    cities = [
        {"slug": c.slug, "name": c.get_name(lang), "active": city is not None and c.id == city.id}
        for c in country.cities.filter(is_active=True).order_by("order", "name_uk")
    ]
    return {
        "lang": lang,
        "country": country,
        "country_name": country.get_name(lang),
        "countries": [{"code": c.code, "name": c.get_name(lang), "active": c.id == country.id} for c in countries],
        "city": city,
        "city_name": city.get_name(lang) if city else "",
        "cities": cities,
    }


def _published(ctx):
    qs = queries.published().filter(country=ctx["country"])
    if ctx["city"]:
        qs = qs.filter(city=ctx["city"])
    return qs.select_related("category", "city").prefetch_related("photos")


# --- представление заведений для шаблонов --------------------------------------------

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
        "description": description[:160] + ("…" if len(description) > 160 else ""),
        "photo": telegram.media_url(photos[0].file_id, "photo") if photos else "",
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


def _paginate(request, qs):
    page = Paginator(qs.order_by("-priority", "-rating_avg", "name"), PAGE_SIZE).get_page(request.GET.get("page"))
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
    sections = []
    for section in queries.sections():
        count = queries.in_category(qs, section.id).count()
        sections.append({"slug": section.slug, "label": section.get_name(lang), "emoji": section.emoji, "count": count})
    ctx.update(
        sections=sections,
        partners=[_item(b, lang) for b in qs.filter(priority=2).order_by("-rating_avg", "name")[:6]],
        newest=[_item(b, lang) for b in qs.order_by("-approved_at")[:8]],
        ad=_ad(ctx),
        total=qs.count(),
    )
    return _remember(request, render(request, "web/home.html", ctx), ctx["country"], ctx["city"])


def category(request, slug):
    ctx = _base(request)
    lang = ctx["lang"]
    cat = get_object_or_404(Category.objects.select_related("parent"), slug=slug, is_active=True)
    section = cat.parent or cat
    qs = queries.in_category(_published(ctx), cat.id)
    page, page_base = _paginate(request, qs)
    ctx.update(
        title=cat.get_name(lang),
        emoji=section.emoji,
        section={"slug": section.slug, "label": section.get_name(lang), "active": cat.id == section.id},
        children=[
            {"slug": c.slug, "label": c.get_name(lang), "active": c.id == cat.id}
            for c in section.children.filter(is_active=True).order_by("order", "name_uk")
        ],
        items=[_item(b, lang) for b in page.object_list],
        page=page,
        page_base=page_base,
        found=tr(lang, "found", count=page.paginator.count),
        ad=_ad(ctx, cat.id),
    )
    return _remember(request, render(request, "web/list.html", ctx), ctx["country"], ctx["city"])


def search(request):
    ctx = _base(request)
    lang = ctx["lang"]
    query = " ".join(request.GET.get("q", "").split())[:64]
    if len(query) < 2:
        return redirect("web:home")
    qs = queries.text_search(_published(ctx), query)
    page, page_base = _paginate(request, qs)
    ctx.update(
        title=tr(lang, "search_title", query=query),
        query=query,
        items=[_item(b, lang) for b in page.object_list],
        page=page,
        page_base=page_base,
        found=tr(lang, "found", count=page.paginator.count),
        ad=_ad(ctx),
    )
    return _remember(request, render(request, "web/list.html", ctx), ctx["country"], ctx["city"])


def business(request, pk):
    lang = request.site_lang
    obj = get_object_or_404(
        queries.published().select_related("category", "category__parent", "city", "country").prefetch_related(
            "photos", "videos"
        ),
        pk=pk,
    )
    Business.objects.filter(pk=pk).update(views_count=F("views_count") + 1)
    reviews = [
        {"stars": _stars(r.rating), "author": r.author_name(), "text": r.text, "date": r.created_at}
        for r in obj.reviews.filter(is_visible=True).select_related("author")[:30]
    ]
    section = obj.category.parent or obj.category
    ctx = {
        "b": obj,
        "item": _item(obj, lang),
        "description": obj.get_description(lang),
        "photos": [telegram.media_url(p.file_id, "photo") for p in obj.photos.all()],
        "videos": [telegram.media_url(v.file_id, "video") for v in obj.videos.all()],
        "section": {"slug": section.slug, "label": section.get_name(lang)},
        "category_slug": obj.category.slug,
        "maps_url": obj.maps_url(),
        "telegram_url": f"https://t.me/{obj.telegram}" if obj.telegram else "",
        "instagram_url": f"https://instagram.com/{obj.instagram}" if obj.instagram else "",
        "phone_href": "tel:" + "".join(ch for ch in obj.phone if ch.isdigit() or ch == "+") if obj.phone else "",
        "reviews": reviews,
        "review_url": telegram.bot_link(f"review_{obj.id}"),
        "open_in_bot_url": telegram.bot_link(f"biz_{obj.id}"),
        "reviews_count": tr(lang, "reviews_count", count=obj.rating_count),
    }
    return render(request, "web/business.html", ctx)


def tg_file(request, kind, file_id):
    """Скачивает фото/видео заведения из Telegram (один раз) и перенаправляет на файл."""
    model = {"photo": BusinessPhoto, "video": BusinessVideo}.get(kind)
    if model is None or not model.objects.filter(file_id=file_id, business__status=Business.Status.APPROVED).exists():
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
    return HttpResponseRedirect(ad.url or "/")


def not_found(request, exception=None):
    return render(request, "web/404.html", status=404)
