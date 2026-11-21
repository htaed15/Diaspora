"""Перевод описаний через Anthropic Messages API (aiohttp уже есть в зависимостях aiogram)."""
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


class Translator:
    def __init__(self, api_key, model, timeout=60):
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    @property
    def enabled(self):
        return bool(self.api_key)

    async def translate(self, text, source, target):
        """Перевод или None при ошибке. Ошибки пишутся в лог, исключения не пробрасываются."""
        if not self.enabled or not text or source == target:
            return None
        payload = {
            "model": self.model,
            "max_tokens": 2000,
            "system": SYSTEM_PROMPT.format(source=LANG_ENGLISH_NAMES[source], target=LANG_ENGLISH_NAMES[target]),
            "messages": [{"role": "user", "content": text}],
        }
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": API_VERSION,
            "content-type": "application/json",
        }
        try:
            timeout = aiohttp.ClientTimeout(total=self.timeout)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.post(API_URL, json=payload, headers=headers) as response:
                    if response.status != 200:
                        body = await response.text()
                        logger.warning("Перевод %s→%s: HTTP %s %s", source, target, response.status, body[:300])
                        return None
                    data = await response.json()
        except (aiohttp.ClientError, TimeoutError) as error:
            logger.warning("Перевод %s→%s: %s", source, target, error)
            return None
        parts = [block.get("text", "") for block in data.get("content", []) if block.get("type") == "text"]
        result = "".join(parts).strip()
        return result or None
