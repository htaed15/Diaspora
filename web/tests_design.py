"""Оформление сайта: палитра из site.css проходит контраст WCAG AA, оценки понятны без зрения."""

import re
from pathlib import Path

from django.core.management import call_command
from django.test import SimpleTestCase, TestCase

from catalog.models import Business

CSS = Path(__file__).resolve().parent / "static" / "web" / "site.css"
AA = 4.5  # обычный текст, WCAG 2.1, критерий 1.4.3

# (текст, фон) — пары переменных, которые в стилях действительно встречаются вместе
TEXT_ON = [
    ("text", "bg"),
    ("text", "surface"),
    ("text", "field"),
    ("text", "partner-bg"),
    ("text", "verified-bg"),
    ("text-soft", "surface"),
    ("text-soft", "partner-bg"),
    ("muted", "bg"),
    ("muted", "surface"),
    ("muted", "partner-bg"),
    ("muted", "brand-soft"),
    ("link", "bg"),
    ("link", "surface"),
    ("link", "brand-soft"),
    ("link", "partner-bg"),
    ("on-brand", "brand"),
    ("on-brand", "brand-dark"),
    ("on-brand", "cta"),
    ("brand", "on-brand"),
    ("brand", "on-brand-soft"),
    ("on-partner", "partner"),
    ("partner-text", "surface"),
    ("partner-text", "partner-bg"),
    ("partner-text", "warn-bg"),
    ("verified-text", "verified-bg"),
    ("danger", "surface"),
    ("danger", "danger-bg"),
    ("danger-text", "danger-bg"),
    ("warn-text", "warn-bg"),
]


def luminance(color):
    """Относительная яркость цвета #rrggbb по формуле WCAG."""
    channels = [int(color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(first, second):
    lighter, darker = sorted((luminance(first), luminance(second)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


def variables(block):
    return dict(re.findall(r"--([a-z-]+):\s*(#[0-9a-fA-F]{6})\s*;", block))


def root_blocks(css):
    """Блоки с переменными: [(селектор, текст блока)] в порядке появления в файле."""
    return [(selector.strip(), body) for selector, body in re.findall(r"(:root[^{]*)\{([^}]*)\}", css)]


class PaletteTest(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.css = CSS.read_text(encoding="utf-8")
        cls.blocks = root_blocks(cls.css)
        cls.light = variables(cls.blocks[0][1])

    def assert_readable(self, palette, theme):
        for text, background in TEXT_ON:
            with self.subTest(theme=theme, text=text, background=background):
                ratio = contrast(palette[text], palette[background])
                self.assertGreaterEqual(ratio, AA, f"--{text} на --{background}: {ratio:.2f}")

    def test_light_palette_passes_aa(self):
        self.assert_readable(self.light, "light")

    def test_colours_live_in_variables(self):
        # вне блоков :root цвет задаётся только переменной; исключение — просмотр фото и точки на карте,
        # они одинаковы в обеих темах (чёрная подложка, белые значки)
        rest = re.sub(r":root[^{]*\{[^}]*\}", "", self.css)
        self.assertEqual(set(re.findall(r"#[0-9a-fA-F]{3,8}\b", rest)), {"#000", "#fff"})


class RatingForScreenReaderTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_hu", "--demo", verbosity=0)
        cls.cafe = Business.objects.get(name="Демо: Кафе «Варенична»")

    def test_review_stars_are_announced_as_a_number(self):
        response = self.client.get(f"/b/{self.cafe.id}/")
        # в отзыве оценка показана только звёздами — её число уходит в подпись
        self.assertContains(response, 'class="rating__stars" role="img" aria-label="5/5"')
        # в шапке объявления рядом со звёздами стоит число, сами звёзды читать не нужно
        self.assertContains(response, 'class="rating__stars" aria-hidden="true"')
