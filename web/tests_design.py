"""Оформление сайта: палитра из site.css проходит контраст WCAG AA в обеих темах, значки надразделов,
шапка и панель контактов на телефоне, подписи для тех, кто слушает страницу, а не смотрит на неё."""

import re
from pathlib import Path

from django.core.management import call_command
from django.test import SimpleTestCase, TestCase

from catalog.models import Business, CategoryGroup, TelegramUser

from .context import GROUP_ICONS

WEB = Path(__file__).resolve().parent
CSS = WEB / "static" / "web" / "site.css"
BASE = WEB / "templates" / "web" / "base.html"
ICONS = WEB / "templates" / "web" / "_icons.html"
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
    ("link", "warn-bg"),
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


def declarations(block):
    """Все объявления блока: переменные и свойства вместе, {имя: значение}."""
    return {name: " ".join(value.split()) for name, value in re.findall(r"([a-z-]+):\s*([^;]+);", block)}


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
        # тёмных блоков два: по настройке системы и по атрибуту data-theme (тема Telegram в Mini App)
        cls.dark_blocks = [(selector, body) for selector, body in cls.blocks[1:] if "--bg" in body]

    def assert_readable(self, palette, theme):
        for text, background in TEXT_ON:
            with self.subTest(theme=theme, text=text, background=background):
                ratio = contrast(palette[text], palette[background])
                self.assertGreaterEqual(ratio, AA, f"--{text} на --{background}: {ratio:.2f}")

    def test_light_palette_passes_aa(self):
        self.assert_readable(self.light, "light")

    def test_dark_palette_passes_aa(self):
        self.assertEqual(len(self.dark_blocks), 2)
        for selector, body in self.dark_blocks:
            self.assert_readable({**self.light, **variables(body)}, selector)

    def test_both_dark_blocks_are_the_same(self):
        (system, by_system), (chosen, by_attribute) = self.dark_blocks
        self.assertIn('not([data-theme="light"])', system)
        self.assertEqual(chosen, ':root[data-theme="dark"]')
        self.assertEqual(declarations(by_system), declarations(by_attribute))
        self.assertEqual(declarations(by_system)["color-scheme"], "dark")

    def test_browser_bar_matches_the_header(self):
        # шапка стоит на --surface; тот же цвет получает панель браузера на телефоне
        page = BASE.read_text(encoding="utf-8")
        colours = dict(
            re.findall(
                r'<meta name="theme-color" content="(#[0-9a-f]{6})" media="\(prefers-color-scheme: (\w+)\)">', page
            )
        )
        dark = {**self.light, **variables(self.dark_blocks[0][1])}
        self.assertEqual(colours, {self.light["surface"]: "light", dark["surface"]: "dark"})

    def test_colours_live_in_variables(self):
        # вне блоков :root цвет задаётся только переменной; исключение — просмотр фото и точки на карте,
        # они одинаковы в обеих темах (чёрная подложка, белые значки)
        rest = re.sub(r":root[^{]*\{[^}]*\}", "", self.css)
        self.assertEqual(set(re.findall(r"#[0-9a-fA-F]{3,8}\b", rest)), {"#000", "#fff"})


class FontTest(TestCase):
    def test_site_fonts_are_light_and_preloaded(self):
        css = CSS.read_text(encoding="utf-8")
        files = re.findall(
            r'@font-face \{[^}]*url\("(fonts/[a-z0-9-]+\.woff2)"\) format\("woff2"\)[^}]*font-display: swap', css
        )
        self.assertEqual(files, ["fonts/inter-400.woff2", "fonts/inter-600.woff2"])
        html = self.client.get("/about/").content.decode()
        for name in files:
            data = (CSS.parent / name).read_bytes()
            self.assertEqual(data[:4], b"wOF2", name)
            self.assertLess(len(data), 40_000, name)  # полный файл весит 600 КБ — на сайт идёт только нужное
            # без crossorigin браузер скачал бы шрифт дважды: раз по preload и раз по site.css
            preload = f'<link rel="preload" href="/static/web/{name}" as="font" type="font/woff2" crossorigin>'
            self.assertIn(preload, html)
            self.assertLess(html.index(preload), html.index('rel="stylesheet"'))


class ThemeTest(TestCase):
    def test_page_follows_the_system_and_telegram(self):
        response = self.client.get("/about/")
        self.assertContains(response, '<meta name="color-scheme" content="light dark">')
        # тема Telegram ставится до отрисовки; встроенный скрипт разрешён только с nonce
        html = response.content.decode()
        script = re.search(r'<script nonce="([^"]+)">try\{var l=localStorage.getItem\("theme"\)', html)
        self.assertIsNotNone(script)
        self.assertIn(f"'nonce-{script.group(1)}'", response.headers["Content-Security-Policy"])
        self.assertLess(html.index("sessionStorage.getItem"), html.index('rel="stylesheet"'))
        # свой выбор из кабинета важнее темы Telegram: сначала читается он
        self.assertLess(html.index('localStorage.getItem("theme")'), html.index('sessionStorage.getItem("theme")'))

    def test_mini_app_remembers_the_telegram_theme(self):
        response = self.client.get("/app/")
        self.assertContains(response, 'window.sessionStorage.setItem("theme", tg.colorScheme)')
        # тема Telegram не перебивает ту, что человек выбрал сам
        self.assertContains(response, 'if (own !== "dark" && own !== "light") {')

    def test_dashboard_offers_three_themes(self):
        user = TelegramUser.objects.create(telegram_id=6303, first_name="Ира", language="ru")
        session = self.client.session
        session["tg_user_id"] = user.id
        session.save()
        html = self.client.get("/my/?lang=ru").content.decode()
        # выбор хранит браузер, поэтому до запуска site.js блок скрыт
        self.assertIn('<section class="block" id="appearance" data-theme-switch hidden>', html)
        choices = re.findall(r'data-theme-choice="(\w+)" aria-pressed="(\w+)">([^<]+)</button>', html)
        self.assertEqual(
            choices, [("auto", "true", "Как в системе"), ("light", "false", "Светлая"), ("dark", "false", "Тёмная")]
        )
        # тем, кто не вошёл, переключатель не показывается: у них тема системы
        self.assertNotIn("data-theme-switch", self.client.get("/about/").content.decode())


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


class NoEmojiTest(SimpleTestCase):
    """На сайте нет смайликов — решение владельца. Звёзды рейтинга, галочка и стрелки смайликами не считаются."""

    EMOJI = re.compile("[\U0001f000-\U0001ffff\u2600-\u2604\u2607-\u26ff\u2700-\u2712\u2714-\u27bf\u2b00-\u2bff\ufe0f]")

    def test_templates_texts_and_scripts_have_no_emoji(self):
        files = [*(WEB / "templates").rglob("*.html"), WEB / "texts.py", *(WEB / "static" / "web").glob("*.js")]
        found = {
            str(path.relative_to(WEB)): sorted(set(self.EMOJI.findall(path.read_text(encoding="utf-8"))))
            for path in files
        }
        self.assertEqual({name: chars for name, chars in found.items() if chars}, {})
        # колокольчик на кнопках «Подписаться» и «Напомнить» — рисунок из набора значков, а не смайлик
        bell = '<svg class="icon" aria-hidden="true"><use href="#i-bell"/></svg>'
        for name in ("list.html", "business.html"):
            self.assertIn(bell, (WEB / "templates" / "web" / name).read_text(encoding="utf-8"), name)


class AlignmentTest(SimpleTestCase):
    """То, что стоит рядом, — одной высоты и ширины; у страницы на телефоне есть поля по бокам."""

    def setUp(self):
        self.css = CSS.read_text(encoding="utf-8")

    def test_filled_and_outlined_buttons_have_one_height(self):
        # у заливной кнопки прозрачная рамка той же толщины, что видимая у контурной: иначе контурная выше на 2 px
        self.assertRegex(self.css, r"\.btn \{[^}]*border: 1px solid transparent;")
        self.assertIn(
            ".btn--ghost { background: var(--surface); color: var(--link); border-color: var(--line); }", self.css
        )

    def test_phone_page_has_side_margins_and_the_header_keeps_them(self):
        self.assertIn("--space-5: 20px;", self.css)
        self.assertIn("  .wrap { padding: 0 var(--space-5); }\n", self.css)
        # раньше отступы шапки на телефоне обнулялись, и логотип с кнопкой входа стояли вплотную к краям экрана
        self.assertRegex(self.css, r"\.topbar__row \{ flex-wrap: wrap; [^}]*padding: 6px var\(--space-5\);")
        self.assertNotIn("padding: 6px 0;", self.css)
        # выпадающие панели города и каталога стоят по тем же полям
        self.assertIn(".loc__panel { top: calc(100% + 1px); left: var(--space-5); right: var(--space-5);", self.css)
        self.assertIn("  .cat__panel { left: var(--space-5); right: var(--space-5); }\n", self.css)

    def test_sign_in_buttons_have_one_width(self):
        self.assertIn(".login .btn--provider { width: 100%; max-width: 280px; }", self.css)

    def test_controls_in_one_row_have_one_height(self):
        desktop = self.css[self.css.index("/* на компьютере то, что стоит в одну строку") :]
        desktop = desktop[: desktop.index("}\n}") + 3]
        self.assertIn(".topbar .loc__button, .topbar .cat__button, .topbar__search input, .topbar__nav .btn {", desktop)
        self.assertIn("height: 40px; padding-top: 0; padding-bottom: 0; }", desktop)
        self.assertIn(".filters select, .filters .filters__number, .filters .btn { height: 36px;", desktop)
        # на телефоне фильтры — ровная форма: подписи одной ширины, поля до правого края, кнопка во всю ширину
        self.assertIn("grid-template-columns: 7.5em 1fr; grid-auto-flow: column; }", self.css)
        self.assertIn(".filters select, .filters .filters__number { width: 100%; min-height: 44px; }", self.css)
        self.assertIn("  .filters__actions { flex: 1 1 100%; }\n  .filters__actions .btn { flex: 1; }\n", self.css)


class LayoutTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_hu", "--demo", verbosity=0)
        cls.cafe = Business.objects.get(name="Демо: Кафе «Варенична»")

    def test_every_catalogue_group_has_its_own_icon(self):
        drawn = set(re.findall(r'<symbol id="i-([a-z]+)"', ICONS.read_text(encoding="utf-8")))
        self.assertEqual(drawn, GROUP_ICONS | {"other", "bell"})  # колокольчик — на кнопках подписки
        # новый надраздел в seed_data без рисунка получил бы запасной значок — пусть об этом скажет тест
        self.assertEqual(set(CategoryGroup.objects.values_list("slug", flat=True)) - GROUP_ICONS, set())

    def test_filter_apply_and_reset_stay_together(self):
        # «Применить» и «Сбросить» — одна группа: на телефоне они делят строку, а не занимают две
        html = self.client.get(f"/c/{self.cafe.category.slug}/?lang=ru&verified=1").content.decode()
        self.assertRegex(
            html,
            r'<div class="filters__actions">\s*<button class="btn btn--small" type="submit">Применить</button>'
            r'\s*<a class="filters__reset" href="[^"]+">Сбросить</a>\s*</div>',
        )
        # без выбранных фильтров сбрасывать нечего
        plain = self.client.get(f"/c/{self.cafe.category.slug}/?lang=ru").content.decode()
        self.assertIn('<div class="filters__actions">', plain)
        self.assertNotIn("filters__reset", plain)

    def test_home_shows_groups_as_tiles(self):
        response = self.client.get("/")
        groups = [g for g in response.context["catalog_menu"].groups if g["slug"]]
        self.assertTrue(groups)
        html = response.content.decode()
        tiles = re.findall(r'<a class="tile( is-empty)?" href="/g/([a-z-]+)/">', html)
        self.assertEqual([slug for _, slug in tiles], [g["slug"] for g in groups])
        # пустой надраздел приглушён, а не спрятан (решение владельца от 15.12.2026)
        self.assertEqual({slug for empty, slug in tiles if empty}, {g["slug"] for g in groups if not g["count"]})
        for g in groups:
            # значок стоит и в плитке, и в кнопке «Каталог»
            self.assertEqual(html.count(f'<use href="#i-{g["icon"]}"/>'), 2, g["slug"])

    def test_group_without_a_drawing_gets_the_spare_icon(self):
        group = CategoryGroup.objects.get(slug="venues")
        CategoryGroup.objects.filter(pk=group.pk).update(slug="bazaar")
        groups = {g["slug"]: g["icon"] for g in self.client.get("/").context["catalog_menu"].groups}
        self.assertEqual(groups["bazaar"], "other")

    def test_header_starts_with_skip_link_and_keeps_the_map_by_the_catalogue(self):
        html = self.client.get("/about/?lang=en").content.decode()
        self.assertLess(
            html.index('<a class="skip" href="#main">Skip to content</a>'), html.index('<header class="topbar">')
        )
        self.assertIn('<main id="main">', html)
        header = html[html.index('<header class="topbar">') : html.index("</header>")]
        self.assertEqual(header.count('href="/map/"'), 1)
        # «Карта» — рядом с каталогом: на телефоне это вторая строка шапки, и первая не переносится
        tools = header[header.index('class="topbar__tools"') : header.index('class="topbar__nav"')]
        self.assertIn('<a class="topbar__link" href="/map/">Map</a>', tools)

    def test_account_button_is_short_on_a_phone(self):
        user = TelegramUser.objects.create(telegram_id=6301, first_name="Ира", language="ru")
        session = self.client.session
        session["tg_user_id"] = user.id
        session.save()
        self.assertContains(
            self.client.get("/about/?lang=ru"),
            '<span class="hide-sm">Мой кабинет</span><span class="show-sm">Кабинет</span>',
        )

    def test_sign_out_lives_in_the_dashboard(self):
        user = TelegramUser.objects.create(telegram_id=6302, first_name="Ира", language="ru")
        session = self.client.session
        session["tg_user_id"] = user.id
        session.save()
        # в подвале каждой страницы кнопки больше нет
        self.assertNotContains(self.client.get("/about/?lang=ru"), "/logout/")
        dashboard = self.client.get("/my/?lang=ru").content.decode()
        line = dashboard[
            dashboard.index('<div class="account-line">') : dashboard.index(
                'class="my-list"' if 'class="my-list"' in dashboard else 'class="empty"'
            )
        ]
        self.assertIn("Вы вошли как Ира", line)
        self.assertIn('<form action="/logout/" method="post">', line)
        self.assertIn("csrfmiddlewaretoken", line)
        self.assertIn('type="submit">Выйти</button>', line)
        self.assertRedirects(self.client.post("/logout/"), "/", fetch_redirect_response=False)
        self.assertEqual(self.client.get("/my/").status_code, 302)

    def test_dashboard_buttons_keep_their_places_in_every_language(self):
        user = TelegramUser.objects.create(telegram_id=6304, first_name="Ира", language="ru")
        session = self.client.session
        session["tg_user_id"] = user.id
        session.save()
        # На телефоне «Сохранённые» и «Добавить» делят строку пополам. С полной подписью русские кнопки
        # в строку не помещались и вставали друг под друга, а украинские и английские — нет.
        for lang, saved, full, short in (
            ("ru", "Сохранённые", "Добавить объявление", "Добавить"),
            ("uk", "Збережені", "Додати оголошення", "Додати"),
            ("en", "Saved", "Add a listing", "Add"),
        ):
            html = self.client.get(f"/my/?lang={lang}").content.decode()
            pair = html[
                html.index('<div class="page-head__actions page-head__actions--pair">') : html.index(
                    '<div class="account-line">'
                )
            ]
            self.assertIn(f'<a class="btn btn--ghost" href="/saved/">★ {saved}</a>', pair, lang)
            self.assertIn(f'<span class="hide-sm">+ {full}</span><span class="show-sm">+ {short}</span>', pair, lang)
        css = CSS.read_text(encoding="utf-8")
        phone = css[css.index("/* кабинет на телефоне") :]
        self.assertRegex(phone[: phone.index("}\n}") + 3], r"\.page-head__actions--pair \{ display: grid; [^}]*1fr\)")
        # строка «Вы вошли как …» с кнопкой выхода не прижата к кнопкам над ней
        self.assertRegex(css, r"\.account-line \{[^}]*margin: var\(--space-3\) 0 var\(--space-4\);")

    def test_contact_bar_holds_call_and_messengers(self):
        Business.objects.filter(pk=self.cafe.pk).update(
            phone="+36 30 123 4567", telegram="varenychna", messengers=["whatsapp", "viber"]
        )
        response = self.client.get(f"/b/{self.cafe.id}/?lang=ru")
        self.assertEqual(
            [(c["label"], c["url"]) for c in response.context["contact_bar"]],
            [
                ("Позвонить", "tel:+36301234567"),
                ("Telegram", "https://t.me/varenychna"),
                ("WhatsApp", "https://wa.me/36301234567"),
                ("Viber", "viber://chat?number=%2B36301234567"),
            ],
        )
        html = response.content.decode()
        self.assertIn('<body class="has-contact-bar">', html)
        # панель лежит внутри блока контактов: нажатия на неё считаются в статистике владельца
        side = html[html.index("data-contact-ping=") : html.index("</aside>")]
        bar = side[side.index('<div class="contact-bar">') :]
        self.assertEqual(bar.count("<a "), 4)
        self.assertIn('<a class="btn" href="tel:+36301234567">Позвонить</a>', bar)

    def test_no_contact_bar_without_quick_contacts(self):
        Business.objects.filter(pk=self.cafe.pk).update(phone="", telegram="", messengers=[])
        response = self.client.get(f"/b/{self.cafe.id}/")
        self.assertEqual(response.context["contact_bar"], [])
        self.assertNotContains(response, "contact-bar")
        self.assertContains(response, "<body>")
