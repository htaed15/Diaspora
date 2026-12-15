from datetime import timedelta

from django.conf import settings
from django.contrib import admin, messages
from django.db.models import Q
from django.utils import timezone

from .i18n import LANGS
from .models import (
    Ad,
    BotState,
    Business,
    BusinessPhoto,
    BusinessVideo,
    Category,
    CategoryGroup,
    ChannelPost,
    City,
    Complaint,
    ContactClick,
    Country,
    DailyStat,
    EventReminder,
    PromoRequest,
    Review,
    SavedListing,
    SearchMiss,
    Subscription,
    TelegramUser,
)


@admin.register(Country)
class CountryAdmin(admin.ModelAdmin):
    list_display = ("code", "name_uk", "name_ru", "name_en", "is_active", "channels_list", "order")
    list_editable = ("is_active", "order")
    search_fields = ("code", "name_uk", "name_ru", "name_en")
    fieldsets = (
        (None, {"fields": ("code", "name_uk", "name_ru", "name_en", "currency", "order")}),
        (
            "Рамка на карте",
            {
                "fields": (("south", "west"), ("north", "east")),
                "description": "Основная территория в градусах. По ней карта анкеты показывает страну, "
                "а метка далеко за рамкой не принимается, когда сервис карт не отвечает.",
            },
        ),
        (
            "Запуск",
            {
                "fields": ("is_active",),
                "description": "Пока флаг снят, страну можно готовить: города, заведения, каналы. "
                "Пользователи бота увидят её после включения.",
            },
        ),
        (
            "Новостные каналы",
            {
                "fields": ("channel_uk", "channel_ru", "channel_en"),
                "description": "Бот должен быть админом каналов с правом публикации. Пустой язык — без постов.",
            },
        ),
    )

    @admin.display(description="Каналы")
    def channels_list(self, obj):
        return ", ".join(obj.channels().values()) or "—"


@admin.register(City)
class CityAdmin(admin.ModelAdmin):
    list_display = ("name_uk", "name_ru", "name_en", "country", "order", "is_active")
    list_filter = ("country", "is_active")
    list_editable = ("order", "is_active")
    search_fields = ("name_uk", "name_ru", "name_en", "slug")


class SubcategoryInline(admin.TabularInline):
    model = Category
    fk_name = "parent"
    extra = 0
    fields = ("name_uk", "name_ru", "name_en", "slug", "order", "is_active")


class SectionInline(admin.TabularInline):
    model = Category
    fk_name = "group"
    extra = 0
    fields = ("name_uk", "name_ru", "name_en", "slug", "emoji", "order", "is_active")
    verbose_name = "Раздел"
    verbose_name_plural = "Разделы надраздела"


@admin.register(CategoryGroup)
class CategoryGroupAdmin(admin.ModelAdmin):
    list_display = ("name_ru", "name_uk", "name_en", "kind", "emoji", "slug", "order", "is_active")
    list_editable = ("order", "is_active")
    list_filter = ("kind",)
    search_fields = ("name_uk", "name_ru", "name_en", "slug")
    inlines = [SectionInline]


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("__str__", "group", "emoji", "slug", "order", "is_active")
    list_filter = ("is_active", "group", ("parent", admin.RelatedOnlyFieldListFilter))
    search_fields = ("name_uk", "name_ru", "name_en", "slug")
    list_editable = ("order", "is_active")
    inlines = [SubcategoryInline]

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("parent", "group")


@admin.register(TelegramUser)
class TelegramUserAdmin(admin.ModelAdmin):
    list_display = (
        "__str__",
        "telegram_id",
        "email",
        "with_google",
        "first_name",
        "language",
        "country",
        "city",
        "is_blocked",
        "created_at",
        "last_seen_at",
    )
    list_filter = ("language", "is_blocked", "country", "city")
    search_fields = ("username", "first_name", "email")
    list_editable = ("is_blocked",)
    # способы входа меняет сам человек в кабинете; вручную — только почту (например, исправить опечатку)
    readonly_fields = ("telegram_id", "google_sub", "created_at", "last_seen_at")

    @admin.display(description="Google", boolean=True)
    def with_google(self, obj):
        return bool(obj.google_sub)

    def save_model(self, request, obj, form, change):
        obj.email = (
            obj.email or ""
        ).strip().lower() or None  # пустая почта хранится как NULL: иначе не даст уникальность
        super().save_model(request, obj, form, change)


class BusinessPhotoInline(admin.TabularInline):
    model = BusinessPhoto
    extra = 0
    fields = ("image", "file_id", "order", "credit", "source_url")


class BusinessVideoInline(admin.TabularInline):
    model = BusinessVideo
    extra = 0
    fields = ("video", "file_id", "order")


class ReviewInline(admin.TabularInline):
    model = Review
    extra = 0
    fields = ("rating", "text", "author", "is_visible", "created_at")
    readonly_fields = ("rating", "text", "author", "created_at")
    can_delete = True
    show_change_link = True

    def has_add_permission(self, request, obj=None):
        return False  # отзывы пишут пользователи в боте


@admin.register(Business)
class BusinessAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "category",
        "city",
        "status",
        "is_partner",
        "is_verified",
        "verified_until",
        "rating_avg",
        "rating_count",
        "views_count",
        "created_at",
    )
    list_filter = (
        "status",
        "is_partner",
        "is_verified",
        "translation_status",
        "city",
        ("category__parent", admin.RelatedOnlyFieldListFilter),
    )
    search_fields = (
        "name",
        "name_uk",
        "name_ru",
        "name_en",
        "description_uk",
        "description_ru",
        "description_en",
        "phone",
        "address",
        "telegram",
    )
    list_select_related = ("category", "category__parent", "city")
    # подразделов почти 400 — выбор с поиском, а не длинный список
    autocomplete_fields = ("owner", "category", "extra_categories")
    readonly_fields = (
        "created_at",
        "updated_at",
        "approved_at",
        "views_count",
        "announced",
        "owner_notified",
        "last_report_at",
        "priority",
        "rating_avg",
        "rating_count",
        "geocoded_address",
        "subs_sent",
    )
    inlines = [BusinessPhotoInline, BusinessVideoInline, ReviewInline]
    actions = [
        "approve_selected",
        "reject_selected",
        "retranslate_selected",
        "retranslate_names_selected",
        "hide_selected",
    ]
    fieldsets = (
        (
            "Основное",
            {"fields": ("name", "category", "extra_categories", "country", "city", "owner", "status", "reject_reason")},
        ),
        (
            "Партнёрство и знак «Проверено»",
            {
                "fields": (
                    "is_partner",
                    "partner_until",
                    "partner_offer",
                    "is_verified",
                    "verified_at",
                    "admin_review",
                    "no_language_note",
                    "priority",
                    "rating_avg",
                    "rating_count",
                ),
                "description": "Партнёр — всегда вверху списка и выделен цветом; обязательно предложение для "
                "клиентов платформы. «Проверено» — вы сами воспользовались услугой; нужен ваш отзыв.",
            },
        ),
        (
            "Название на языках сайта",
            {
                "fields": ("name_uk", "name_ru", "name_en"),
                "description": "Заполняет воркер: переводит описательную часть («Салон красоты» → «Beauty salon»), "
                "имена собственные оставляет как написаны. Неудачный перевод можно исправить здесь — воркер его "
                "не перезапишет. Пустое поле воркер заполнит снова. При смене названия переводы сбрасываются.",
            },
        ),
        (
            "Описание",
            {"fields": ("source_language", "description_uk", "description_ru", "description_en", "translation_status")},
        ),
        (
            "Контакты",
            {"fields": ("address", "phone", "messengers", "telegram", "instagram", "website", "languages", "hours")},
        ),
        (
            "Вакансия, событие, жильё, туристическое место",
            {
                "fields": ("details", "starts_at", "expires_at", "expiry_notified"),
                "description": "«Поля анкеты» — то, что автор заполнил сверх общего: зарплата, цена, комнаты, вход. "
                "«Показывать до»: вакансии и жильё видны 30 дней после публикации, событие — до конца своего дня; "
                "пусто — бессрочно. Тип анкеты задаёт надраздел категории.",
            },
        ),
        (
            "Карта",
            {
                "fields": ("latitude", "longitude", "geocoded_address"),
                "description": "Координаты воркер находит по адресу сам. Можно вписать вручную — тогда их не тронет.",
            },
        ),
        (
            "Служебное",
            {
                "fields": (
                    "announced",
                    "owner_notified",
                    "admin_notified",
                    "subs_sent",
                    "views_count",
                    "last_report_at",
                    "created_at",
                    "updated_at",
                    "approved_at",
                )
            },
        ),
    )

    @admin.display(description="«Проверено» до")
    def verified_until(self, obj):
        """Знак действует год; после этой даты — повторная проверка или снять знак (бот напомнит за 2 недели)."""
        if not obj.is_verified or not obj.verified_at:
            return "—"
        until = obj.verified_at + timedelta(days=365)
        return f"{until:%d.%m.%Y}" + (" — истёк" if until < timezone.localdate() else "")

    NAME_TRANSLATIONS = ("name_uk", "name_ru", "name_en")

    def save_model(self, request, obj, form, change):
        # Название изменили, а переводы не трогали — они от прежнего названия: сбрасываем, воркер переведёт заново
        if "name" in form.changed_data and not set(self.NAME_TRANSLATIONS) & set(form.changed_data):
            for field in self.NAME_TRANSLATIONS:
                setattr(obj, field, "")
        # Статус, выставленный вручную в форме, проходит через ту же логику, что и кнопки в боте.
        if "status" in form.changed_data:
            if obj.status == Business.Status.APPROVED:
                obj.approve()
            elif obj.status == Business.Status.REJECTED:
                obj.reject(obj.reject_reason)
        elif "starts_at" in form.changed_data and "expires_at" not in form.changed_data and obj.kind == "event":
            obj.refresh_expiry()  # дату события перенесли — срок показа считается от новой даты
        super().save_model(request, obj, form, change)
        self._warn_partner_limit(request, obj)

    PARTNERS_PER_CATEGORY = 3  # обещано на странице «Для бизнеса»: не больше трёх партнёров в категории города

    def _warn_partner_limit(self, request, obj):
        if not obj.partner_active():
            return
        today = timezone.localdate()
        others = (
            Business.objects.filter(category_id=obj.category_id, city_id=obj.city_id, is_partner=True)
            .exclude(pk=obj.pk)
            .filter(Q(partner_until__isnull=True) | Q(partner_until__gte=today))
        )
        if others.count() >= self.PARTNERS_PER_CATEGORY:
            names = ", ".join(others.values_list("name", flat=True)[:5])
            self.message_user(
                request,
                f"В категории «{obj.category}» города {obj.city} теперь {others.count() + 1} партнёра "
                f"(обещано не больше {self.PARTNERS_PER_CATEGORY}). Другие партнёры: {names}.",
                messages.WARNING,
            )

    @admin.action(description="Одобрить и опубликовать")
    def approve_selected(self, request, queryset):
        count = 0
        for business in queryset:
            business.approve()
            business.save()
            count += 1
        self.message_user(request, f"Одобрено: {count}", messages.SUCCESS)

    @admin.action(description="Отклонить")
    def reject_selected(self, request, queryset):
        count = 0
        for business in queryset:
            business.reject(business.reject_reason)
            business.save()
            count += 1
        self.message_user(request, f"Отклонено: {count}. Причину можно указать в карточке.", messages.WARNING)

    def changelist_view(self, request, extra_context=None):
        if request.method == "GET" and "_popup" not in request.GET:
            self._translation_notice(request)
        return super().changelist_view(request, extra_context)

    def _translation_notice(self, request):
        """Подсказка над списком, если описания не переводятся: нет ключа API или перевод падает с ошибкой."""
        failed = Business.objects.filter(
            status=Business.Status.APPROVED, translation_status=Business.TranslationStatus.FAILED
        ).count()
        if not settings.ANTHROPIC_API_KEY:
            self.message_user(
                request,
                "Автоперевод выключен: в .env на сервере не задан ANTHROPIC_API_KEY, описания показываются "
                f"на языке автора. Объявлений без перевода: {failed}. После добавления ключа и перезапуска "
                "воркер переведёт их сам.",
                messages.WARNING,
            )
        elif failed:
            error = BotState.get("translate_error")
            self.message_user(
                request,
                f"Не переведено объявлений: {failed}."
                + (f" Последняя ошибка: {error}." if error else "")
                + " Воркер повторит попытку сам — раз в сутки и после перезапуска; фильтр «Перевод: Не удалось» "
                "покажет эти объявления.",
                messages.WARNING,
            )

    @admin.action(description="Перевести описание заново")
    def retranslate_selected(self, request, queryset):
        count = 0
        for business in queryset:
            source = business.source_description()
            if not source:
                continue
            for code in LANGS:
                if code != business.source_language:
                    setattr(business, f"description_{code}", "")
            business.translation_status = Business.TranslationStatus.PENDING
            business.save()
            count += 1
        self.message_user(request, f"Поставлено в очередь на перевод: {count}", messages.SUCCESS)

    @admin.action(description="Перевести название заново")
    def retranslate_names_selected(self, request, queryset):
        count = queryset.update(name_uk="", name_ru="", name_en="")
        self.message_user(request, f"Названий в очереди на перевод: {count}", messages.SUCCESS)

    @admin.action(description="Скрыть из каталога")
    def hide_selected(self, request, queryset):
        updated = queryset.update(status=Business.Status.HIDDEN)
        self.message_user(request, f"Скрыто: {updated}", messages.SUCCESS)


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("business", "rating", "short_text", "author", "has_reply", "is_visible", "created_at")
    list_filter = ("is_visible", "rating", "language")
    list_editable = ("is_visible",)
    search_fields = ("text", "business__name", "author__username", "author__first_name")
    autocomplete_fields = ("business", "author")
    list_select_related = ("business", "author")
    actions = ["hide_selected", "show_selected"]

    @admin.display(description="Текст")
    def short_text(self, obj):
        return (obj.text[:80] + "…") if len(obj.text) > 80 else obj.text

    @admin.display(description="Ответ владельца", boolean=True)
    def has_reply(self, obj):
        return bool(obj.reply)

    def _set_visible(self, request, queryset, visible):
        count = 0
        for review in queryset:  # по одному, чтобы пересчитался рейтинг заведения
            review.is_visible = visible
            review.save()
            count += 1
        self.message_user(request, f"Изменено: {count}", messages.SUCCESS)

    @admin.action(description="Скрыть отзывы")
    def hide_selected(self, request, queryset):
        self._set_visible(request, queryset, False)

    @admin.action(description="Показать отзывы")
    def show_selected(self, request, queryset):
        self._set_visible(request, queryset, True)

    def delete_queryset(self, request, queryset):
        for review in queryset:  # массовое удаление тоже пересчитывает рейтинг
            review.delete()


@admin.register(Ad)
class AdAdmin(admin.ModelAdmin):
    list_display = ("title", "placement", "country", "category", "is_active", "starts_on", "ends_on", "shows", "clicks")
    list_filter = ("is_active", "placement", "country")
    list_editable = ("is_active",)
    search_fields = ("title", "text", "url")
    readonly_fields = ("shows", "clicks", "created_at")


@admin.register(ChannelPost)
class ChannelPostAdmin(admin.ModelAdmin):
    list_display = ("__str__", "kind", "country", "language", "channel", "status", "attempts", "created_at", "sent_at")
    list_filter = ("kind", "country", "language", "status")
    search_fields = ("text",)
    readonly_fields = ("status", "attempts", "error", "message_id", "created_at", "sent_at")
    fields = ("kind", "country", "language", "channel", "text", "photo_file_id", "business") + readonly_fields
    autocomplete_fields = ("business",)
    actions = ["resend_selected"]

    def save_model(self, request, obj, form, change):
        if not obj.channel and obj.country_id:
            obj.channel = obj.country.channels().get(obj.language, "")
        if not obj.channel:
            self.message_user(
                request,
                "Канал не задан: выбери страну, у которой заполнен канал этого языка, или впиши канал вручную.",
                messages.WARNING,
            )
        super().save_model(request, obj, form, change)

    @admin.action(description="Отправить ещё раз")
    def resend_selected(self, request, queryset):
        updated = queryset.update(status=ChannelPost.PostStatus.PENDING, attempts=0, error="")
        self.message_user(request, f"Снова в очереди: {updated}", messages.SUCCESS)


# --- бот-помощник: подписки, напоминания, жалобы, заявки -----------------------------------------


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ("user", "group", "category", "city", "country", "created_at")
    list_filter = ("country", "group")
    list_select_related = ("user", "group", "category", "city", "country")
    autocomplete_fields = ("user",)
    readonly_fields = ("created_at", "last_sent_at")


@admin.register(EventReminder)
class EventReminderAdmin(admin.ModelAdmin):
    list_display = ("business", "user", "created_at", "sent_at")
    list_select_related = ("business", "user")
    autocomplete_fields = ("user", "business")
    readonly_fields = ("created_at",)


@admin.register(ContactClick)
class ContactClickAdmin(admin.ModelAdmin):
    list_display = ("business", "user", "created_at", "asked_at")
    list_select_related = ("business", "user")
    autocomplete_fields = ("user", "business")
    readonly_fields = ("created_at",)


@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = ("business", "about", "reason", "short_text", "reporter", "status", "created_at")
    list_filter = ("status", "reason")
    list_select_related = ("business", "reporter", "review")
    search_fields = ("business__name", "text")
    autocomplete_fields = ("reporter", "business", "review")
    readonly_fields = ("created_at", "decided_at", "admin_notified")
    actions = ["hide_selected", "keep_selected"]

    @admin.display(description="На что")
    def about(self, obj):
        return "отзыв" if obj.review_id else "объявление"

    @admin.display(description="Комментарий")
    def short_text(self, obj):
        return obj.text[:60]

    @admin.action(description="Скрыть то, на что жалуются")
    def hide_selected(self, request, queryset):
        count = 0
        for complaint in queryset.filter(status=Complaint.Status.NEW):
            complaint.decide(True)
            count += 1
        self.message_user(request, f"Скрыто по жалобам: {count}", messages.WARNING)

    @admin.action(description="Оставить как есть")
    def keep_selected(self, request, queryset):
        count = 0
        for complaint in queryset.filter(status=Complaint.Status.NEW):
            complaint.decide(False)
            count += 1
        self.message_user(request, f"Оставлено: {count}", messages.SUCCESS)


@admin.register(PromoRequest)
class PromoRequestAdmin(admin.ModelAdmin):
    list_display = ("kind", "business", "user", "is_done", "created_at")
    list_filter = ("is_done", "kind")
    list_editable = ("is_done",)
    list_select_related = ("business", "user")
    autocomplete_fields = ("user", "business")
    readonly_fields = ("created_at", "admin_notified")


@admin.register(SearchMiss)
class SearchMissAdmin(admin.ModelAdmin):
    """Что искали и не нашли — список тех, кого стоит позвать в каталог."""

    list_display = ("query", "count", "city", "source", "last_at")
    list_filter = ("source", "city")
    search_fields = ("query",)
    readonly_fields = ("query", "source", "city", "count", "first_at", "last_at")

    def has_add_permission(self, request):
        return False


@admin.register(DailyStat)
class DailyStatAdmin(admin.ModelAdmin):
    list_display = ("business", "day", "views", "contacts")
    list_select_related = ("business",)
    date_hierarchy = "day"
    search_fields = ("business__name",)
    autocomplete_fields = ("business",)


@admin.register(SavedListing)
class SavedListingAdmin(admin.ModelAdmin):
    list_display = ("business", "user", "created_at")
    list_select_related = ("business", "user")
    autocomplete_fields = ("user", "business")
    readonly_fields = ("created_at",)
