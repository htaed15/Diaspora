from django.conf import settings


def is_auth_only():
    """BOT_MODE=auth: бот только подтверждает вход на сайт (см. handlers/auth_only.py)."""
    return settings.BOT_MODE != "full"


def get_routers():
    """Порядок важен. Модерация — первой: кнопки «Одобрить / Отклонить» в заявках работают в обоих режимах.
    В полном режиме меню идёт раньше анкет (кнопка меню прерывает анкету),
    поиск — последним (ловит свободный текст и старые кнопки)."""
    from . import moderation

    if is_auth_only():
        from . import auth_only as auth_handlers

        return [moderation.router, auth_handlers.router]

    from . import add_business, menu, my_business, reviews, search

    return [
        moderation.router,
        menu.router,
        add_business.router,
        my_business.router,
        reviews.router,
        search.router,
    ]
