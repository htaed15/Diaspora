"""Собрать лёгкие шрифты сайта из полных файлов Inter.

В web/fonts/ лежат OTF по 600 КБ — ими рисуются картинки-превью. Сайту столько не нужно: скрипт оставляет
латиницу с венгерскими буквами, кириллицу (украинскую и русскую) и знаки, которые встречаются в текстах,
и сохраняет результат в web/static/web/fonts/ в формате woff2 — около 30 КБ на начертание.

Запускать после замены файлов в web/fonts/ или смены набора знаков:

    pip install fonttools brotli
    python scripts/build_fonts.py
"""

from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "web" / "fonts"
TARGET = ROOT / "web" / "static" / "web" / "fonts"

# начертание в site.css → исходный файл
FACES = {400: "Inter-Regular.otf", 600: "Inter-SemiBold.otf"}

UNICODES = ",".join(
    [
        "U+0020-007E",  # латиница, цифры, знаки
        "U+00A0-00FF",  # «», ·, ×, é, ö, ü…
        "U+0100-017F",  # ő, ű и остальная расширенная латиница
        "U+0400-045F",  # кириллица: русская и украинская (є, і, ї)
        "U+0490-0491",  # ґ
        "U+2010-2015",  # дефисы и тире
        "U+2018-201E",  # кавычки
        "U+2022,U+2026,U+2030,U+2039-203A",  # •, …, ‰, ‹ ›
        "U+20AC,U+20B4,U+2116",  # €, ₴, №
        "U+2190-2193,U+2197,U+2212",  # стрелки и минус
    ]
)
# возможности шрифта, которые остаются: кернинг, лигатуры, табличные цифры, знаки при прописных
FEATURES = ["kern", "liga", "calt", "ccmp", "locl", "mark", "mkmk", "tnum", "case"]


def build(weight, source):
    options = subset.Options()
    options.flavor = "woff2"
    options.layout_features = FEATURES
    options.name_IDs = [1, 2, 4, 6]
    options.notdef_outline = True
    font = TTFont(SOURCE / source)
    subsetter = subset.Subsetter(options)
    subsetter.populate(unicodes=subset.parse_unicodes(UNICODES))
    subsetter.subset(font)
    font.flavor = "woff2"
    target = TARGET / f"inter-{weight}.woff2"
    font.save(target)
    return target


if __name__ == "__main__":
    TARGET.mkdir(parents=True, exist_ok=True)
    for weight, source in FACES.items():
        path = build(weight, source)
        print(
            f"{path.relative_to(ROOT)}: {path.stat().st_size // 1024} КБ, знаков: {len(TTFont(path).getGlyphOrder())}"
        )
