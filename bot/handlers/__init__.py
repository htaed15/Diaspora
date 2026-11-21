from . import add_business, menu, moderation, my_business, reviews, search


def get_routers():
    """Порядок важен: меню раньше анкет (кнопка меню прерывает анкету),
    поиск последним (ловит свободный текст и старые кнопки)."""
    return [
        moderation.router,
        menu.router,
        add_business.router,
        my_business.router,
        reviews.router,
        search.router,
    ]
