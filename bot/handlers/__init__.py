from django.conf import settings


def is_auth_only():
    """BOT_MODE=auth: бот — помощник сайта (вход, уведомления, подписки), без каталога в чате.
    См. handlers/auth_only.py и соседние owner.py, subs.py, rating.py, admin.py, inline.py."""
    return settings.BOT_MODE != "full"


def get_routers():
    """Порядок важен. Модерация — первой: кнопки «Одобрить / Отклонить» в заявках работают в обоих режимах.
    Бот-помощник: auth_only — последним, он отвечает на всё, что не разобрали остальные.
    В полном режиме меню идёт раньше анкет (кнопка меню прерывает анкету),
    поиск — последним (ловит свободный текст и старые кнопки)."""
    from . import moderation

    if is_auth_only():
        from . import admin, inline, owner, rating, subs
        from . import auth_only as auth_handlers

        return [
            moderation.router,
            admin.router,
            owner.router,
            subs.router,
            rating.router,
            inline.router,
            auth_handlers.router,
        ]

    from . import add_business, menu, my_business, reviews, search

    return [
        moderation.router,
        menu.router,
        add_business.router,
        my_business.router,
        reviews.router,
        search.router,
    ]
