from django.conf import settings

from catalog.i18n import LANG_NAMES, LANGS

from . import telegram
from .texts import all_texts


def site(request):
    """Общий контекст шаблонов сайта: язык, тексты, ссылки на бота."""
    lang = getattr(request, "site_lang", settings.SITE_DEFAULT_LANG)
    lang_links = []
    for code in LANGS:
        params = request.GET.copy()
        params["lang"] = code
        params.pop("page", None)
        lang_links.append({"code": code, "label": LANG_NAMES[code], "url": "?" + params.urlencode(), "active": code == lang})
    return {
        "lang": lang,
        "T": all_texts(lang, settings.PROJECT_NAME),
        "brand": settings.PROJECT_NAME,
        "lang_links": lang_links,
        "bot_url": telegram.bot_link(),
        "add_url": telegram.bot_link("add"),
        "privacy_url": settings.PRIVACY_URL,
        "support_contact": settings.SUPPORT_CONTACT,
    }
