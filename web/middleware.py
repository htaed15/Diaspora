from django.conf import settings

from catalog.i18n import LANGS

COOKIE = "site_lang"
YEAR = 60 * 60 * 24 * 365


def _from_header(header):
    """Первый подходящий язык из Accept-Language (uk, ru, en)."""
    for part in (header or "").split(","):
        code = part.split(";")[0].strip().lower().split("-")[0]
        if code in LANGS:
            return code
    return ""


class SiteLanguageMiddleware:
    """Язык сайта: ?lang=… (запоминается в cookie) → cookie → язык браузера → SITE_DEFAULT_LANG."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        chosen = request.GET.get("lang", "")
        chosen = chosen if chosen in LANGS else ""
        request.site_lang = (
            chosen
            or (request.COOKIES.get(COOKIE) if request.COOKIES.get(COOKIE) in LANGS else "")
            or _from_header(request.headers.get("Accept-Language"))
            or (settings.SITE_DEFAULT_LANG if settings.SITE_DEFAULT_LANG in LANGS else "ru")
        )
        response = self.get_response(request)
        if chosen:
            response.set_cookie(COOKIE, chosen, max_age=YEAR, samesite="Lax")
        return response
