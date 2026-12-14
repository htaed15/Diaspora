"""Аккаунты сайта: один человек — одна запись TelegramUser, у которой может быть Telegram, Google и почта.

Правила:
- вход через Google или по коду из письма находит аккаунт по Google ID или по почте, иначе создаёт новый;
- почта считается подтверждённой в обоих случаях (код пришёл на неё, либо её подтвердил Google),
  поэтому вход через Google и вход по почте с тем же адресом — один аккаунт;
- привязка способа входа, который уже есть у другого аккаунта: если один из двух аккаунтов пустой
  (без объявлений, отзывов, подписок и заявок), они объединяются; если оба с содержимым — отказ,
  такие случаи разбирает админ."""

from django.db import IntegrityError, transaction

from .i18n import LANGS
from .models import TelegramUser


class Blocked(Exception):
    """Аккаунт заблокирован админом."""


CONTENT = ("businesses", "reviews", "promo_requests", "subscriptions", "event_reminders", "complaints")
MOVABLE = ("saved", "contact_clicks")  # мелочи: переносим, что переносится


def has_content(user):
    return any(getattr(user, name).exists() for name in CONTENT)


def _clean_lang(lang):
    return lang if lang in LANGS else ""


def _name_from_email(email):
    return email.split("@")[0][:128]


def _allowed(user):
    if user.is_blocked:
        raise Blocked
    return user


def by_email(email, lang=""):
    """Вход по коду из письма: (пользователь, создан ли)."""
    user = TelegramUser.objects.filter(email=email).first()
    if user:
        return _allowed(user), False
    try:
        return TelegramUser.objects.create(
            email=email, first_name=_name_from_email(email), language=_clean_lang(lang)
        ), True
    except IntegrityError:  # два входа одновременно
        return _allowed(TelegramUser.objects.get(email=email)), False


def by_google(sub, email, name="", lang=""):
    """Вход через Google: (пользователь, создан ли). Почту Google уже подтвердил."""
    user = TelegramUser.objects.filter(google_sub=sub).first()
    if user:
        return _allowed(user), False
    user = TelegramUser.objects.filter(email=email).first() if email else None
    if user:
        _allowed(user)
        user.google_sub = sub
        user.save(update_fields=["google_sub"])
        return user, False
    user = TelegramUser.objects.create(
        google_sub=sub,
        email=email or None,
        first_name=(name or _name_from_email(email or ""))[:128],
        language=_clean_lang(lang),
    )
    return user, True


def _absorb(target, source):
    """Способы входа и мелочи пустого аккаунта source переходят к target, source удаляется."""
    fields = {name: getattr(source, name) for name in ("telegram_id", "google_sub", "email")}
    moved = {"username": source.username, "first_name": source.first_name}
    for name in MOVABLE:
        for row in getattr(source, name).all():
            try:
                with transaction.atomic():
                    type(row).objects.filter(pk=row.pk).update(user=target)
            except IntegrityError:  # у target уже есть такая же запись
                pass
    source.delete()
    changed = []
    for name, value in fields.items():
        if value and not getattr(target, name):
            setattr(target, name, value)
            changed.append(name)
    if fields["telegram_id"] and target.telegram_id == fields["telegram_id"]:
        # имя и @username из Telegram точнее, чем имя из адреса почты
        target.username = moved["username"] or target.username
        target.first_name = moved["first_name"] or target.first_name
        changed += ["username", "first_name"]
    if changed:
        target.save(update_fields=changed)
    return target


@transaction.atomic
def link(user, **identity):
    """Привязывает к аккаунту способ входа: link(user, telegram_id=…), link(user, google_sub=…, email=…)
    или link(user, email=…). Возвращает (итог, аккаунт, под которым человек остаётся):
    'ok' — привязано; 'merged' — объединено с другим аккаунтом (аккаунт может смениться);
    'taken' — способ принадлежит другому аккаунту с объявлениями; 'has' — у аккаунта уже есть другой такой способ."""
    key = "telegram_id" if "telegram_id" in identity else "google_sub" if "google_sub" in identity else "email"
    value = identity[key]
    current = getattr(user, key)
    if current and current != value:
        return "has", user
    other = TelegramUser.objects.select_for_update().filter(**{key: value}).exclude(pk=user.pk).first()
    if other is None and key == "google_sub" and identity.get("email"):
        # тот же адрес у аккаунта, созданного входом по почте, — это тот же человек
        other = TelegramUser.objects.select_for_update().filter(email=identity["email"]).exclude(pk=user.pk).first()
    if other is not None:
        if other.is_blocked:
            return "taken", user
        if not has_content(other):
            user = _absorb(user, other)
            status = "merged"
        elif not has_content(user):
            user = _absorb(other, user)
            status = "merged"
        else:
            return "taken", user
    else:
        status = "ok"
    changed = []
    if not getattr(user, key):
        setattr(user, key, value)
        changed.append(key)
    extra_email = identity.get("email") if key == "google_sub" else None
    if (
        extra_email
        and not user.email
        and not TelegramUser.objects.filter(email=extra_email).exclude(pk=user.pk).exists()
    ):
        user.email = extra_email
        changed.append("email")
    if changed:
        user.save(update_fields=changed)
    return status, user
