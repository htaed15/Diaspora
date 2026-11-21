from aiogram import BaseMiddleware

from . import db


class UserMiddleware(BaseMiddleware):
    """Загружает пользователя из базы и передаёт его в хендлеры как аргумент `user`.
    Заблокированных пользователей молча игнорирует."""

    async def __call__(self, handler, event, data):
        chat = data.get("event_chat")
        if chat is not None and chat.type != "private":
            return None  # бот работает только в личке; в чатах сообщества он молчит
        from_user = data.get("event_from_user")
        if from_user is None or from_user.is_bot:
            return await handler(event, data)
        user = await db.ensure_user(from_user.id, from_user.username, from_user.first_name)
        if user.is_blocked:
            return None
        data["user"] = user
        return await handler(event, data)
