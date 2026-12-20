"""Вход через Google по стандарту OpenID Connect, серверный путь («authorization code»).

Браузер уходит на страницу Google и возвращается с одноразовым кодом; сервер сам, по HTTPS и с секретом
приложения, меняет код на удостоверение (ID token) и читает из него, кто вошёл. Удостоверение получено
от Google напрямую, поэтому его подпись отдельно не проверяется — проверяются издатель, получатель, срок
и одноразовая метка (nonce), которую мы сами выдали этому браузеру."""

import base64
import binascii
import json
import time
import urllib.error
import urllib.parse
import urllib.request

from django.conf import settings
from django.utils.crypto import constant_time_compare

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
ISSUERS = {"https://accounts.google.com", "accounts.google.com"}
CLOCK_SKEW = 60  # секунд: часы сервера и Google могут немного расходиться


class GoogleError(Exception):
    pass


def enabled():
    return bool(settings.GOOGLE_LOGIN)


def auth_url(redirect_uri, state, nonce, lang=""):
    params = {
        "client_id": settings.GOOGLE_CLIENT_ID,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "nonce": nonce,
        "prompt": "select_account",  # человек видит, каким аккаунтом входит, и может выбрать другой
    }
    if lang:
        params["hl"] = lang
    return f"{AUTH_URL}?{urllib.parse.urlencode(params)}"


def _exchange(code, redirect_uri):
    body = urllib.parse.urlencode(
        {
            "code": code,
            "client_id": settings.GOOGLE_CLIENT_ID,
            "client_secret": settings.GOOGLE_CLIENT_SECRET,
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
        }
    ).encode("ascii")
    request = urllib.request.Request(
        TOKEN_URL, data=body, method="POST", headers={"Content-Type": "application/x-www-form-urlencoded"}
    )
    try:
        with urllib.request.urlopen(request, timeout=8) as response:  # noqa: S310 — адрес фиксированный
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        # Google отвечает JSON в несколько строк, а журнал сервера читают построчно: причина идёт одной строкой
        answer = " ".join(error.read().decode("utf-8", "replace").split())
        raise GoogleError(f"Google отклонил код: {error.code} {answer[:200]}") from error
    except (OSError, ValueError) as error:
        raise GoogleError(f"нет ответа Google: {error}") from error


def _claims(id_token):
    try:
        payload = id_token.split(".")[1]
        return json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    except (AttributeError, IndexError, ValueError, binascii.Error) as error:
        raise GoogleError("удостоверение Google не читается") from error


def identity(code, redirect_uri, nonce):
    """Кто вошёл: {'sub': постоянный номер аккаунта Google, 'email': подтверждённая почта или '', 'name': имя}."""
    claims = _claims(_exchange(code, redirect_uri).get("id_token"))
    audience = claims.get("aud")
    if claims.get("iss") not in ISSUERS:
        raise GoogleError("удостоверение выдано не Google")
    if audience != settings.GOOGLE_CLIENT_ID and not (
        isinstance(audience, list) and settings.GOOGLE_CLIENT_ID in audience
    ):
        raise GoogleError("удостоверение выдано другому приложению")
    if not isinstance(claims.get("exp"), (int, float)) or claims["exp"] < time.time() - CLOCK_SKEW:
        raise GoogleError("удостоверение просрочено")
    if not nonce or not constant_time_compare(str(claims.get("nonce", "")), nonce):
        raise GoogleError("удостоверение от другого входа")
    sub = str(claims.get("sub") or "")
    if not sub or len(sub) > 64:
        raise GoogleError("в удостоверении нет номера аккаунта")
    email = str(claims.get("email") or "").strip().lower()
    if claims.get("email_verified") not in (True, "true"):
        email = ""  # неподтверждённый адрес нельзя считать адресом человека
    return {"sub": sub, "email": email[:254], "name": str(claims.get("given_name") or claims.get("name") or "")[:128]}
