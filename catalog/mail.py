"""Письма сайта: код входа и уведомления тем, у кого нет Telegram.

Отправка идёт через обычную почту Django (django.core.mail): в тестах письма попадают в mail.outbox,
на сервере — в почтовый сервис. ResendBackend отправляет письмо одним запросом HTTPS: почтовые порты
(25, 465, 587) у хостинга закрыты, а этот путь работает всегда."""

import json
import logging
import re
import urllib.error
import urllib.request
from html import escape, unescape

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.core.mail.backends.base import BaseEmailBackend

logger = logging.getLogger(__name__)

SUBJECT_MAX = 120


class MailError(Exception):
    pass


class ResendBackend(BaseEmailBackend):
    """Почтовый сервис Resend: POST https://api.resend.com/emails с ключом в заголовке Authorization.
    Сервис отклоняет запросы без заголовка User-Agent (ответ 403), поэтому он задан явно."""

    URL = "https://api.resend.com/emails"

    def send_messages(self, email_messages):
        sent = 0
        for message in email_messages or []:
            payload = {
                "from": message.from_email,
                "to": list(message.to),
                "subject": message.subject,
                "text": message.body,
            }
            html = next((body for body, kind in getattr(message, "alternatives", []) if kind == "text/html"), "")
            if html:
                payload["html"] = html
            request = urllib.request.Request(
                self.URL,
                data=json.dumps(payload).encode("utf-8"),
                method="POST",
                headers={
                    "Authorization": f"Bearer {settings.EMAIL_API_KEY}",
                    "Content-Type": "application/json",
                    "User-Agent": "site-mailer/1.0",
                },
            )
            try:
                with urllib.request.urlopen(request, timeout=settings.EMAIL_TIMEOUT or 10) as response:  # noqa: S310
                    response.read()
                sent += 1
            except urllib.error.HTTPError as error:
                detail = error.read().decode("utf-8", "replace")[:300]
                if not self.fail_silently:
                    raise MailError(f"почтовый сервис ответил {error.code}: {detail}") from error
            except OSError as error:
                if not self.fail_silently:
                    raise MailError(f"почтовый сервис недоступен: {error}") from error
        return sent


def enabled():
    return bool(settings.MAIL_ENABLED)


def normalize(address):
    """Адрес в том виде, в каком он хранится и сравнивается: без пробелов, строчными буквами."""
    return (address or "").strip().lower()


def page(body_html):
    """Простая вёрстка письма: название сайта, текст, подпись. Без картинок и внешних стилей —
    так письмо одинаково выглядит в любой почте и реже попадает в спам."""
    brand = escape(settings.PROJECT_NAME)
    site = settings.SITE_URL.rstrip("/")
    footer = f'<a href="{escape(site)}" style="color:#6b7280">{escape(site.split("://")[-1])}</a>' if site else brand
    return (
        '<div style="font-family:Arial,Helvetica,sans-serif;font-size:16px;line-height:1.5;color:#111827;'
        'max-width:520px;margin:0 auto;padding:24px 16px">'
        f'<p style="font-size:18px;font-weight:bold;color:#2563eb;margin:0 0 16px">{brand}</p>'
        f"{body_html}"
        '<p style="font-size:13px;color:#6b7280;margin:24px 0 0;border-top:1px solid #e5e7eb;padding-top:12px">'
        f"{footer}</p>"
        "</div>"
    )


def send(to, subject, text, html=""):
    """True — письмо принято к отправке. Ошибки почтового сервиса не поднимаются выше: пишутся в журнал."""
    if not enabled() or not to:
        return False
    message = EmailMultiAlternatives(subject=" ".join(subject.split())[:SUBJECT_MAX], body=text, to=[to])
    if html:
        message.attach_alternative(page(html), "text/html")
    try:
        return message.send() > 0
    except Exception:  # noqa: BLE001 — письмо не должно ронять вход или воркер
        # с трассировкой: сбой почты — это поломка настройки или сервиса, о ней нужно узнать (адрес в журнал не пишем)
        logger.exception("Письмо не отправлено")
        return False


TAG = re.compile(r"<[^>]+>")
BARE_URL = re.compile(r"""(?<![">=])(https?://[^\s<]+)""")


def send_chat_text(to, text, links=()):
    """Сообщение, написанное для чата бота (разметка Telegram: <b>, <i>, <a href>), — письмом.
    Тема — первая строка; кнопки-ссылки из-под сообщения (links: пары «подпись, адрес») идут строками в конце."""
    plain = unescape(TAG.sub("", text)).strip()
    if not plain:
        return False
    subject = plain.splitlines()[0]
    html = "<p>" + BARE_URL.sub(r'<a href="\1">\1</a>', text.strip()).replace("\n", "<br>") + "</p>"
    for label, url in links:
        plain += f"\n\n{label}: {url}"
        html += f'<p><a href="{escape(url)}">{escape(label)}</a></p>'
    return send(to, subject, plain, html)
