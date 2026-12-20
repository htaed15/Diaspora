"""Вход без Telegram — по коду из письма и через Google — и привязка способов входа в кабинете.
Вход через бота остаётся в views_account (login_view, login_check)."""

import ipaddress
import logging
import secrets
from datetime import timedelta
from html import escape

from django.conf import settings
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.http import Http404
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.crypto import constant_time_compare
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from catalog import accounts, companion, mail
from catalog.models import EmailLogin, SiteLogin

from . import brand, google, telegram
from .auth import log_in, login_required, safe_next
from .texts import tr
from .views_account import LINK_SESSION, LOGIN_SESSION, NEXT_SESSION, _remember_language, link_note, login_context

logger = logging.getLogger(__name__)

EMAIL_SESSION = "email_login_id"
GOOGLE_SESSION = "google_login"

CODE_PAUSE = timedelta(seconds=60)  # новый код на тот же адрес — не чаще раза в минуту
CODES_PER_EMAIL = 5  # в час на один адрес
CODES_PER_IP = 15  # в час с одного адреса в сети


def _client_ip(request):
    """Адрес посетителя: последнюю запись X-Forwarded-For дописывает наш веб-сервер, ей можно верить."""
    raw = request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[-1].strip() or request.META.get("REMOTE_ADDR", "")
    try:
        return str(ipaddress.ip_address(raw))
    except ValueError:
        return None


def _finish(request, identity, find):
    """Конец входа по почте или через Google. Кто уже вошёл (пришёл из кабинета) — тому способ входа
    привязывается к аккаунту; остальные входят."""
    lang = request.site_lang
    current = request.tg_user
    if current is not None:
        status, user = accounts.link(current, **identity)
        link_note(request, status)
        if user.id != current.id:
            log_in(request, user)
        return redirect("/my/")
    try:
        user, _created = find()
    except accounts.Blocked:
        messages.error(request, tr(lang, "login_blocked"))
        return redirect("/login/")
    next_url = safe_next(request, request.session.pop(NEXT_SESSION, "/"))
    log_in(request, user)
    _remember_language(request, user)
    companion.remember_login(user)
    return redirect(next_url)


# --- код из письма -------------------------------------------------------------------


def _email_error(address, ip):
    """Ключ текста с причиной, почему код отправить нельзя; пустая строка — можно."""
    try:
        if len(address) > 254:
            raise ValidationError("too long")
        validate_email(address)
    except ValidationError:
        return "login_email_bad"
    now = timezone.now()
    hour = EmailLogin.objects.filter(created_at__gte=now - timedelta(hours=1))
    if hour.filter(email=address, created_at__gte=now - CODE_PAUSE).exists():
        return "login_email_wait"
    if hour.filter(email=address).count() >= CODES_PER_EMAIL or (ip and hour.filter(ip=ip).count() >= CODES_PER_IP):
        return "login_email_many"
    if EmailLogin.objects.filter(created_at__gte=now - timedelta(days=1)).count() >= settings.EMAIL_CODES_PER_DAY:
        return "login_email_off"
    return ""


@require_POST
def email_start(request):
    """Адрес почты → письмо с кодом → страница для кода."""
    if not mail.enabled():
        raise Http404
    lang = request.site_lang
    address = mail.normalize(request.POST.get("email"))
    ip = _client_ip(request)
    error = _email_error(address, ip)
    if error == "login_email_wait":
        waiting = EmailLogin.objects.filter(
            id=request.session.get(EMAIL_SESSION), email=address, used_at__isnull=True
        ).first()
        if waiting and not waiting.is_expired():
            return redirect("/login/email/code/")  # код на этот адрес уже ушёл — остаётся его ввести
    if not error:
        login, code = EmailLogin.issue(address, ip)
        brand = settings.PROJECT_NAME
        text = tr(lang, "mail_code_text", code=code, brand=brand)
        big = f'<b style="font-size:26px;letter-spacing:3px">{code}</b>'
        html = "<p>" + escape(text).replace(code, big, 1).replace("\n", "<br>") + "</p>"
        if mail.send(address, tr(lang, "mail_code_subject", code=code, brand=brand), text, html):
            request.session[EMAIL_SESSION] = login.id
            return redirect("/login/email/code/")
        login.delete()  # письмо не ушло — попытку не засчитываем
        error = "login_email_failed"
    if request.tg_user:
        messages.error(request, tr(lang, error))
        return redirect("/my/")
    context = {**login_context(request), "email_error": tr(lang, error), "email_value": address}
    return render(request, "web/login.html", context)


@require_http_methods(["GET", "POST"])
def email_code(request):
    """Страница для кода из письма."""
    lang = request.site_lang
    back = "/my/" if request.tg_user else "/login/"
    login = EmailLogin.objects.filter(id=request.session.get(EMAIL_SESSION)).first()
    if login is None:
        return redirect(back)
    error = ""
    if request.method == "POST":
        result = login.check_code(request.POST.get("code", ""))
        if result == "ok":
            request.session.pop(EMAIL_SESSION, None)
            return _finish(request, {"email": login.email}, lambda: accounts.by_email(login.email, lang))
        if result == "wrong":
            error = tr(lang, "login_code_wrong", left=EmailLogin.MAX_ATTEMPTS - login.attempts)
    if not error and (login.used_at or login.is_expired() or login.attempts >= EmailLogin.MAX_ATTEMPTS):
        request.session.pop(EMAIL_SESSION, None)
        messages.error(request, tr(lang, "login_code_expired"))
        return redirect(back)
    return render(
        request,
        "web/login_code.html",
        {
            "code_text": tr(lang, "login_code_text", email=login.email),
            "error": error,
            "back": back,
            "noindex": True,
        },
    )


# --- Google --------------------------------------------------------------------------


def _google_return(request):
    """Адрес возврата — он же вписан в Google Cloud Console; должен совпадать буква в букву."""
    site = settings.SITE_URL.rstrip("/")
    base = site if site.startswith("http") else request.build_absolute_uri("/").rstrip("/")
    return f"{base}/login/google/callback/"


@require_GET
def google_start(request):
    if not google.enabled():
        raise Http404
    state, nonce = secrets.token_urlsafe(24), secrets.token_urlsafe(24)
    request.session[GOOGLE_SESSION] = {"state": state, "nonce": nonce}
    return redirect(google.auth_url(_google_return(request), state, nonce, request.site_lang))


@require_GET
def google_callback(request):
    if not google.enabled():
        raise Http404
    lang = request.site_lang
    back = "/my/" if request.tg_user else "/login/"
    saved = request.session.pop(GOOGLE_SESSION, None) or {}
    if request.GET.get("error") == "access_denied":
        return redirect(back)  # человек сам отказался на странице Google
    state, code = request.GET.get("state", ""), request.GET.get("code", "")
    if not code or not state or not constant_time_compare(state, saved.get("state", "-")):
        # Причина нужна в журнале: человеку во всех случаях показана одна и та же фраза.
        if request.GET.get("error"):
            reason = "Google вернул ошибку " + "".join(
                ch for ch in request.GET["error"][:60] if ch.isalnum() or ch == "_"
            )
        elif not saved:
            reason = "в сессии нет начатого входа — возврат пришёл без cookie или повторно"
        elif not code:
            reason = "в адресе возврата нет кода"
        else:
            reason = "метка входа (state) не совпала"
        logger.warning("Вход через Google не удался: %s", reason)
        messages.error(request, tr(lang, "login_google_failed"))
        return redirect(back)
    try:
        who = google.identity(code, _google_return(request), saved.get("nonce", ""))
    except google.GoogleError as error:
        logger.warning("Вход через Google не удался: %s", error)
        messages.error(request, tr(lang, "login_google_failed"))
        return redirect(back)
    return _finish(
        request,
        {"google_sub": who["sub"], "email": who["email"]},
        lambda: accounts.by_google(who["sub"], who["email"], who["name"], lang),
    )


# --- привязка Telegram к аккаунту без него --------------------------------------------------


@login_required
def link_telegram(request):
    """Та же страница с кнопкой бота, что и при входе, но подтверждение в боте привязывает Telegram
    к аккаунту, в который человек уже вошёл (см. login_check)."""
    if request.tg_user.telegram_id or not telegram.bot_username():
        return redirect("/my/")
    login = SiteLogin.start()
    request.session[LOGIN_SESSION] = login.token
    request.session[LINK_SESSION] = login.token
    return render(
        request,
        "web/login.html",
        {
            "link": True,
            "bot_url": telegram.bot_link(f"login_{login.token}"),
            "icons": brand.icons(),
            "noindex": True,
        },
    )
