"""Анкета объявления в кабинете (заведение, вакансия, событие, жильё, туристическое место)
и проверка загружаемых фото и видео."""
import os
import uuid
from datetime import timedelta

from django import forms
from django.conf import settings
from django.utils import timezone

from bot.utils import (
    DESCRIPTION_MAX,
    DESCRIPTION_MIN,
    NAME_MAX,
    NAME_MIN,
    SHORT_FIELD_MAX,
    clean_text,
    normalize_instagram,
    normalize_phone,
    normalize_telegram,
    normalize_website,
    split_phones,
)
from catalog import kinds, services
from catalog.i18n import SERVED_LANG_LABELS, SERVED_LANGS
from catalog.models import Category, City

from .texts import tr

MAX_PHOTOS, MAX_VIDEOS = 5, 2
PHOTO_MAX_BYTES = 10 * 1024 * 1024
VIDEO_MAX_BYTES = 20 * 1024 * 1024
PHOTO_TYPES = {".jpg": b"\xff\xd8\xff", ".jpeg": b"\xff\xd8\xff", ".png": b"\x89PNG"}
VIDEO_TYPES = {".mp4", ".mov"}


def section_kind(section):
    return section.group.kind if section.group_id else kinds.BUSINESS


def category_choices(lang, kind=kinds.BUSINESS):
    """Список для выбора в анкете — только разделы этого типа анкеты, сгруппированные по надразделам:
    «Заведения › Еда» → подкатегории; разделы без подкатегорий — прямо под названием надраздела."""
    sections = (
        Category.objects.filter(is_active=True, parent__isnull=True)
        .select_related("group")
        .prefetch_related("children")
        .order_by("group__order", "order", "name_uk")
    )
    choices = []
    plain = {}  # надраздел → разделы без подкатегорий
    for section in sections:
        if section_kind(section) != kind:
            continue
        group_name = section.group.get_name(lang) if section.group and section.group.is_active else ""
        children = sorted((c for c in section.children.all() if c.is_active), key=lambda c: (c.order, c.name_uk))
        if children:
            title = f"{group_name} › {section.get_name(lang)}" if group_name else section.get_name(lang)
            choices.append((title, [(c.id, c.get_name(lang)) for c in children]))
        else:
            key = group_name or tr(lang, "cat_other")
            if key not in plain:
                plain[key] = []
                choices.append((key, plain[key]))
            plain[key].append((section.id, section.get_name(lang)))
    return choices


def city_choices(lang, keep_id=None):
    """Города для анкеты; города от пользователей — только с опубликованными заведениями (и keep_id)."""
    cities = services.listed_cities(City.objects.filter(country__is_active=True).select_related("country"), keep_id)
    cities.sort(key=lambda c: (c.country.order, c.country.code))  # сортировка устойчивая: порядок городов сохраняется
    countries = {}
    for city in cities:
        countries.setdefault(city.country.get_name(lang), []).append((city.id, city.get_name(lang)))
    if len(countries) == 1:
        return next(iter(countries.values()))
    return list(countries.items())


class BusinessForm(forms.Form):
    name = forms.CharField(max_length=NAME_MAX)
    category = forms.TypedChoiceField(coerce=int)
    city = forms.TypedChoiceField(coerce=int)
    # название города, если выбран «Другой город»
    city_name = forms.CharField(max_length=services.CITY_NAME_MAX, required=False)
    address = forms.CharField(max_length=SHORT_FIELD_MAX, required=False)
    # точка на карте: её ставит поиск по адресу, автор поправляет и подтверждает
    latitude = forms.FloatField(required=False, min_value=-90, max_value=90, widget=forms.HiddenInput)
    longitude = forms.FloatField(required=False, min_value=-180, max_value=180, widget=forms.HiddenInput)
    location_ok = forms.BooleanField(required=False)
    phone = forms.CharField(max_length=50, required=False)
    telegram = forms.CharField(max_length=100, required=False)
    instagram = forms.CharField(max_length=200, required=False)
    website = forms.CharField(max_length=200, required=False)
    languages = forms.MultipleChoiceField(
        choices=[(c, SERVED_LANG_LABELS[c]) for c in SERVED_LANGS], widget=forms.CheckboxSelectMultiple
    )
    hours = forms.CharField(max_length=SHORT_FIELD_MAX, required=False)
    description = forms.CharField(widget=forms.Textarea(attrs={"rows": 6}), max_length=DESCRIPTION_MAX + 200)
    no_language_note = forms.CharField(max_length=SHORT_FIELD_MAX, required=False)
    consent = forms.BooleanField(required=False)

    # порядок полей на странице; дополнительные поля типа встают на место "*"
    ORDER = [
        "name", "category", "starts_at", "*", "city", "city_name", "address", "latitude", "longitude", "location_ok",
        "hours", "phone", "telegram", "instagram", "website", "languages", "description", "no_language_note", "consent",
    ]

    def __init__(self, *args, lang="ru", require_consent=True, keep_city=None, kind=kinds.BUSINESS, **kwargs):
        super().__init__(*args, **kwargs)
        self.lang = lang
        self.kind = kind
        self.require_consent = require_consent
        self._build_for_kind()
        self.fields["category"].choices = category_choices(lang, kind)
        self.fields["city"].choices = city_choices(lang, keep_city)
        # «Другой город» есть в каждой стране; по этим id страница показывает поле для названия
        self.other_city_ids = list(
            City.objects.filter(slug=services.OTHER_CITY_SLUG, is_active=True).values_list("id", flat=True)
        )
        # страна каждого города — чтобы поиск адреса на карте не уходил в другие страны
        self.city_countries = {
            str(city_id): code.lower()
            for city_id, code in City.objects.filter(is_active=True).values_list("id", "country__code")
        }
        self.fields["city_name"].label = tr(lang, "f_city_name")
        self.fields["city_name"].widget.attrs["placeholder"] = tr(lang, "f_city_name_hint")
        self.fields["location_ok"].label = tr(lang, "f_location_ok")
        labels = {
            "name": "f_name", "category": "f_category", "city": "f_city", "address": "f_address", "phone": "f_phone",
            "telegram": "f_telegram", "instagram": "f_instagram", "website": "f_website", "languages": "f_languages",
            "hours": "f_hours", "description": "f_description", "no_language_note": "f_no_language",
        }
        for field_name, key in labels.items():
            if field_name in self.fields:
                self.fields[field_name].label = tr(lang, key)
        # у вакансии, события, жилья и места часть общих полей называется по-своему
        for field_name in ("name", "hours", "website", "address", "description"):
            key = f"{field_name}.{kind}"
            if field_name in self.fields and key in kinds.TEXTS:
                self.fields[field_name].label = kinds.tx(lang, key)
        self.fields["consent"].label = tr(lang, "f_consent", brand=settings.PROJECT_NAME)

    def _build_for_kind(self):
        """Убирает общие поля, которые этому типу не нужны, и добавляет его собственные."""
        kind, lang = self.kind, self.lang
        if kind not in kinds.WITH_LANGUAGES:
            del self.fields["languages"], self.fields["no_language_note"]
        if kind not in kinds.WITH_HOURS:
            del self.fields["hours"]
        extra = []
        if kind == kinds.EVENT:
            self.fields["starts_at"] = forms.DateTimeField(
                required=False,
                label=kinds.tx(lang, "starts_at"),
                input_formats=["%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M"],
                widget=forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
            )
        for name, field_type, options in kinds.FIELDS[kind]:
            label = kinds.label(lang, kind, name)
            if field_type == "int":
                field = forms.IntegerField(required=False, min_value=0, max_value=1_000_000_000, label=label)
            elif field_type == "bool":
                field = forms.BooleanField(required=False, label=label)
            elif field_type == "date":
                field = forms.DateField(
                    required=False, label=label, widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")
                )
            elif field_type == "choice":
                names = {"HUF": "Ft (HUF)", "EUR": "€ (EUR)"}
                choices = [(o, names.get(o) or kinds.tx(lang, f"{name}.{o}")) for o in options]
                field = forms.ChoiceField(required=False, choices=choices, label=label)
            else:
                field = forms.CharField(required=False, max_length=SHORT_FIELD_MAX, label=label)
            field.wide = kinds.is_wide(name, field_type)
            self.fields[name] = field
            extra.append(name)
        self.extra_fields = extra
        order = []
        for name in self.ORDER:
            order.extend(extra if name == "*" else [name])
        self.order_fields([name for name in order if name in self.fields])

    def extra_bound(self):
        """Дополнительные поля типа — для шаблона: выводятся одной сеткой в две колонки."""
        return [
            {
                "field": self[name],
                "wide": self.fields[name].wide,
                "check": isinstance(self.fields[name], forms.BooleanField),
            }
            for name in self.extra_fields
        ]

    def details(self):
        """Дополнительные поля типа — в том виде, в котором они сохраняются в Business.details."""
        data = {}
        for name in self.extra_fields:
            value = self.cleaned_data.get(name)
            data[name] = clean_text(value).replace("\n", " ") if isinstance(value, str) else value
        return kinds.clean_details(self.kind, data)

    def _t(self, key, **kwargs):
        return tr(self.lang, key, **kwargs)

    def clean_name(self):
        name = clean_text(self.cleaned_data["name"]).replace("\n", " ")
        if not NAME_MIN <= len(name) <= NAME_MAX:
            raise forms.ValidationError(self._t("f_name_error", min=NAME_MIN, max=NAME_MAX))
        return name

    def clean_description(self):
        text = clean_text(self.cleaned_data["description"])
        if not DESCRIPTION_MIN <= len(text) <= DESCRIPTION_MAX:
            raise forms.ValidationError(self._t("f_description_error", min=DESCRIPTION_MIN, max=DESCRIPTION_MAX, count=len(text)))
        return text

    def clean_phone(self):
        raw = self.cleaned_data["phone"].strip()
        if not raw:
            return ""
        phone = normalize_phone(raw)
        if not phone:
            raise forms.ValidationError(self._t("f_two_phones" if split_phones(raw) else "f_bad_phone"))
        return phone

    def _link(self, field_name, normalize):
        raw = self.cleaned_data[field_name].strip()
        if not raw:
            return ""
        value = normalize(raw)
        if not value:
            raise forms.ValidationError(self._t(f"f_bad_{field_name}"))
        return value

    def clean_telegram(self):
        # на сайте можно писать и просто имя, без @
        return self._link("telegram", lambda v: normalize_telegram(v) or normalize_telegram("@" + v.lstrip("@")))

    def clean_instagram(self):
        return self._link(
            "instagram", lambda v: normalize_instagram(v) or normalize_instagram("instagram.com/" + v.lstrip("@"))
        )

    def clean_website(self):
        return self._link("website", normalize_website)

    def clean_address(self):
        return clean_text(self.cleaned_data["address"]).replace("\n", ", ")[:255]

    def clean_hours(self):
        return clean_text(self.cleaned_data["hours"]).replace("\n", ", ")[:255]

    def clean_no_language_note(self):
        return clean_text(self.cleaned_data["no_language_note"]).replace("\n", " ")

    def clean_city_name(self):
        return services.clean_city_name(self.cleaned_data["city_name"])

    def clean(self):
        data = super().clean()
        if data.get("city") in self.other_city_ids:
            if not data.get("city_name"):
                self.add_error("city_name", self._t("f_city_name_error"))
        else:
            data["city_name"] = ""
        if data.get("address"):
            has_point = data.get("latitude") is not None and data.get("longitude") is not None
            map_failed = self.data.get("location_auto") == "1" and not has_point  # карта на странице не загрузилась
            if map_failed:
                data["latitude"] = data["longitude"] = None  # точку по адресу найдёт воркер
            elif not has_point or not data.get("location_ok"):
                self.add_error("location_ok", self._t("f_location_error"))
        else:
            data["latitude"] = data["longitude"] = None
        kind, lang = self.kind, self.lang
        if kind in kinds.ADDRESS_REQUIRED and not data.get("address"):
            self.add_error("address", kinds.tx(lang, "err.place_address"))
        if kind == kinds.JOB:
            low, high = data.get("salary_from"), data.get("salary_to")
            if low and high and high < low:
                self.add_error("salary_to", kinds.tx(lang, "err.salary_range"))
        if kind == kinds.EVENT:
            starts_at = data.get("starts_at")
            if not starts_at and not data.get("hours") and "starts_at" not in self.errors:
                self.add_error("starts_at", kinds.tx(lang, "err.event_when"))
            elif starts_at and starts_at < timezone.now() - timedelta(days=1):
                self.add_error("starts_at", kinds.tx(lang, "err.event_past"))
        needs_contact = kind in kinds.CONTACT_REQUIRED
        if needs_contact and not self.errors and not any(data.get(f) for f in ("phone", "telegram", "instagram", "website")):
            raise forms.ValidationError(self._t("f_need_contact"))
        if self.require_consent and not data.get("consent"):
            self.add_error("consent", self._t("f_consent_error"))
        return data


def _head(upload, size):
    upload.seek(0)
    head = upload.read(size)
    upload.seek(0)
    return head


def check_photo(upload):
    ext = os.path.splitext(upload.name)[1].lower()
    magic = PHOTO_TYPES.get(ext)
    return bool(magic) and upload.size <= PHOTO_MAX_BYTES and _head(upload, len(magic)) == magic


def check_video(upload):
    ext = os.path.splitext(upload.name)[1].lower()
    # MP4 и MOV начинаются с размера блока и «ftyp» (иногда с «moov»/«wide» у старых MOV)
    head = _head(upload, 12)
    return ext in VIDEO_TYPES and upload.size <= VIDEO_MAX_BYTES and head[4:8] in {b"ftyp", b"moov", b"wide", b"mdat"}


def renamed(upload):
    """Имя файла на диске — случайное: не раскрываем имена файлов пользователя."""
    upload.name = uuid.uuid4().hex + os.path.splitext(upload.name)[1].lower()
    return upload
