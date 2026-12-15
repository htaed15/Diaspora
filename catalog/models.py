import random
import secrets
from datetime import timedelta
from urllib.parse import quote_plus

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import IntegrityError, models, transaction
from django.db.models import Avg, Count, Q
from django.utils import timezone
from django.utils.crypto import constant_time_compare, salted_hmac

from .i18n import LANGS, localized

LANG_CHOICES = [("uk", "Українська"), ("ru", "Русский"), ("en", "English")]
LISTING_DAYS = 30  # столько дней показываются вакансия и объявление о жилье; потом владелец продлевает


# Подразделов у объявления: основной и ещё два (решение 26.11.2026).
MAX_CATEGORIES = 3
# мессенджеры, которые владелец отмечает у своего номера: на странице появляются кнопки «WhatsApp» и «Viber»
MESSENGERS = {"whatsapp": "WhatsApp", "viber": "Viber"}
# как в стране пишут номер без кода: (начало номера, код страны) — «06 30 123 4567» → 36 30 123 4567
NATIONAL_PREFIX = {"HU": ("06", "36")}


def international_phone(phone, country_code=""):
    """Цифры номера с кодом страны — для ссылок wa.me и viber://; пусто, если код страны неизвестен.
    «+36 30 123-45-67» и «0036 30…» → «36301234567»; венгерское «06 30/123-4567» → «36301234567»."""
    value = (phone or "").strip()
    digits = "".join(ch for ch in value if ch.isdigit())
    if value.startswith("+"):
        pass
    elif digits.startswith("00"):
        digits = digits[2:]
    elif country_code in NATIONAL_PREFIX and digits.startswith(NATIONAL_PREFIX[country_code][0]):
        prefix, code = NATIONAL_PREFIX[country_code]
        digits = code + digits[len(prefix) :]
    else:
        return ""
    return digits if 8 <= len(digits) <= 15 else ""


MAX_EXTRA_CATEGORIES = MAX_CATEGORIES - 1


class TranslatedName(models.Model):
    """Название на трёх языках. Украинское обязательно, остальные — по возможности."""

    name_uk = models.CharField("Название (UA)", max_length=120)
    name_ru = models.CharField("Название (RU)", max_length=120, blank=True)
    name_en = models.CharField("Название (EN)", max_length=120, blank=True)

    class Meta:
        abstract = True

    def __str__(self):
        return self.name_ru or self.name_uk or self.name_en

    def get_name(self, lang="uk"):
        return localized(self, "name", lang)


class Country(TranslatedName):
    """Сервис общий для всех стран. Флаг «Открыта» решает, можно ли в стране размещать объявления.
    В каталоге (выбор страны на сайте) видны только страны, где уже есть опубликованные объявления."""

    code = models.CharField("Код страны", max_length=2, unique=True, help_text="HU, DE, PL…")
    currency = models.CharField("Валюта", max_length=3, default="EUR")
    is_active = models.BooleanField("Открыта", default=False, help_text="Видна пользователям бота")
    order = models.PositiveSmallIntegerField("Порядок", default=0)
    # рамка основной территории в градусах: карта анкеты показывает страну, метка вне рамки не принимается,
    # когда сервис карт не может назвать страну точки
    south = models.FloatField("Юг, широта", null=True, blank=True)
    west = models.FloatField("Запад, долгота", null=True, blank=True)
    north = models.FloatField("Север, широта", null=True, blank=True)
    east = models.FloatField("Восток, долгота", null=True, blank=True)
    channel_uk = models.CharField("Канал UA", max_length=100, blank=True, help_text="@username канала или числовой id")
    channel_ru = models.CharField("Канал RU", max_length=100, blank=True)
    channel_en = models.CharField("Канал EN", max_length=100, blank=True)

    class Meta:
        verbose_name = "Страна"
        verbose_name_plural = "Страны"
        ordering = ["order", "code"]

    def bounds(self):
        """Рамка страны (юг, запад, север, восток) или None, если она не задана."""
        frame = (self.south, self.west, self.north, self.east)
        return None if None in frame else frame

    def contains(self, lat, lng):
        """Грубая проверка «точка в стране» по рамке с запасом на неточность (не меньше 0,2° и 10% размера).
        Страна без рамки принимает любую точку."""
        frame = self.bounds()
        if frame is None:
            return True
        south, west, north, east = frame
        pad_lat, pad_lng = max(0.2, (north - south) * 0.1), max(0.2, (east - west) * 0.1)
        return south - pad_lat <= lat <= north + pad_lat and west - pad_lng <= lng <= east + pad_lng

    def map_view(self):
        """(широта, долгота, масштаб), чтобы карта показала страну целиком; без рамки — середину Европы."""
        frame = self.bounds()
        if frame is None:
            return 48.5, 19.0, 5
        south, west, north, east = frame
        span = max(north - south, (east - west) * 0.65)  # градус долготы в Европе короче градуса широты
        zoom = next(
            (
                z
                for limit, z in ((0.15, 12), (0.4, 10), (0.9, 9), (1.8, 8), (4.5, 7), (8.5, 6), (16, 5))
                if span <= limit
            ),
            4,
        )
        return round((south + north) / 2, 3), round((west + east) / 2, 3), zoom

    def channels(self):
        """Новостные каналы страны: {язык: канал}, только заполненные. Бот должен быть их админом."""
        return {lang: getattr(self, f"channel_{lang}") for lang in LANGS if getattr(self, f"channel_{lang}")}


class City(TranslatedName):
    country = models.ForeignKey(Country, on_delete=models.PROTECT, related_name="cities", verbose_name="Страна")
    slug = models.SlugField("Слаг", max_length=60)
    order = models.PositiveSmallIntegerField("Порядок", default=0)
    is_active = models.BooleanField("Активен", default=True)

    class Meta:
        verbose_name = "Город"
        verbose_name_plural = "Города"
        ordering = ["order", "name_uk"]
        constraints = [models.UniqueConstraint(fields=["country", "slug"], name="unique_city_slug_per_country")]


class Kind(models.TextChoices):
    """Тип анкеты. От него зависит, какие поля спрашивает сайт и как показывается карточка (catalog/kinds.py)."""

    BUSINESS = "business", "Заведение или услуга"
    JOB = "job", "Вакансия"
    EVENT = "event", "Событие"
    HOUSING = "housing", "Жильё"
    PLACE = "place", "Туристическое место"


class CategoryGroup(TranslatedName):
    """Надраздел каталога (Заведения, Мастера, Услуги…). Объединяет разделы, сам заведений не содержит."""

    slug = models.SlugField("Слаг", max_length=60, unique=True)
    kind = models.CharField("Тип анкеты", max_length=16, choices=Kind.choices, default="business")
    emoji = models.CharField("Эмодзи (для бота)", max_length=8, blank=True)
    order = models.PositiveSmallIntegerField("Порядок", default=0)
    is_active = models.BooleanField("Активен", default=True)

    class Meta:
        verbose_name = "Надраздел"
        verbose_name_plural = "Надразделы"
        ordering = ["order", "name_uk"]

    def label(self, lang="uk"):
        return self.get_name(lang)  # смайлики в названиях разделов не показываем ни на сайте, ни в боте


class Category(TranslatedName):
    """Каталог: надраздел (CategoryGroup) → раздел (Еда, Красота…) → подкатегория (Парикмахеры…).
    Надраздел указывается только у разделов; у раздела подкатегорий может и не быть."""

    group = models.ForeignKey(
        CategoryGroup,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sections",
        verbose_name="Надраздел",
        help_text="Только для разделов (у подкатегорий не заполняется)",
    )
    parent = models.ForeignKey(
        "self", on_delete=models.CASCADE, null=True, blank=True, related_name="children", verbose_name="Раздел"
    )
    slug = models.SlugField("Слаг", max_length=60, unique=True)
    emoji = models.CharField("Эмодзи", max_length=8, blank=True)
    order = models.PositiveSmallIntegerField("Порядок", default=0)
    is_active = models.BooleanField("Активна", default=True)

    class Meta:
        verbose_name = "Категория"
        verbose_name_plural = "Категории"
        ordering = ["order", "name_uk"]

    def __str__(self):
        base = super().__str__()
        return f"{self.parent} › {base}" if self.parent_id else base

    def label(self, lang="uk"):
        return self.get_name(lang)  # смайлики в названиях разделов не показываем ни на сайте, ни в боте


class TelegramUser(models.Model):
    """Пользователь сайта и бота. Название класса историческое: войти можно через Telegram, Google или по коду
    из письма, и у человека может быть любой набор этих способов. Пустые способы хранятся как NULL —
    так уникальность не мешает людям без Telegram или без почты."""

    telegram_id = models.BigIntegerField("Telegram ID", unique=True, null=True, blank=True)
    email = models.EmailField(
        "Почта", unique=True, null=True, blank=True, help_text="Подтверждена кодом из письма или входом Google."
    )
    google_sub = models.CharField("Google ID", max_length=64, unique=True, null=True, blank=True)
    username = models.CharField("Username", max_length=64, blank=True)
    first_name = models.CharField("Имя", max_length=128, blank=True)
    language = models.CharField("Язык", max_length=2, choices=LANG_CHOICES, blank=True, default="")
    country = models.ForeignKey(Country, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Страна")
    city = models.ForeignKey(City, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Город")
    is_blocked = models.BooleanField("Заблокирован", default=False)
    created_at = models.DateTimeField("Создан", auto_now_add=True)
    last_seen_at = models.DateTimeField("Был в боте", auto_now=True)

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"
        ordering = ["-created_at"]

    def __str__(self):
        handle = f"@{self.username}" if self.username else self.first_name or "—"
        return f"{handle} ({self.telegram_id or self.email or self.pk})"

    @property
    def chat(self):
        """Куда слать уведомления: чат Telegram, если он есть, иначе почта («mail:адрес»), иначе None.
        Отправку по такому адресу делает bot.sender.Postman."""
        if self.telegram_id:
            return self.telegram_id
        return f"mail:{self.email}" if self.email else None

    def display_name(self):
        if self.first_name:
            return self.first_name
        if self.username:
            return f"@{self.username}"
        return self.email or str(self.telegram_id or self.pk)

    def login_methods(self):
        return {"telegram": bool(self.telegram_id), "google": bool(self.google_sub), "email": bool(self.email)}


class Business(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "На модерации"
        APPROVED = "approved", "Опубликовано"
        REJECTED = "rejected", "Отклонено"
        HIDDEN = "hidden", "Скрыто владельцем"
        CLOSED = "closed", "Закрыто владельцем (вакансия занята, жильё сдано)"

    class TranslationStatus(models.TextChoices):
        NONE = "none", "Не нужен"
        PENDING = "pending", "В очереди"
        DONE = "done", "Готово"
        FAILED = "failed", "Не удалось"

    owner = models.ForeignKey(
        TelegramUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="businesses",
        verbose_name="Владелец",
    )
    country = models.ForeignKey(Country, on_delete=models.PROTECT, verbose_name="Страна")
    city = models.ForeignKey(City, on_delete=models.PROTECT, verbose_name="Город")
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name="businesses", verbose_name="Категория"
    )
    # Мастер делает и маникюр, и брови: основной подраздел — category, ещё до двух из того же раздела — здесь.
    extra_categories = models.ManyToManyField(
        Category,
        blank=True,
        related_name="extra_businesses",
        verbose_name="Ещё подразделы",
        help_text=f"До {MAX_EXTRA_CATEGORIES} подразделов того же раздела, кроме основного",
    )

    name = models.CharField("Название", max_length=150)
    # Название на языках сайта: заполняет воркер. Переводится только описательная часть
    # («Салон красоты» → «Beauty salon»), имена собственные остаются как написаны.
    name_uk = models.CharField("Название (UA)", max_length=150, blank=True)
    name_ru = models.CharField("Название (RU)", max_length=150, blank=True)
    name_en = models.CharField("Название (EN)", max_length=150, blank=True)
    description_uk = models.TextField("Описание (UA)", blank=True)
    description_ru = models.TextField("Описание (RU)", blank=True)
    description_en = models.TextField("Описание (EN)", blank=True)
    source_language = models.CharField("Язык оригинала", max_length=2, choices=LANG_CHOICES, default="uk")

    address = models.CharField("Адрес", max_length=255, blank=True)
    phone = models.CharField("Телефон", max_length=50, blank=True)
    messengers = models.JSONField(
        "Мессенджеры на этом номере", default=list, blank=True, help_text='Например: ["whatsapp", "viber"]'
    )
    telegram = models.CharField("Telegram (username)", max_length=100, blank=True)
    instagram = models.CharField("Instagram (username)", max_length=100, blank=True)
    website = models.URLField("Сайт", blank=True)
    languages = models.JSONField(
        "Языки обслуживания", default=list, blank=True, help_text='Например: ["uk", "ru", "hu"]'
    )
    hours = models.CharField("Часы работы", max_length=255, blank=True)
    no_language_note = models.CharField(
        "Как обслуживают без языка",
        max_length=255,
        blank=True,
        help_text="Онлайн-запись, меню на английском, переводчик… Обязательно для партнёра, "
        "который не говорит по-украински и по-русски.",
    )

    status = models.CharField("Статус", max_length=16, choices=Status.choices, default=Status.PENDING, db_index=True)
    reject_reason = models.CharField("Причина отказа", max_length=255, blank=True)

    # Знак «Проверено» (платная услуга): админ сам воспользовался услугой и написал честный отзыв
    is_verified = models.BooleanField("Проверено", default=False)
    verified_at = models.DateField("Дата проверки", null=True, blank=True)
    admin_review = models.TextField(
        "Отзыв админа", blank=True, help_text="Показывается в карточке рядом со знаком «Проверено»"
    )
    # Партнёрство (платная услуга): всегда вверху списка, выделено цветом, обязательное предложение
    is_partner = models.BooleanField("Партнёр", default=False)
    partner_until = models.DateField("Партнёр до", null=True, blank=True, help_text="Пусто — бессрочно")
    partner_offer = models.CharField(
        "Предложение партнёра",
        max_length=255,
        blank=True,
        help_text="Обязательно для партнёра. Например: «−10% на первый визит для клиентов из Diaspora»",
    )
    priority = models.PositiveSmallIntegerField(
        "Приоритет в выдаче", default=0, editable=False, help_text="2 — партнёр, 1 — проверено, 0 — обычное"
    )
    rating_avg = models.FloatField("Средняя оценка", default=0, editable=False)
    rating_count = models.PositiveIntegerField("Отзывов", default=0, editable=False)
    translation_status = models.CharField(
        "Перевод", max_length=16, choices=TranslationStatus.choices, default=TranslationStatus.NONE
    )
    announced = models.BooleanField("Анонсировано в каналах", default=False)
    owner_notified = models.BooleanField("Владелец уведомлён о решении", default=True)
    admin_notified = models.BooleanField(
        "Заявка отправлена админам", default=True, help_text="Заявки с сайта отправляет в бот воркер"
    )
    latitude = models.FloatField("Широта", null=True, blank=True)
    longitude = models.FloatField("Долгота", null=True, blank=True)
    geocoded_address = models.CharField(
        "Адрес для карты",
        max_length=300,
        blank=True,
        editable=False,
        help_text="Какой адрес искали на карте; при смене адреса координаты ищутся заново",
    )

    # Поля, которые есть только у вакансии, события, жилья или туристического места (зарплата, цена, комнаты…)
    details = models.JSONField("Поля анкеты", default=dict, blank=True)
    starts_at = models.DateTimeField("Начало события", null=True, blank=True)
    # Вакансии и жильё показываются 30 дней, событие — до конца своего дня; пусто — бессрочно
    expires_at = models.DateTimeField("Показывать до", null=True, blank=True)
    expiry_notified = models.BooleanField("Владелец предупреждён, что срок показа кончается", default=False)

    # бот-помощник: подписчикам раздела новое объявление рассылается один раз; о конце партнёрства напоминаем заранее
    subs_sent = models.BooleanField("Разослано подписчикам раздела", default=False)
    partner_reminded_for = models.DateField(
        "Напомнили о конце партнёрства (для даты)", null=True, blank=True, editable=False
    )
    verified_reminded_for = models.DateField(
        "Напомнили, что знаку «Проверено» скоро год (для даты проверки)", null=True, blank=True, editable=False
    )

    views_count = models.PositiveIntegerField("Просмотры", default=0)
    views_week_base = models.PositiveIntegerField(
        "Просмотров на момент прошлой сводки админу", default=0, editable=False
    )
    views_at_last_report = models.PositiveIntegerField("Просмотров на момент отчёта", default=0)
    last_report_at = models.DateTimeField("Последний отчёт владельцу", null=True, blank=True)
    created_at = models.DateTimeField("Создано", auto_now_add=True)
    updated_at = models.DateTimeField("Изменено", auto_now=True)
    approved_at = models.DateTimeField("Опубликовано", null=True, blank=True)

    class Meta:
        verbose_name = "Заведение"
        verbose_name_plural = "Заведения"
        ordering = ["-priority", "-rating_avg", "name"]
        indexes = [models.Index(fields=["status", "city", "category"])]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        self.priority = self.compute_priority()
        if self.is_verified and not self.verified_at:
            self.verified_at = timezone.localdate()
        if self.city_id and not self.country_id:
            self.country_id = self.city.country_id
        update_fields = kwargs.get("update_fields")
        if update_fields is not None and "priority" not in update_fields:
            kwargs["update_fields"] = [*update_fields, "priority"]
        super().save(*args, **kwargs)

    def clean(self):
        errors = {}
        if self.is_partner and not self.partner_offer.strip():
            errors["partner_offer"] = (
                "Партнёр обязательно даёт предложение клиентам платформы, например скидку на первый визит."
            )
        if self.is_partner and not set(self.languages or []) & {"uk", "ru"} and not self.no_language_note.strip():
            errors["no_language_note"] = (
                "Здесь не говорят по-украински и по-русски: опишите, как клиент получит услугу без языка."
            )
        if self.is_verified and not self.admin_review.strip():
            errors["admin_review"] = "Знак «Проверено» даётся вместе с вашим отзывом."
        if errors:
            raise ValidationError(errors)

    # --- выдача и рейтинг ---

    def partner_active(self, today=None):
        if not self.is_partner:
            return False
        return self.partner_until is None or self.partner_until >= (today or timezone.localdate())

    def compute_priority(self):
        if self.partner_active():
            return 2
        return 1 if self.is_verified else 0

    def recalc_rating(self):
        stats = self.reviews.filter(is_visible=True).aggregate(avg=Avg("rating"), count=Count("id"))
        self.rating_avg = round(stats["avg"] or 0, 2)
        self.rating_count = stats["count"] or 0
        # update(), а не save(): пересчёт рейтинга не должен менять «Изменено» и статус
        Business.objects.filter(pk=self.pk).update(rating_avg=self.rating_avg, rating_count=self.rating_count)

    # --- тип анкеты и срок показа ---

    def all_categories(self):
        """Основной подраздел и дополнительные (в порядке каталога), основной — первым."""
        extra = sorted(self.extra_categories.all(), key=lambda c: (c.order, c.name_uk)) if self.pk else []
        return [self.category, *(c for c in extra if c.id != self.category_id)]

    @property
    def kind(self):
        """Тип анкеты задаёт надраздел: у вакансий — «Вакансии», у событий — «События» и т. д."""
        category = self.category
        section = category.parent if category.parent_id else category
        return section.group.kind if section.group_id else Kind.BUSINESS.value

    def refresh_expiry(self, now=None):
        """Считает срок показа заново: при публикации и при продлении владельцем."""
        now = now or timezone.now()
        kind = self.kind
        self.expiry_notified = False  # о новом сроке воркер предупредит заново
        if kind in (Kind.JOB, Kind.HOUSING):
            self.expires_at = now + timedelta(days=LISTING_DAYS)
        elif kind == Kind.EVENT:
            self.expires_at = self.starts_at + timedelta(days=1) if self.starts_at else None
        else:
            self.expires_at = None

    def is_expired(self, now=None):
        return self.expires_at is not None and self.expires_at <= (now or timezone.now())

    # --- описание на трёх языках ---

    def get_name(self, lang):
        """Название на языке читателя; пока перевода нет — так, как его написал автор."""
        return getattr(self, f"name_{lang}", "") or self.name

    def set_name(self, text):
        """Название от владельца. Если оно изменилось, прежние переводы к нему больше не подходят."""
        if text != self.name:
            for code in LANGS:
                setattr(self, f"name_{code}", "")
        self.name = text

    def missing_name_languages(self):
        return [code for code in LANGS if not getattr(self, f"name_{code}", "")]

    def get_description(self, lang):
        return localized(self, "description", lang)

    def set_description(self, text, lang):
        """Новое описание от владельца: старые переводы больше не актуальны."""
        for code in LANGS:
            setattr(self, f"description_{code}", "")
        setattr(self, f"description_{lang}", text)
        self.source_language = lang
        self.translation_status = self.TranslationStatus.NONE

    def source_description(self):
        return getattr(self, f"description_{self.source_language}", "") or self.get_description(self.source_language)

    def missing_languages(self):
        return [code for code in LANGS if not getattr(self, f"description_{code}", "")]

    # --- модерация ---

    def submit(self):
        """Автор создал или изменил объявление на сайте. С проверкой до публикации (PREMODERATION=1) оно ждёт
        решения админа; без неё публикуется сразу. Отклонённое объявление после правки ждёт решения в любом
        случае — иначе отказ снимался бы простым «сохранить ещё раз». Карточку админам в бот отправит воркер."""
        self.admin_notified = False
        if settings.PREMODERATION or self.status == self.Status.REJECTED:
            self.status = self.Status.PENDING
        else:
            self.approve()

    def approve(self):
        self.status = self.Status.APPROVED
        self.reject_reason = ""
        if not self.approved_at:
            self.approved_at = timezone.now()
        self.refresh_expiry()
        self.owner_notified = self.owner_id is None
        if self.missing_languages() and self.source_description():
            self.translation_status = self.TranslationStatus.PENDING
        else:
            self.translation_status = self.TranslationStatus.DONE

    def reject(self, reason=""):
        self.status = self.Status.REJECTED
        self.reject_reason = reason
        self.owner_notified = self.owner_id is None

    # --- ссылки для карточки ---

    def full_address(self):
        if not self.address:
            return ""
        city_name = (self.city.name_en or self.city.name_uk) if self.city_id else ""
        return f"{self.address}, {city_name}" if city_name else self.address

    def messenger_links(self):
        """Кнопки «WhatsApp» и «Viber» для страницы: только отмеченные владельцем и только если в номере
        есть код страны (иначе ссылка открыла бы чужой номер или ничего)."""
        chosen = [code for code in MESSENGERS if code in (self.messengers or [])]
        digits = international_phone(self.phone, self.country.code if self.country_id else "") if chosen else ""
        if not digits:
            return []
        # wa.me — обычная страница (откроет приложение или WhatsApp Web); viber:// открывает само приложение
        urls = {"whatsapp": f"https://wa.me/{digits}", "viber": f"viber://chat?number=%2B{digits}"}
        return [
            {"code": code, "label": MESSENGERS[code], "url": urls[code], "web": code == "whatsapp"} for code in chosen
        ]

    def maps_url(self):
        if self.latitude is not None and self.longitude is not None:
            return f"https://www.google.com/maps/search/?api=1&query={self.latitude},{self.longitude}"
        if not self.address:
            return ""
        return "https://www.google.com/maps/search/?api=1&query=" + quote_plus(self.full_address())


class BusinessPhoto(models.Model):
    """Фото из бота (file_id в Telegram) или загруженное на сайте (image). Фото с сайта бот
    отправляет файлом один раз, а полученный file_id сохраняет — дальше шлёт по нему."""

    business = models.ForeignKey(Business, on_delete=models.CASCADE, related_name="photos", verbose_name="Заведение")
    file_id = models.CharField("Telegram file_id", max_length=255, blank=True)
    image = models.FileField("Файл (загружен на сайте)", upload_to="photos/%Y/%m/", blank=True)
    # уменьшенная копия для карточек в списках; само фото после загрузки ужимается до 1600 точек по большей стороне
    thumb = models.FileField("Миниатюра", upload_to="photos/%Y/%m/", blank=True)
    optimized = models.BooleanField("Уменьшено", default=False, editable=False)
    order = models.PositiveSmallIntegerField("Порядок", default=0)
    # чужое фото под свободной лицензией (Викисклад): автор и лицензия показываются под фото — так требует лицензия
    credit = models.CharField(
        "Автор и лицензия", max_length=255, blank=True, help_text="Например: Christo / Wikimedia Commons, CC BY-SA 4.0"
    )
    source_url = models.URLField("Источник фото", max_length=500, blank=True)
    created_at = models.DateTimeField("Добавлено", auto_now_add=True)

    class Meta:
        verbose_name = "Фото"
        verbose_name_plural = "Фото"
        ordering = ["order", "id"]

    def __str__(self):
        return f"Фото #{self.pk} — {self.business}"


class BusinessVideo(models.Model):
    business = models.ForeignKey(Business, on_delete=models.CASCADE, related_name="videos", verbose_name="Заведение")
    file_id = models.CharField("Telegram file_id", max_length=255, blank=True)
    video = models.FileField("Файл (загружен на сайте)", upload_to="videos/%Y/%m/", blank=True)
    order = models.PositiveSmallIntegerField("Порядок", default=0)
    created_at = models.DateTimeField("Добавлено", auto_now_add=True)

    class Meta:
        verbose_name = "Видео"
        verbose_name_plural = "Видео"
        ordering = ["order", "id"]

    def __str__(self):
        return f"Видео #{self.pk} — {self.business}"


class Review(models.Model):
    """Отзыв пользователя бота: одна оценка от человека на заведение (повторная заменяет прежнюю)."""

    business = models.ForeignKey(Business, on_delete=models.CASCADE, related_name="reviews", verbose_name="Заведение")
    author = models.ForeignKey(TelegramUser, on_delete=models.CASCADE, related_name="reviews", verbose_name="Автор")
    rating = models.PositiveSmallIntegerField("Оценка", validators=[MinValueValidator(1), MaxValueValidator(5)])
    text = models.TextField("Текст", blank=True)
    language = models.CharField("Язык", max_length=2, choices=LANG_CHOICES, default="uk")
    is_visible = models.BooleanField("Показывать", default=True, help_text="Снимите, чтобы скрыть спам или оскорбления")
    owner_notified = models.BooleanField(
        "Владелец уведомлён", default=True, help_text="Об отзывах с сайта владельцу пишет воркер"
    )
    reply = models.TextField("Ответ владельца", blank=True)
    reply_at = models.DateTimeField("Когда ответил владелец", null=True, blank=True)
    reply_notified = models.BooleanField(
        "Автору сообщили об ответе", default=True, help_text="Об ответе владельца автору отзыва пишет воркер"
    )
    created_at = models.DateTimeField("Создан", auto_now_add=True)
    updated_at = models.DateTimeField("Изменён", auto_now=True)

    class Meta:
        verbose_name = "Отзыв"
        verbose_name_plural = "Отзывы"
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["business", "author"], name="one_review_per_author")]

    def __str__(self):
        return f"{self.business} — {self.rating}★"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        self.business.recalc_rating()

    def delete(self, *args, **kwargs):
        business = self.business
        result = super().delete(*args, **kwargs)
        business.recalc_rating()
        return result

    def author_name(self):
        return (self.author.first_name or "").split(" ")[0][:30] or "—"


class Ad(models.Model):
    """Реклама: строка с кнопкой в списках бота и баннер на сайте."""

    class Placement(models.TextChoices):
        ALL = "all", "Бот и сайт"
        BOT = "bot", "Только бот"
        SITE = "site", "Только сайт"

    title = models.CharField("Заголовок", max_length=80)
    text = models.CharField("Текст", max_length=300, blank=True)
    url = models.URLField("Ссылка", blank=True)
    image = models.FileField("Картинка для сайта", upload_to="ads/", blank=True, help_text="JPG/PNG, лучше 1200×300")
    country = models.ForeignKey(
        Country, on_delete=models.CASCADE, null=True, blank=True, verbose_name="Страна", help_text="Пусто — везде"
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Раздел",
        help_text="Пусто — во всех разделах. Раздел включает его подкатегории.",
    )
    placement = models.CharField("Где показывать", max_length=8, choices=Placement.choices, default=Placement.ALL)
    is_active = models.BooleanField("Включена", default=True)
    starts_on = models.DateField("С", null=True, blank=True)
    ends_on = models.DateField("По", null=True, blank=True)
    shows = models.PositiveIntegerField("Показы", default=0, editable=False)
    clicks = models.PositiveIntegerField("Переходы", default=0, editable=False)
    created_at = models.DateTimeField("Создана", auto_now_add=True)

    class Meta:
        verbose_name = "Реклама"
        verbose_name_plural = "Реклама"
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    @classmethod
    def pick(cls, placement, country_id=None, category_id=None):
        """Случайное подходящее объявление (или None) с учётом страны, раздела и дат; считает показ."""
        today = timezone.localdate()
        qs = cls.objects.filter(is_active=True, placement__in=[cls.Placement.ALL, placement])
        qs = qs.filter(Q(starts_on__isnull=True) | Q(starts_on__lte=today))
        qs = qs.filter(Q(ends_on__isnull=True) | Q(ends_on__gte=today))
        qs = qs.filter(Q(country__isnull=True) | Q(country_id=country_id))
        if category_id:
            parent_id = Category.objects.filter(id=category_id).values_list("parent_id", flat=True).first()
            ids = [category_id] + ([parent_id] if parent_id else [])
            qs = qs.filter(Q(category__isnull=True) | Q(category_id__in=ids))
        else:
            qs = qs.filter(category__isnull=True)
        ads = list(qs[:20])
        if not ads:
            return None
        ad = random.choice(ads)
        cls.objects.filter(pk=ad.pk).update(shows=models.F("shows") + 1)
        return ad


class ChannelPost(models.Model):
    """Очередь постов в новостные каналы. Отправляет воркер (runworker)."""

    class Kind(models.TextChoices):
        NEW_BUSINESS = "new_business", "Новое заведение"
        DIGEST = "digest", "Дайджест недели"
        MANUAL = "manual", "Ручной пост"

    class PostStatus(models.TextChoices):
        PENDING = "pending", "В очереди"
        SENT = "sent", "Отправлен"
        FAILED = "failed", "Ошибка"

    business = models.ForeignKey(
        Business, on_delete=models.CASCADE, null=True, blank=True, related_name="posts", verbose_name="Заведение"
    )
    kind = models.CharField("Тип", max_length=16, choices=Kind.choices, default=Kind.MANUAL)
    country = models.ForeignKey(
        Country, on_delete=models.CASCADE, null=True, blank=True, related_name="posts", verbose_name="Страна"
    )
    language = models.CharField("Язык", max_length=2, choices=LANG_CHOICES)
    channel = models.CharField(
        "Канал", max_length=100, blank=True, help_text="Пусто = канал этого языка из настроек страны"
    )
    text = models.TextField("Текст (HTML Telegram)")
    photo_file_id = models.CharField("Фото (file_id)", max_length=255, blank=True)
    status = models.CharField("Статус", max_length=16, choices=PostStatus.choices, default=PostStatus.PENDING)
    attempts = models.PositiveSmallIntegerField("Попытки", default=0)
    error = models.TextField("Ошибка", blank=True)
    message_id = models.BigIntegerField("ID сообщения", null=True, blank=True)
    created_at = models.DateTimeField("Создан", auto_now_add=True)
    sent_at = models.DateTimeField("Отправлен", null=True, blank=True)

    class Meta:
        verbose_name = "Пост в канал"
        verbose_name_plural = "Посты в каналы"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.get_kind_display()} [{self.language}] #{self.pk}"


class SiteLogin(models.Model):
    """Вход на сайт через бота: сайт выдаёт одноразовый код, человек открывает бота по ссылке
    t.me/<бот>?start=login_<код>, бот подтверждает — браузер с этим кодом входит."""

    TTL = timedelta(minutes=10)

    token = models.CharField("Код", max_length=64, unique=True)
    user = models.ForeignKey(
        TelegramUser,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="site_logins",
        verbose_name="Пользователь",
    )
    created_at = models.DateTimeField("Создан", auto_now_add=True)
    confirmed_at = models.DateTimeField("Подтверждён", null=True, blank=True)
    used_at = models.DateTimeField("Использован", null=True, blank=True)

    class Meta:
        verbose_name = "Вход на сайт"
        verbose_name_plural = "Входы на сайт"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Вход #{self.pk}"

    @classmethod
    def start(cls):
        return cls.objects.create(token=secrets.token_urlsafe(24))

    def is_expired(self):
        return timezone.now() - self.created_at > self.TTL

    @classmethod
    def confirm(cls, token, user_id):
        """Подтверждение из бота: 'ok' | 'expired' | 'unknown'."""
        login = cls.objects.filter(token=token).first()
        if not login or login.used_at or login.confirmed_at:
            return "unknown"
        if login.is_expired():
            return "expired"
        login.user_id = user_id
        login.confirmed_at = timezone.now()
        login.save(update_fields=["user", "confirmed_at"])
        return "ok"


class EmailLogin(models.Model):
    """Вход по коду из письма: шесть цифр, живут 15 минут, пять попыток. Сам код не хранится — только его отпечаток."""

    TTL = timedelta(minutes=15)
    MAX_ATTEMPTS = 5

    email = models.EmailField("Почта", db_index=True)
    code_hash = models.CharField("Отпечаток кода", max_length=64)
    ip = models.GenericIPAddressField("Адрес", null=True, blank=True)
    attempts = models.PositiveSmallIntegerField("Попыток", default=0)
    created_at = models.DateTimeField("Создан", auto_now_add=True, db_index=True)
    used_at = models.DateTimeField("Использован", null=True, blank=True)

    class Meta:
        verbose_name = "Код входа по почте"
        verbose_name_plural = "Коды входа по почте"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Код #{self.pk} для {self.email}"

    @staticmethod
    def fingerprint(email, code):
        return salted_hmac("email-login", f"{email}:{code}", algorithm="sha256").hexdigest()

    @classmethod
    def issue(cls, email, ip=None):
        """Новый код для адреса: (запись, код). Прежние неиспользованные коды этого адреса гасятся."""
        code = f"{secrets.randbelow(10**6):06d}"
        cls.objects.filter(email=email, used_at__isnull=True).update(used_at=timezone.now())
        return cls.objects.create(email=email, code_hash=cls.fingerprint(email, code), ip=ip), code

    def is_expired(self):
        return timezone.now() - self.created_at > self.TTL

    def check_code(self, code):
        """'ok' | 'wrong' | 'expired' (вышло время, код уже использован или кончились попытки)."""
        if self.used_at or self.is_expired() or self.attempts >= self.MAX_ATTEMPTS:
            return "expired"
        if not constant_time_compare(self.code_hash, self.fingerprint(self.email, "".join(str(code).split()))):
            self.attempts += 1
            self.save(update_fields=["attempts"])
            return "expired" if self.attempts >= self.MAX_ATTEMPTS else "wrong"
        self.used_at = timezone.now()
        self.save(update_fields=["used_at"])
        return "ok"


# --- бот-помощник: подписки, напоминания, оценки, жалобы, заявки ---------------------------


class Subscription(models.Model):
    """Подписка на новые объявления раздела: бот присылает их после публикации.
    Раздел — это надраздел («Вакансии») или категория («Завод и склад»); город пустой — вся страна."""

    LIMIT = 20  # подписок на одного человека

    user = models.ForeignKey(
        TelegramUser, on_delete=models.CASCADE, related_name="subscriptions", verbose_name="Пользователь"
    )
    country = models.ForeignKey(Country, on_delete=models.CASCADE, verbose_name="Страна")
    group = models.ForeignKey(
        CategoryGroup,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="subscriptions",
        verbose_name="Надраздел",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="subscriptions",
        verbose_name="Категория",
    )
    city = models.ForeignKey(
        City, on_delete=models.CASCADE, null=True, blank=True, verbose_name="Город", help_text="Пусто — вся страна"
    )
    created_at = models.DateTimeField("Создана", auto_now_add=True)
    # до какого момента публикации объявления уже отправлены — защита от повторов после сбоя связи
    last_sent_at = models.DateTimeField("Отправлено по", null=True, blank=True, editable=False)

    class Meta:
        verbose_name = "Подписка"
        verbose_name_plural = "Подписки"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Подписка #{self.pk}"

    def label(self, lang):
        target = self.category or self.group
        place = self.city.get_name(lang) if self.city_id else self.country.get_name(lang)
        return f"{target.get_name(lang) if target else '—'} · {place}"


class EventReminder(models.Model):
    """«Напомнить о событии»: бот пишет за день до начала."""

    user = models.ForeignKey(
        TelegramUser, on_delete=models.CASCADE, related_name="event_reminders", verbose_name="Пользователь"
    )
    business = models.ForeignKey(Business, on_delete=models.CASCADE, related_name="reminders", verbose_name="Событие")
    created_at = models.DateTimeField("Создано", auto_now_add=True)
    sent_at = models.DateTimeField("Отправлено", null=True, blank=True)

    class Meta:
        verbose_name = "Напоминание о событии"
        verbose_name_plural = "Напоминания о событиях"
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["user", "business"], name="one_reminder_per_event")]

    def __str__(self):
        return f"Напоминание #{self.pk}"


class ContactClick(models.Model):
    """Вошедший на сайт человек открыл контакты объявления. Через неделю бот спросит, как всё прошло,
    и предложит поставить оценку."""

    user = models.ForeignKey(
        TelegramUser, on_delete=models.CASCADE, related_name="contact_clicks", verbose_name="Пользователь"
    )
    business = models.ForeignKey(
        Business, on_delete=models.CASCADE, related_name="contact_clicks", verbose_name="Объявление"
    )
    created_at = models.DateTimeField("Когда", auto_now_add=True)
    asked_at = models.DateTimeField("Спросили об оценке", null=True, blank=True)

    class Meta:
        verbose_name = "Открытые контакты"
        verbose_name_plural = "Открытые контакты"
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["user", "business"], name="one_contact_click_per_user")]

    def __str__(self):
        return f"Контакты #{self.pk}"


class Complaint(models.Model):
    """Жалоба посетителя на объявление или отзыв. Приходит админам в бот с кнопками «Скрыть» / «Оставить»."""

    class Reason(models.TextChoices):
        SPAM = "spam", "Спам или обман"
        WRONG = "wrong", "Неверные данные"
        CLOSED = "closed", "Больше не работает / неактуально"
        OFFENSIVE = "offensive", "Оскорбления"
        OTHER = "other", "Другое"

    class Status(models.TextChoices):
        NEW = "new", "Новая"
        HIDDEN = "hidden", "Скрыто"
        KEPT = "kept", "Оставлено"

    reporter = models.ForeignKey(
        TelegramUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="complaints",
        verbose_name="От кого",
    )
    business = models.ForeignKey(
        Business, on_delete=models.CASCADE, related_name="complaints", verbose_name="Объявление"
    )
    review = models.ForeignKey(
        Review,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="complaints",
        verbose_name="Отзыв",
        help_text="Заполнено, если жалуются на отзыв, а не на объявление",
    )
    reason = models.CharField("Причина", max_length=16, choices=Reason.choices, default=Reason.OTHER)
    text = models.CharField("Комментарий", max_length=500, blank=True)
    status = models.CharField("Решение", max_length=16, choices=Status.choices, default=Status.NEW, db_index=True)
    admin_notified = models.BooleanField("Отправлена админам в бот", default=False)
    created_at = models.DateTimeField("Создана", auto_now_add=True)
    decided_at = models.DateTimeField("Решена", null=True, blank=True)

    class Meta:
        verbose_name = "Жалоба"
        verbose_name_plural = "Жалобы"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Жалоба #{self.pk}"

    def decide(self, hide, reason_text=""):
        """Скрыть: отзыв перестаёт показываться, объявление отклоняется с причиной (владелец увидит её в кабинете).
        reason_text — причина на языке владельца; пусто — по-русски."""
        if hide and self.review_id:
            review = self.review
            review.is_visible = False
            review.save()
        elif hide:
            business = self.business
            business.reject((reason_text or "Скрыто по жалобе: " + self.get_reason_display().lower())[:255])
            business.save()
        self.status = self.Status.HIDDEN if hide else self.Status.KEPT
        self.decided_at = timezone.now()
        self.save(update_fields=["status", "decided_at"])


class PromoRequest(models.Model):
    """Заявка владельца из кабинета: знак «Проверено», партнёрство или реклама. Приходит админам в бот."""

    class Kind(models.TextChoices):
        VERIFIED = "verified", "Знак «Проверено»"
        PARTNER = "partner", "Партнёрство"
        AD = "ad", "Реклама"

    user = models.ForeignKey(
        TelegramUser, on_delete=models.CASCADE, related_name="promo_requests", verbose_name="Пользователь"
    )
    business = models.ForeignKey(
        Business,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="promo_requests",
        verbose_name="Объявление",
    )
    kind = models.CharField("Что хочет", max_length=16, choices=Kind.choices)
    admin_notified = models.BooleanField("Отправлена админам в бот", default=False)
    is_done = models.BooleanField("Обработана", default=False)
    created_at = models.DateTimeField("Создана", auto_now_add=True)

    class Meta:
        verbose_name = "Заявка на продвижение"
        verbose_name_plural = "Заявки на продвижение"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Заявка #{self.pk}: {self.get_kind_display()}"


class BotState(models.Model):
    """Мелкие отметки воркера между запусками, например «сводка за неделю отправлена такого-то числа»."""

    key = models.CharField("Ключ", max_length=64, unique=True)
    value = models.CharField("Значение", max_length=255, blank=True)
    updated_at = models.DateTimeField("Изменено", auto_now=True)

    class Meta:
        verbose_name = "Отметка воркера"
        verbose_name_plural = "Отметки воркера"

    def __str__(self):
        return self.key

    @classmethod
    def get(cls, key, default=""):
        return cls.objects.filter(key=key).values_list("value", flat=True).first() or default

    @classmethod
    def set(cls, key, value):
        cls.objects.update_or_create(key=key, defaults={"value": str(value)})


# --- статистика, сохранённое, поиск без результатов ------------------------------------------


class DailyStat(models.Model):
    """Просмотры и открытия контактов объявления за день — для статистики в кабинете владельца."""

    business = models.ForeignKey(
        Business, on_delete=models.CASCADE, related_name="daily_stats", verbose_name="Объявление"
    )
    day = models.DateField("День")
    views = models.PositiveIntegerField("Просмотры", default=0)
    contacts = models.PositiveIntegerField("Открыли контакты", default=0)

    class Meta:
        verbose_name = "Статистика за день"
        verbose_name_plural = "Статистика по дням"
        ordering = ["-day"]
        constraints = [models.UniqueConstraint(fields=["business", "day"], name="one_stat_per_day")]

    def __str__(self):
        return f"{self.business_id} · {self.day}"

    @classmethod
    def bump(cls, business_id, field, day=None):
        """+1 к просмотрам или контактам за сегодня. Строка дня создаётся при первом событии."""
        day = day or timezone.localdate()
        if cls.objects.filter(business_id=business_id, day=day).update(**{field: models.F(field) + 1}):
            return
        try:
            with transaction.atomic():
                cls.objects.create(business_id=business_id, day=day, **{field: 1})
        except IntegrityError:  # строку дня только что создал параллельный запрос
            cls.objects.filter(business_id=business_id, day=day).update(**{field: models.F(field) + 1})


class SavedListing(models.Model):
    """Объявление, которое посетитель сохранил себе («☆ Сохранить»)."""

    user = models.ForeignKey(TelegramUser, on_delete=models.CASCADE, related_name="saved", verbose_name="Пользователь")
    business = models.ForeignKey(Business, on_delete=models.CASCADE, related_name="saved_by", verbose_name="Объявление")
    created_at = models.DateTimeField("Сохранено", auto_now_add=True)

    class Meta:
        verbose_name = "Сохранённое объявление"
        verbose_name_plural = "Сохранённые объявления"
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["user", "business"], name="save_listing_once")]

    def __str__(self):
        return f"{self.user_id} → {self.business_id}"


class SearchMiss(models.Model):
    """Запрос, по которому ничего не нашлось: кого не хватает в каталоге. Кто искал — не храним."""

    class Source(models.TextChoices):
        SITE = "site", "Поиск на сайте"
        BOT = "bot", "Поиск через бота в чате"

    query = models.CharField("Запрос", max_length=64)
    source = models.CharField("Где искали", max_length=8, choices=Source.choices, default=Source.SITE)
    city = models.ForeignKey(City, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Город")
    count = models.PositiveIntegerField("Сколько раз", default=1)
    first_at = models.DateTimeField("Впервые", auto_now_add=True)
    last_at = models.DateTimeField("Последний раз", auto_now=True)

    class Meta:
        verbose_name = "Поиск без результатов"
        verbose_name_plural = "Поиски без результатов"
        ordering = ["-count", "-last_at"]

    def __str__(self):
        return self.query

    @classmethod
    def note(cls, query, source, city=None):
        query = " ".join(str(query or "").lower().split())[:64]
        if len(query) < 2:
            return
        if not cls.objects.filter(query=query, source=source, city=city).update(
            count=models.F("count") + 1, last_at=timezone.now()
        ):
            cls.objects.create(query=query, source=source, city=city)
