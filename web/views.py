"""Публичный сайт-каталог: списки, страница объявления, карта. Объявления добавляются в кабинете (views_account.py).
В режиме BOT_MODE=full у объявления есть ещё кнопка «Открыть в Telegram»."""

from urllib.parse import urlencode, urlparse

from django.conf import settings
from django.core.cache import cache
from django.core.paginator import Paginator
from django.db.models import Count, F, Q
from django.http import FileResponse, Http404, HttpResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from catalog import companion, kinds, queries
from catalog.i18n import LANGS, format_served_langs
from catalog.models import (
    Ad,
    Business,
    BusinessPhoto,
    BusinessVideo,
    Category,
    CategoryGroup,
    City,
    Country,
    DailyStat,
    Review,
    SavedListing,
    SearchMiss,
)

from . import listing_filters as lf
from . import og, seo, telegram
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


def thumb_url(photo):
    """Миниатюра для карточки в списке; если её нет (фото из Telegram или ещё не уменьшено) — само фото."""
    if photo.thumb:
        return photo.thumb.url
    return photo_url(photo)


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
        "name": business.get_name(lang),
        "category": business.category.get_name(lang),
        "city": business.city.get_name(lang),
        # главное про вакансию, событие, жильё или место: зарплата, дата, цена
        "fact": kinds.card_fact(business, business.kind, lang),
        "description": description[:160] + ("…" if len(description) > 160 else ""),
        "photo": thumb_url(photos[0]) if photos else "",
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


DEFAULT_ORDER = lf.ORDER_RATING
LIST_RELATED = ("category", "category__group", "category__parent", "category__parent__group", "city")
HOME_ROW = 12  # объявлений в ряду на главной


def _of_kinds(qs, kind_list):
    """Объявления этих типов (тип задаёт надраздел категории или её раздела)."""
    return qs.filter(Q(category__group__kind__in=kind_list) | Q(category__parent__group__kind__in=kind_list))


def _group_url(kind, city_part):
    group_obj = CategoryGroup.objects.filter(kind=kind, is_active=True).order_by("order").first()
    return f"/g/{group_obj.slug}/{city_part}" if group_obj else ""


# --- страницы ---------------------------------------------------------------------------


HOME_STATS_SECONDS = 5 * 60
SIMILAR_ON_PAGE = 4  # похожих объявлений под страницей объявления


def _phone_href(phone):
    return "tel:" + "".join(ch for ch in phone if ch.isdigit() or ch == "+") if phone else ""


def _contact_bar(obj, lang):
    """Панель внизу экрана телефона на странице объявления: то, чем связываются в одно нажатие, —
    звонок, Telegram, WhatsApp, Viber. Остальные контакты остаются в блоке «Контакты»."""
    items = []
    if obj.phone:
        items.append({"label": tr(lang, "call"), "url": _phone_href(obj.phone), "web": False})
    if obj.telegram:
        items.append({"label": "Telegram", "url": f"https://t.me/{obj.telegram}", "web": True})
    items += [{"label": m["label"], "url": m["url"], "web": m["web"]} for m in obj.messenger_links()]
    return items


def home_stats(country):
    """Числа под заголовком главной: сколько в стране объявлений, городов и разделов с объявлениями.
    Считаются одним запросом и хранятся пять минут: главную открывают чаще, чем меняется каталог."""
    key = f"home_stats:{country.id}"
    stats = cache.get(key)
    if stats is None:
        rows = queries.published().filter(country=country).values_list("city_id", "category__parent_id", "category_id")
        rows = list(rows)
        stats = {
            "listings": len(rows),
            "cities": len({city for city, _section, _category in rows}),
            # у подраздела раздел — его родитель, у объявления прямо в разделе — сама категория
            "sections": len({section or category for _city, section, category in rows}),
        }
        cache.set(key, stats, HOME_STATS_SECONDS)
    return stats


def home(request):
    ctx = _base(request)
    lang = ctx["lang"]
    qs = _published(ctx)
    city_part = get_place(request).city_part
    # ряд ближайших событий листается вбок. Вакансий, жилья и мест на главной нет (решение от 26.11.2026):
    # главная — для партнёров, заведений, рекламы, позже новостей; остальное — в своих надразделах.
    rows = []
    for title, kind, objects in (
        (
            "home_events",
            kinds.EVENT,
            _of_kinds(qs, [kinds.EVENT]).filter(starts_at__gte=timezone.now()).order_by("starts_at", "id")[:HOME_ROW],
        ),
    ):
        items = [_item(b, lang) for b in objects]
        if items:
            rows.append({"title": tr(lang, title), "items": items, "url": _group_url(kind, city_part)})
    # Ниже — только заведения, мастера, услуги и перевозки (решение от 26.11.2026): туристических мест на
    # главной нет, они в своём надразделе. Партнёры — первым рядом, дальше «Проверено», потом новые.
    businesses = _of_kinds(qs, [kinds.BUSINESS])
    page = Paginator(businesses.exclude(priority=2).order_by(*lf.ORDER_NEW), PAGE_SIZE).get_page(
        request.GET.get("page")
    )
    ctx.update(
        partners=[_item(b, lang) for b in businesses.filter(priority=2).order_by("-rating_avg", "name")[:PARTNERS_ROW]],
        rows=rows,
        newest=[_item(b, lang) for b in page.object_list],
        newest_title=tr(lang, "new_title_rest"),
        page=page,
        ad=_ad(ctx),
        total=qs.count(),
        stats=home_stats(ctx["country"]),
        ld_json=seo.dump(seo.site(request)),
    )
    return render(request, "web/home.html", ctx)


def _crumbs(lang, group=None, section=None, city_part=""):
    crumbs = []
    if group is not None:
        crumbs.append({"url": f"/g/{group.slug}/{city_part}", "label": group.get_name(lang)})
    if section is not None:
        crumbs.append({"url": f"/c/{section.slug}/{city_part}", "label": section.get_name(lang)})
    return crumbs


def _place_from_path(request, base, city_slug):
    """Город раздела берётся из адреса: /c/hairdressers/budapest/. Старые ссылки ?city=… и город, запомненный
    в cookie, ведут на такой адрес. Возвращает перенаправление или None — показывать страницу."""
    place = get_place(request)
    if place.country is None:
        raise Http404("Каталог ещё не открыт")
    kept = {k: v for k, v in request.GET.items() if k not in ("city", "country", "page")}
    query = ("?" + urlencode(kept)) if kept else ""
    if "city" in request.GET:
        slug = request.GET["city"]
        city = place.find_city(slug) if slug not in ("", "all") else None
        return redirect(base + (f"{city.slug}/" if city else "") + query)
    if city_slug is None:
        if place.cookie_city is not None:  # у поисковиков cookie нет — они видят раздел по всей стране
            return redirect(base + f"{place.cookie_city.slug}/" + query)
        place.base = base
        return None
    city = place.find_city(city_slug)
    if city is None:
        raise Http404
    place.use_city(city)
    place.base = base
    return None


def _city_chips(qs, base, place, lang):
    """Ссылки на этот же раздел по городам, где есть объявления: «Будапешт 12 · Дебрецен 3»."""
    counts = dict(qs.values_list("city_id").annotate(n=Count("id")).order_by())
    if not counts:
        return []
    cities = sorted(City.objects.filter(id__in=counts), key=lambda c: (-counts[c.id], c.order, c.name_uk))
    # со страницы города «Все города» ведут через ?city=all: он забывает запомненный город,
    # иначе сайт тут же вернул бы посетителя обратно
    everywhere = base if place.city is None else f"{base}?city=all"
    chips = [
        {"url": everywhere, "label": tr(lang, "city_all"), "count": sum(counts.values()), "active": place.city is None}
    ]
    chips += [
        {
            "url": f"{base}{c.slug}/",
            "label": c.get_name(lang),
            "count": counts[c.id],
            "active": place.city is not None and c.id == place.city.id,
        }
        for c in cities
    ]
    return chips


EMPTY_TEXTS = {
    kinds.JOB: "nothing_job",
    kinds.EVENT: "nothing_event",
    kinds.HOUSING: "nothing_housing",
    kinds.PLACE: "nothing_place",
}


def _list_page(request, ctx, qs, ad_category_id=None, kind=kinds.BUSINESS, **extra):
    """Общая часть страниц со списком: фильтры по типу, сортировка, страницы, реклама."""
    lang = ctx["lang"]
    choice = lf.read(request.GET, kind, ctx["country"].currency)
    qs = lf.apply(qs, choice)
    page, objects = lf.paginate(qs, choice, request.GET.get("page"), related=LIST_RELATED, prefetch=("photos",))
    params = request.GET.copy()
    params.pop("page", None)
    params.pop("lang", None)
    total = page.paginator.count
    place_name = ctx["city_name"] or ctx["country_name"]
    if total == 0:
        key = EMPTY_TEXTS.get(kind, "nothing_first") if "query" not in extra else "nothing"
        ctx["empty_text"] = tr(lang, key).replace("{brand}", settings.PROJECT_NAME)
        if "query" not in extra:
            ctx["empty_add_url"] = f"/my/new/?kind={kind}"  # «Добавить бесплатно» открывает анкету нужного типа
            # в разделе пусто и фильтры не трогали: строка фильтров и «Найдено: 0» только мешают приглашению
            ctx["quiet_empty"] = not lf.any_filter_param(request.GET)
        city_chips = extra.get("city_chips") or []
        # в выбранном городе пусто, а в стране объявления есть — не оставляем посетителя в тупике
        if ctx["city"] and city_chips and city_chips[0]["count"] and not lf.any_filter_param(request.GET):
            ctx["empty_text"] = tr(lang, "nothing_in_city", city=ctx["city_name"], count=city_chips[0]["count"])
            ctx["empty_all_url"] = city_chips[0]["url"]
    ctx.update(
        items=[_item(b, lang) for b in objects],
        page=page,
        page_base=("?" + params.urlencode() + "&") if params else "?",
        found=tr(lang, "found", count=total),
        ad=_ad(ctx, ad_category_id),
        filters=lf.form(choice, lang, request.GET),
        seo_description=tr(lang, "list_description", title=extra.get("title", ""), place=place_name, count=total),
        noindex=total == 0,  # пустые страницы поисковикам не нужны
        **extra,
    )
    crumbs = ctx.get("crumbs")
    if crumbs and "query" not in extra:
        # последняя «крошка» может быть этой же страницей (раздел) — тогда её второй раз не добавляем
        current = None if crumbs[-1]["url"] == request.path else extra.get("title")
        ctx["ld_json"] = seo.dump(seo.breadcrumbs(request, crumbs, current=current))
    return render(request, "web/list.html", ctx)


def _companion_link(payload):
    """Ссылка, по которой бот-помощник оформляет подписку или напоминание. Полный бот (BOT_MODE=full)
    таких ссылок не понимает — там кнопок нет."""
    return telegram.bot_link(payload) if settings.BOT_MODE != "full" else ""


def _subscribe_url(ctx, target, target_id):
    """Кнопка «Подписаться»: ссылка открывает бота, и он оформляет подписку на раздел в выбранном городе."""
    payload = companion.subscribe_payload(target, target_id, ctx["city"].id if ctx["city"] else 0, ctx["country"].code)
    return _companion_link(payload)


def group(request, slug, city_slug=None):
    """Надраздел: все объявления его разделов, разделы — чипами. /g/jobs/ — вся страна, /g/jobs/budapest/ — город."""
    grp = get_object_or_404(CategoryGroup, slug=slug, is_active=True)
    base = f"/g/{grp.slug}/"
    moved = _place_from_path(request, base, city_slug)
    if moved:
        return moved
    ctx = _base(request)
    lang = ctx["lang"]
    place = get_place(request)
    sections = list(grp.sections.filter(is_active=True, parent__isnull=True).order_by("order", "name_uk"))
    chips = [{"url": request.path, "label": tr(lang, "all_in_section"), "active": True}]
    chips += [{"url": f"/c/{x.slug}/{place.city_part}", "label": x.get_name(lang), "active": False} for x in sections]
    country_qs = queries.in_group(queries.published().filter(country=ctx["country"]), grp.id)
    return _list_page(
        request,
        ctx,
        queries.in_group(_published(ctx), grp.id),
        title=grp.get_name(lang),
        crumbs=_crumbs(lang, grp, city_part=place.city_part),
        chips=chips if sections else [],
        city_chips=_city_chips(country_qs, base, place, lang),
        cat_group=grp.slug,
        cat_group_page=True,
        kind=grp.kind,
        subscribe_url=_subscribe_url(ctx, "g", grp.id),
    )


def category(request, slug, city_slug=None):
    cat = get_object_or_404(
        Category.objects.select_related("parent", "parent__group", "group"), slug=slug, is_active=True
    )
    base = f"/c/{cat.slug}/"
    moved = _place_from_path(request, base, city_slug)
    if moved:
        return moved
    ctx = _base(request)
    lang = ctx["lang"]
    place = get_place(request)
    section = cat.parent or cat
    # чипы подразделов — только те, где есть объявления в выбранном месте (и открытый сейчас)
    counts = queries.category_counts(queries.in_category(_published(ctx), section.id))
    children = [
        c
        for c in section.children.filter(is_active=True).order_by("order", "name_uk")
        if counts.get(c.id) or c.id == cat.id
    ]
    city_part = place.city_part
    chips = [
        {"url": f"/c/{section.slug}/{city_part}", "label": tr(lang, "all_in_section"), "active": cat.id == section.id}
    ]
    chips += [
        {"url": f"/c/{c.slug}/{city_part}", "label": c.get_name(lang), "active": c.id == cat.id} for c in children
    ]
    crumbs = _crumbs(lang, section.group, section, city_part)
    country_qs = queries.in_category(queries.published().filter(country=ctx["country"]), cat.id)
    return _list_page(
        request,
        ctx,
        queries.in_category(_published(ctx), cat.id),
        ad_category_id=cat.id,
        title=cat.get_name(lang),
        crumbs=crumbs,
        chips=chips if children else [],
        city_chips=_city_chips(country_qs, base, place, lang),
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
    found = queries.text_search(_published(ctx), query)
    if request.GET.get("page") in (None, "", "1") and not lf.any_filter_param(request.GET) and not found.exists():
        SearchMiss.note(query, SearchMiss.Source.SITE, ctx["city"])  # кого не хватает в каталоге
    return _list_page(request, ctx, found, title=tr(lang, "search_title", query=query), query=query)


LISTING_RELATED = ("category", "category__parent", "category__group", "category__parent__group", "city", "country")


def business(request, pk):
    lang = request.site_lang
    obj = Business.objects.select_related(*LISTING_RELATED).prefetch_related("photos", "videos").filter(pk=pk).first()
    if obj is None:
        raise Http404
    if obj.status != Business.Status.APPROVED or obj.is_expired():
        if obj.approved_at is None:
            raise Http404  # ни разу не публиковалось — не показываем, что оно есть
        return _gone(request, obj)
    if not is_bot_agent(request):  # поисковые роботы и превью ссылок в мессенджерах — не просмотры
        Business.objects.filter(pk=pk).update(views_count=F("views_count") + 1)
        DailyStat.bump(pk, "views")
    user = request.tg_user
    reviews = [
        {
            "id": r.id,
            "stars": _stars(r.rating),
            "rating": r.rating,  # число — для тех, кто слушает страницу, а не смотрит на звёзды
            "author": r.author_name(),
            "text": r.text,
            "date": r.created_at,
            "mine": user is not None and r.author_id == user.id,  # на свой отзыв не жалуются
            "reply": r.reply,
            "reply_at": r.reply_at,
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
        # все подразделы объявления: «Маникюр и педикюр, Брови и ресницы»
        "categories_label": ", ".join(c.get_name(lang) for c in obj.all_categories()),
        "description": obj.get_description(lang),
        "meta_description": " ".join(obj.get_description(lang).split()),  # без переносов строк
        "photos": [url for url in (photo_url(p) for p in obj.photos.all()) if url],
        "videos": [url for url in (video_url(v) for v in obj.videos.all()) if url],
        # автор и лицензия чужих фото (Викисклад) — подпись под галереей обязательна по лицензии
        "photo_credits": [(p.credit, p.source_url) for p in obj.photos.all() if p.credit],
        # «хлебные крошки» ведут в раздел в городе объявления
        "crumbs": _crumbs(lang, section.group, section, f"{obj.city.slug}/"),
        "category_slug": f"{obj.category.slug}/{obj.city.slug}" if obj.category_id != section.id else "",
        "cat_current": obj.category.slug,
        "cat_group": section.group.slug if section.group else "",
        "maps_url": obj.maps_url(),
        "website_url": obj.website if obj.website.lower().startswith(("http://", "https://")) else "",
        "telegram_url": f"https://t.me/{obj.telegram}" if obj.telegram else "",
        "instagram_url": f"https://instagram.com/{obj.instagram}" if obj.instagram else "",
        "phone_href": _phone_href(obj.phone),
        # «WhatsApp» и «Viber» — если владелец отметил их у своего номера
        "messenger_links": obj.messenger_links(),
        "contact_bar": _contact_bar(obj, lang),
        # что уйдёт в «Поделиться» вместе со ссылкой: «Название — раздел, город»
        "share_text": f"{obj.get_name(lang)} — {obj.category.get_name(lang)}, {obj.city.get_name(lang)}",
        "reviews": reviews,
        # куда пойти дальше, если это объявление не подошло: тот же подраздел в городе, затем раздел
        "similar": similar_listings(obj, lang, limit=SIMILAR_ON_PAGE),
        # в боте карточку можно открыть, только когда он работает полностью (BOT_MODE=full)
        "open_in_bot_url": telegram.bot_link(f"biz_{obj.id}") if settings.BOT_MODE == "full" else "",
        "reviews_count": tr(lang, "reviews_count", count=obj.rating_count),
        "is_owner": is_owner,
        "is_saved": user is not None and SavedListing.objects.filter(user=user, business=obj).exists(),
        "my_review": my_review,
        "login_url": "/login/?" + urlencode({"next": f"/b/{obj.id}/#reviews"}),
        "remind_url": _companion_link(f"rem_{obj.id}") if remind else "",
        # нажатие на контакт считается в статистике владельца; вошедшего через неделю бот спросит, как всё прошло
        "contact_ping": not is_owner,
        "og_image": absolute(request, photo_url(obj.photos.all()[0]))
        if obj.photos.all()
        else (absolute(request, f"/b/{obj.id}/og.jpg?lang={lang}") if og.available() else ""),
        "complain_reasons": [(code, tr(lang, f"complain_{code}")) for code in COMPLAIN_REASONS],
        "complain_login_url": "/login/?" + urlencode({"next": f"/b/{obj.id}/"}),
        "point": {"lat": obj.latitude, "lng": obj.longitude, "name": obj.get_name(lang)}
        if obj.latitude is not None and obj.longitude is not None
        else None,
    }
    description = ctx["description"]
    ctx["ld_json"] = seo.dump(
        seo.breadcrumbs(request, ctx["crumbs"], current=obj.get_name(lang)),
        seo.listing(request, obj, lang, description, ctx["photos"]),
    )
    return render(request, "web/business.html", ctx)


BOT_AGENTS = (
    "bot",
    "crawl",
    "spider",
    "slurp",
    "facebookexternalhit",
    "preview",
    "whatsapp",
    "telegram",
    "curl",
    "python",
)


def is_bot_agent(request):
    agent = request.headers.get("User-Agent", "").lower()
    return not agent or any(word in agent for word in BOT_AGENTS)


def similar_listings(obj, lang, limit=6):
    """Похожие опубликованные: та же категория в том же городе, потом тот же раздел и тот же надраздел по стране."""
    section = obj.category.parent or obj.category
    base = queries.published().filter(country=obj.country_id).exclude(pk=obj.pk).select_related(*LIST_RELATED)
    base = base.prefetch_related("photos")
    steps = [queries.in_category(base, obj.category_id).filter(city=obj.city_id), queries.in_category(base, section.id)]
    if section.group_id:
        steps.append(queries.in_group(base, section.group_id))
    found = []
    for qs in steps:
        if len(found) >= limit:
            break
        found += list(qs.exclude(pk__in=[b.pk for b in found]).order_by(*DEFAULT_ORDER)[: limit - len(found)])
    return [_item(b, lang) for b in found]


def _gone(request, obj):
    """Объявление было опубликовано, но сейчас его нет в каталоге: закрыто, истекло, скрыто, на повторной проверке.
    Ответ 410 — поисковики уберут страницу, а человек увидит, что случилось, и похожие объявления."""
    lang = request.site_lang
    kind = obj.kind
    if obj.status == Business.Status.CLOSED:
        reason = {kinds.JOB: "gone_job_closed", kinds.HOUSING: "gone_housing_closed"}.get(kind, "gone_closed")
    elif obj.status == Business.Status.APPROVED:  # срок показа истёк
        reason = "gone_event_over" if kind == kinds.EVENT else "gone_expired"
    elif obj.status == Business.Status.PENDING:
        reason = "gone_updating"
    else:
        reason = "gone_removed"
    section = obj.category.parent or obj.category
    response = render(
        request,
        "web/gone.html",
        {
            "b": obj,
            "listing_name": obj.get_name(lang),
            "reason": tr(lang, reason),
            "items": similar_listings(obj, lang),
            "section_url": f"/c/{section.slug}/",
            "section_name": section.get_name(lang),
            "crumbs": _crumbs(lang, section.group, section),
            "noindex": True,
        },
        status=404 if reason == "gone_updating" else 410,
    )
    return response


# --- картинки-превью для ссылок ----------------------------------------------------------


def absolute(request, path):
    """Полный адрес для превью ссылок: с доменом сайта из SITE_URL, если он задан."""
    if path.startswith(("http://", "https://")):
        return path
    if settings.SITE_URL.startswith("https://"):
        return settings.SITE_URL.rstrip("/") + path
    return request.build_absolute_uri(path)


def _og_lang(request):
    lang = request.GET.get("lang", "")
    return lang if lang in LANGS else request.site_lang


def _image_response(path):
    response = FileResponse(open(path, "rb"), content_type="image/jpeg")  # noqa: SIM115 — FileResponse закроет файл
    response["Cache-Control"] = "public, max-age=86400"
    return response


def og_card(obj, lang):
    """Текст картинки-превью объявления."""
    section = obj.category.parent or obj.category
    parts = [
        section.group.get_name(lang) if section.group_id else "",
        obj.category.get_name(lang),
        obj.city.get_name(lang),
    ]
    badges = []
    colors = og.badge_colors()
    brand = settings.PROJECT_NAME
    if obj.partner_active():
        badges.append(("★ " + tr(lang, "badge_partner"), colors["partner"]))
    if obj.is_verified:
        badges.append(("✓ " + tr(lang, "badge_verified").replace("{brand}", brand), colors["verified"]))
    rating = ""
    if obj.rating_count and obj.kind in kinds.WITH_REVIEWS:
        rating = f"★ {obj.rating_avg:.1f} · " + tr(lang, "reviews_count", count=obj.rating_count)
    return {
        "brand": brand,
        "title": obj.get_name(lang),
        "subtitle": " · ".join(dict.fromkeys(p for p in parts if p)),
        "fact": kinds.card_fact(obj, obj.kind, lang),
        "badges": badges,
        "rating": rating,
        "domain": _domain(),
    }


def _domain():
    return urlparse(settings.SITE_URL).hostname or ""


def og_listing(request, pk):
    lang = _og_lang(request)
    obj = get_object_or_404(queries.published().select_related(*LISTING_RELATED), pk=pk)
    path = og.cached(f"b{pk}-{lang}", og_card(obj, lang))
    if path is None:
        raise Http404
    return _image_response(path)


def og_site(request):
    """Визитка сайта — картинка-превью для ссылок на главную и на страницы без своей картинки."""
    lang = _og_lang(request)
    # на визитке — страны, где уже есть объявления (одна-две; если больше, плашки со страной нет)
    listed = queries.published().values_list("country_id", flat=True).distinct()
    countries = [country.get_name(lang) for country in Country.objects.filter(is_active=True, id__in=listed)[:3]]
    card = {
        "layout": "site",
        "brand": settings.PROJECT_NAME,
        "title": tr(lang, "hero_title"),
        "country": " · ".join(countries) if len(countries) <= 2 else "",
        "stats": [tr(lang, "og_site_langs")],  # строка под заголовком: на каких языках сайт
        "topics": [group.label(lang) for group in CategoryGroup.objects.filter(is_active=True)[:8]],
        "cta": tr(lang, "og_site_cta"),
        "domain": _domain(),
    }
    path = og.cached(f"site-{lang}", card)
    if path is None:
        raise Http404
    return _image_response(path)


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
        if slug
        else None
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
            "name": b.get_name(lang),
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
    templates = {
        "about": "web/about.html",
        "for-business": "web/for_business.html",
        "privacy": "web/privacy.html",
        "rules": "web/rules.html",
    }
    if name not in templates:
        raise Http404
    ctx = {
        "country_name": get_place(request).country_name,
        "operator": settings.OPERATOR_NAME,
        "contact": settings.SUPPORT_CONTACT,
    }
    if name == "for-business":
        ctx.update(_promo_form(request))
    return render(request, templates[name], ctx)


def _promo_form(request):
    """Заявка на «Проверено», партнёрство или рекламу прямо со страницы «Для бизнеса»."""
    user = request.tg_user
    if user is None:
        return {"promo_login_url": "/login/?" + urlencode({"next": "/for-business/#request"})}
    listings = Business.objects.filter(owner=user, status=Business.Status.APPROVED).order_by("name")
    return {"promo_listings": [{"id": b.id, "name": b.name} for b in listings]}


def offers(request):
    """Все предложения партнёров выбранного места: скидки и подарки клиентам платформы."""
    ctx = _base(request)
    lang = ctx["lang"]
    qs = _published(ctx).filter(priority=2).exclude(partner_offer="").order_by("-rating_avg", "name")
    items = [_item(b, lang) for b in qs[:200]]
    ctx.update(items=items, noindex=not items, loc_here=True)
    return render(request, "web/offers.html", ctx)


# --- для поисковиков --------------------------------------------------------------------


def robots_txt(request):
    lines = [
        "User-agent: *",
        "Disallow: /my/",
        "Disallow: /login/",
        "Disallow: /go/",
        "Disallow: /search/",
        "Disallow: /tg/",
        "Disallow: /app/",
        "Disallow: /saved/",
    ]
    if settings.SITE_URL.startswith("https://"):
        lines.append(f"Sitemap: {settings.SITE_URL.rstrip('/')}/sitemap.xml")
    return HttpResponse("\n".join(lines) + "\n", content_type="text/plain; charset=utf-8")


SITEMAP_LISTINGS = 5000


def sitemap_xml(request):
    """Карта сайта для поисковиков: страницы, надразделы и разделы, где есть объявления (вся страна и города),
    опубликованные объявления. Каждая страница — в трёх языковых версиях (?lang=) с указанием друг на друга."""
    base = seo.site_base(request)
    paths = ["/", "/map/", "/about/", "/for-business/", "/rules/"]
    published = queries.published().filter(country__is_active=True)
    if published.filter(priority=2).exclude(partner_offer="").exists():
        paths.append("/offers/")  # без предложений страница пустая и закрыта от поисковиков
    groups = {g.id: g.slug for g in CategoryGroup.objects.filter(is_active=True)}
    sections = {}
    for cat in Category.objects.filter(is_active=True).select_related("parent"):
        sections[cat.id] = cat
    city_slugs = dict(City.objects.values_list("id", "slug"))
    group_city, cat_city = set(), set()
    pairs = set(published.values_list("category_id", "city_id").distinct())
    # подразделы, где объявление стоит дополнительно, тоже не пустые
    pairs |= set(
        Business.extra_categories.through.objects.filter(business__in=published.values("id"))
        .values_list("category_id", "business__city_id")
        .distinct()
    )
    for category_id, city_id in pairs:
        cat = sections.get(category_id)
        if cat is None:
            continue
        section = cat.parent or cat
        cat_city.add((cat.slug, city_id))
        if cat.parent_id:
            cat_city.add((section.slug, city_id))
        if section.group_id in groups:
            group_city.add((groups[section.group_id], city_id))
    # пустые разделы закрыты от поисковиков (noindex), поэтому и в карту сайта не попадают
    paths += [f"/g/{slug}/" for slug in sorted({slug for slug, _city in group_city})]
    paths += [f"/c/{slug}/" for slug in sorted({slug for slug, _city in cat_city})]
    paths += [f"/g/{slug}/{city_slugs[city]}/" for slug, city in sorted(group_city) if city in city_slugs]
    paths += [f"/c/{slug}/{city_slugs[city]}/" for slug, city in sorted(cat_city) if city in city_slugs]
    paths += [f"/b/{pk}/" for pk in published.order_by("-approved_at").values_list("id", flat=True)[:SITEMAP_LISTINGS]]
    entries = []
    for path in paths:
        links = (
            "".join(
                f'<xhtml:link rel="alternate" hreflang="{code}" href="{base}{path}?lang={code}"/>' for code in LANGS
            )
            + f'<xhtml:link rel="alternate" hreflang="x-default" href="{base}{path}"/>'
        )
        for code in LANGS:
            entries.append(f"<url><loc>{base}{path}?lang={code}</loc>{links}</url>")
    body = "".join(entries)
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">'
        f"{body}</urlset>"
    )
    return HttpResponse(xml, content_type="application/xml; charset=utf-8")
