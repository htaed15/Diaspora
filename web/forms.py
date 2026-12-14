"""Анкета объявления в кабинете (заведение, вакансия, событие, жильё, туристическое место)
и проверка загружаемых фото и видео."""

import os
import re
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
from catalog.models import MAX_CATEGORIES, MESSENGERS, Category, City, international_phone

from .pins import pin_in_country
from .texts import tr

MAX_PHOTOS, MAX_VIDEOS = 5, 2
PHOTO_MAX_BYTES = 10 * 1024 * 1024
VIDEO_MAX_BYTES = 20 * 1024 * 1024
PHOTO_TYPES = {".jpg": b"\xff\xd8\xff", ".jpeg": b"\xff\xd8\xff", ".png": b"\x89PNG"}
VIDEO_TYPES = {".mp4", ".mov"}
# пометка рядом с номером («+36 30 123 4567 (Viber)») — то же, что отметка мессенджера
PHONE_HINTS = {"whatsapp": re.compile(r"whats\s?app", re.I), "viber": re.compile(r"viber", re.I)}


def section_kind(section):
    return section.group.kind if section.group_id else kinds.BUSINESS


def section_tree(lang, kind=kinds.BUSINESS):
    """Разделы этого типа анкеты, сгруппированные по надразделам, с подразделами — для выбора в два шага:
    [(название надраздела, [{"id", "label", "subs": [(id, название)], "other": bool}])].
    «Другое» — это сам раздел: его предлагаем, если в разделе нет своего «Другие …»."""
    sections = (
        Category.objects.filter(is_active=True, parent__isnull=True)
        .select_related("group")
        .prefetch_related("children")
        .order_by("group__order", "order", "name_uk")
    )
    groups, by_name = [], {}
    for section in sections:
        if section_kind(section) != kind:
            continue
        group_name = (
            section.group.get_name(lang) if section.group and section.group.is_active else tr(lang, "cat_other")
        )
        children = sorted((c for c in section.children.all() if c.is_active), key=lambda c: (c.order, c.name_uk))
        entry = {
            "id": section.id,
            "label": section.get_name(lang),
            "subs": [(c.id, c.get_name(lang)) for c in children],
            "other": bool(children) and not any("other" in c.slug.split("-") for c in children),
        }
        if group_name not in by_name:
            by_name[group_name] = []
            groups.append((group_name, by_name[group_name]))
        by_name[group_name].append(entry)
    return groups


def category_fields(business):
    """Раздел и отмеченные подразделы объявления — для анкеты при правке."""
    category = business.category
    section_id = category.parent_id or category.id
    checked = [c.id for c in business.all_categories()]
    return {"section": section_id, "subcats": checked}


def form_countries(lang, keep_id=None):
    """Открытые страны с городами для анкеты, по алфавиту названий: [{"country", "cities": [(id, название)]}].
    Города от пользователей — только с опубликованными заведениями (и keep_id); «Другой город» — последним."""
    cities = services.listed_cities(City.objects.filter(country__is_active=True).select_related("country"), keep_id)
    by_country = {}
    for city in cities:
        entry = by_country.setdefault(city.country_id, {"country": city.country, "cities": []})
        entry["cities"].append((city.id, city.get_name(lang)))
    return sorted(by_country.values(), key=lambda entry: entry["country"].get_name(lang).casefold())


def city_choices(countries, lang):
    """Варианты поля «Город»: при одной стране — просто города, иначе — города по странам."""
    if len(countries) == 1:
        return countries[0]["cities"]
    return [(entry["country"].get_name(lang), entry["cities"]) for entry in countries]


class BusinessForm(forms.Form):
    name = forms.CharField(max_length=NAME_MAX)
    # категория выбирается в два шага: раздел, потом до трёх его подразделов (или «Другое» — сам раздел)
    section = forms.TypedChoiceField(coerce=int)
    subcats = forms.TypedMultipleChoiceField(coerce=int, required=False)
    city = forms.TypedChoiceField(coerce=int)
    # название города, если выбран «Другой город»
    city_name = forms.CharField(max_length=services.CITY_NAME_MAX, required=False)
    address = forms.CharField(max_length=SHORT_FIELD_MAX, required=False)
    # точка на карте: её ставит поиск по адресу, автор поправляет и подтверждает
    latitude = forms.FloatField(required=False, min_value=-90, max_value=90, widget=forms.HiddenInput)
    longitude = forms.FloatField(required=False, min_value=-180, max_value=180, widget=forms.HiddenInput)
    location_ok = forms.BooleanField(required=False)
    phone = forms.CharField(max_length=50, required=False)
    # на этом номере есть WhatsApp / Viber — на странице появятся кнопки
    messengers = forms.MultipleChoiceField(
        choices=list(MESSENGERS.items()), required=False, widget=forms.CheckboxSelectMultiple
    )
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
        "name",
        "section",
        "subcats",
        "starts_at",
        "*",
        "city",
        "city_name",
        "address",
        "latitude",
        "longitude",
        "location_ok",
        "hours",
        "phone",
        "messengers",
        "telegram",
        "instagram",
        "website",
        "languages",
        "description",
        "no_language_note",
        "consent",
    ]

    def __init__(
        self,
        *args,
        lang="ru",
        require_consent=True,
        keep_city=None,
        kind=kinds.BUSINESS,
        keep_category=None,
        default_country="",
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self.lang = lang
        self.kind = kind
        self.require_consent = require_consent
        self.keep_category = keep_category  # основной подраздел при правке остаётся основным
        self._build_for_kind()
        self.section_groups = section_tree(lang, kind)
        self.sections = {s["id"]: s for _name, items in self.section_groups for s in items}
        self.fields["section"].choices = [("", tr(lang, "f_section_pick"))] + [
            (name, [(s["id"], s["label"]) for s in items]) for name, items in self.section_groups
        ]
        self.fields["subcats"].choices = [
            (value, label)
            for s in self.sections.values()
            for value, label in [*s["subs"], *([(s["id"], tr(lang, "f_subcat_other"))] if s["other"] else [])]
        ]
        self.max_categories = MAX_CATEGORIES
        countries = form_countries(lang, keep_city)
        self.fields["city"].choices = city_choices(countries, lang)
        self.city_country = {city_id: entry["country"] for entry in countries for city_id, _name in entry["cities"]}
        # Страна, с которой открывается анкета: страна уже выбранного города, иначе та, что человек смотрит в каталоге
        # (не через self["city"]: такое обращение запоминает поле с ещё не переведённой подписью)
        try:
            chosen_city = int((self.data if self.is_bound else self.initial).get("city") or 0)
        except (TypeError, ValueError):
            chosen_city = 0
        start = self.city_country.get(chosen_city)
        if start is None:
            start = next((e["country"] for e in countries if e["country"].code == default_country), None)
        if start is None and countries:
            start = min((e["country"] for e in countries), key=lambda c: (c.order, c.code))
        self.start_country = start.code.lower() if start else ""
        # Список для страницы: по стране она показывает её города, ставит карту и валюту
        self.country_list = [
            {
                "code": e["country"].code.lower(),
                "name": e["country"].get_name(lang),
                "view": list(e["country"].map_view()),
                "currency": e["country"].currency,
                "cities": [[city_id, name] for city_id, name in e["cities"]],
            }
            for e in countries
        ]
        if start is not None and not self.is_bound:
            for name in ("salary_currency", "price_currency"):  # в новой анкете — валюта страны
                if (
                    name in self.fields
                    and name not in self.initial
                    and start.currency in dict(self.fields[name].choices)
                ):
                    self.fields[name].initial = start.currency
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
        self.fields["subcats"].label = tr(lang, "f_subcats", max=MAX_CATEGORIES)
        labels = {
            "name": "f_name",
            "section": "f_section",
            "city": "f_city",
            "address": "f_address",
            "phone": "f_phone",
            "messengers": "f_messengers",
            "telegram": "f_telegram",
            "instagram": "f_instagram",
            "website": "f_website",
            "languages": "f_languages",
            "hours": "f_hours",
            "description": "f_description",
            "no_language_note": "f_no_language",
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
                if name.endswith("_currency"):  # «Ft (HUF)», «€ (EUR)»; у валют без своего знака — просто код
                    choices = [(o, f"{kinds.CURRENCY[o]} ({o})" if o in kinds.CURRENCY else o) for o in options]
                else:
                    choices = [(o, kinds.tx(lang, f"{name}.{o}")) for o in options]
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

    def subcat_groups(self):
        """Подразделы для шаблона: по разделам, с отметками (из отправленной анкеты или из объявления)."""
        if self.is_bound:
            checked = {int(x) for x in self.data.getlist("subcats") if str(x).isdigit()}
        else:
            checked = set(self.initial.get("subcats") or [])
        return [
            {
                "id": s["id"],
                "label": s["label"],
                "subs": [{"id": i, "label": label, "checked": i in checked} for i, label in s["subs"]],
                "other": s["other"],
                "other_checked": s["id"] in checked,
            }
            for s in self.sections.values()
            if s["subs"]
        ]

    def _clean_categories(self, data):
        """Основная категория и дополнительные подразделы из выбранного раздела и отметок."""
        section = self.sections.get(data.get("section"))
        if section is None:
            return
        if not section["subs"]:  # раздел без подразделов («Другая работа»)
            data["category"], data["extra_categories"] = section["id"], []
            return
        ticked = set(data.get("subcats") or [])
        # в порядке каталога; отметки в других разделах (выбрали раздел, потом передумали) не считаются
        chosen = [i for i, _label in section["subs"] if i in ticked]
        if not chosen:
            if section["id"] in ticked:  # «Другое» — объявление стоит в самом разделе
                data["category"], data["extra_categories"] = section["id"], []
            else:
                self.add_error("subcats", self._t("f_subcats_error"))
            return
        if len(chosen) > MAX_CATEGORIES:
            self.add_error("subcats", self._t("f_subcats_max", max=MAX_CATEGORIES, count=len(chosen)))
            return
        main = self.keep_category if self.keep_category in chosen else chosen[0]
        data["category"] = main
        data["extra_categories"] = [i for i in chosen if i != main]

    def _clean_messengers(self, data):
        """Отметки «на этом номере есть WhatsApp / Viber». Кнопкам нужен номер с кодом страны —
        без него просим дописать код, а не показываем кнопку, которая никуда не ведёт."""
        chosen = set(data.get("messengers") or [])
        chosen |= {code for code, hint in PHONE_HINTS.items() if hint.search(self.data.get("phone", ""))}
        phone = data.get("phone")
        if not phone:
            chosen = set()  # телефона нет (или в нём ошибка) — отмечать нечего
        elif chosen:
            country = self.city_countries.get(str(data.get("city")), "").upper()
            if not international_phone(phone, country):
                self.add_error("phone", self._t("f_phone_code"))
        data["messengers"] = [code for code in MESSENGERS if code in chosen]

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
            raise forms.ValidationError(
                self._t("f_description_error", min=DESCRIPTION_MIN, max=DESCRIPTION_MAX, count=len(text))
            )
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
        self._clean_categories(data)
        if data.get("city") in self.other_city_ids:
            if not data.get("city_name"):
                self.add_error("city_name", self._t("f_city_name_error"))
        else:
            data["city_name"] = ""
        if data.get("address"):
            has_point = data.get("latitude") is not None and data.get("longitude") is not None
            map_failed = self.data.get("location_auto") == "1" and not has_point  # карта на странице не загрузилась
            country = self.city_country.get(data.get("city"))
            if map_failed:
                data["latitude"] = data["longitude"] = None  # точку по адресу найдёт воркер
            elif not has_point or not data.get("location_ok"):
                self.add_error("location_ok", self._t("f_location_error"))
            elif country is not None and not pin_in_country(country, data["latitude"], data["longitude"])[0]:
                # метку можно поставить только внутри страны объявления
                self.add_error("location_ok", self._t("f_location_country", country=country.get_name(self.lang)))
        else:
            data["latitude"] = data["longitude"] = None
        self._clean_messengers(data)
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
        if (
            needs_contact
            and not self.errors
            and not any(data.get(f) for f in ("phone", "telegram", "instagram", "website"))
        ):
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
