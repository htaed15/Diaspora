"""Тесты без базы и без Telegram: тексты, разбор ввода, карточки.
Запуск: python manage.py test bot   (или без Django: python -m unittest bot.tests)"""

import unittest

from catalog.i18n import LANGS, fallback_order, localized, normalize_lang

from .cards import CAPTION_LIMIT, build_card_text, build_links, fit_card_text, stars
from .texts import TEXTS, t, variants
from .utils import (
    normalize_instagram,
    normalize_phone,
    normalize_telegram,
    normalize_website,
    parse_links,
    split_phones,
    truncate,
    validate_description,
    validate_name,
)


class TextsTest(unittest.TestCase):
    def test_every_key_has_all_languages(self):
        for key, translations in TEXTS.items():
            self.assertEqual(set(translations), set(LANGS), key)
            for lang, text in translations.items():
                self.assertTrue(text.strip(), f"{key}/{lang} пустой")

    def test_placeholders_match_across_languages(self):
        import string

        for key, translations in TEXTS.items():
            fields = {
                lang: {name for _, name, _, _ in string.Formatter().parse(text) if name}
                for lang, text in translations.items()
            }
            self.assertEqual(len(set(map(frozenset, fields.values()))), 1, f"{key}: {fields}")

    def test_menu_buttons_are_unique_across_keys(self):
        keys = ["btn_search", "btn_add", "btn_my", "btn_city", "btn_lang"]
        seen = set()
        for key in keys:
            for text in variants(key):
                self.assertNotIn(text, seen)
                seen.add(text)

    def test_fallback_to_ukrainian(self):
        self.assertEqual(t("xx", "btn_back"), TEXTS["btn_back"]["uk"])
        self.assertIn("5", t("ru", "photo_added", count=5))


class I18nTest(unittest.TestCase):
    def test_normalize_lang(self):
        self.assertEqual(normalize_lang("ru-RU"), "ru")
        self.assertEqual(normalize_lang("de"), "")
        self.assertEqual(normalize_lang(None), "")

    def test_localized_falls_back(self):
        class Obj:
            name_uk = "Перукарі"
            name_ru = ""
            name_en = "Hairdressers"

        self.assertEqual(localized(Obj, "name", "ru"), "Перукарі")
        self.assertEqual(localized(Obj, "name", "en"), "Hairdressers")
        self.assertEqual(fallback_order("en"), ["en", "uk", "ru"])


class ValidatorsTest(unittest.TestCase):
    def test_phone(self):
        self.assertEqual(normalize_phone("+36 30 123 4567"), "+36 30 123 4567")
        self.assertEqual(normalize_phone("+36  30-123-45-67"), "+36 30-123-45-67")
        self.assertIsNone(normalize_phone("позвоните мне"))
        self.assertIsNone(normalize_phone("123"))

    def test_too_long_for_database(self):
        self.assertIsNone(normalize_website("https://example.com/" + "a" * 200))
        self.assertEqual(normalize_website("example.com/menu"), "https://example.com/menu")
        self.assertIsNone(normalize_phone("+36 30 123 4567" + " " * 2 + "(.)" * 20))

    def test_telegram(self):
        self.assertEqual(normalize_telegram("@my_salon"), "my_salon")
        self.assertEqual(normalize_telegram("https://t.me/my_salon"), "my_salon")
        self.assertEqual(normalize_telegram("t.me/my_salon/"), "my_salon")
        self.assertIsNone(normalize_telegram("@ab"))
        self.assertIsNone(normalize_telegram("my_salon"))

    def test_instagram_and_website(self):
        self.assertEqual(normalize_instagram("instagram.com/my.salon"), "my.salon")
        self.assertEqual(normalize_instagram("https://www.instagram.com/my_salon/?hl=uk"), "my_salon")
        self.assertEqual(normalize_website("mysalon.hu"), "https://mysalon.hu")
        self.assertEqual(normalize_website("http://mysalon.hu/menu"), "http://mysalon.hu/menu")
        self.assertIsNone(normalize_website("не сайт"))

    def test_what_people_really_type(self):
        # венгерская запись через косую черту и пометки мессенджеров
        self.assertEqual(normalize_phone("06 30/123-4567"), "06 30/123-4567")
        self.assertEqual(normalize_phone("+36 30 123 4567 (Viber)"), "+36 30 123 4567")
        self.assertEqual(normalize_phone("тел.: +36 70 123 4567"), "+36 70 123 4567")
        self.assertEqual(normalize_phone("WhatsApp +380 67 123 45 67"), "+380 67 123 45 67")
        self.assertIsNone(normalize_phone("+36 70 123 4567, +36 30 765 4321"))
        self.assertEqual(split_phones("+36 70 123 4567, +36 30 765 4321"), ["+36 70 123 4567", "+36 30 765 4321"])
        self.assertEqual(split_phones("+36 70 123 4567"), [])
        # Telegram: ссылка с параметрами, приглашение в группу, номер телефона
        self.assertEqual(normalize_telegram("https://t.me/multi_market?start=site"), "multi_market")
        self.assertEqual(normalize_telegram("https://t.me/+AbCdEfGh123"), "+AbCdEfGh123")
        self.assertEqual(normalize_telegram("t.me/joinchat/AbCdEfGh12"), "joinchat/AbCdEfGh12")
        self.assertEqual(normalize_telegram("https://t.me/s/multi_market"), "multi_market")
        self.assertEqual(normalize_telegram("+36 70 123 4567"), "+36701234567")
        self.assertIsNone(normalize_telegram("+36"))
        # Instagram: ссылка из приложения, вкладка профиля, история; пост — не профиль
        self.assertEqual(normalize_instagram("https://www.instagram.com/multi.market?igsh=MTN2c2"), "multi.market")
        self.assertEqual(normalize_instagram("https://instagram.com/multi.market/reels/"), "multi.market")
        self.assertEqual(normalize_instagram("instagram.com/stories/multi.market/3412/"), "multi.market")
        self.assertIsNone(normalize_instagram("https://www.instagram.com/p/C1abcDEF/"))
        self.assertEqual(normalize_website("мойсайт.рф"), "https://мойсайт.рф")

    def test_parse_links(self):
        links, unknown = parse_links("@my_salon\ninstagram.com/my_salon\nmysalon.hu\nщось")
        self.assertEqual(links, {"telegram": "my_salon", "instagram": "my_salon", "website": "https://mysalon.hu"})
        self.assertEqual(unknown, ["щось"])
        links, _ = parse_links("https://t.me/bus_kyiv")
        self.assertEqual(links["telegram"], "bus_kyiv")
        self.assertEqual(links["website"], "")

    def test_name_and_description(self):
        self.assertEqual(validate_name("  Кафе   «Варенична» "), "Кафе «Варенична»")
        self.assertIsNone(validate_name("К"))
        value, length = validate_description("коротко")
        self.assertIsNone(value)
        self.assertEqual(length, 7)
        value, _ = validate_description("Домашні вареники, борщ і деруни щодня")
        self.assertTrue(value)

    def test_truncate(self):
        self.assertEqual(truncate("abcdef", 4), "abc…")
        self.assertEqual(truncate("abc", 4), "abc")


class CardsTest(unittest.TestCase):
    FIELDS = dict(
        lang="uk",
        name="Кафе <Варенична> & Co",
        category="Ресторани й кафе",
        city="Будапешт",
        description="Домашні вареники",
        address="Andrássy út 1",
        phone="+36 30 000 0002",
        hours="Щодня 11:00–22:00",
        languages=["uk", "hu"],
    )

    def test_html_is_escaped(self):
        text = build_card_text(**self.FIELDS)
        self.assertIn("<b>Кафе &lt;Варенична&gt; &amp; Co</b>", text)
        self.assertIn("UA, HU", text)

    def test_fit_card_text_respects_limit(self):
        fields = {**self.FIELDS, "description": "Дуже довгий опис. " * 200}
        text = fit_card_text(CAPTION_LIMIT, reserved=120, **fields)
        self.assertLessEqual(len(text) + 120, CAPTION_LIMIT)
        self.assertIn("Andrássy", text)

    def test_links(self):
        links = build_links("en", telegram="my_salon", website="https://x.hu", maps_url="https://maps")
        self.assertEqual([label for label, _ in links], ["Telegram", "Website", "Directions"])
        self.assertEqual(links[0][1], "https://t.me/my_salon")


if __name__ == "__main__":
    unittest.main()


class BadgesTest(unittest.TestCase):
    def test_partner_verified_rating(self):
        text = build_card_text(
            lang="ru",
            name="Кафе",
            category="Кафе",
            city="Будапешт",
            description="Описание кафе",
            brand="Diasporain",
            is_partner=True,
            partner_offer="−10% <на первый>",
            is_verified=True,
            admin_review="Проверили лично",
            rating_avg=4.5,
            rating_count=12,
            no_language_note="Меню на английском",
        )
        self.assertIn("Партнёр Diasporain", text)
        self.assertIn("Проверено Diasporain", text)
        self.assertIn("отзывов: 12", text)
        self.assertIn("&lt;на первый&gt;", text)
        self.assertIn("Проверили лично", text)
        self.assertIn("Меню на английском", text)

    def test_offer_hidden_without_partnership(self):
        text = build_card_text(lang="en", name="X", category="C", city="B", description="", partner_offer="Gift")
        self.assertNotIn("Gift", text)

    def test_stars(self):
        self.assertEqual(stars(4.6), "★★★★★")
        self.assertEqual(stars(3.2), "★★★☆☆")
