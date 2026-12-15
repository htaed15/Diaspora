"""Снимки страниц сайта: для ревью оформления в pull request и для README.

Сайт должен уже работать с демо-данными (в них нет настоящих людей и заведений):

    python manage.py migrate
    python manage.py seed_hu --demo
    python manage.py runserver

    pip install playwright        # браузер ставить не нужно: берётся установленный Chrome
    python scripts/screenshots.py [адрес сайта] [папка для снимков]

То же делает задание «Screenshots and Lighthouse» в CI — снимки каждого pull request лежат в артефактах прогона.
Рядом со снимками скрипт пишет urls.txt: по этим адресам CI запускает Lighthouse.
"""

import contextlib
import sys
from pathlib import Path

from playwright.sync_api import TimeoutError as PlaywrightTimeout
from playwright.sync_api import sync_playwright

SITE = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://127.0.0.1:8000"
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "pages")
LANG = "en"  # README на английском

# (имя, ширина, высота, плотность точек, телефон, тема)
VIEWS = [
    ("desktop", 1280, 800, 1, False, "light"),
    ("desktop-dark", 1280, 800, 1, False, "dark"),
    ("phone", 390, 844, 2, True, "light"),
    ("phone-dark", 390, 844, 2, True, "dark"),
]
# страницы целиком, а не только первый экран: (страница, вид)
FULL = [("home", "phone"), ("listing", "phone"), ("home", "desktop")]


def with_lang(path):
    return f"{SITE}{path}{'&' if '?' in path else '?'}lang={LANG}"


def find_pages(page):
    """Адреса страниц. Объявление берём с главной: первое с телефоном, чтобы на снимке были контакты."""
    page.goto(with_lang("/"), wait_until="load")
    links = page.eval_on_selector_all("a.card", "cards => cards.map(card => card.getAttribute('href'))")
    listing = links[0]
    for link in links[:12]:
        page.goto(with_lang(link), wait_until="load")
        if page.locator(".contact-bar").count():
            listing = link
            break
    return {"home": "/", "group": "/g/venues/", "listing": listing, "map": "/map/", "login": "/login/"}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        pages = find_pages(browser.new_page())
        (OUT / "urls.txt").write_text(
            "".join(f"{name} {with_lang(pages[name])}\n" for name in ("home", "listing")), encoding="utf-8"
        )
        for view, width, height, scale, phone, scheme in VIEWS:
            context = browser.new_context(
                viewport={"width": width, "height": height},
                device_scale_factor=scale,
                is_mobile=phone,
                has_touch=phone,
                color_scheme=scheme,
            )
            page = context.new_page()
            for name, path in pages.items():
                # карта догружает плитки дольше остальных страниц — тогда снимаем то, что успело появиться
                with contextlib.suppress(PlaywrightTimeout):
                    page.goto(with_lang(path), wait_until="networkidle", timeout=20_000)
                page.evaluate("document.fonts.ready")
                page.screenshot(path=OUT / f"{name}-{view}.png")
                if (name, view) in FULL:
                    page.screenshot(path=OUT / f"{name}-{view}-full.jpg", full_page=True, type="jpeg", quality=82)
                print(f"{name}-{view}")
            context.close()
        browser.close()


if __name__ == "__main__":
    main()
