"""Перевод описаний и названий через Anthropic Messages API (aiohttp уже есть в зависимостях aiogram)."""

import json
import logging

import aiohttp

from catalog.i18n import LANG_ENGLISH_NAMES

logger = logging.getLogger(__name__)

API_URL = "https://api.anthropic.com/v1/messages"
API_VERSION = "2023-06-01"

SYSTEM_PROMPT = (
    "You translate listings for a directory of small businesses. "
    "Translate the user's text from {source} to {target}. "
    "Keep business names, brand names, addresses, phone numbers, URLs, prices and opening hours unchanged. "
    "Keep the line breaks and the tone. Reply with the translation only, without quotes or comments."
)

NAME_PROMPT = (
    "You translate the names of listings in a directory of small businesses from {source} to {target}. "
    "Translate only the descriptive words, for example «Салон красоты» → «Beauty salon». "
    "Keep proper names, personal names, brand names and anything in quotation marks exactly as written: "
    "do not translate or transliterate them, and keep the quotation marks. "
    "If the whole name is a proper name, return it unchanged. "
    "Reply with the name only, on one line, without comments."
)
NAME_LIMIT = 150  # как у поля названия


class Translator:
    def __init__(self, api_key, model, timeout=60):
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        self.last_error = ""  # почему не удался последний перевод; пусто — удался (видно в админке)

    @property
    def enabled(self):
        return bool(self.api_key)

    async def translate(self, text, source, target):
        """Перевод описания или None при ошибке. Ошибки пишутся в лог, исключения не пробрасываются."""
        if not self.enabled or not text or source == target:
            return None
        return await self._ask(SYSTEM_PROMPT, text, source, target, max_tokens=2000)

    async def translate_name(self, name, source, target):
        """Название объявления на другом языке или None при ошибке. Переводится только описательная
        часть; имена собственные остаются как написаны (решение владельца от 15.12.2026)."""
        if not self.enabled or not name or source == target:
            return None
        result = await self._ask(NAME_PROMPT, name, source, target, max_tokens=200)
        return result.splitlines()[0].strip()[:NAME_LIMIT] if result else None

    async def _ask(self, prompt, text, source, target, max_tokens):
        payload = {
            "model": self.model,
            "max_tokens": max_tokens,
            "system": prompt.format(source=LANG_ENGLISH_NAMES[source], target=LANG_ENGLISH_NAMES[target]),
            "messages": [{"role": "user", "content": text}],
        }
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": API_VERSION,
            "content-type": "application/json",
        }
        try:
            timeout = aiohttp.ClientTimeout(total=self.timeout)
            async with (
                aiohttp.ClientSession(timeout=timeout) as session,
                session.post(API_URL, json=payload, headers=headers) as response,
            ):
                if response.status != 200:
                    body = await response.text()
                    logger.warning("Перевод %s→%s: HTTP %s %s", source, target, response.status, body[:300])
                    self.last_error = f"HTTP {response.status}: {_error_message(body)}"
                    return None
                data = await response.json()
        except (aiohttp.ClientError, TimeoutError) as error:
            logger.warning("Перевод %s→%s: %s", source, target, error)
            self.last_error = str(error)[:150] or type(error).__name__
            return None
        parts = [block.get("text", "") for block in data.get("content", []) if block.get("type") == "text"]
        result = "".join(parts).strip()
        self.last_error = "" if result else "пустой ответ"
        return result or None


def _error_message(body):
    """Короткая причина из ответа API: «invalid x-api-key», «credit balance is too low»…"""
    try:
        message = json.loads(body)["error"]["message"]
    except (ValueError, KeyError, TypeError):
        message = body
    return str(message).strip()[:150]
