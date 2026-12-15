"""Для поисковиков: адрес страницы без лишних параметров (canonical), её языковые версии (hreflang)
и разметка schema.org (JSON-LD): вакансии попадают в поиск работы Google, события — в поиск событий,
у заведений в выдаче видны звёзды рейтинга, у всех страниц — «хлебные крошки».

Языковые версии — тот же адрес с ?lang=uk / ?lang=ru / ?lang=en; без параметра страница показывается
на языке браузера (x-default)."""

import json
from urllib.parse import urlencode

from django.conf import settings
from django.utils import timezone

from catalog import kinds
from catalog.i18n import LANGS

# страницы, которые поисковикам не нужны: кабинет, вход, поиск, страница для Telegram
PRIVATE_PREFIXES = ("/my/", "/login/", "/logout/", "/app/", "/search/", "/saved/", "/tg/", "/go/")
# параметры, которые не меняют содержимое страницы по существу
PLAIN_PARAMS = {"lang", "page"}

EMPLOYMENT = {"full": "FULL_TIME", "part": "PART_TIME", "shift": "OTHER", "temp": "TEMPORARY"}
SALARY_UNIT = {"month": "MONTH", "hour": "HOUR"}


def site_base(request):
    """https://diasporain.com — из SITE_URL, если он задан, иначе из запроса."""
    if settings.SITE_URL.startswith("https://"):
        return settings.SITE_URL.rstrip("/")
    return f"{request.scheme}://{request.get_host()}"


def page_links(request):
    """canonical, языковые версии и noindex для шапки страницы."""
    base = site_base(request) + request.path
    page = request.GET.get("page", "")
    page = page if page.isdigit() and page != "1" else ""

    def url(lang=""):
        params = {}
        if lang:
            params["lang"] = lang
        if page:
            params["page"] = page
        return base + ("?" + urlencode(params) if params else "")

    explicit = request.GET.get("lang", "")
    canonical = url(explicit if explicit in LANGS else "")
    alternates = [{"lang": code, "url": url(code)} for code in LANGS] + [{"lang": "x-default", "url": url()}]
    extra = set(request.GET) - PLAIN_PARAMS
    noindex = request.path.startswith(PRIVATE_PREFIXES) or bool(extra)
    return {"canonical_url": canonical, "alternates": alternates, "auto_noindex": noindex}


def dump(*items):
    """JSON-LD для <script type="application/ld+json">: «<», «>» и «&» экранированы, чтобы текст объявления
    не мог закрыть тег."""
    items = [item for item in items if item]
    if not items:
        return ""
    data = items[0] if len(items) == 1 else {"@context": "https://schema.org", "@graph": [_bare(i) for i in items]}
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return text.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def _bare(item):
    return {k: v for k, v in item.items() if k != "@context"}


def breadcrumbs(request, crumbs, current=None):
    """crumbs: [{"url": "/g/jobs/", "label": "Вакансии"}, …]; current — название этой страницы."""
    base = site_base(request)
    items = [{"name": settings.PROJECT_NAME, "url": base + "/"}]
    items += [{"name": c["label"], "url": base + c["url"]} for c in crumbs]
    if current:
        items.append({"name": current, "url": base + request.path})
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i, "name": item["name"], "item": item["url"]}
            for i, item in enumerate(items, start=1)
        ],
    }


def _address(obj):
    address = {
        "@type": "PostalAddress",
        "addressLocality": obj.city.name_en or obj.city.name_uk,
        "addressCountry": obj.country.code,
    }
    if obj.address:
        address["streetAddress"] = obj.address
    return address


def _geo(obj):
    if obj.latitude is None or obj.longitude is None:
        return None
    return {"@type": "GeoCoordinates", "latitude": obj.latitude, "longitude": obj.longitude}


def _iso(moment):
    return timezone.localtime(moment).isoformat(timespec="minutes") if moment else None


def _clean(data):
    return {k: v for k, v in data.items() if v not in (None, "", [], {})}


def listing(request, obj, lang, description, images):
    """Разметка объявления по типу: вакансия, событие, заведение, туристическое место. У жилья — только крошки."""
    url = site_base(request) + request.path
    kind = obj.kind
    details = obj.details or {}
    images = [site_base(request) + i if i.startswith("/") else i for i in images]
    name = obj.get_name(lang)  # название — на языке страницы, как и описание
    if kind == kinds.JOB:
        return _job(obj, url, name, description, details)
    if kind == kinds.EVENT and obj.starts_at:
        return _event(obj, url, name, description, details, images)
    if kind == kinds.BUSINESS:
        return _business(obj, url, name, description, images)
    if kind == kinds.PLACE:
        return _clean(
            {
                "@context": "https://schema.org",
                "@type": "TouristAttraction",
                "name": name,
                "url": url,
                "description": description[:500],
                "image": images[:3],
                "address": _address(obj),
                "geo": _geo(obj),
                "isAccessibleForFree": True if details.get("is_free") else None,
            }
        )
    return None


def _job(obj, url, name, description, details):
    salary = None
    low, high = details.get("salary_from"), details.get("salary_to")
    if low or high:
        value = {"@type": "QuantitativeValue", "unitText": SALARY_UNIT.get(details.get("salary_period"), "MONTH")}
        if low and high and low != high:
            value.update(minValue=low, maxValue=high)
        else:
            value["value"] = low or high
        salary = {"@type": "MonetaryAmount", "currency": details.get("salary_currency", "HUF"), "value": value}
    return _clean(
        {
            "@context": "https://schema.org",
            "@type": "JobPosting",
            "title": name,
            "description": description or name,
            "datePosted": _iso(obj.approved_at),
            "validThrough": _iso(obj.expires_at),
            "employmentType": EMPLOYMENT.get(details.get("employment", "")),
            "hiringOrganization": {"@type": "Organization", "name": details.get("employer") or name},
            "jobLocation": {"@type": "Place", "address": _address(obj)},
            "baseSalary": salary,
            "directApply": False,
            "url": url,
        }
    )


def _event(obj, url, name, description, details, images):
    offers = None
    if details.get("is_free"):
        offers = {"@type": "Offer", "price": 0, "priceCurrency": obj.country.currency, "url": url}
    return _clean(
        {
            "@context": "https://schema.org",
            "@type": "Event",
            "name": name,
            "startDate": _iso(obj.starts_at),
            "eventStatus": "https://schema.org/EventScheduled",
            "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
            "location": _clean({"@type": "Place", "name": obj.address or obj.city.name_en, "address": _address(obj)}),
            "description": description[:1000],
            "image": images[:3],
            "isAccessibleForFree": True if details.get("is_free") else None,
            "offers": offers,
            "url": url,
        }
    )


def _business(obj, url, name, description, images):
    rating = None
    if obj.rating_count:
        rating = {
            "@type": "AggregateRating",
            "ratingValue": round(obj.rating_avg, 1),
            "reviewCount": obj.rating_count,
            "bestRating": 5,
            "worstRating": 1,
        }
    return _clean(
        {
            "@context": "https://schema.org",
            "@type": "LocalBusiness",
            "name": name,
            "url": url,
            "description": description[:500],
            "image": images[:3],
            "telephone": obj.phone,
            "address": _address(obj),
            "geo": _geo(obj),
            "aggregateRating": rating,
        }
    )


def site(request):
    """Главная: что это за сайт (для карточки сайта в поиске)."""
    base = site_base(request)
    return {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": settings.PROJECT_NAME,
        "url": base + "/",
        "inLanguage": list(LANGS),
    }
