"""Тексты сообщений бота-помощника, собранные из данных: карточка объявления, жалоба, заявка, сводка.
Данные от людей экранируются здесь — сообщения уходят с parse_mode=HTML."""

from .cards import stars
from .texts import t
from .utils import escape


def listing_message(item, lang, header="", link=""):
    """Короткая карточка: название, раздел и город, главное (зарплата, дата, цена), начало описания.
    item — словарь из catalog.companion.brief()."""
    lines = [header] if header else []
    lines.append(f"<b>{escape(item['name'])}</b>")
    marks = [
        t(lang, key)
        for key, on in (("mark_partner", item.get("is_partner")), ("mark_verified", item.get("is_verified")))
        if on
    ]
    if marks:
        lines.append(" · ".join(marks))
    place = f"{escape(item['category'])} · {escape(item['city'])}"
    if item.get("rating"):
        place += f" · ★ {item['rating']}"
    lines.append(place)
    if item.get("fact"):
        lines.append(escape(item["fact"]))
    if item.get("description"):
        lines += ["", escape(item["description"])]
    if link:
        lines += ["", link]
    return "\n".join(lines)


def my_listing_text(item, lang):
    """Карточка своего объявления в «Мои объявления»: статус, срок показа, причина отказа, просмотры."""
    lines = [f"<b>{escape(item['name'])}</b>", f"{escape(item['category'])} · {escape(item['city'])}"]
    if item["fact"]:
        lines.append(escape(item["fact"]))
    lines.append(t(lang, "status_line", status=t(lang, "status_" + item["status"])))
    if item["status"] == "expired":
        lines.append(t(lang, "my_expired", date=item["expires"]))
    elif item["expires"] and item["status"] == "approved":
        lines.append(t(lang, "my_expires", date=item["expires"]))
    if item["reason"]:
        lines.append(t(lang, "my_reason", reason=escape(item["reason"])))
    views = t(lang, "my_views", views=item["views"])
    if item["rating"]:
        views += f" · ★ {item['rating']} ({item['rating_count']})"
    lines.append(views)
    return "\n".join(lines)


def complaint_text(complaint, lang):
    key = "cmp_new_review" if complaint["review"] else "cmp_new"
    lines = [t(lang, key, id=complaint["id"], name=escape(complaint["name"]))]
    review = complaint["review"]
    if review:
        lines.append(
            t(
                lang,
                "cmp_review_quote",
                stars=stars(review["rating"]),
                author=escape(review["author"]),
                text=escape(review["text"][:500]) or "—",
            )
        )
    lines.append(t(lang, "cmp_reason", reason=t(lang, "cmp_" + complaint["reason"])))
    if complaint["text"]:
        lines.append(f"«{escape(complaint['text'])}»")
    lines.append(t(lang, "mod_from", owner=escape(complaint["reporter"])))
    return "\n".join(lines)


def promo_text(request, lang):
    return t(
        lang,
        "promo_new",
        id=request["id"],
        kind=t(lang, "promo_" + request["kind"]),
        name=escape(request["name"]) or "—",
        city=escape(request["city"]) or "—",
        user=escape(request["user"]),
    )


def stats_text(stats, lang):
    numbers = {key: value for key, value in stats.items() if key not in {"popular", "days"}}
    lines = [f"<b>{t(lang, 'stats_title', days=stats['days'])}</b>", "", t(lang, "stats_body", **numbers), ""]
    if stats["popular"]:
        lines.append(t(lang, "stats_popular"))
        lines += [f"• {escape(name)} — {views}" for _id, name, views in stats["popular"]]
    else:
        lines.append(t(lang, "stats_no_views"))
    return "\n".join(lines)
