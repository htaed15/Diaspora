from collections import defaultdict
from pathlib import Path
from urllib.parse import quote

from django.conf import settings
from django.db.models import Count
from django.utils.functional import cached_property

from catalog import queries
from catalog.i18n import LANG_NAMES, LANGS
from catalog.models import Category, CategoryGroup

from . import og, seo, telegram
from .auth import safe_next
from .location import get_place
from .texts import all_texts, tr


def _assets_version():
    """Метка для ссылок на site.css и site.js: после обновления сайта браузер берёт свежие файлы, а не старые из
    памяти."""
    folder = Path(__file__).resolve().parent / "static" / "web"
    try:
        return str(int(max((folder / name).stat().st_mtime for name in ("site.css", "site.js", "form.js"))))
    except OSError:
        return "1"


def nav_login_url(request):
    """Ссылка «Войти» в шапке: после входа человек возвращается на страницу, с которой ушёл.

    На страницах входа берём адрес возврата, с которым человек туда пришёл. Иначе ссылка вела бы
    на страницу входа с возвратом на страницу входа — и с каждым переходом на уровень глубже:
    по такой цепочке без конца ходили роботы, и каждый их запрос заводил одноразовый код входа.
    """
    if request.path.startswith("/login/"):
        target = safe_next(request, request.GET.get("next"), default="")
        if target.startswith("/login"):
            target = ""
    else:
        target = request.get_full_path()
    return "/login/?next=" + quote(target, safe="/") if target else "/login/"


def site(request):
    """Общий контекст шаблонов сайта: язык, тексты, ссылки на бота."""
    lang = getattr(request, "site_lang", settings.SITE_DEFAULT_LANG)
    lang_links = []
    for code in LANGS:
        params = request.GET.copy()
        params["lang"] = code
        params.pop("page", None)
        lang_links.append(
            {"code": code, "label": LANG_NAMES[code], "url": "?" + params.urlencode(), "active": code == lang}
        )
    return {
        "lang": lang,
        "T": all_texts(lang, settings.PROJECT_NAME),
        "brand": settings.PROJECT_NAME,
        "lang_links": lang_links,
        # бот-помощник (BOT_MODE=auth): общей ссылки на бота нет — только вход, «Подписаться» и «Напомнить»
        "bot_url": telegram.bot_link() if settings.BOT_MODE == "full" else "",
        "add_url": "/my/new/",
        "nav_login_url": nav_login_url(request),  # не login_url: так зовётся ссылка в отзывах
        "privacy_url": "/privacy/",
        "support_contact": settings.SUPPORT_CONTACT,
        # какие способы входа включены ключами в .env: от этого зависят кабинет и политика конфиденциальности
        "google_enabled": bool(settings.GOOGLE_LOGIN),
        "mail_enabled": bool(settings.MAIL_ENABLED),
        "site_user": _user_label(getattr(request, "tg_user", None)),
        "place": get_place(request),
        "assets_v": _assets_version(),  # два обращения к диску на страницу — недорого
        "catalog_menu": CatalogMenu(request, lang),
        # картинка-превью для ссылок на страницы без своей (у объявлений — фото или своя картинка)
        # v — номер оформления визитки: с новым номером соцсети скачивают новую картинку, а не показывают старую
        "og_default": seo.site_base(request) + f"/og.jpg?lang={lang}&v={og.SITE_VERSION}" if og.available() else "",
        **seo.page_links(request),
    }


# Надразделы, для которых нарисован значок (web/templates/web/_icons.html); остальным достаётся «other».
GROUP_ICONS = frozenset({"venues", "masters", "services", "transport", "places", "events", "jobs", "housing"})


class CatalogMenu:
    """Каталог для кнопки «Каталог»: надразделы → разделы → подкатегории с числом заведений
    в выбранных стране и городе. Считается при первом обращении из шаблона."""

    def __init__(self, request, lang):
        self.request = request
        self.lang = lang

    @cached_property
    def groups(self):
        place = get_place(self.request)
        if place.country is None:
            return []
        qs = queries.published().filter(country=place.country)
        if place.city:
            qs = qs.filter(city=place.city)
        main = dict(qs.values_list("category_id").annotate(n=Count("id")).order_by())
        counts = queries.category_counts(qs)  # с дополнительными подразделами объявлений
        categories = list(Category.objects.order_by("order", "name_uk"))
        in_children = defaultdict(int)
        children = defaultdict(list)
        for c in categories:
            if c.parent_id:
                # раздел считаем по основной категории: объявление в двух его подразделах — одно
                in_children[c.parent_id] += main.get(c.id, 0)
                # посетителям — только подразделы, где есть объявления (в анкете видны все)
                if c.is_active and counts.get(c.id, 0):
                    children[c.parent_id].append(c)
        by_group = defaultdict(list)
        for s in categories:
            if s.parent_id is None and s.is_active:
                by_group[s.group_id].append(
                    {
                        "slug": s.slug,
                        "label": s.get_name(self.lang),
                        "count": main.get(s.id, 0) + in_children[s.id],
                        "subs": [
                            {"slug": c.slug, "label": c.get_name(self.lang), "count": counts.get(c.id, 0)}
                            for c in children[s.id]
                        ],
                    }
                )
        result = []
        shown = set()
        for g in CategoryGroup.objects.filter(is_active=True).order_by("order", "name_uk"):
            sections = by_group.get(g.id)
            if sections:
                shown.add(g.id)
                result.append(
                    {
                        "slug": g.slug,
                        "icon": g.slug if g.slug in GROUP_ICONS else "other",
                        "label": g.get_name(self.lang),
                        "count": sum(x["count"] for x in sections),
                        "sections": sections,
                    }
                )
        # разделы без надраздела (или в выключенном) — в конце, в «Другом»
        loose = [x for group_id, sections in by_group.items() if group_id not in shown for x in sections]
        if loose:
            result.append(
                {
                    "slug": "",
                    "icon": "other",
                    "label": tr(self.lang, "cat_other"),
                    "count": sum(x["count"] for x in loose),
                    "sections": loose,
                }
            )
        return result


def _user_label(user):
    if user is None:
        return None
    return {"name": user.display_name()}
