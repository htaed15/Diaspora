"""Картинки-превью для ссылок (og:image): что показывают Telegram, Viber, Threads и Facebook, когда ссылку
на сайт отправляют в чат или пост. У объявления с фото превью — само фото; у объявления без фото — картинка
1200×630 с названием, разделом, городом и главным (зарплата, дата, цена). У остальных страниц — «визитка»
сайта (render_site): что это, для какой страны, на каких языках, разделы каталога и приглашение бизнесу.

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
# визитка сайта: белый текст на фирменном синем
DEEP = (16, 44, 150)  # тёмный край фона, текст на белых плашках
ACCENT = (255, 205, 86)  # выделенная строка заголовка
SOFT = (214, 226, 255)  # второстепенный текст
SCALE = 2  # визитка рисуется вдвое крупнее и уменьшается: края кругов и плашек получаются гладкими
SITE_VERSION = (
    "3"  # номер оформления визитки; стоит в адресе картинки, чтобы соцсети скачали новую, а не показали старую
)
NBSP = "\u00a0"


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


def _site_font(weight, size):
    return _font(weight, size * SCALE)


def _site_wrap(draw, text, font, width):
    """Строки не шире width. Короткое слово (и, й, в, на…) в конце строки не остаётся — уходит на следующую."""
    words = []
    for word in text.split():
        if words and len(words[-1].rsplit(NBSP, 1)[-1]) <= 2 and words[-1] != "—":
            words[-1] += NBSP + word
        else:
            words.append(word)
    lines, line = [], ""
    for word in words:
        candidate = f"{line} {word}".strip()
        if line and draw.textlength(candidate, font=font) > width:
            lines.append(line)
            line = word
        else:
            line = candidate
    return lines + [line] if line else lines


def render_site(card):
    """Визитка сайта, JPEG-байты. card: brand, title («… — …»: часть после тире выделяется цветом), country,
    stats [строки под заголовком], topics [названия надразделов, до 8], cta, domain."""
    s = SCALE
    full = (WIDTH * s, HEIGHT * s)
    # фон: фирменный синий, темнеющий к правому нижнему углу
    across = Image.linear_gradient("L").rotate(90, expand=True).resize(full)
    down = Image.linear_gradient("L").resize(full)
    image = Image.composite(Image.new("RGB", full, DEEP), Image.new("RGB", full, BRAND), Image.blend(across, down, 0.5))

    # круги расходятся от знака сайта — «рядом с вами»
    center_x, center_y = 908, 318
    rings = Image.new("RGBA", full, (0, 0, 0, 0))
    ring_draw = ImageDraw.Draw(rings)

    def circle(target, radius, **style):
        box = [(center_x - radius) * s, (center_y - radius) * s, (center_x + radius) * s, (center_y + radius) * s]
        target.ellipse(box, **style)

    for radius, alpha in ((96, 70), (190, 46), (292, 30), (400, 18)):
        circle(ring_draw, radius, outline=(255, 255, 255, alpha), width=3 * s)
    image = Image.alpha_composite(image.convert("RGBA"), rings).convert("RGB")
    draw = ImageDraw.Draw(image)
    circle(draw, 34, fill=(255, 255, 255))
    circle(draw, 22, fill=BRAND)
    circle(draw, 9, fill=(255, 255, 255))

    # надразделы каталога белыми плашками вокруг знака: сверху и снизу по одной (самые длинные), между ними три пары
    pill_font = _site_font("SemiBold", 29)
    by_length = sorted(card.get("topics", [])[:8], key=len, reverse=True)
    ordered = by_length[:1] + by_length[2:] + by_length[1:2]
    places = [(-232, "c"), (-118, "l"), (-118, "r"), (0, "l"), (0, "r"), (118, "l"), (118, "r"), (232, "c")]
    left_edge, right_edge = 652, WIDTH - 32
    for text, (shift, side) in zip(ordered, places, strict=False):
        width = draw.textlength(text, font=pill_font) / s + 46
        gap = 62 if shift == 0 else 14  # в среднем ряду между плашками стоит знак
        if side == "c":
            x = center_x - width / 2
        elif side == "l":
            x = center_x - gap - width
        else:
            x = center_x + gap
        x = max(left_edge, min(x, right_edge - width))
        y = center_y + shift
        draw.rounded_rectangle(
            (x * s, (y - 27) * s, (x + width) * s, (y + 27) * s), radius=27 * s, fill=(255, 255, 255)
        )
        draw.text(((x + width / 2) * s, y * s), text, font=pill_font, fill=DEEP, anchor="mm")

    # левая колонка: знак и название, страна, заголовок, цифры, приглашение бизнесу, адрес
    left, top = PAD * s, 64 * s
    brand_font = _site_font("SemiBold", 38)
    draw.ellipse((left, top, left + 44 * s, top + 44 * s), outline=(255, 255, 255), width=7 * s)
    draw.ellipse((left + 15 * s, top + 15 * s, left + 29 * s, top + 29 * s), fill=(255, 255, 255))
    draw.text((left + 60 * s, top + 22 * s), card["brand"], font=brand_font, fill=(255, 255, 255), anchor="lm")
    if card.get("country"):
        country_font = _site_font("SemiBold", 25)
        x = left + 60 * s + draw.textlength(card["brand"], font=brand_font) + 22 * s
        width = draw.textlength(card["country"], font=country_font) + 34 * s
        if x + width <= (left_edge - 20) * s:  # длинный список стран не залезает на плашки
            draw.rounded_rectangle(
                (x, top + 2 * s, x + width, top + 42 * s), radius=20 * s, outline=(255, 255, 255), width=2 * s
            )
            draw.text((x + 17 * s, top + 22 * s), card["country"], font=country_font, fill=(255, 255, 255), anchor="lm")

    column = 566 * s
    head, _, tail = card["title"].partition(" — ")
    size = 60
    while True:  # самый крупный шрифт, при котором заголовок — не больше трёх строк
        title_font = _site_font("SemiBold", size)
        head_lines = _site_wrap(draw, head, title_font, column)
        tail_lines = _site_wrap(draw, tail, title_font, column)
        if (len(head_lines) <= 2 and len(tail_lines) <= 1) or size <= 40:
            break
        size -= 2
    y = 152 * s
    for line, color in [(line, (255, 255, 255)) for line in head_lines[:3]] + [
        (line, ACCENT) for line in tail_lines[:2]
    ]:
        draw.text((left, y), line, font=title_font, fill=color)
        y += int(size * 1.16 * s)
    # строка под заголовком — целиком в одну строку: шрифт уменьшается, пока она не поместится
    note, note_size = "  ·  ".join(card.get("stats", [])), 30
    while note_size > 22 and draw.textlength(note, font=_site_font("Regular", note_size)) > column:
        note_size -= 1
    note_font = _site_font("Regular", note_size)
    y += 20 * s
    for line in _site_wrap(draw, note, note_font, column)[:1]:
        draw.text((left, y), line, font=note_font, fill=SOFT)

    button_top = (HEIGHT - 150) * s
    if card.get("cta"):
        button_font = _site_font("SemiBold", 28)
        width = draw.textlength(card["cta"], font=button_font) + 56 * s
        draw.rounded_rectangle(
            (left, button_top, left + width, button_top + 62 * s), radius=31 * s, fill=(255, 255, 255)
        )
        draw.text((left + 28 * s, button_top + 31 * s), card["cta"], font=button_font, fill=DEEP, anchor="lm")
    draw.text(
        (left + 4 * s, (HEIGHT - 48) * s),
        card.get("domain", ""),
        font=_site_font("Regular", 26),
        fill=SOFT,
        anchor="ls",
    )

    out_file = BytesIO()
    image.resize((WIDTH, HEIGHT), Image.LANCZOS).save(out_file, "JPEG", quality=90, optimize=True)
    return out_file.getvalue()


def render(card):
    """JPEG-байты картинки. card: title, subtitle, fact, badges [(текст, цвет)], rating, domain, brand.
    card с layout="site" — визитка сайта, её рисует render_site."""
    if card.get("layout") == "site":
        return render_site(card)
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
    version = SITE_VERSION if card.get("layout") == "site" else VERSION
    digest = hashlib.sha1(repr((version, sorted(card.items()))).encode()).hexdigest()[:12]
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
