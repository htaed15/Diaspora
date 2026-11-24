from django.conf import settings
from django.utils import translation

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


class SecurityHeadersMiddleware:
    """Дополнительная защита страниц сайта. Основная защита от вставки чужого кода (XSS) — экранирование
    в шаблонах; эти правила ограничивают вред, если вставка всё же случится:
    - чужой сайт не может показать наш во фрейме (подмена кнопок);
    - формы отправляются только на наш сайт (нельзя увести пароль или отзыв на чужой адрес);
    - нельзя подменить базовый адрес ссылок и встроить плагины."""

    POLICY = "base-uri 'self'; form-action 'self'; frame-ancestors 'none'; object-src 'none'"

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        response.headers.setdefault("Content-Security-Policy", self.POLICY)
        return response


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
        if request.path.startswith("/" + settings.ADMIN_PATH):
            return self.get_response(request)  # админка всегда на LANGUAGE_CODE
        # встроенные сообщения Django (ошибки форм) — на языке сайта
        with translation.override(request.site_lang):
            response = self.get_response(request)
        if chosen:
            response.set_cookie(COOKIE, chosen, max_age=YEAR, samesite="Lax")
        return response
