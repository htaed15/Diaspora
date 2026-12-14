"""Сборка карточки заведения из полей. Без зависимостей от Django и aiogram."""

from dataclasses import dataclass, field

from catalog.i18n import format_served_langs

from .texts import t
from .utils import escape, instagram_url, telegram_url, truncate

CAPTION_LIMIT = 1024  # подпись к фото в Telegram
MESSAGE_LIMIT = 4096


ADMIN_REVIEW_LIMIT = 300


@dataclass
class Card:
    text: str
    photos: list = field(default_factory=list)  # file_id
    links: list = field(default_factory=list)  # [(текст кнопки, url)]
    videos: list = field(default_factory=list)  # file_id
    business_id: int = 0
    review_count: int = 0
    is_own: bool = False  # карточку смотрит владелец — без кнопки «Оставить отзыв»
    live: bool = False  # карточка админу: объявление уже на сайте (опубликовано без проверки)


def stars(rating):
    full = max(0, min(5, round(rating)))
    return "★" * full + "☆" * (5 - full)


def build_card_text(
    *,
    lang,
    name,
    category,
    city,
    description,
    address="",
    phone="",
    hours="",
    languages=None,
    description_limit=None,
    brand="",
    is_partner=False,
    partner_offer="",
    is_verified=False,
    admin_review="",
    rating_avg=0,
    rating_count=0,
    no_language_note="",
    photo_credit="",
):
    lines = [f"<b>{escape(name)}</b>"]
    badges = []
    if is_partner:
        badges.append(t(lang, "badge_partner", brand=escape(brand)))
    if is_verified:
        badges.append(t(lang, "badge_verified", brand=escape(brand)))
    if badges:
        lines.append(" · ".join(badges))
    lines.append(f"{escape(category)} · {escape(city)}")
    if rating_count:
        lines.append(t(lang, "rating_line", stars=stars(rating_avg), avg=f"{rating_avg:.1f}", count=rating_count))
    if is_partner and partner_offer:
        lines += ["", f"{t(lang, 'label_offer')} <b>{escape(partner_offer)}</b>"]
    if description:
        if description_limit is not None:
            description = truncate(description, description_limit)
        lines += ["", escape(description)]
    details = []
    if address:
        details.append(f"{t(lang, 'label_address')} {escape(address)}")
    if phone:
        details.append(f"{t(lang, 'label_phone')} {escape(phone)}")
    if hours:
        details.append(f"{t(lang, 'label_hours')} {escape(hours)}")
    served = format_served_langs(languages)
    if served:
        details.append(f"{t(lang, 'label_languages')} {served}")
    if no_language_note:
        details.append(f"{t(lang, 'label_no_language')} {escape(no_language_note)}")
    if details:
        lines += [""] + details
    if is_verified and admin_review:
        review = truncate(admin_review, ADMIN_REVIEW_LIMIT)
        lines += ["", t(lang, "label_admin_review", brand=escape(brand)) + f" <i>{escape(review)}</i>"]
    if photo_credit:  # автор и лицензия фото с Викисклада — этого требует лицензия
        lines += ["", f"<i>{t(lang, 'label_photo')} {escape(photo_credit)}</i>"]
    return "\n".join(lines)


def fit_card_text(limit, reserved=0, **fields):
    """Карточка, укороченная по описанию так, чтобы вместе с `reserved` символами влезть в `limit`."""
    text = build_card_text(**fields)
    description = fields.get("description") or ""
    if len(text) + reserved <= limit or not description:
        return text
    allowed = len(description)
    while allowed > 40:
        allowed = max(40, allowed - max(20, (len(text) + reserved - limit)))
        text = build_card_text(**{**fields, "description_limit": allowed})
        if len(text) + reserved <= limit:
            return text
    return build_card_text(**{**fields, "description": ""})


def build_links(lang, *, telegram="", instagram="", website="", maps_url=""):
    links = []
    if telegram:
        links.append((t(lang, "btn_telegram"), telegram_url(telegram)))
    if instagram:
        links.append((t(lang, "btn_instagram"), instagram_url(instagram)))
    if website:
        links.append((t(lang, "btn_website"), website))
    if maps_url:
        links.append((t(lang, "btn_route"), maps_url))
    return links
