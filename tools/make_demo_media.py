"""Рисует демо-картинки и короткие видео для `seed_hu --demo` в catalog/demo_media.

Это иллюстрации, а не фотографии реальных мест. Запускать нужно только если хочется их перерисовать:
    pip install pillow   (и установленный ffmpeg для видео)
    python tools/make_demo_media.py
Шрифты: Inter и Noto Color Emoji (пути ниже — для Linux).
"""

import random
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "catalog" / "demo_media"
sys.path.insert(0, str(ROOT / "catalog"))
import seed_data  # noqa: E402 — без Django: в файле только данные

W, H = 1200, 800
INTER = "/usr/share/fonts/opentype/inter/Inter-{}.otf"
EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"

# key: (цвет 1, цвет 2, главный значок, два маленьких, заголовок карточки, строки карточки, подпись внизу)
ART = {
    "cafe": (
        "#f6a23c",
        "#e4572e",
        "🥟",
        "🍲☕",
        "Меню",
        [
            ("Вареники с картошкой", "1 900 Ft"),
            ("Борщ с пампушками", "2 200 Ft"),
            ("Деруны со сметаной", "1 800 Ft"),
            ("Сырники", "1 600 Ft"),
            ("Комплексный обед", "2 900 Ft"),
        ],
        "Ежедневно 11:00–22:00",
    ),
    "sushi": (
        "#16324f",
        "#e63946",
        "🍣",
        "🥢🍱",
        "Сеты",
        [
            ("Сет «Киото», 24 шт.", "7 900 Ft"),
            ("Филадельфия", "3 200 Ft"),
            ("Калифорния", "2 800 Ft"),
            ("Поке с лососем", "3 400 Ft"),
        ],
        "Бесплатная доставка от 10 000 Ft",
    ),
    "cakes": (
        "#f8b4c4",
        "#c9578c",
        "🎂",
        "🧁🍰",
        "Торты на заказ",
        [
            ("Медовик, 1 кг", "9 000 Ft"),
            ("Наполеон, 1 кг", "9 500 Ft"),
            ("Бенто-торт", "6 000 Ft"),
            ("Капкейки, 6 шт.", "4 500 Ft"),
        ],
        "Заказ за 3 дня",
    ),
    "grocery": (
        "#7cb518",
        "#2b7a0b",
        "🛒",
        "🥫🍬",
        "В наличии",
        [
            ("Гречка, 800 г", "990 Ft"),
            ("Сгущёнка", "890 Ft"),
            ("Пельмени, 1 кг", "2 900 Ft"),
            ("Квас, 1,5 л", "790 Ft"),
            ("Селёдка", "1 490 Ft"),
        ],
        "Свежий завоз по четвергам",
    ),
    "salon": (
        "#b388eb",
        "#6a4c93",
        "💇‍♀️",
        "✂️💈",
        "Прайс",
        [
            ("Женская стрижка", "8 000 Ft"),
            ("Мужская стрижка", "5 000 Ft"),
            ("Окрашивание", "от 15 000 Ft"),
            ("Укладка", "6 000 Ft"),
        ],
        "Запись в Telegram",
    ),
    "nails": (
        "#ff8fab",
        "#d6336c",
        "💅",
        "✨🌸",
        "Прайс",
        [
            ("Маникюр с покрытием", "9 000 Ft"),
            ("Педикюр", "11 000 Ft"),
            ("Укрепление", "3 000 Ft"),
            ("Снятие", "1 500 Ft"),
        ],
        "Стерильные инструменты",
    ),
    "massage": (
        "#74c69d",
        "#2d6a4f",
        "💆",
        "🌿🕯️",
        "Сеансы",
        [
            ("Классический, 60 мин", "14 000 Ft"),
            ("Спортивный, 60 мин", "16 000 Ft"),
            ("Расслабляющий, 90 мин", "20 000 Ft"),
        ],
        "По предварительной записи",
    ),
    "plumber": (
        "#4dabf7",
        "#1864ab",
        "🔧",
        "🚿🚰",
        "Работы",
        [
            ("Выезд и диагностика", "8 000 Ft"),
            ("Замена смесителя", "от 12 000 Ft"),
            ("Установка бойлера", "от 30 000 Ft"),
            ("Устранение засора", "от 15 000 Ft"),
        ],
        "Выезд в день обращения",
    ),
    "cleaning": (
        "#63e6be",
        "#0c8599",
        "🧹",
        "🧽✨",
        "Уборка",
        [
            ("Квартира до 50 м²", "22 000 Ft"),
            ("Генеральная уборка", "от 35 000 Ft"),
            ("После ремонта", "от 45 000 Ft"),
            ("Мытьё окон", "от 8 000 Ft"),
        ],
        "Свои средства и инвентарь",
    ),
    "auto": (
        "#495057",
        "#f08c00",
        "🚗",
        "🔧🛞",
        "Услуги",
        [
            ("Диагностика", "9 000 Ft"),
            ("Замена масла", "от 12 000 Ft"),
            ("Ремонт ходовой", "от 25 000 Ft"),
            ("Подготовка к техосмотру", "от 18 000 Ft"),
        ],
        "Пн–Пт 8:00–18:00",
    ),
    "dentist": (
        "#a5d8ff",
        "#1c7ed6",
        "🦷",
        "🪥😁",
        "Приём",
        [
            ("Консультация", "10 000 Ft"),
            ("Пломба", "от 25 000 Ft"),
            ("Чистка", "22 000 Ft"),
            ("Коронка", "от 90 000 Ft"),
        ],
        "Говорим по-украински и по-русски",
    ),
    "translator": (
        "#ffd43b",
        "#e8590c",
        "🗣️",
        "📄🇭🇺",
        "Перевод",
        [
            ("Устный, 1 час", "12 000 Ft"),
            ("Сопровождение к врачу", "от 15 000 Ft"),
            ("Документ, 1 страница", "от 6 000 Ft"),
        ],
        "Венгерский · русский · украинский",
    ),
    "accountant": (
        "#748ffc",
        "#364fc7",
        "📊",
        "🧾💼",
        "Услуги",
        [
            ("Регистрация ИП", "25 000 Ft"),
            ("Ведение учёта, в месяц", "от 20 000 Ft"),
            ("Годовая декларация", "от 30 000 Ft"),
            ("Консультация", "12 000 Ft"),
        ],
        "KATA, ÁFA, отчётность",
    ),
    "courses": (
        "#38d9a9",
        "#087f5b",
        "📚",
        "✏️🇭🇺",
        "Группы",
        [
            ("С нуля (A1), 2 раза в неделю", "32 000 Ft/мес"),
            ("Продолжающие (A2)", "34 000 Ft/мес"),
            ("Субботний интенсив", "28 000 Ft/мес"),
            ("Индивидуально, 60 мин", "9 000 Ft"),
        ],
        "Группы до 6 человек",
    ),
    "kids": (
        "#ffe066",
        "#f76707",
        "🎨",
        "🧸🖍️",
        "Занятия",
        [
            ("Рисование, 4–6 лет", "Пн, Ср 16:00"),
            ("Лепка, 5–8 лет", "Вт, Чт 16:00"),
            ("Подготовка к школе", "Пн–Пт 17:30"),
            ("Субботняя мастерская", "Сб 10:00"),
        ],
        "Первое занятие бесплатно",
    ),
    "photo": (
        "#868e96",
        "#212529",
        "📷",
        "🌇👨‍👩‍👧",
        "Съёмки",
        [("Портрет, 1 час", "25 000 Ft"), ("Семейная прогулка", "35 000 Ft"), ("Фото на документы", "4 000 Ft")],
        "Готовые фото за 5 дней",
    ),
    "bus": (
        "#ffd43b",
        "#1971c2",
        "🚐",
        "🧳📦",
        "Рейсы",
        [
            ("Будапешт → Киев", "Вт, Пт 18:00"),
            ("Киев → Будапешт", "Ср, Сб 20:00"),
            ("Билет", "25 000 Ft"),
            ("Посылка, до 10 кг", "от 5 000 Ft"),
        ],
        "Выезд от автовокзала Népliget",
    ),
    "parcels": (
        "#e8a87c",
        "#85603f",
        "📦",
        "🚚📮",
        "Тарифы",
        [
            ("До 2 кг", "3 500 Ft"),
            ("До 10 кг", "7 000 Ft"),
            ("До 30 кг", "15 000 Ft"),
            ("Доставка до двери", "+2 000 Ft"),
        ],
        "3–5 дней в пути",
    ),
    "transfer": (
        "#3b5bdb",
        "#0b1f4b",
        "🚕",
        "✈️🧳",
        "Цены",
        [
            ("Аэропорт → центр", "11 000 Ft"),
            ("Минивэн до 7 человек", "16 000 Ft"),
            ("Будапешт → Вена", "80 000 Ft"),
            ("Детское кресло", "бесплатно"),
        ],
        "Круглосуточно, фиксированная цена",
    ),
    "bastion": (
        "#f6d365",
        "#5b6c8f",
        "🏰",
        "🌅📸",
        "Что нужно знать",
        [
            ("Лучшее время", "рассвет и закат"),
            ("Как добраться", "автобус 16 от Deák tér"),
            ("Нижние террасы", "вход свободный"),
            ("Сколько времени", "около часа"),
        ],
        "Рядом — церковь Матьяша",
    ),
    "baths": (
        "#74c0fc",
        "#f59f00",
        "♨️",
        "🏊🌡️",
        "Что нужно знать",
        [
            ("Как добраться", "метро M1, Széchenyi fürdő"),
            ("С собой", "шлёпанцы и полотенце"),
            ("Бассейны", "открытые и крытые"),
            ("Сколько времени", "2–3 часа"),
        ],
        "Билеты удобнее купить заранее",
    ),
    "island": (
        "#8ce99a",
        "#2b8a3e",
        "🌳",
        "🚲⛲",
        "Что нужно знать",
        [
            ("Как добраться", "трамваи 4 и 6, Margit híd"),
            ("Беговая дорожка", "5,3 км"),
            ("Музыкальный фонтан", "в тёплый сезон"),
            ("Прокат", "велосипеды и веломобили"),
        ],
        "Вход свободный",
    ),
    "club": (
        "#f783ac",
        "#7048e8",
        "💬",
        "☕🎲",
        "Четверг, 19:00",
        [("Знакомство", "19:00"), ("Тема вечера", "19:30"), ("Настольные игры", "20:30")],
        "Вход свободный",
    ),
    "concert": (
        "#5f3dc4",
        "#1a1040",
        "🎸",
        "🎤🎶",
        "12 декабря",
        [("Сбор гостей", "18:30"), ("Начало", "19:00"), ("Билет", "5 000 Ft"), ("Детям до 12 лет", "бесплатно")],
        "Количество мест ограничено",
    ),
    "party": (
        "#fa5252",
        "#2b8a3e",
        "🎄",
        "🎅🎁",
        "20 декабря",
        [("Спектакль", "11:00"), ("Хоровод и игры", "11:45"), ("Подарки", "12:30"), ("Билет с подарком", "8 000 Ft")],
        "Для детей 3–9 лет",
    ),
    "factory": (
        "#adb5bd",
        "#343a40",
        "🏭",
        "⚙️🦺",
        "Условия",
        [
            ("Зарплата на руки", "от 320 000 Ft"),
            ("График", "5/2, три смены"),
            ("Жильё", "предоставляется"),
            ("Доставка на работу", "бесплатно"),
        ],
        "Официальное оформление",
    ),
    "cook": (
        "#ffa94d",
        "#d9480f",
        "👨‍🍳",
        "🍳🔪",
        "Условия",
        [
            ("Зарплата на руки", "от 400 000 Ft"),
            ("График", "2/2, 11:00–23:00"),
            ("Питание", "включено"),
            ("Опыт", "от 1 года"),
        ],
        "Венгерский не обязателен",
    ),
    "flat": (
        "#ffe8cc",
        "#e67700",
        "🏢",
        "🛋️🔑",
        "Квартира",
        [
            ("Аренда в месяц", "280 000 Ft"),
            ("Депозит", "2 месяца"),
            ("Площадь", "52 м²"),
            ("Этаж", "3, есть лифт"),
            ("Коммунальные", "≈ 35 000 Ft"),
        ],
        "Метро в 5 минутах",
    ),
    "room": (
        "#d0bfff",
        "#5f3dc4",
        "🛏️",
        "🎓🔑",
        "Комната",
        [("Аренда в месяц", "95 000 Ft"), ("Депозит", "1 месяц"), ("Коммунальные", "включены"), ("Интернет", "есть")],
        "Рядом с университетом",
    ),
    "phone": (
        "#dee2e6",
        "#495057",
        "📱",
        "🔌🎧",
        "Продаю",
        [("Модель", "iPhone 13"), ("Память", "128 ГБ"), ("Аккумулятор", "89%"), ("Цена", "150 000 Ft")],
        "Самовывоз в Будапеште",
    ),
    "stroller": (
        "#96f2d7",
        "#1098ad",
        "👶",
        "🎁🍼",
        "Отдам даром",
        [("Тип", "прогулочная"), ("Состояние", "рабочее"), ("В комплекте", "дождевик"), ("Цена", "бесплатно")],
        "Самовывоз, XI район",
    ),
}


def rgb(hex_color):
    hex_color = hex_color.lstrip("#")
    return tuple(int(hex_color[i : i + 2], 16) for i in (0, 2, 4))


def gradient(c1, c2):
    a, b = rgb(c1), rgb(c2)
    small = Image.new("RGB", (2, 2))
    small.putdata(
        [
            a,
            tuple((x + y) // 2 for x, y in zip(a, b, strict=False)),
            tuple((x + y) // 2 for x, y in zip(a, b, strict=False)),
            b,
        ]
    )
    return small.resize((W, H), Image.BICUBIC)


def emoji(char, size):
    font = ImageFont.truetype(EMOJI, 109)
    tile = Image.new("RGBA", (600, 180), (0, 0, 0, 0))
    ImageDraw.Draw(tile).text((10, 10), char, font=font, embedded_color=True)
    tile = tile.crop(tile.getbbox())
    scale = size / max(tile.size)
    return tile.resize((round(tile.width * scale), round(tile.height * scale)), Image.LANCZOS)


def paste_center(base, tile, cx, cy):
    base.alpha_composite(tile, (round(cx - tile.width / 2), round(cy - tile.height / 2)))


def cover(key):
    c1, c2, main, small, *_ = ART[key]
    rnd = random.Random(key)
    img = gradient(c1, c2).convert("RGBA")
    # мягкие круги на фоне
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    for _ in range(7):
        r = rnd.randint(90, 260)
        x, y = rnd.randint(0, W), rnd.randint(0, H)
        draw.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, rnd.randint(14, 34)))
    img.alpha_composite(layer)
    # белый круг с тенью и главный значок
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse((W / 2 - 215, H / 2 - 195, W / 2 + 215, H / 2 + 235), fill=(0, 0, 0, 70))
    img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(28)))
    ImageDraw.Draw(img).ellipse((W / 2 - 210, H / 2 - 210, W / 2 + 210, H / 2 + 210), fill=(255, 255, 255, 255))
    paste_center(img, emoji(main, 250), W / 2, H / 2)
    # два маленьких значка в белых кружках по бокам
    chars = split_emoji(small)
    for char, (cx, cy) in zip(chars, ((W / 2 - 330, H / 2 + 150), (W / 2 + 330, H / 2 - 150)), strict=False):
        ImageDraw.Draw(img).ellipse((cx - 85, cy - 85, cx + 85, cy + 85), fill=(255, 255, 255, 235))
        paste_center(img, emoji(char, 100), cx, cy)
    return img.convert("RGB")


def split_emoji(text):
    """Делит строку на значки, не разрывая составные (с ZWJ, селектором и флаги)."""
    out, i = [], 0
    while i < len(text):
        j = i + 1
        if 0x1F1E6 <= ord(text[i]) <= 0x1F1FF and j < len(text):
            j += 1  # флаг — два символа
        while j < len(text) and (text[j] in "‍️" or text[j - 1] == "‍"):
            j += 1
        out.append(text[i:j])
        i = j
    return out


def font(weight, size):
    return ImageFont.truetype(INTER.format(weight), size)


def card(key, name):
    c1, c2, main, _small, title, rows, note = ART[key]
    img = Image.blend(Image.new("RGB", (W, H), "#ffffff"), gradient(c1, c2), 0.22).convert("RGBA")
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((110, 90, W - 110, H - 70), 36, fill=(0, 0, 0, 60))
    img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(24)))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((100, 70, W - 100, H - 80), 36, fill="#ffffff")
    draw.rounded_rectangle((100, 70, W - 100, 86), 8, fill=rgb(c2))
    paste_center(img, emoji(main, 84), 200, 170)
    draw.text((270, 122), name, font=fit(name, "SemiBold", 40, W - 100 - 270 - 50), fill="#1c2430")
    draw.text((270, 178), title, font=font("Medium", 30), fill=rgb(c2))
    y = 270
    step = min(78, (H - 80 - 110 - y) // len(rows))
    for label, value in rows:
        draw.text((160, y), label, font=font("Regular", 34), fill="#1c2430")
        value_font = font("SemiBold", 34)
        draw.text((W - 160 - draw.textlength(value, font=value_font), y), value, font=value_font, fill="#1c2430")
        draw.line((160, y + 56, W - 160, y + 56), fill="#e9ecef", width=2)
        y += step
    draw.text((160, H - 80 - 78), note, font=font("Medium", 28), fill="#6b7785")
    return img.convert("RGB")


def fit(text, weight, size, width):
    while size > 22 and font(weight, size).getlength(text) > width:
        size -= 2
    return font(weight, size)


def video(key):
    """6 секунд: обложка с медленным приближением, затем плавный переход к карточке."""
    a, b, target = OUT / f"{key}-1.jpg", OUT / f"{key}-2.jpg", OUT / f"{key}.mp4"
    zoom = "zoompan=z='min(zoom+0.0009,1.12)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=100:s=720x480:fps=25"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(a),
            "-i",
            str(b),
            "-filter_complex",
            f"[0:v]scale=1440:960,{zoom}[v0];[1:v]scale=1440:960,{zoom}[v1];"
            "[v0][v1]xfade=transition=fade:duration=1:offset=3,format=yuv420p[v]",
            "-map",
            "[v]",
            "-t",
            "6",
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-crf",
            "27",
            "-movflags",
            "+faststart",
            "-an",
            str(target),
        ],
        check=True,
    )


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for item in seed_data.DEMO_BUSINESSES:
        key = item["key"]
        name = item["name"].removeprefix("Демо: ")
        cover(key).save(OUT / f"{key}-1.jpg", quality=84, optimize=True)
        card(key, name).save(OUT / f"{key}-2.jpg", quality=86, optimize=True)
        if key in seed_data.DEMO_VIDEOS:
            video(key)
    print("готово:", len(list(OUT.iterdir())), "файлов")


if __name__ == "__main__":
    main()
