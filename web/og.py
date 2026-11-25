"""Картинки-превью для ссылок (og:image): что показывают Telegram, Viber и Facebook, когда ссылку на сайт
отправляют в чат. У объявления с фото превью — само фото; у объявления без фото и у остальных страниц —
картинка 1200×630 с названием, разделом, городом и главным (зарплата, дата, цена).

Готовые картинки лежат в MEDIA_ROOT/og/ и рисуются заново, только когда меняется их текст.
Нужна библиотека Pillow; без неё превью нет (страницы работают как раньше)."""
import hashlib
import logging
from io import BytesIO
from pathlib import Path

from django.conf import settings

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:  # pragma: no cover
    Image = ImageDraw = ImageFont = None

logger = logging.getLogger(__name__)

WIDTH, HEIGHT = 1200, 630
PAD = 72
FONTS = Path(__file__).resolve().parent / "fonts"
BG = (246, 247, 249)
CARD = (255, 255, 255)
INK = (28, 36, 48)
MUTED = (107, 118, 134)
BRAND = (31, 94, 255)
PARTNER = (244, 165, 28)
VERIFIED = (26, 155, 95)
VERSION = "1"  # поменять, чтобы перерисовать все картинки после правки оформления


def available():
    return Image is not None


def _font(weight, size):
    return ImageFont.truetype(str(FONTS / f"Inter-{weight}.otf"), size)


def _wrap(draw, text, font, width, max_lines):
    """Строки не шире width; лишнее обрезается многоточием."""
    words, lines, line = text.split(), [], ""
    for word in words:
        candidate = f"{line} {word}".strip()
        if draw.textlength(candidate, font=font) <= width:
            line = candidate
            continue
        if line:
            lines.append(line)
        line = word
        while draw.textlength(line, font=font) > width:  # одно слово длиннее строки
            cut = len(line)
            while cut > 1 and draw.textlength(line[:cut] + "…", font=font) > width:
                cut -= 1
            lines.append(line[:cut] + "…")
            line = ""
            break
    if line:
        lines.append(line)
    if len(lines) > max_lines:
        last = lines[max_lines - 1]
        while last and draw.textlength(last + "…", font=font) > width:
            last = last[:-1].rstrip()
        lines = lines[: max_lines - 1] + [last + "…"]
    return lines


def _logo(draw, x, y, brand):
    """Знак сайта (кольцо с точкой, как ◎ в шапке) и название."""
    draw.ellipse((x, y, x + 40, y + 40), outline=BRAND, width=6)
    draw.ellipse((x + 13, y + 13, x + 27, y + 27), fill=BRAND)
    draw.text((x + 56, y + 20), brand, font=_font("SemiBold", 34), fill=INK, anchor="lm")


def _pill(draw, x, y, text, color, font):
    width = draw.textlength(text, font=font)
    draw.rounded_rectangle((x, y, x + width + 36, y + 52), radius=26, fill=color)
    draw.text((x + 18, y + 26), text, font=font, fill=(255, 255, 255), anchor="lm")
    return x + width + 36 + 14


def render(card):
    """JPEG-байты картинки. card: title, subtitle, fact, badges [(текст, цвет)], rating, domain, brand."""
    image = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((32, 32, WIDTH - 32, HEIGHT - 32), radius=36, fill=CARD)
    draw.rectangle((32, HEIGHT - 44, WIDTH - 32, HEIGHT - 32), fill=BRAND)  # полоса фирменного цвета снизу
    _logo(draw, PAD, PAD - 4, card["brand"])

    y = PAD + 76
    badge_font = _font("SemiBold", 26)
    if card.get("badges"):
        x = PAD
        for text, color in card["badges"]:
            x = _pill(draw, x, y, text, color, badge_font)
        y += 76
    title_font = _font("SemiBold", 64 if len(card["title"]) < 40 else 54)
    lines = _wrap(draw, card["title"], title_font, WIDTH - 2 * PAD, 2 if card.get("badges") else 3)
    for line in lines:
        draw.text((PAD, y), line, font=title_font, fill=INK)
        y += int(title_font.size * 1.2)
    y += 10
    if card.get("subtitle"):
        sub_font = _font("Regular", 34)
        for line in _wrap(draw, card["subtitle"], sub_font, WIDTH - 2 * PAD, 1):
            draw.text((PAD, y), line, font=sub_font, fill=MUTED)
            y += 48
    bottom = HEIGHT - PAD - 30
    if card.get("fact"):
        fact_font = _font("SemiBold", 36)
        fact = _wrap(draw, card["fact"], fact_font, WIDTH - 2 * PAD, 1)[0]
        draw.text((PAD, min(y + 18, bottom - 60)), fact, font=fact_font, fill=BRAND)
    footer_font = _font("Regular", 28)
    draw.text((PAD, bottom), card.get("domain", ""), font=footer_font, fill=MUTED, anchor="ls")
    if card.get("rating"):
        draw.text((WIDTH - PAD, bottom), card["rating"], font=_font("SemiBold", 30), fill=PARTNER, anchor="rs")
    out_file = BytesIO()
    image.save(out_file, "JPEG", quality=86, optimize=True)
    return out_file.getvalue()


def cached(key, card):
    """Путь к готовой картинке в MEDIA_ROOT/og/ (рисует, если её ещё нет) или None без Pillow.
    key — что это за картинка («b12-ru», «site-uk»); прежние картинки с тем же key удаляются."""
    if Image is None:
        return None
    digest = hashlib.sha1(repr((VERSION, sorted(card.items()))).encode()).hexdigest()[:12]
    folder = Path(settings.MEDIA_ROOT) / "og"
    target = folder / f"{key}-{digest}.jpg"
    if target.exists():
        return target
    try:
        data = render(card)
    except Exception:  # noqa: BLE001 — превью не должно ронять страницу
        logger.exception("Картинка-превью %s не нарисована", key)
        return None
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob(f"{key}-*.jpg"):
        old.unlink(missing_ok=True)
    temp = target.with_suffix(".part")
    temp.write_bytes(data)
    temp.replace(target)
    return target


def badge_colors():
    return {"partner": PARTNER, "verified": VERIFIED}
