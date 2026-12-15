"""Ставит на сайт туристические места из catalog/places_hu.py: объявление в «Местах» с описанием на трёх
языках, адресом, точкой на карте и фото с Викисклада (автор и лицензия — в подписи к фото).

Запускается при каждом деплое после seed_hu (docker-compose.yml, сервис migrate) и ничего не ломает:
- место добавляется один раз; удалённое в админке не возвращается, правки админа не затираются;
- фото, которое не скачалось (нет сети, Викисклад не ответил), докачивается при следующем запуске;
- в каналы и подписчикам места не рассылаются — это справочник, а не новые объявления;
- любая ошибка только пишется в лог: из-за мест деплой не должен останавливаться.

    python manage.py import_places              # тексты и фото
    python manage.py import_places --no-photos  # без скачивания фото
"""

import logging
import time
import urllib.parse
import urllib.request

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from catalog import photos as photo_tools
from catalog.models import BotState, Business, BusinessPhoto, Category, City, Country
from catalog.places_hu import ALIASES, NAMES, NAMES_VERSION, NEW_CITIES, PLACES
from catalog.services import USER_CITY_ORDER

logger = logging.getLogger(__name__)

STATE_PREFIX = "places_hu:"  # BotState: «listing» — место добавлено, «photo» — и фото скачано
NAMES_STATE = "places_names_version"  # какая версия списка названий уже стоит в базе
PHOTO_WIDTH = 1280  # такую ширину Викисклад отдаёт готовой (стандартный размер миниатюр)
DOWNLOAD_TIMEOUT = 30
MAX_PHOTO_BYTES = 15 * 1024 * 1024
PAUSE = 1.0  # между скачиваниями — правила Викисклада просят не спешить


def commons_file_url(name):
    return "https://commons.wikimedia.org/wiki/File:" + urllib.parse.quote(name.replace(" ", "_"))


def commons_download_url(name):
    return (
        "https://commons.wikimedia.org/wiki/Special:FilePath/"
        + urllib.parse.quote(name.replace(" ", "_"))
        + f"?width={PHOTO_WIDTH}"
    )


def photo_credit(author, license_name):
    return f"{author} / Wikimedia Commons, {license_name}"


def download(url):
    """Байты картинки. Викисклад требует понятный User-Agent со ссылкой на проект."""
    site = settings.SITE_URL or "https://diasporain.com"
    request = urllib.request.Request(
        url, headers={"User-Agent": f"{settings.PROJECT_NAME}/1.0 ({site}) catalog import"}
    )
    with urllib.request.urlopen(request, timeout=DOWNLOAD_TIMEOUT) as response:
        data = response.read(MAX_PHOTO_BYTES + 1)
    if len(data) > MAX_PHOTO_BYTES:
        raise ValueError("слишком большой файл")
    return data


class Command(BaseCommand):
    help = "Туристические места Венгрии (catalog/places_hu.py): добавить на сайт и скачать фото"

    def add_arguments(self, parser):
        parser.add_argument("--no-photos", action="store_true", help="не скачивать фото")

    def handle(self, *args, **options):
        try:
            self._run(photos=not options["no_photos"])
        except Exception as error:  # noqa: BLE001 — деплой не должен падать из-за справочника мест
            logger.exception("Места не загружены")
            self.stderr.write(f"Места не загружены: {error}")

    def _run(self, photos):
        country = Country.objects.filter(code="HU").first()
        if country is None:
            self.stdout.write("Страны HU нет — сначала seed_hu")
            return
        created = downloaded = 0
        # Список названий обновили (или ставим его впервые) — он перезаписывает то, что стоит в базе
        self.fresh_names = BotState.get(NAMES_STATE) != NAMES_VERSION
        for place in PLACES:
            try:
                result = self._place(country, place, photos)
            except Exception as error:  # noqa: BLE001 — одно место с ошибкой не мешает остальным
                logger.exception("Место %s не загружено", place.key)
                self.stderr.write(f"Место {place.key} не загружено: {error}")
                continue
            created += result.startswith("created")
            downloaded += result.endswith("photo")
        BotState.set(NAMES_STATE, NAMES_VERSION)
        self.stdout.write(
            self.style.SUCCESS(f"Места: добавлено {created}, фото скачано {downloaded}, всего в списке {len(PLACES)}")
        )

    def _place(self, country, place, photos):
        """Что сделано с местом: "created", "photo", "created+photo" или ""."""
        done = ""
        state = BotState.get(STATE_PREFIX + place.key)
        business = Business.objects.filter(details__place_key=place.key).first()
        if business is None and state:
            return done  # место удалили в админке (или убрали из него метку) — не возвращаем
        if business is None:
            business = self._create(country, place)
            if business is None:
                return done
            done = "created"
            BotState.set(STATE_PREFIX + place.key, "listing")
            state = "listing"
        self._set_names(business, place)
        if photos and state != "photo":
            if business.photos.exists():
                BotState.set(STATE_PREFIX + place.key, "photo")  # фото уже есть — например, поставил админ
            elif self._add_photo(business, place):
                BotState.set(STATE_PREFIX + place.key, "photo")
                done = "created+photo" if done else "photo"
                time.sleep(PAUSE)
        return done

    def _city(self, country, slug):
        city = City.objects.filter(country=country, slug=slug).first()
        if city is not None:
            return city
        names = NEW_CITIES[slug]
        wanted = {name.casefold() for name in names}
        for city in City.objects.filter(country=country):
            if wanted & {city.name_uk.casefold(), city.name_ru.casefold(), city.name_en.casefold()}:
                return city  # такой город уже вписал кто-то из пользователей
        uk, ru, en = names
        return City.objects.create(
            country=country, slug=slug, name_uk=uk, name_ru=ru, name_en=en, order=USER_CITY_ORDER
        )

    @transaction.atomic
    def _set_names(self, business, place):
        """Название места на трёх языках — из списка (places_hu.NAMES), а не от переводчика.
        Пустые поля заполняются всегда; заполненные перезаписываются один раз, когда список обновился.
        Место, которое переименовали в админке, не трогаем: его названия ведёт админ."""
        if business.name != place.name:
            return
        russian, english = NAMES[place.key]
        wanted = {"name_uk": place.name, "name_ru": russian, "name_en": english}
        changed = {
            field: value
            for field, value in wanted.items()
            if getattr(business, field) != value and (self.fresh_names or not getattr(business, field))
        }
        if changed:
            Business.objects.filter(pk=business.pk).update(**changed)

    def _create(self, country, place):
        category = Category.objects.filter(slug=place.category, parent__isnull=False).first()
        if category is None:
            self.stderr.write(f"Место {place.key}: нет подраздела {place.category} — пропущено")
            return None
        details = {"place_key": place.key, **place.details}
        if ALIASES.get(place.key):
            details["aliases"] = ALIASES[place.key]  # русское и английское название — для поиска
        if place.free:
            details["is_free"] = True
        business = Business.objects.create(
            country=country,
            city=self._city(country, place.city),
            category=category,
            name=place.name,
            description_uk=place.uk,
            description_ru=place.ru,
            description_en=place.en,
            source_language="uk",
            address=place.address,
            website=place.website,
            latitude=place.lat,
            longitude=place.lng,
            details=details,
            status=Business.Status.APPROVED,
            approved_at=timezone.now(),
            translation_status=Business.TranslationStatus.DONE,
            # справочник, а не новое объявление: без постов в каналах, рассылки подписчикам и заявок админам
            announced=True,
            subs_sent=True,
            admin_notified=True,
            owner_notified=True,
        )
        extra = Category.objects.filter(slug__in=place.extra, parent_id=category.parent_id).exclude(pk=category.pk)
        if extra:
            business.extra_categories.set(extra)
        return business

    def _add_photo(self, business, place):
        name, author, license_name = place.photo
        try:
            data = download(commons_download_url(name))
        except Exception as error:  # noqa: BLE001 — сеть, 404, 429: попробуем при следующем деплое
            logger.warning("Фото для места %s не скачано: %s", place.key, error)
            self.stderr.write(f"Фото {place.key} не скачано: {error}")
            return False
        prepared = photo_tools.prepare(data)
        if prepared is None and photo_tools.available():
            self.stderr.write(f"Фото {place.key}: файл не читается")
            return False
        photo = BusinessPhoto(
            business=business,
            order=0,
            credit=photo_credit(author, license_name),
            source_url=commons_file_url(name),
        )
        if prepared is None:  # без Pillow — сохраняем как есть, воркер уменьшит позже
            photo.image.save(photo_tools._name(), ContentFile(data), save=False)
        else:
            main, thumb = prepared
            photo.image.save(main.name, main, save=False)
            photo.thumb.save(thumb.name, thumb, save=False)
            photo.optimized = True
        photo.save()
        return True
