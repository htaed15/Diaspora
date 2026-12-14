"""Фото объявлений: при загрузке ужимаем до 1600 точек по большей стороне и делаем миниатюру 640 точек для карточек.
Заодно поворачиваем по EXIF и убираем EXIF целиком — в нём бывают координаты места съёмки.

Нужна библиотека Pillow (requirements.txt). Если её нет, фото сохраняются как раньше, без обработки."""

import logging
import os
import uuid
from io import BytesIO

from django.core.files.base import ContentFile

try:
    from PIL import Image, ImageOps
except ImportError:  # pragma: no cover — без Pillow сайт работает, просто фото не уменьшаются
    Image = ImageOps = None

logger = logging.getLogger(__name__)

MAIN_SIZE = 1600
THUMB_SIZE = 640
QUALITY = 82


def available():
    return Image is not None


def _render(data, size):
    """JPEG не больше size×size из байтов картинки."""
    with Image.open(BytesIO(data)) as source:
        source.draft("RGB", (size, size))  # JPEG сразу декодируется в уменьшенном виде — меньше памяти
        image = ImageOps.exif_transpose(source)
        if image.mode in ("RGBA", "LA") or (image.mode == "P" and "transparency" in image.info):
            image = image.convert("RGBA")
            background = Image.new("RGB", image.size, (255, 255, 255))
            background.paste(image, mask=image.getchannel("A"))
            image = background
        elif image.mode != "RGB":
            image = image.convert("RGB")
        image.thumbnail((size, size), Image.LANCZOS)
        out = BytesIO()
        image.save(out, "JPEG", quality=QUALITY, optimize=True, progressive=True)
        return out.getvalue()


def _name():
    return uuid.uuid4().hex + ".jpg"


def prepare(data):
    """(фото, миниатюра) как ContentFile или None, если обработать не получилось (нет Pillow, битый файл)."""
    if Image is None:
        return None
    try:
        main = ContentFile(_render(data, MAIN_SIZE), name=_name())
        thumb = ContentFile(_render(data, THUMB_SIZE), name=_name())
    except Exception as error:  # noqa: BLE001 — неизвестный формат, обрезанный файл, слишком большая картинка
        logger.warning("Фото не обработано: %s", error)
        return None
    return main, thumb


def read_upload(upload):
    upload.seek(0)
    data = upload.read()
    upload.seek(0)
    return data


def optimize(photo):
    """Уменьшает уже сохранённое фото (загруженное до появления обработки). True — сделано."""
    if not photo.image:
        photo.optimized = True
        photo.save(update_fields=["optimized"])
        return False
    try:
        with photo.image.open("rb") as file:
            data = file.read()
    except (OSError, ValueError) as error:
        logger.warning("Фото #%s не прочитано: %s", photo.pk, error)
        photo.optimized = True
        photo.save(update_fields=["optimized"])
        return False
    prepared = prepare(data)
    if prepared is None:
        photo.optimized = True
        photo.save(update_fields=["optimized"])
        return False
    main, thumb = prepared
    old_name = photo.image.name
    storage = photo.image.storage
    photo.image.save(main.name, main, save=False)
    photo.thumb.save(thumb.name, thumb, save=False)
    photo.optimized = True
    photo.save(update_fields=["image", "thumb", "optimized"])
    if old_name and old_name != photo.image.name and not old_name.startswith("demo/"):
        storage.delete(old_name)  # демо-картинки из seed_hu не удаляем: их копирует команда заново
    return True


def remove_files(photo):
    """Удаляет файлы фото с диска (при удалении фото владельцем)."""
    for field in (photo.image, photo.thumb):
        if field and not field.name.startswith("demo/"):
            field.delete(save=False)


def extension_ok(name):
    return os.path.splitext(name)[1].lower() in {".jpg", ".jpeg", ".png"}
