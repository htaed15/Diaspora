"""Работа бота с базой. Вся логика ORM — в синхронных функциях, обёрнутых в sync_to_async,
поэтому хендлеры получают готовые данные (dataclass, списки) и не трогают ORM напрямую."""

from dataclasses import dataclass, field
from datetime import timedelta
from math import ceil
from urllib.parse import urlencode

from asgiref.sync import sync_to_async
from django.conf import settings
from django.db import connections, transaction
from django.db.models import F
from django.utils import timezone

from catalog import kinds, queries, services
from catalog.models import (
    Ad,
    Business,
    BusinessPhoto,
    BusinessVideo,
    Category,
    CategoryGroup,
    City,
    Country,
    Review,
    SiteLogin,
    TelegramUser,
)

from .cards import Card, build_card_text, build_links, stars
from .texts import t
from .utils import MAX_PHOTOS, MAX_VIDEOS, escape, truncate

PAGE_SIZE = 8
Status = Business.Status


@dataclass
class UserCtx:
    id: int
    telegram_id: int
    lang: str
    lang_chosen: bool
    city_id: int | None
    is_admin: bool
    is_blocked: bool
    display: str = ""
    country_id: int | None = None

    def with_lang(self, lang):
        return UserCtx(**{**self.__dict__, "lang": lang, "lang_chosen": True})

    def with_city(self, city_id):
        return UserCtx(**{**self.__dict__, "city_id": city_id})


@dataclass
class ListPage:
    title: str
    items: list = field(default_factory=list)  # [(id, label)]
    total: int = 0
    page: int = 0
    pages: int = 1
    back_to: int | None = None
    ad_text: str = ""  # строка рекламы под списком
    ad: tuple | None = None  # (текст кнопки, url)


def _ctx(user):
    handle = f"@{user.username}" if user.username else user.first_name
    # Страну закрыли (флаг «Открыта» снят) — пользователь выберет страну и город заново
    country_open = bool(user.country_id) and user.country.is_active
    return UserCtx(
        id=user.id,
        telegram_id=user.telegram_id,
        lang=user.language or "uk",
        lang_chosen=bool(user.language),
        city_id=user.city_id if country_open else None,
        country_id=user.country_id if country_open else None,
        is_admin=user.telegram_id in settings.TELEGRAM_ADMIN_IDS,
        is_blocked=user.is_blocked,
        display=f"{handle} (id {user.telegram_id})",
    )


def close_stale_connections():
    """Закрывает протухшие соединения с базой — как Django делает между запросами сайта.

    Бот и воркер работают сутками, поэтому перед работой проверяют соединение сами.
    Соединение внутри открытой транзакции не трогаем: после закрытия все следующие
    запросы в ней упали бы с ошибкой «the connection is closed».
    """
    for connection in connections.all(initialized_only=True):
        if not connection.in_atomic_block:
            connection.close_if_unusable_or_obsolete()


# --- пользователи ---------------------------------------------------------------


@sync_to_async
def ensure_user(telegram_id, username, first_name):
    close_stale_connections()
    user, created = TelegramUser.objects.select_related("country").get_or_create(
        telegram_id=telegram_id, defaults={"username": username or "", "first_name": first_name or ""}
    )
    if not created:
        stale = timezone.now() - user.last_seen_at > timedelta(hours=1)
        if stale or user.username != (username or "") or user.first_name != (first_name or ""):
            user.username = username or ""
            user.first_name = first_name or ""
            user.save(update_fields=["username", "first_name", "last_seen_at"])
    return _ctx(user)


@sync_to_async
def set_language(user_id, lang):
    TelegramUser.objects.filter(id=user_id).update(language=lang)


@sync_to_async
def set_city(user_id, city_id, lang):
    city = City.objects.filter(id=city_id, is_active=True, country__is_active=True).first()
    if not city:
        return None
    TelegramUser.objects.filter(id=user_id).update(city=city, country_id=city.country_id)
    return city.get_name(lang)


# --- страны ------------------------------------------------------------------------


def _open_countries():
    return Country.objects.filter(is_active=True).order_by("order", "code")


@sync_to_async
def list_countries(lang):
    return [(country.id, country.get_name(lang)) for country in _open_countries()]


@sync_to_async
def resolve_country(user_id):
    """Страна пользователя и число открытых стран. Если открыта одна страна,
    назначает её сама — тогда шага выбора страны пользователь не видит вовсе."""
    open_ids = list(_open_countries().values_list("id", flat=True))
    country_id = TelegramUser.objects.filter(id=user_id).values_list("country_id", flat=True).first()
    if country_id in open_ids:
        return country_id, len(open_ids)
    if len(open_ids) == 1:
        TelegramUser.objects.filter(id=user_id).update(country_id=open_ids[0], city=None)
        return open_ids[0], 1
    return None, len(open_ids)


@sync_to_async
def set_country(user_id, country_id, lang):
    """Смена страны сбрасывает город, если он из другой страны."""
    country = _open_countries().filter(id=country_id).first()
    if not country:
        return None
    user = TelegramUser.objects.select_related("city").get(id=user_id)
    user.country = country
    if user.city_id and user.city.country_id != country.id:
        user.city = None
    user.save(update_fields=["country", "city", "last_seen_at"])
    return country.get_name(lang)


@sync_to_async
def list_cities(country_id, lang):
    # города, вписанные авторами анкет, — только с опубликованными заведениями; «Другой город» последним
    cities = services.listed_cities(City.objects.filter(country_id=country_id, country__is_active=True))
    return [(city.id, city.get_name(lang)) for city in cities]


@sync_to_async
def is_other_city(city_id):
    return City.objects.filter(id=city_id, slug=services.OTHER_CITY_SLUG).exists()


@sync_to_async
def city_name(city_id, lang):
    city = City.objects.filter(id=city_id).first()
    return city.get_name(lang) if city else ""


# --- категории ------------------------------------------------------------------

# Каталог: надраздел → раздел → подкатегория. В кнопках надраздел передаётся отрицательным id
# (-group.id), раздел и подкатегория — своим id, 0 — корень каталога.


def _sections():
    return Category.objects.filter(is_active=True, parent__isnull=True)


@sync_to_async
def list_categories(parent_id, lang):
    """0 — надразделы (и разделы без надраздела), <0 — разделы надраздела, >0 — подкатегории раздела."""
    if parent_id < 0:
        qs = _sections().filter(group_id=-parent_id)
    elif parent_id > 0:
        qs = Category.objects.filter(is_active=True, parent_id=parent_id)
    else:
        groups = (
            CategoryGroup.objects.filter(is_active=True, sections__is_active=True, sections__parent__isnull=True)
            .distinct()
            .order_by("order", "name_uk")
        )
        items = [(-g.id, g.label(lang)) for g in groups]
        loose = _sections().exclude(group__is_active=True).order_by("order", "name_uk")
        return items + [(cat.id, cat.label(lang)) for cat in loose]
    return [(cat.id, cat.label(lang)) for cat in qs.order_by("order", "name_uk")]


@sync_to_async
def category_info(cat_id, lang):
    """back_to — куда ведёт «Назад» из списка подпунктов: из раздела — в его надраздел, из надраздела — в корень."""
    if cat_id < 0:
        group = CategoryGroup.objects.filter(id=-cat_id, is_active=True).first()
        if not group:
            return None
        return {"id": cat_id, "label": group.label(lang), "parent_id": None, "has_children": True, "back_to": 0}
    cat = Category.objects.filter(id=cat_id, is_active=True).select_related("group").first()
    if not cat:
        return None
    group_back = -cat.group_id if cat.group_id and cat.group.is_active else 0
    return {
        "id": cat.id,
        "label": cat.label(lang),
        "parent_id": cat.parent_id,
        "has_children": cat.children.filter(is_active=True).exists(),
        "back_to": cat.parent_id or group_back,
    }


# --- поиск --------------------------------------------------------------------------


def site_url(path=""):
    """Ссылка на сайт для кнопок. Только https: кнопку с localhost Telegram отклонит вместе с сообщением."""
    base = settings.SITE_URL.rstrip("/")
    if not base.startswith("https://"):
        return ""
    return f"{base}/{path.lstrip('/')}"


def app_url(next_path=""):
    """Сайт внутри Telegram (кнопка-WebApp): /app/ сам входит на сайт по данным Telegram и открывает next_path.
    Пусто, если у сайта нет адреса с https — такую кнопку Telegram не примет."""
    base = site_url("/app/")
    if not base or not next_path:
        return base
    return f"{base}?{urlencode({'next': next_path})}"


def list_label(name, priority, is_verified, rating_avg, rating_count):
    """Строка в списке: название и рейтинг в конце (партнёры и так стоят первыми)."""
    suffix = f" · ★{rating_avg:.1f}" if rating_count else ""
    return truncate(name, 60) + suffix


def _page(qs, page, title):
    total = qs.count()
    pages = max(1, ceil(total / PAGE_SIZE))
    page = min(max(0, page), pages - 1)
    rows = qs.order_by("-priority", "-rating_avg", "name").values_list(
        "id", "name", "priority", "is_verified", "rating_avg", "rating_count"
    )[page * PAGE_SIZE : (page + 1) * PAGE_SIZE]
    items = [(row[0], list_label(*row[1:])) for row in rows]
    return ListPage(title=title, items=items, total=total, page=page, pages=pages)


def _attach_ad(result, lang, city_id, category_id=None):
    country_id = City.objects.filter(id=city_id).values_list("country_id", flat=True).first()
    ad = Ad.pick(Ad.Placement.BOT, country_id, category_id)
    if not ad:
        return result
    text = f"<b>{escape(ad.title)}</b>" + (f" — {escape(ad.text)}" if ad.text else "")
    result.ad_text = f"{t(lang, 'ad_prefix')}: {text}"
    if ad.url:
        # Через сайт, если он есть, — чтобы считать переходы
        result.ad = (f"{t(lang, 'ad_prefix')}: {truncate(ad.title, 40)}", site_url(f"go/ad/{ad.id}/") or ad.url)
    return result


@sync_to_async
def list_by_category(cat_id, city_id, page, lang):
    """cat_id < 0 — всё в надразделе -cat_id."""
    if cat_id < 0:
        group = CategoryGroup.objects.filter(id=-cat_id).first()
        if not group:
            return None
        qs = queries.in_group(queries.published().filter(city_id=city_id), group.id)
        result = _page(qs, page, group.label(lang))
        result.back_to = cat_id  # к разделам надраздела
        return _attach_ad(result, lang, city_id)
    cat = Category.objects.filter(id=cat_id).select_related("group").first()
    if not cat:
        return None
    qs = queries.in_category(queries.published().filter(city_id=city_id), cat_id)
    result = _page(qs, page, cat.label(lang))
    has_children = cat.children.filter(is_active=True).exists()
    # «Назад»: из подкатегории — к её разделу, из «Всё в разделе» — к подкатегориям,
    # из раздела без подкатегорий — к его надразделу
    group_back = -cat.group_id if cat.group_id and cat.group.is_active else 0
    result.back_to = cat.parent_id or (cat.id if has_children else group_back)
    return _attach_ad(result, lang, city_id, cat_id)


@sync_to_async
def search(query, city_id, page, lang):
    qs = queries.text_search(queries.published().filter(city_id=city_id), query)
    return _attach_ad(_page(qs, page, t(lang, "search_title", query=query)), lang, city_id)


# --- карточки -----------------------------------------------------------------------


def _business(bid):
    return (
        Business.objects.select_related("category", "city").prefetch_related("photos", "videos").filter(id=bid).first()
    )


def card_fields(business, lang, description=None):
    """Поля карточки для build_card_text — общие для бота и постов в каналы.
    У вакансии, события, жилья и места перед описанием идут поля их анкеты: зарплата, дата, цена."""
    text = business.get_description(lang) if description is None else description
    rows = kinds.detail_rows(business, business.kind, lang)
    if rows:
        text = "\n".join(f"{row['label']}: {row['value']}" for row in rows) + "\n\n" + text
    return {
        "lang": lang,
        "name": business.get_name(lang),
        # основной подраздел и дополнительные: «Маникюр и педикюр, Брови и ресницы»
        "category": ", ".join(c.get_name(lang) for c in business.all_categories()),
        "city": business.city.get_name(lang),
        "description": text,
        "address": business.address,
        "phone": business.phone,
        "hours": business.hours,
        "languages": business.languages,
        "brand": settings.PROJECT_NAME,
        "is_partner": business.partner_active(),
        "partner_offer": business.partner_offer,
        "is_verified": business.is_verified,
        "admin_review": business.admin_review,
        "rating_avg": business.rating_avg,
        "rating_count": business.rating_count,
        "no_language_note": business.no_language_note,
        "photo_credit": "; ".join(p.credit for p in business.photos.all() if p.credit),
    }


def _card(business, lang, description=None):
    fields = card_fields(business, lang, description)
    links = build_links(
        lang,
        telegram=business.telegram,
        instagram=business.instagram,
        website=business.website,
        maps_url=business.maps_url(),
    )
    return Card(
        text=build_card_text(**fields),
        photos=[media_ref(p.pk, p.file_id, p.image) for p in business.photos.all()],
        videos=[media_ref(v.pk, v.file_id, v.video) for v in business.videos.all()],
        links=links,
        business_id=business.id,
        review_count=business.rating_count,
    )


def media_ref(pk, file_id, upload):
    """file_id из Telegram или ('file', pk, путь) для файла, загруженного на сайте."""
    if file_id:
        return file_id
    if upload:
        try:
            return ("file", pk, upload.path)
        except (ValueError, NotImplementedError):
            return None
    return None


@sync_to_async
def public_card(bid, lang, viewer_id=None):
    business = _business(bid)
    if not business or business.status != Status.APPROVED:
        return None
    Business.objects.filter(id=bid).update(views_count=F("views_count") + 1)
    card = _card(business, lang)
    card.is_own = viewer_id is not None and business.owner_id == viewer_id
    return card


@sync_to_async
def preview_card(data, lang):
    """Карточка из данных анкеты (ещё не сохранена в базе)."""
    category = Category.objects.get(id=data["category_id"])
    city = City.objects.get(id=data["city_id"])
    typed_city = data.get("city_name", "")  # выбран «Другой город» и название вписано
    draft = Business(city=city, category=category, address=data.get("address", ""))
    text = build_card_text(
        lang=lang,
        name=data["name"],
        category=category.get_name(lang),
        city=typed_city or city.get_name(lang),
        description=data.get("description", ""),
        address=data.get("address", ""),
        phone=data.get("phone", ""),
        hours=data.get("hours", ""),
        languages=data.get("languages", []),
    )
    links = build_links(
        lang,
        telegram=data.get("telegram", ""),
        instagram=data.get("instagram", ""),
        website=data.get("website", ""),
        maps_url=draft.maps_url(),
    )
    return Card(text=text, photos=list(data.get("photos", [])), videos=list(data.get("videos", [])), links=links)


@sync_to_async
def admin_card(bid, edited=False):
    """Карточка для модерации: описание в оригинале, шапка с номером заявки и автором."""
    lang = settings.ADMIN_LANGUAGE
    business = (
        Business.objects.select_related("category", "category__parent", "city", "owner")
        .prefetch_related("photos", "videos")
        .filter(id=bid)
        .first()
    )
    if not business:
        return None
    card = _card(business, lang, description=business.source_description())
    owner = business.owner
    owner_label = (f"@{owner.username}" if owner.username else owner.first_name or "—") if owner else "—"
    card.live = business.status == Business.Status.APPROVED  # опубликовано без проверки: решать уже нечего
    title = ("mod_edited_live" if edited else "mod_new_live") if card.live else ("mod_edited" if edited else "mod_new")
    header = [
        t(lang, title, id=business.id),
        t(lang, "mod_from", owner=escape(owner_label)),
    ]
    card.text = "\n".join(header) + "\n\n" + card.text
    return card


# --- анкета и модерация ------------------------------------------------------------


@sync_to_async
def create_business(owner_id, data, lang):
    with transaction.atomic():
        city = City.objects.select_related("country").get(id=data["city_id"])
        if data.get("city_name"):
            city = services.find_or_create_city(city.country, data["city_name"])
        business = Business(
            owner_id=owner_id,
            country_id=city.country_id,
            city=city,
            category_id=data["category_id"],
            name=data["name"],
            address=data.get("address", ""),
            phone=data.get("phone", ""),
            telegram=data.get("telegram", ""),
            instagram=data.get("instagram", ""),
            website=data.get("website", ""),
            languages=data.get("languages", []),
            hours=data.get("hours", ""),
            status=Status.PENDING,
        )
        business.set_description(data["description"], lang)
        business.save()
        BusinessPhoto.objects.bulk_create(
            [
                BusinessPhoto(business=business, file_id=fid, order=i)
                for i, fid in enumerate(data.get("photos", [])[:MAX_PHOTOS])
            ]
        )
        BusinessVideo.objects.bulk_create(
            [
                BusinessVideo(business=business, file_id=fid, order=i)
                for i, fid in enumerate(data.get("videos", [])[:MAX_VIDEOS])
            ]
        )
    return business.id


@sync_to_async
def moderate(bid, approve, reason_key="", reason_text=""):
    """Название заведения; None — заведения нет; "" — заявку уже рассмотрели (другой админ или админка).
    Причина отказа: reason_text — своя, написанная админом; иначе типовая (reject_<reason_key>) на языке владельца."""
    business = Business.objects.select_related("owner").filter(id=bid).first()
    if not business:
        return None
    # опубликованное без проверки (PREMODERATION=0) можно снять с сайта той же кнопкой
    live = business.status == Business.Status.APPROVED and not settings.PREMODERATION
    if business.status != Business.Status.PENDING and not live:
        return ""
    if approve:
        if live:
            return business.name  # уже на сайте — оставляем как есть
        business.approve()
    else:
        lang = (business.owner.language if business.owner else "") or "uk"
        reason = " ".join(reason_text.split()) or (t(lang, "reject_" + reason_key) if reason_key else "")
        business.reject(reason[:255])
    business.save()
    return business.name


@sync_to_async
def review_state(bid):
    """Что админ может сделать с объявлением из карточки: "pending" — ждёт решения; "live" — опубликовано без
    проверки (PREMODERATION=0), его можно оставить или снять с сайта; "" — решение уже принято; None — его нет."""
    status = Business.objects.filter(id=bid).values_list("status", flat=True).first()
    if status is None:
        return None
    if status == Business.Status.PENDING:
        return "pending"
    if status == Business.Status.APPROVED and not settings.PREMODERATION:
        return "live"
    return ""


@sync_to_async
def pending_name(bid):
    """Название заявки, которая ещё ждёт решения; None — её нет или её уже рассмотрели."""
    return Business.objects.filter(id=bid, status=Business.Status.PENDING).values_list("name", flat=True).first()


@sync_to_async
def retry_admin_notification(bid):
    """Заявка не дошла до админов из-за сбоя связи — воркер отправит её ещё раз."""
    Business.objects.filter(id=bid, status=Business.Status.PENDING).update(admin_notified=False)


# --- «Мои заведения» ---------------------------------------------------------------


@sync_to_async
def my_businesses(owner_id):
    return list(Business.objects.filter(owner_id=owner_id).order_by("-created_at").values_list("id", "name", "status"))


@sync_to_async
def owner_card(bid, owner_id, lang):
    business = _business(bid)
    if not business or business.owner_id != owner_id:
        return None
    card = _card(business, lang)
    card.text += "\n\n" + t(lang, "status_line", status=t(lang, "status_" + business.status))
    return card, business.status


@sync_to_async
def set_visibility(bid, owner_id, visible):
    business = Business.objects.filter(id=bid, owner_id=owner_id).first()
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


@sync_to_async
def update_field(bid, owner_id, field_name, value, lang):
    """Правка владельцем: заведение уходит на повторную модерацию."""
    business = Business.objects.filter(id=bid, owner_id=owner_id).first()
    if not business:
        return False
    if field_name == "description":
        business.set_description(value, lang)
    elif field_name == "links":
        business.telegram = value.get("telegram", "")
        business.instagram = value.get("instagram", "")
        business.website = value.get("website", "")
    elif field_name == "name":
        business.set_name(value)  # новое название — прежние переводы сбрасываются
    elif field_name in {"address", "phone", "hours"}:
        setattr(business, field_name, value)
    else:
        return False
    business.status = Status.PENDING
    business.save()
    return True


# --- отзывы ---------------------------------------------------------------------------


@sync_to_async
def review_target(bid, user_id):
    """Можно ли пользователю оценить заведение: None — заведения нет; иначе dict с флагами."""
    business = queries.published().filter(id=bid).values("id", "name", "owner_id").first()
    if not business:
        return None
    existing = Review.objects.filter(business_id=bid, author_id=user_id).values_list("rating", flat=True).first()
    return {"name": business["name"], "own": business["owner_id"] == user_id, "existing": existing}


@sync_to_async
def save_review(bid, user_id, rating, text, lang):
    """Сохраняет (или заменяет) отзыв. Возвращает данные для уведомления владельца или None."""
    return services.submit_review(bid, user_id, rating, text, lang)


@sync_to_async
def list_reviews(bid, limit=5):
    business = queries.published().filter(id=bid).values("name").first()
    if not business:
        return None
    reviews = Review.objects.filter(business_id=bid, is_visible=True).select_related("author")[:limit]
    return business["name"], [
        (stars(r.rating), r.author_name(), r.text, timezone.localtime(r.created_at).strftime("%d.%m.%Y"))
        for r in reviews
    ]


# --- вход на сайт --------------------------------------------------------------------


@sync_to_async
def confirm_login(token, user_id):
    return SiteLogin.confirm(token, user_id)


# --- фото и видео, загруженные на сайте ---------------------------------------------


@sync_to_async
def save_media_file_ids(photo_ids, video_ids):
    """После первой отправки файла с сайта сохраняем его file_id — дальше бот шлёт по нему."""
    for pk, file_id in photo_ids.items():
        BusinessPhoto.objects.filter(pk=pk, file_id="").update(file_id=file_id)
    for pk, file_id in video_ids.items():
        BusinessVideo.objects.filter(pk=pk, file_id="").update(file_id=file_id)
