"""Вход на сайт через бота. Пользователь сайта — это TelegramUser; Django-пользователи
(django.contrib.auth) остаются только для админки."""

from functools import wraps
from urllib.parse import urlencode

from django.shortcuts import redirect
from django.utils.http import url_has_allowed_host_and_scheme

from catalog.models import TelegramUser

SESSION_KEY = "tg_user_id"


def get_user(request):
    user_id = request.session.get(SESSION_KEY)
    if not user_id:
        return None
    return TelegramUser.objects.filter(id=user_id, is_blocked=False).first()


def log_in(request, user):
    request.session.cycle_key()  # новый id сессии после входа
    request.session[SESSION_KEY] = user.id


def log_out(request):
    request.session.flush()


def safe_next(request, value, default="/"):
    if value and url_has_allowed_host_and_scheme(
        value, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return value
    return default


def login_required(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if request.tg_user is None:
            return redirect("/login/?" + urlencode({"next": request.get_full_path()}))
        return view(request, *args, **kwargs)

    return wrapper


class SiteUserMiddleware:
    """request.tg_user — вошедший пользователь сайта или None."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.tg_user = get_user(request)
        return self.get_response(request)
