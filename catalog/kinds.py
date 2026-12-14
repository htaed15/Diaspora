"""Типы анкет: что дополнительно спрашиваем у вакансии, события, жилья и туристического места
и как это показываем. Общие поля (название, описание, адрес, контакты, фото) одинаковы для всех;
дополнительные лежат в Business.details, дата события — в Business.starts_at."""

from datetime import date

from django.utils import timezone, translation
from django.utils.formats import date_format

from .europe import CURRENCIES

BUSINESS, JOB, EVENT, HOUSING, PLACE = "business", "job", "event", "housing", "place"
KINDS = [BUSINESS, JOB, EVENT, HOUSING, PLACE]

# Дополнительные поля анкеты: (имя, тип, варианты). Типы: text, int, bool, date, choice.
FIELDS = {
    BUSINESS: [],
    JOB: [
        ("employer", "text", None),
        ("salary_from", "int", None),
        ("salary_to", "int", None),
        ("salary_currency", "choice", CURRENCIES),
        ("salary_period", "choice", ["month", "hour"]),
        ("employment", "choice", ["", "full", "part", "shift", "temp"]),
        ("housing_provided", "bool", None),
        ("no_language_ok", "bool", None),
    ],
    EVENT: [
        ("is_free", "bool", None),
        ("price", "text", None),
    ],
    HOUSING: [
        ("price", "int", None),
        ("price_currency", "choice", CURRENCIES),
        ("price_period", "choice", ["month", "day", "total"]),
        ("deposit", "text", None),
        ("rooms", "int", None),
        ("area", "int", None),
        ("floor", "text", None),
        ("available_from", "date", None),
        ("utilities", "text", None),
        ("furnished", "bool", None),
        ("kids_ok", "bool", None),
        ("pets_ok", "bool", None),
    ],
    PLACE: [
        ("is_free", "bool", None),
        ("price", "text", None),
        ("how_to_get", "text", None),
        ("duration", "text", None),
    ],
}

# Каким типам нужны общие поля анкеты
WITH_LANGUAGES = {BUSINESS}  # «Языки обслуживания» и «Как обслуживают без языка»
WITH_HOURS = {BUSINESS, JOB, EVENT, PLACE}
CONTACT_REQUIRED = {BUSINESS, JOB, EVENT, HOUSING}  # у туристического места контактов может не быть
ADDRESS_REQUIRED = {PLACE}  # место без точки на карте бесполезно
WITH_REVIEWS = {BUSINESS, EVENT, PLACE}
EXPIRING = {JOB, HOUSING}  # показываются LISTING_DAYS дней, потом владелец продлевает
WITH_SPEAKS_FILTER = {BUSINESS}  # фильтр «Говорят» в списке
# поля, которые в анкете занимают всю строку, хотя по типу были бы в полстроки, и наоборот
WIDE_FIELDS = {"employment"}
NARROW_FIELDS = {"deposit", "floor"}

# как валюта пишется после суммы; у остальных — трёхбуквенный код
CURRENCY = {"HUF": "Ft", "EUR": "€", "GBP": "£", "PLN": "zł", "CZK": "Kč", "UAH": "грн", "RON": "lei"}
NBSP = "\u00a0"  # неразрывный пробел: «350 000 Ft» не переносится посреди суммы

TEXTS = {
    # --- выбор типа ---
    "kind.business": {
        "uk": "Заклад, майстер або послуга",
        "ru": "Заведение, мастер или услуга",
        "en": "Business, specialist or service",
    },
    "kind.job": {"uk": "Вакансія", "ru": "Вакансия", "en": "Job"},
    "kind.event": {"uk": "Подія", "ru": "Событие", "en": "Event"},
    "kind.housing": {"uk": "Житло", "ru": "Жильё", "en": "Housing"},
    "kind.place": {"uk": "Туристичне місце", "ru": "Туристическое место", "en": "Tourist place"},
    "kind.business.hint": {
        "uk": "Кафе, салон, магазин, лікар, перекладач, перевізник",
        "ru": "Кафе, салон, магазин, врач, переводчик, перевозчик",
        "en": "Café, salon, shop, doctor, translator, carrier",
    },
    "kind.job.hint": {
        "uk": "Шукаєте працівника. Показується {days} днів, потім можна продовжити",
        "ru": "Ищете работника. Показывается {days} дней, потом можно продлить",
        "en": "You are hiring. Shown for {days} days, then you can renew it",
    },
    "kind.event.hint": {
        "uk": "Концерт, зустріч, майстер-клас, клуб",
        "ru": "Концерт, встреча, мастер-класс, клуб",
        "en": "Concert, meetup, workshop, club",
    },
    "kind.housing.hint": {
        "uk": "Здаєте, продаєте або шукаєте. Показується {days} днів, потім можна продовжити",
        "ru": "Сдаёте, продаёте или ищете. Показывается {days} дней, потом можно продлить",
        "en": "Renting out, selling or looking. Shown for {days} days, then you can renew it",
    },
    "kind.place.hint": {
        "uk": "Пам'ятка, музей, парк, купальня. Контакти не потрібні",
        "ru": "Достопримечательность, музей, парк, купальня. Контакты не нужны",
        "en": "Sight, museum, park, thermal bath. No contacts needed",
    },
    "new.business": {"uk": "Новий заклад", "ru": "Новое заведение", "en": "New business"},
    "new.job": {"uk": "Нова вакансія", "ru": "Новая вакансия", "en": "New job"},
    "new.event": {"uk": "Нова подія", "ru": "Новое событие", "en": "New event"},
    "new.housing": {"uk": "Нове оголошення про житло", "ru": "Новое объявление о жилье", "en": "New housing listing"},
    "new.place": {"uk": "Нове туристичне місце", "ru": "Новое туристическое место", "en": "New tourist place"},
    # --- подписи общих полей, которые у типа называются иначе ---
    "name.job": {"uk": "Посада", "ru": "Должность", "en": "Job title"},
    "name.event": {"uk": "Назва події", "ru": "Название события", "en": "Event name"},
    "name.housing": {
        "uk": "Заголовок, наприклад: 2 кімнати, VII район",
        "ru": "Заголовок, например: 2 комнаты, VII район",
        "en": "Title, for example: 2 rooms, District VII",
    },
    "name.place": {"uk": "Назва місця", "ru": "Название места", "en": "Place name"},
    "hours.job": {
        "uk": "Графік роботи (необов'язково)",
        "ru": "График работы (необязательно)",
        "en": "Working hours (optional)",
    },
    "hours.event": {
        "uk": "Коли проходить, якщо без точної дати або повторюється. Наприклад: щочетверга о 19:00",
        "ru": "Когда проходит, если без точной даты или повторяется. Например: каждый четверг в 19:00",
        "en": "When it takes place, if recurring or without a fixed date. For example: every Thursday at 7 pm",
    },
    "website.event": {
        "uk": "Посилання на квитки або сторінку події (необов'язково)",
        "ru": "Ссылка на билеты или страницу события (необязательно)",
        "en": "Link to tickets or the event page (optional)",
    },
    "address.place": {
        "uk": "Адреса або назва місця на карті",
        "ru": "Адрес или название места на карте",
        "en": "Address or the place name on the map",
    },
    "address.event": {"uk": "Де проходить: адреса", "ru": "Где проходит: адрес", "en": "Venue address"},
    "starts_at": {"uk": "Дата й час початку", "ru": "Дата и время начала", "en": "Start date and time"},
    "description.job": {
        "uk": "Опис: обов'язки, вимоги, умови (20–1000 символів)",
        "ru": "Описание: обязанности, требования, условия (20–1000 символов)",
        "en": "Description: duties, requirements, conditions (20–1000 characters)",
    },
    "description.event": {
        "uk": "Опис: що буде, для кого, як записатися (20–1000 символів)",
        "ru": "Описание: что будет, для кого, как записаться (20–1000 символов)",
        "en": "Description: what happens, who it is for, how to sign up (20–1000 characters)",
    },
    "description.housing": {
        "uk": "Опис: що за житло, район, умови (20–1000 символів)",
        "ru": "Описание: что за жильё, район, условия (20–1000 символов)",
        "en": "Description: the property, the area, the terms (20–1000 characters)",
    },
    "description.place": {
        "uk": "Опис: чим цікаве місце, що варто знати (20–1000 символів)",
        "ru": "Описание: чем интересно место, что стоит знать (20–1000 символов)",
        "en": "Description: why it is worth a visit, what to know (20–1000 characters)",
    },
    # подпись «Часы работы» на странице объявления
    "hours_label.job": {"uk": "Графік", "ru": "График", "en": "Schedule"},
    "hours_label.event": {"uk": "Розклад", "ru": "Расписание", "en": "Schedule"},
    # --- подписи дополнительных полей ---
    "employer": {
        "uk": "Роботодавець (необов'язково)",
        "ru": "Работодатель (необязательно)",
        "en": "Employer (optional)",
    },
    "salary_from": {"uk": "Зарплата від", "ru": "Зарплата от", "en": "Salary from"},
    "salary_to": {"uk": "Зарплата до", "ru": "Зарплата до", "en": "Salary to"},
    "salary_currency": {"uk": "Валюта", "ru": "Валюта", "en": "Currency"},
    "salary_period": {"uk": "За який період", "ru": "За какой период", "en": "Per"},
    "employment": {"uk": "Зайнятість", "ru": "Занятость", "en": "Employment"},
    "housing_provided": {"uk": "Житло надається", "ru": "Жильё предоставляется", "en": "Accommodation provided"},
    "no_language_ok": {
        "uk": "Можна без знання місцевої мови",
        "ru": "Можно без знания местного языка",
        "en": "Local language not required",
    },
    "is_free": {"uk": "Вхід вільний", "ru": "Вход свободный", "en": "Free entry"},
    "event.price": {
        "uk": "Ціна квитка, наприклад: 5 000 Ft",
        "ru": "Цена билета, например: 5 000 Ft",
        "en": "Ticket price, for example: 5,000 Ft",
    },
    "place.price": {
        "uk": "Ціна входу, наприклад: від 3 000 Ft",
        "ru": "Цена входа, например: от 3 000 Ft",
        "en": "Entry price, for example: from 3,000 Ft",
    },
    "housing.price": {"uk": "Ціна", "ru": "Цена", "en": "Price"},
    "price_currency": {"uk": "Валюта", "ru": "Валюта", "en": "Currency"},
    "price_period": {"uk": "За що ціна", "ru": "За что цена", "en": "Price is"},
    "deposit": {
        "uk": "Депозит, наприклад: 2 місяці",
        "ru": "Депозит, например: 2 месяца",
        "en": "Deposit, for example: 2 months",
    },
    "rooms": {"uk": "Кімнат", "ru": "Комнат", "en": "Rooms"},
    "area": {"uk": "Площа, м²", "ru": "Площадь, м²", "en": "Area, m²"},
    "floor": {"uk": "Поверх", "ru": "Этаж", "en": "Floor"},
    "available_from": {"uk": "Вільно з", "ru": "Свободно с", "en": "Available from"},
    "utilities": {
        "uk": "Комунальні, наприклад: ≈ 35 000 Ft або включені",
        "ru": "Коммунальные, например: ≈ 35 000 Ft или включены",
        "en": "Utilities, for example: ≈ 35,000 Ft or included",
    },
    "furnished": {"uk": "З меблями", "ru": "С мебелью", "en": "Furnished"},
    "kids_ok": {"uk": "Можна з дітьми", "ru": "Можно с детьми", "en": "Children welcome"},
    "pets_ok": {"uk": "Можна з тваринами", "ru": "Можно с животными", "en": "Pets allowed"},
    "how_to_get": {
        "uk": "Як дістатися (необов'язково)",
        "ru": "Как добраться (необязательно)",
        "en": "How to get there (optional)",
    },
    "duration": {
        "uk": "Скільки часу закласти, наприклад: 2 години",
        "ru": "Сколько времени заложить, например: 2 часа",
        "en": "Time to allow, for example: 2 hours",
    },
    # --- варианты выбора ---
    "salary_period.month": {"uk": "на місяць", "ru": "в месяц", "en": "per month"},
    "salary_period.hour": {"uk": "за годину", "ru": "в час", "en": "per hour"},
    "employment.": {"uk": "Не вказано", "ru": "Не указано", "en": "Not specified"},
    "employment.full": {"uk": "Повна зайнятість", "ru": "Полная занятость", "en": "Full-time"},
    "employment.part": {"uk": "Часткова зайнятість", "ru": "Частичная занятость", "en": "Part-time"},
    "employment.shift": {"uk": "Змінний графік", "ru": "Сменный график", "en": "Shift work"},
    "employment.temp": {"uk": "Тимчасова робота", "ru": "Временная работа", "en": "Temporary"},
    "price_period.month": {"uk": "на місяць", "ru": "в месяц", "en": "per month"},
    "price_period.day": {"uk": "за добу", "ru": "в сутки", "en": "per night"},
    "price_period.total": {"uk": "за весь об'єкт", "ru": "за весь объект", "en": "total"},
    # --- карточка ---
    "row.employer": {"uk": "Роботодавець", "ru": "Работодатель", "en": "Employer"},
    "row.salary": {"uk": "Зарплата", "ru": "Зарплата", "en": "Salary"},
    "row.employment": {"uk": "Зайнятість", "ru": "Занятость", "en": "Employment"},
    "row.conditions": {"uk": "Умови", "ru": "Условия", "en": "Conditions"},
    "row.when": {"uk": "Коли", "ru": "Когда", "en": "When"},
    "row.entry": {"uk": "Вхід", "ru": "Вход", "en": "Entry"},
    "row.price": {"uk": "Ціна", "ru": "Цена", "en": "Price"},
    "row.deposit": {"uk": "Депозит", "ru": "Депозит", "en": "Deposit"},
    "row.rooms": {"uk": "Кімнат", "ru": "Комнат", "en": "Rooms"},
    "row.area": {"uk": "Площа", "ru": "Площадь", "en": "Area"},
    "row.floor": {"uk": "Поверх", "ru": "Этаж", "en": "Floor"},
    "row.available_from": {"uk": "Вільно з", "ru": "Свободно с", "en": "Available from"},
    "row.utilities": {"uk": "Комунальні", "ru": "Коммунальные", "en": "Utilities"},
    "row.how_to_get": {"uk": "Як дістатися", "ru": "Как добраться", "en": "How to get there"},
    "row.duration": {"uk": "Скільки часу", "ru": "Сколько времени", "en": "Time to allow"},
    "from": {"uk": "від {value}", "ru": "от {value}", "en": "from {value}"},
    "to": {"uk": "до {value}", "ru": "до {value}", "en": "up to {value}"},
    "free": {"uk": "Вхід вільний", "ru": "Вход свободный", "en": "Free entry"},
    "free_short": {"uk": "безкоштовно", "ru": "бесплатно", "en": "free"},  # в строке «Вход: бесплатно»
    "rooms.short": {"uk": "{n} кімн.", "ru": "{n} комн.", "en": "rooms: {n}"},
    "area.short": {"uk": "{n} м²", "ru": "{n} м²", "en": "{n} m²"},
    # --- ошибки анкеты ---
    "err.salary_range": {
        "uk": "Зарплата «до» менша, ніж «від».",
        "ru": "Зарплата «до» меньше, чем «от».",
        "en": "“Salary to” is lower than “salary from”.",
    },
    "err.event_when": {
        "uk": "Вкажіть дату й час початку або напишіть нижче, коли подія проходить.",
        "ru": "Укажите дату и время начала или напишите ниже, когда событие проходит.",
        "en": "Enter the start date and time, or describe below when the event takes place.",
    },
    "err.event_past": {
        "uk": "Ця дата вже минула.",
        "ru": "Эта дата уже прошла.",
        "en": "This date is in the past.",
    },
    "err.place_address": {
        "uk": "Вкажіть адресу або назву місця й поставте мітку на карті.",
        "ru": "Укажите адрес или название места и поставьте метку на карте.",
        "en": "Enter the address or place name and put a pin on the map.",
    },
}


def tx(lang, key, **kwargs):
    variants = TEXTS[key]
    text = variants.get(lang) or variants["ru"]
    return text.format(**kwargs) if kwargs else text


def is_wide(name, field_type):
    """Занимает ли поле всю строку анкеты: тексты и галочки — да, числа, даты и списки — полстроки."""
    if name in WIDE_FIELDS:
        return True
    if name in NARROW_FIELDS:
        return False
    return field_type in ("text", "bool")


def label(lang, kind, name):
    """Подпись поля анкеты: сначала своя для типа («event.price»), потом общая («price»)."""
    key = f"{kind}.{name}" if f"{kind}.{name}" in TEXTS else name
    return tx(lang, key)


def clean_details(kind, data):
    """Оставляет в details только поля этого типа и только заполненные; даты — строкой ГГГГ-ММ-ДД."""
    result = {}
    for name, _field_type, _options in FIELDS.get(kind, []):
        value = data.get(name)
        if isinstance(value, date):
            value = value.isoformat()
        if value in (None, "", False):
            continue
        result[name] = value
    # валюта и период без суммы ничего не значат
    if not (result.get("salary_from") or result.get("salary_to")):
        result.pop("salary_currency", None)
        result.pop("salary_period", None)
    if kind == HOUSING and not result.get("price"):
        result.pop("price_currency", None)
        result.pop("price_period", None)
    return result


# --- показ ---


def _digits(amount):
    return f"{int(amount):,}".replace(",", NBSP)


def money(amount, currency):
    return _digits(amount) + NBSP + CURRENCY.get(currency, currency or "")


def _range(lang, low, high, currency):
    if low and high:
        if low == high:
            return money(low, currency)
        return _digits(low) + "–" + money(high, currency)
    if low:
        return tx(lang, "from", value=money(low, currency))
    if high:
        return tx(lang, "to", value=money(high, currency))
    return ""


def salary_text(details, lang):
    amount = _range(lang, details.get("salary_from"), details.get("salary_to"), details.get("salary_currency", "HUF"))
    if not amount:
        return ""
    return f"{amount} {tx(lang, 'salary_period.' + details.get('salary_period', 'month'))}"


def housing_price_text(details, lang):
    if not details.get("price"):
        return ""
    amount = money(details["price"], details.get("price_currency", "HUF"))
    period = details.get("price_period", "month")
    return amount if period == "total" else f"{amount} {tx(lang, 'price_period.' + period)}"


def entry_text(details, lang, short=False):
    """«Вход свободный» для карточки в списке; short — значение для строки «Вход: бесплатно»."""
    if details.get("is_free"):
        return tx(lang, "free_short" if short else "free")
    return details.get("price", "")


def when_text(business, lang):
    """Дата события («12 декабря 2026, 19:00») или текст из поля «Когда проходит»."""
    if business.starts_at:
        with translation.override(lang):  # название месяца — на языке карточки, а не сервера
            return date_format(timezone.localtime(business.starts_at), "j E Y, H:i")
    return business.hours


def day_text(moment, lang):
    """«24 декабря» — день, до которого показывается объявление."""
    with translation.override(lang):
        return date_format(timezone.localtime(moment), "j E")


def _date_text(value, lang):
    try:
        with translation.override(lang):
            return date_format(date.fromisoformat(value), "j E Y")
    except (TypeError, ValueError):
        return ""


# Поля анкеты можно поправить руками в админке. Если там окажется что-то неожиданное
# (текст вместо числа, незнакомый вариант), карточка просто останется без этой строки, а страница не упадёт.
BAD_DETAILS = (AttributeError, KeyError, TypeError, ValueError)


def card_fact(business, kind, lang):
    """Одна короткая строка для карточки в списке: зарплата, дата, цена."""
    try:
        return _card_fact(business, kind, lang)
    except BAD_DETAILS:
        return ""


def detail_rows(business, kind, lang):
    """Строки «подпись — значение» для страницы объявления."""
    try:
        return _detail_rows(business, kind, lang)
    except BAD_DETAILS:
        return []


def _card_fact(business, kind, lang):
    details = business.details or {}
    if kind == JOB:
        return salary_text(details, lang)
    if kind == EVENT:
        return " · ".join(filter(None, [when_text(business, lang), entry_text(details, lang)]))
    if kind == HOUSING:
        parts = [housing_price_text(details, lang)]
        if details.get("rooms"):
            parts.append(tx(lang, "rooms.short", n=details["rooms"]))
        if details.get("area"):
            parts.append(tx(lang, "area.short", n=details["area"]))
        return " · ".join(filter(None, parts))
    if kind == PLACE:
        return entry_text(details, lang)
    return ""


def _detail_rows(business, kind, lang):
    details = business.details or {}
    rows = []

    def add(key, value):
        if value:
            rows.append({"label": tx(lang, "row." + key), "value": value})

    def flags(*names):
        return ", ".join(tx(lang, name) for name in names if details.get(name))

    if kind == JOB:
        add("salary", salary_text(details, lang))
        add("employer", details.get("employer"))
        if details.get("employment"):
            add("employment", tx(lang, "employment." + details["employment"]))
        add("conditions", flags("housing_provided", "no_language_ok"))
    elif kind == EVENT:
        add("when", when_text(business, lang))
        add("entry", entry_text(details, lang, short=True))
    elif kind == HOUSING:
        add("price", housing_price_text(details, lang))
        add("deposit", details.get("deposit"))
        add("rooms", str(details["rooms"]) if details.get("rooms") else "")
        add("area", tx(lang, "area.short", n=details["area"]) if details.get("area") else "")
        add("floor", details.get("floor"))
        add("available_from", _date_text(details.get("available_from"), lang))
        add("utilities", details.get("utilities"))
        add("conditions", flags("furnished", "kids_ok", "pets_ok"))
    elif kind == PLACE:
        add("entry", entry_text(details, lang, short=True))
        add("how_to_get", details.get("how_to_get"))
        add("duration", details.get("duration"))
    return rows
