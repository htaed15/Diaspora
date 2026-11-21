"""Тексты сайта на трёх языках. Без зависимостей от Django.
{brand} подставляется автоматически (название платформы)."""

TEXTS = {
    "nav_add": {"uk": "Додати бізнес", "ru": "Добавить бизнес", "en": "Add your business"},
    "hero_title": {
        "uk": "Заклади й послуги поруч — вашою мовою",
        "ru": "Заведения и услуги рядом — на вашем языке",
        "en": "Places and services nearby — in your language",
    },
    "hero_sub": {
        "uk": "Перукарі, лікарі, перевізники, майстри, кафе й не тільки. Справжні відгуки та перевірені місця.",
        "ru": "Парикмахеры, врачи, перевозчики, мастера, кафе и не только. Настоящие отзывы и проверенные места.",
        "en": "Hairdressers, doctors, movers, repair pros, cafés and more. Real reviews and verified places.",
    },
    "search_placeholder": {
        "uk": "Що шукаєте? Наприклад, перукар",
        "ru": "Что ищете? Например, парикмахер",
        "en": "What are you looking for? E.g. hairdresser",
    },
    "btn_search": {"uk": "Знайти", "ru": "Найти", "en": "Search"},
    "city_all": {"uk": "Усі міста", "ru": "Все города", "en": "All cities"},
    "sections_title": {"uk": "Розділи", "ru": "Разделы", "en": "Categories"},
    "partners_title": {
        "uk": "Партнери зі спецпропозиціями",
        "ru": "Партнёры со спецпредложениями",
        "en": "Partners with special offers",
    },
    "new_title": {"uk": "Нові в каталозі", "ru": "Новые в каталоге", "en": "New in the directory"},
    "cta_title": {"uk": "У вас свій бізнес?", "ru": "У вас свой бизнес?", "en": "Own a business?"},
    "cta_text": {
        "uk": "Додайте його в каталог безкоштовно — через Telegram-бот, за 3 хвилини. Фото, відео, опис — усе, що потрібно клієнтам.",
        "ru": "Добавьте его в каталог бесплатно — через Telegram-бот, за 3 минуты. Фото, видео, описание — всё, что нужно клиентам.",
        "en": "List it for free via our Telegram bot in 3 minutes. Photos, videos, description — everything customers need.",
    },
    "cta_btn": {"uk": "Додати через Telegram", "ru": "Добавить через Telegram", "en": "Add via Telegram"},
    "found": {"uk": "Знайдено: {count}", "ru": "Найдено: {count}", "en": "Found: {count}"},
    "nothing": {
        "uk": "Тут поки нікого немає. Знаєте хорошого майстра? Розкажіть йому про {brand}!",
        "ru": "Здесь пока никого нет. Знаете хорошего мастера? Расскажите ему о {brand}!",
        "en": "Nobody here yet. Know someone good? Tell them about {brand}!",
    },
    "all_in_section": {"uk": "Усе в розділі", "ru": "Всё в разделе", "en": "Everything"},
    "search_title": {"uk": "Пошук «{query}»", "ru": "Поиск «{query}»", "en": "Search “{query}”"},
    "reviews_title": {"uk": "Відгуки", "ru": "Отзывы", "en": "Reviews"},
    "reviews_empty": {
        "uk": "Відгуків поки немає — станьте першим!",
        "ru": "Отзывов пока нет — станьте первым!",
        "en": "No reviews yet — be the first!",
    },
    "reviews_count": {"uk": "відгуків: {count}", "ru": "отзывов: {count}", "en": "reviews: {count}"},
    "btn_review": {"uk": "Залишити відгук у Telegram", "ru": "Оставить отзыв в Telegram", "en": "Leave a review in Telegram"},
    "btn_open_bot": {"uk": "Відкрити в Telegram", "ru": "Открыть в Telegram", "en": "Open in Telegram"},
    "contacts": {"uk": "Контакти", "ru": "Контакты", "en": "Contacts"},
    "phone": {"uk": "Телефон", "ru": "Телефон", "en": "Phone"},
    "address": {"uk": "Адреса", "ru": "Адрес", "en": "Address"},
    "hours": {"uk": "Години роботи", "ru": "Часы работы", "en": "Opening hours"},
    "languages": {"uk": "Мови обслуговування", "ru": "Языки обслуживания", "en": "Languages spoken"},
    "website": {"uk": "Сайт", "ru": "Сайт", "en": "Website"},
    "route": {"uk": "Маршрут", "ru": "Маршрут", "en": "Directions"},
    "offer_title": {
        "uk": "Пропозиція для клієнтів {brand}",
        "ru": "Предложение для клиентов {brand}",
        "en": "Offer for {brand} customers",
    },
    "admin_review_title": {
        "uk": "Відгук {brand} після перевірки",
        "ru": "Отзыв {brand} после проверки",
        "en": "{brand} review after a visit",
    },
    "no_language_title": {
        "uk": "Як обслуговують без угорської",
        "ru": "Как обслуживают без венгерского",
        "en": "Getting served without Hungarian",
    },
    "badge_partner": {"uk": "Партнер", "ru": "Партнёр", "en": "Partner"},
    "badge_verified": {"uk": "Перевірено {brand}", "ru": "Проверено {brand}", "en": "Verified by {brand}"},
    "verified_hint": {
        "uk": "Ми самі скористалися послугою й залишили чесний відгук.",
        "ru": "Мы сами воспользовались услугой и оставили честный отзыв.",
        "en": "We used the service ourselves and left an honest review.",
    },
    "page_prev": {"uk": "← Назад", "ru": "← Назад", "en": "← Back"},
    "page_next": {"uk": "Далі →", "ru": "Дальше →", "en": "Next →"},
    "ad_label": {"uk": "Реклама", "ru": "Реклама", "en": "Ad"},
    "footer_text": {
        "uk": "{brand} — каталог закладів і послуг для тих, хто переїхав.",
        "ru": "{brand} — каталог заведений и услуг для тех, кто переехал.",
        "en": "{brand} — a directory of places and services for people who moved abroad.",
    },
    "footer_ads": {
        "uk": "Реклама й партнерство",
        "ru": "Реклама и партнёрство",
        "en": "Advertising & partnership",
    },
    "footer_privacy": {"uk": "Конфіденційність", "ru": "Конфиденциальность", "en": "Privacy"},
    "not_found": {"uk": "Сторінку не знайдено", "ru": "Страница не найдена", "en": "Page not found"},
    "back_home": {"uk": "На головну", "ru": "На главную", "en": "Back to home"},
    "photo_alt": {"uk": "Фото: {name}", "ru": "Фото: {name}", "en": "Photo: {name}"},
}


def tr(lang, key, **kwargs):
    variants = TEXTS[key]
    text = variants.get(lang) or variants["ru"]
    return text.format(**kwargs) if kwargs else text


def all_texts(lang, brand):
    """Все тексты на языке — для шаблонов ({{ T.hero_title }}). {brand} подставлен."""
    result = {}
    for key, variants in TEXTS.items():
        text = variants.get(lang) or variants["ru"]
        result[key] = text.replace("{brand}", brand)
    return result
