"""Полный бот (BOT_MODE=full): каталог, анкета, отзывы и «Мои заведения» прямо в чате.

Обработчики вызываются напрямую; Telegram заменяют записывающие объекты из tests_companion.
Ожидаемые тексты берутся из bot/texts.py тем же вызовом, что и в коде, — тест проверяет, какой ответ
пришёл и что изменилось в базе, а не пересказывает формулировки."""

from types import SimpleNamespace

from aiogram.exceptions import TelegramForbiddenError, TelegramNetworkError
from django.core.management import call_command
from django.test import TestCase, override_settings

from catalog.i18n import LANGS
from catalog.models import Business, BusinessPhoto, Category, City, Review, TelegramUser

from . import db
from . import keyboards as kb
from .cards import stars
from .handlers import add_business, menu, my_business, reviews, search
from .handlers.common import privacy_text
from .states import AddForm, EditForm, ReviewForm
from .tests_companion import ADMIN_ID, Bot, Chat, State, buttons, run
from .texts import LANG_PROMPT, t
from .utils import MAX_PHOTOS, MAX_VIDEOS, REVIEW_MAX, escape

SITE = "https://example.test"
DESCRIPTION = "Стрижки и окрашивание для всей семьи"
NOWHERE = 999_999  # id, которого в базе нет


class Form(State):
    """Состояние анкеты, каким его отдаёт aiogram: get_state возвращает имя шага."""

    async def get_state(self):
        return getattr(self.state, "state", self.state)


class Telegram(Bot):
    """Бот, который умеет «отправлять» фото и видео: карточка с фото уходит подписью к нему."""

    def __init__(self):
        super().__init__()
        self.media = []

    async def send_photo(self, chat_id, photo, caption=None, reply_markup=None, **kwargs):
        self.media.append((chat_id, "photo", photo))
        if caption is not None:
            self.sent.append((chat_id, caption, reply_markup))
        return SimpleNamespace(photo=None, video=None)

    async def send_video(self, chat_id, video, caption=None, reply_markup=None, **kwargs):
        self.media.append((chat_id, "video", video))
        if caption is not None:
            self.sent.append((chat_id, caption, reply_markup))
        return SimpleNamespace(photo=None, video=None)


class Offline(Telegram):
    """Связи с Telegram нет: сообщение не уходит никому."""

    async def send_message(self, chat_id, text, reply_markup=None, **kwargs):
        raise TelegramNetworkError(method=None, message="нет связи")


class Blocked(Telegram):
    """Получатель остановил бота."""

    async def send_message(self, chat_id, text, reply_markup=None, **kwargs):
        raise TelegramForbiddenError(method=None, message="Forbidden: bot was blocked by the user")


def data_of(markup):
    """callback_data всех кнопок под сообщением."""
    return [button.callback_data for button in buttons(markup)]


def reply_labels(markup):
    return [button.text for row in markup.keyboard for button in row]


@override_settings(
    BOT_MODE="full",
    SITE_URL=SITE,
    TELEGRAM_ADMIN_IDS=[ADMIN_ID],
    ADMIN_LANGUAGE="ru",
    SITE_DEFAULT_LANG="ru",
    PROJECT_NAME="Diasporain",
    SUPPORT_CONTACT="@support",
    PRIVACY_URL="",
)
class FullBotCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_hu", verbosity=0)
        cls.budapest = City.objects.get(slug="budapest")
        cls.hungary = cls.budapest.country
        cls.hair = Category.objects.get(slug="hairdressers")
        cls.section = cls.hair.parent or cls.hair  # раздел, в котором лежит подкатегория
        cls.group = cls.section.group  # надраздел каталога

    def person(self, telegram_id=8001, city=True, language="ru"):
        """Чат и пользователь с выбранным языком; страна задана всегда, город — по просьбе."""
        chat = Chat(telegram_id, language)
        user = run(db.ensure_user, telegram_id, "", "Тест")
        run(db.set_language, user.id, language)
        run(db.set_country, user.id, self.hungary.id, language)
        user = user.with_lang(language)
        if city:
            run(db.set_city, user.id, self.budapest.id, language)
            user = user.with_city(self.budapest.id)
        return chat, user

    def listing(self, owner=None, name="Салон «Оксана»", approved=True, **fields):
        business = Business(
            owner_id=owner.id if owner else None,
            country=self.hungary,
            city=self.budapest,
            category=self.hair,
            name=name,
            phone="+36 30 123 4567",
            **fields,
        )
        business.set_description(DESCRIPTION, "ru")
        if approved:
            business.approve()
        business.save()
        return business

    def answers(self, chat):
        return chat.texts("answer")


class MenuTest(FullBotCase):
    def start(self, chat, user, args="", state=None, bot=None):
        state, bot = state or Form(), bot or Telegram()
        run(menu.cmd_start, chat.message("/start " + args), user, state, bot, SimpleNamespace(args=args or None))
        return state, bot

    def test_links_from_the_site_are_parsed(self):
        self.assertEqual(menu.parse_payload("add"), ("add", 0))
        self.assertEqual(menu.parse_payload(" biz_12 "), ("biz", 12))
        self.assertEqual(menu.parse_payload("review_7"), ("review", 7))
        for payload in ("", None, "biz", "biz_x", "delete_3"):
            self.assertEqual(menu.parse_payload(payload), (None, 0), payload)

    def test_sign_in_link_asks_for_confirmation_before_language_and_city(self):
        chat = Chat(8002)
        user = run(db.ensure_user, 8002, "", "Новичок")  # язык ещё не выбран
        self.start(chat, user, "login_" + "a" * 60)
        _, text, markup = chat.last
        self.assertEqual(text, t(user.lang, "login_confirm", name="Diasporain"))
        # токен обрезается: вместе с префиксом он должен уложиться в 64 байта callback_data
        self.assertEqual(data_of(markup), ["login:" + "a" * 48, "login:no"])

    def test_sign_in_can_be_refused_and_a_stale_link_is_reported(self):
        chat, user = self.person()
        run(menu.on_login_confirm, chat.press("login:no"), user)
        self.assertEqual(chat.last[1], t("ru", "login_cancelled"))
        run(menu.on_login_confirm, chat.press("login:" + "b" * 32), user)
        self.assertEqual(chat.last[1], t("ru", "login_expired"))

    def test_newcomer_with_a_listing_link_picks_a_language_and_gets_the_listing(self):
        salon = self.listing()
        chat = Chat(8003)
        user = run(db.ensure_user, 8003, "", "Новичок")
        state, bot = self.start(chat, user, f"biz_{salon.id}")
        self.assertEqual(chat.last[1], LANG_PROMPT)
        self.assertEqual(state.data, {"start_payload": f"biz_{salon.id}"})

        run(menu.on_language, chat.press(), kb.LangCb(code="ru"), user, state, bot)
        self.assertEqual(TelegramUser.objects.get(pk=user.id).language, "ru")
        self.assertIn(("edit", t("ru", "lang_saved"), None), chat.log)
        self.assertIsNone(state.data["start_payload"])  # ссылка отработана один раз
        ((chat_id, card, markup),) = bot.sent
        self.assertEqual(chat_id, 8003)
        self.assertIn("Салон «Оксана»", card)
        self.assertIn(f"{SITE}/b/{salon.id}/", [button.url for button in buttons(markup)])

    def test_unknown_language_falls_back_to_ukrainian_and_the_city_is_asked(self):
        chat = Chat(8004)
        user = run(db.ensure_user, 8004, "", "Новичок")
        run(menu.on_language, chat.press(), kb.LangCb(code="xx"), user, Form(), Telegram())
        self.assertEqual(TelegramUser.objects.get(pk=user.id).language, "uk")
        answers = self.answers(chat)
        self.assertEqual(answers[0], t("uk", "welcome", name="Diasporain"))
        self.assertEqual(len(answers), 2)  # приветствие и вопрос о городе (или стране)

    def test_review_and_add_links_open_the_right_step(self):
        salon = self.listing()
        chat, user = self.person()
        state, _ = self.start(chat, user, f"review_{salon.id}")
        self.assertEqual(chat.last[1], t("ru", "review_ask_stars", name="Салон «Оксана»"))
        state, _ = self.start(chat, user, "add")
        self.assertEqual(state.state, AddForm.name)
        # непонятная ссылка — обычное приветствие и меню
        chat.log.clear()
        self.start(chat, user, "something_else")
        self.assertEqual(self.answers(chat), [t("ru", "welcome", name="Diasporain"), t("ru", "menu_hint")])

    def test_cancel_drops_the_form_and_returns_the_menu(self):
        chat, user = self.person()
        state = Form()
        run(state.set_state, AddForm.phone)
        run(state.update_data, name="Салон")
        run(menu.cmd_cancel, chat.message("/cancel"), user, state)
        self.assertEqual((state.state, state.data), (None, {}))
        self.assertEqual(chat.last[1], t("ru", "cancelled"))
        self.assertEqual(reply_labels(chat.last[2]), reply_labels(kb.main_menu("ru")))

    def test_privacy_and_language_prompt(self):
        chat, user = self.person()
        run(menu.cmd_privacy, chat.message("/privacy"), user)
        self.assertEqual(chat.last[1], privacy_text("ru"))
        self.assertIn("@support", chat.last[1])
        state = Form()
        run(state.set_state, AddForm.name)
        run(menu.ask_language, chat.message("Язык"), state)
        self.assertIsNone(state.state)
        self.assertEqual(chat.last[1], LANG_PROMPT)
        self.assertEqual(data_of(chat.last[2]), [kb.LangCb(code=code).pack() for code in LANGS])

    def test_city_is_changed_from_the_list(self):
        chat, user = self.person(city=False)
        state = Form()
        run(state.set_state, AddForm.name)
        run(menu.change_city, chat.message("Город"), user, state)
        self.assertIsNone(state.state)  # кнопка меню прерывает анкету
        self.assertEqual(chat.last[1], t("ru", "city_prompt"))
        self.assertIn(kb.CityCb(id=self.budapest.id, ctx="user").pack(), data_of(chat.last[2]))

        run(menu.on_city, chat.press(), kb.CityCb(id=self.budapest.id, ctx="user"), user)
        self.assertEqual(TelegramUser.objects.get(pk=user.id).city_id, self.budapest.id)
        self.assertIn(("edit", t("ru", "city_saved", city=self.budapest.get_name("ru")), None), chat.log)
        self.assertEqual(chat.last[1], t("ru", "menu_hint"))

        seen = len(chat.log)
        run(menu.on_city, chat.press(), kb.CityCb(id=NOWHERE, ctx="user"), user)
        self.assertEqual(len(chat.log), seen)  # города нет — бот молчит, а не падает

    def test_country_is_changed_and_resets_a_city_from_another_country(self):
        chat, user = self.person()
        run(menu.on_country, chat.press(), kb.CountryCb(id=0, ctx="user"), user)
        what, text, markup = chat.last
        self.assertEqual((what, text), ("edit", t("ru", "country_prompt")))
        self.assertIn(kb.CountryCb(id=self.hungary.id, ctx="user").pack(), data_of(markup))

        run(menu.on_country, chat.press(), kb.CountryCb(id=self.hungary.id, ctx="user"), user)
        self.assertIn(("edit", t("ru", "country_saved", country=self.hungary.get_name("ru")), None), chat.log)
        self.assertEqual(chat.last[1], t("ru", "city_prompt"))
        self.assertEqual(TelegramUser.objects.get(pk=user.id).city_id, self.budapest.id)  # город той же страны остался

        seen = len(chat.log)
        run(menu.on_country, chat.press(), kb.CountryCb(id=NOWHERE, ctx="user"), user)
        self.assertEqual(len(chat.log), seen)

    def test_menu_buttons_open_their_sections(self):
        chat, user = self.person()
        state = Form()
        run(state.set_state, AddForm.phone)
        run(menu.menu_search, chat.message("Найти"), user, state)
        self.assertIsNone(state.state)
        self.assertEqual(chat.last[1], t("ru", "choose_category"))

        run(menu.menu_my, chat.message("Мои заведения"), user, state)
        self.assertEqual(chat.last[1], t("ru", "my_empty"))

        run(menu.menu_add, chat.message("Добавить заведение"), user, state)
        self.assertEqual(state.state, AddForm.name)
        self.assertEqual(chat.last[1], t("ru", "ask_name"))


class SearchTest(FullBotCase):
    def test_search_needs_a_city_first(self):
        chat, user = self.person(city=False)
        run(search.start_browse, chat.message("Найти"), user)
        self.assertEqual(self.answers(chat), [t("ru", "need_city"), t("ru", "city_prompt")])
        chat.log.clear()
        run(search.on_text_search, chat.message("парикмахер"), user, Form())
        self.assertEqual(self.answers(chat)[0], t("ru", "need_city"))

    def test_browsing_goes_from_group_to_section_to_the_list(self):
        salon = self.listing()
        chat, user = self.person()
        run(search.start_browse, chat.message("Найти"), user)
        self.assertIn(kb.CatCb(id=-self.group.id, ctx="s").pack(), data_of(chat.last[2]))

        run(search.on_browse, chat.press(), kb.CatCb(id=-self.group.id, ctx="s"), user)
        what, text, markup = chat.last
        self.assertEqual((what, text), ("edit", t("ru", "choose_subcategory", category=escape(self.group.label("ru")))))
        self.assertIn(kb.CatCb(id=self.section.id, ctx="s").pack(), data_of(markup))
        self.assertIn(kb.CatCb(id=0, ctx="s").pack(), data_of(markup))  # «Назад» — к корню

        if self.section != self.hair:
            run(search.on_browse, chat.press(), kb.CatCb(id=self.section.id, ctx="s"), user)
            # подкатегория открывает сразу список; «Всё в разделе» — список раздела целиком
            self.assertIn(kb.CatCb(id=self.hair.id, ctx="sa").pack(), data_of(chat.last[2]))
            self.assertIn(kb.CatCb(id=self.section.id, ctx="sa").pack(), data_of(chat.last[2]))

        run(search.on_category_list, chat.press(), kb.CatCb(id=self.hair.id, ctx="sa"), user)
        what, text, markup = chat.last
        title = t(
            "ru", "results_title", title=escape(self.hair.label("ru")), city=self.budapest.get_name("ru"), total=1
        )
        self.assertEqual((what, text), ("edit", title))
        self.assertIn(kb.BizCb(id=salon.id).pack(), data_of(markup))

        run(search.on_browse, chat.press(), kb.CatCb(id=0, ctx="s"), user)
        self.assertEqual(chat.last[:2], ("edit", t("ru", "choose_category")))

    def test_whole_section_and_whole_group_list_the_same_listing(self):
        salon = self.listing()
        chat, user = self.person()
        for cat_id in (self.section.id, -self.group.id):
            run(search.on_category_list, chat.press(), kb.CatCb(id=cat_id, ctx="sa"), user)
            self.assertIn(kb.BizCb(id=salon.id).pack(), data_of(chat.last[2]), cat_id)

    def test_empty_category_says_so_and_unknown_one_is_ignored(self):
        chat, user = self.person()
        run(search.on_category_list, chat.press(), kb.CatCb(id=self.hair.id, ctx="sa"), user)
        self.assertTrue(chat.last[1].endswith(t("ru", "nothing_found")))
        seen = len(chat.log)
        run(search.on_browse, chat.press(), kb.CatCb(id=NOWHERE, ctx="s"), user)
        run(search.on_category_list, chat.press(), kb.CatCb(id=NOWHERE, ctx="sa"), user)
        self.assertEqual(len(chat.log), seen)

    def test_listing_of_another_city_or_not_published_is_not_listed(self):
        cities = City.objects.filter(country=self.hungary).exclude(pk=self.budapest.pk)
        other_city = cities.exclude(slug="other").first()
        elsewhere = self.listing(name="В другом городе")
        Business.objects.filter(pk=elsewhere.pk).update(city=other_city)
        self.listing(name="Ещё на проверке", approved=False)
        chat, user = self.person()
        run(search.on_category_list, chat.press(), kb.CatCb(id=self.hair.id, ctx="sa"), user)
        # в списке никого — под ним только «Назад»
        back = self.section.id if self.section != self.hair else -self.group.id
        self.assertEqual(data_of(chat.last[2]), [kb.CatCb(id=back, ctx="s").pack()])

    def test_text_search_finds_by_name_and_remembers_the_query(self):
        salon = self.listing()
        chat, user = self.person()
        state = Form()
        run(search.on_text_search, chat.message("  оксана  "), user, state)
        self.assertEqual(state.data, {"last_query": "оксана"})
        _, text, markup = chat.last
        title = t("ru", "search_title", query="оксана")
        self.assertEqual(text, t("ru", "results_title", title=title, city=self.budapest.get_name("ru"), total=1))
        self.assertIn(kb.BizCb(id=salon.id).pack(), data_of(markup))

        run(search.on_text_search, chat.message("я"), user, state)
        self.assertEqual(chat.last[1], t("ru", "query_too_short"))
        run(search.on_text_search, chat.message("стоматолог"), user, state)
        self.assertEqual(chat.last[1], t("ru", "nothing_found"))

    def test_pages_of_a_category_and_of_a_text_search(self):
        total = db.PAGE_SIZE + 4  # две страницы
        for number in range(total):
            self.listing(name=f"Салон {number:02d}")
        chat, user = self.person()
        run(search.on_category_list, chat.press(), kb.CatCb(id=self.hair.id, ctx="sa"), user)
        first = data_of(chat.last[2])
        forward = kb.ListCb(mode="c", key=self.hair.id, page=1).pack()
        self.assertIn(forward, first)

        run(search.on_page, chat.press(), kb.ListCb(mode="c", key=self.hair.id, page=1), user, Form())
        second = data_of(chat.last[2])
        self.assertIn(kb.ListCb(mode="c", key=self.hair.id, page=0).pack(), second)
        shown = [item for item in first + second if item.startswith("biz:")]
        self.assertEqual((len(shown), len(set(shown))), (total, total))  # показаны все, ни одно дважды

        state = Form()
        run(search.on_page, chat.press(), kb.ListCb(mode="q", key=0, page=1), user, state)
        self.assertEqual(chat.last[1], t("ru", "nothing_found"))  # запрос забыт (бот перезапускали)
        run(state.update_data, last_query="салон")
        run(search.on_page, chat.press(), kb.ListCb(mode="q", key=0, page=1), user, state)
        self.assertEqual(chat.last[0], "edit")
        self.assertIn(kb.ListCb(mode="q", key=0, page=0).pack(), data_of(chat.last[2]))

    def test_listing_card_has_reviews_and_site_buttons_and_counts_the_view(self):
        owner_chat, owner = self.person(8010)
        salon = self.listing(owner=owner)
        chat, user = self.person()
        bot = Telegram()
        run(search.on_business, chat.press(), kb.BizCb(id=salon.id), user, bot)
        ((chat_id, card, markup),) = bot.sent
        self.assertEqual(chat_id, 8001)
        self.assertIn("Салон «Оксана»", card)
        self.assertIn(kb.ReviewCb(id=salon.id, action="new").pack(), data_of(markup))
        self.assertIn(f"{SITE}/b/{salon.id}/", [button.url for button in buttons(markup)])
        self.assertEqual(Business.objects.get(pk=salon.pk).views_count, 1)

        # владельцу своё объявление оценить не предлагают
        bot = Telegram()
        run(search.show_public_card, bot, 8010, owner, salon.id)
        self.assertNotIn(kb.ReviewCb(id=salon.id, action="new").pack(), data_of(bot.sent[0][2]))

    def test_hidden_or_missing_listing_is_reported_as_unavailable(self):
        hidden = self.listing()
        Business.objects.filter(pk=hidden.pk).update(status="hidden")
        chat, user = self.person()
        for business_id in (hidden.id, NOWHERE):
            bot = Telegram()
            run(search.show_public_card, bot, 8001, user, business_id)
            self.assertEqual(bot.sent, [(8001, t("ru", "business_unavailable"), None)])

    def test_section_without_subcategories_opens_its_list_at_once(self):
        salon = self.listing()
        chat, user = self.person()
        run(search.on_browse, chat.press(), kb.CatCb(id=self.hair.id, ctx="s"), user)
        self.assertIn(kb.BizCb(id=salon.id).pack(), data_of(chat.last[2]))
        # кнопка из старого сообщения у человека, который с тех пор сбросил город
        nomad_chat, nomad = self.person(8040, city=False)
        run(search.on_category_list, nomad_chat.press(), kb.CatCb(id=self.hair.id, ctx="sa"), nomad)
        self.assertEqual(self.answers(nomad_chat)[0], t("ru", "need_city"))

    def test_buttons_that_do_nothing_only_stop_the_spinner(self):
        chat, _user = self.person()
        run(search.on_noop, chat.press("noop"))
        run(search.on_stale_button, chat.press("old:button"))
        self.assertEqual(chat.log, [])


class ReviewsTest(FullBotCase):
    def setUp(self):
        self.owner_chat, self.owner = self.person(8020, language="uk")
        self.salon = self.listing(owner=self.owner)
        self.chat, self.user = self.person()
        self.state, self.bot = Form(), Telegram()

    def rate(self, value=4):
        run(
            reviews.on_new_review, self.chat.press(), kb.ReviewCb(id=self.salon.id, action="new"), self.user, self.state
        )
        run(reviews.on_stars, self.chat.press(), kb.StarCb(id=self.salon.id, value=value), self.user, self.state)

    def test_stars_then_text_saves_the_review_and_tells_the_owner_in_their_language(self):
        self.rate(4)
        self.assertEqual(self.state.state, ReviewForm.text)
        self.assertEqual(self.state.data, {"review_id": self.salon.id, "review_stars": 4})
        self.assertEqual(self.chat.last[1], f"{stars(4)}\n\n" + t("ru", "review_ask_text"))
        self.assertEqual(data_of(self.chat.last[2]), [kb.REVIEW_SKIP])

        run(reviews.on_review_text, self.chat.message("  Быстро и   аккуратно "), self.user, self.state, self.bot)
        review = Review.objects.get(business=self.salon)
        self.assertEqual((review.author_id, review.rating, review.text), (self.user.id, 4, "Быстро и аккуратно"))
        self.assertEqual((self.state.state, self.state.data), (None, {}))
        self.assertEqual(self.chat.last[1], t("ru", "review_thanks"))
        note = t("uk", "notify_review", name="Салон «Оксана»", stars=stars(4), text="\n«Быстро и аккуратно»")
        self.assertEqual(self.bot.sent, [(8020, note, None)])

    def test_review_without_words(self):
        self.rate(5)
        run(reviews.on_review_skip, self.chat.press(kb.REVIEW_SKIP), self.user, self.state, self.bot)
        review = Review.objects.get(business=self.salon)
        self.assertEqual((review.rating, review.text), (5, ""))
        note = t("uk", "notify_review", name="Салон «Оксана»", stars=stars(5), text="")
        self.assertEqual(self.bot.sent, [(8020, note, None)])

    def test_second_review_replaces_the_first_and_says_so_beforehand(self):
        self.rate(2)
        run(reviews.on_review_skip, self.chat.press(kb.REVIEW_SKIP), self.user, self.state, self.bot)
        self.chat.log.clear()
        self.rate(5)
        asked = self.answers(self.chat)[0]
        self.assertTrue(asked.endswith(t("ru", "review_replace_note")))
        run(reviews.on_review_text, self.chat.message("Стало лучше"), self.user, self.state, self.bot)
        self.assertEqual(list(Review.objects.values_list("rating", "text")), [(5, "Стало лучше")])

    def test_five_star_buttons_and_only_valid_values_count(self):
        run(reviews.ask_stars, self.chat.message(), self.user, self.state, self.salon.id)
        self.assertEqual(
            data_of(self.chat.last[2]), [kb.StarCb(id=self.salon.id, value=value).pack() for value in range(1, 6)]
        )
        self.chat.log.clear()
        for value in (0, 6):
            run(reviews.on_stars, self.chat.press(), kb.StarCb(id=self.salon.id, value=value), self.user, self.state)
        self.assertEqual((self.chat.log, self.state.state), ([], None))

    def test_own_hidden_and_missing_listings_cannot_be_rated(self):
        run(reviews.ask_stars, self.owner_chat.message(), self.owner, Form(), self.salon.id)
        self.assertEqual(self.owner_chat.last[1], t("uk", "review_own"))
        pending = self.listing(name="На проверке", approved=False)
        for business_id in (pending.id, NOWHERE):
            run(reviews.ask_stars, self.chat.message(), self.user, self.state, business_id)
            self.assertEqual(self.chat.last[1], t("ru", "business_unavailable"))

    def test_too_long_text_is_refused_and_the_step_stays(self):
        self.rate(3)
        run(reviews.on_review_text, self.chat.message("я" * (REVIEW_MAX + 1)), self.user, self.state, self.bot)
        self.assertEqual(self.chat.last[1], t("ru", "err_too_long", limit=REVIEW_MAX))
        self.assertEqual(self.state.state, ReviewForm.text)
        self.assertFalse(Review.objects.exists())
        run(reviews.on_review_not_text, self.chat.message(), self.user)
        self.assertEqual(self.chat.last[1], t("ru", "err_text"))

    def test_lost_session_and_listing_hidden_meanwhile(self):
        run(reviews.on_review_text, self.chat.message("Хорошо"), self.user, self.state, self.bot)
        self.assertEqual(self.chat.last[1], t("ru", "err_session"))  # бот перезапустили между шагами

        self.rate(4)
        Business.objects.filter(pk=self.salon.pk).update(status="hidden")
        run(reviews.on_review_text, self.chat.message("Хорошо"), self.user, self.state, self.bot)
        self.assertEqual(self.chat.last[1], t("ru", "business_unavailable"))
        self.assertEqual((Review.objects.count(), self.bot.sent), (0, []))

    def test_listing_without_an_owner_gets_the_review_and_nobody_is_notified(self):
        self.salon = self.listing(name="Без владельца")
        self.rate(5)
        run(reviews.on_review_skip, self.chat.press(kb.REVIEW_SKIP), self.user, self.state, self.bot)
        self.assertEqual(Review.objects.filter(business=self.salon).count(), 1)
        self.assertEqual(self.bot.sent, [])

    def test_owner_who_stopped_the_bot_does_not_break_the_review(self):
        self.rate(5)
        with self.assertLogs("bot.handlers.reviews", level="INFO"):
            run(reviews.on_review_skip, self.chat.press(kb.REVIEW_SKIP), self.user, self.state, Blocked())
        self.assertEqual(Review.objects.filter(business=self.salon).count(), 1)
        self.assertEqual(self.chat.last[1], t("ru", "review_thanks"))

    def test_reading_reviews(self):
        show = kb.ReviewCb(id=self.salon.id, action="list")
        run(reviews.on_list_reviews, self.chat.press(), show, self.user)
        self.assertEqual(self.chat.last[1], t("ru", "reviews_empty"))

        self.rate(4)
        run(reviews.on_review_text, self.chat.message("Быстро <b>и</b> аккуратно"), self.user, self.state, self.bot)
        reader_chat, reader = self.person(8021)
        run(reviews.on_list_reviews, reader_chat.press(), show, reader)
        _, text, markup = reader_chat.last
        self.assertTrue(text.startswith(t("ru", "reviews_title", name="Салон «Оксана»")))
        self.assertIn(stars(4), text)
        self.assertIn("Быстро &lt;b&gt;и&lt;/b&gt; аккуратно", text)  # чужой текст не становится разметкой
        self.assertEqual(data_of(markup), [kb.ReviewCb(id=self.salon.id, action="new").pack()])

        run(reviews.on_list_reviews, reader_chat.press(), kb.ReviewCb(id=NOWHERE, action="list"), reader)
        self.assertEqual(reader_chat.last[1], t("ru", "business_unavailable"))


class MyBusinessTest(FullBotCase):
    def setUp(self):
        self.chat, self.user = self.person()
        self.salon = self.listing(owner=self.user)
        self.state, self.bot = Form(), Telegram()

    def edit(self, field, value, state=None):
        state = state or self.state
        run(my_business.on_field, self.chat.press(), kb.EditCb(id=self.salon.id, field=field), self.user, state)
        run(my_business.on_value, self.chat.message(value), self.user, state, self.bot)
        self.salon.refresh_from_db()

    def test_list_shows_every_listing_with_its_status(self):
        stranger_chat, stranger = self.person(8030)
        run(my_business.show_list, stranger_chat.message(), stranger)
        self.assertEqual(stranger_chat.last[1], t("ru", "my_empty"))

        waiting = self.listing(owner=self.user, name="Кафе «Мрія»", approved=False)
        run(my_business.show_list, self.chat.message(), self.user)
        _, text, markup = self.chat.last
        self.assertEqual(text, t("ru", "my_title"))
        self.assertEqual(
            sorted(data_of(markup)),
            sorted(kb.MyCb(id=business.id, action="open").pack() for business in (self.salon, waiting)),
        )
        labels = [button.text for button in buttons(markup)]
        self.assertIn(f"Салон «Оксана» — {t('ru', 'status_approved')}", labels)
        self.assertIn(f"Кафе «Мрія» — {t('ru', 'status_pending')}", labels)

    def test_own_card_has_status_and_buttons_and_a_foreign_one_is_not_shown(self):
        run(my_business.on_open, self.chat.press(), kb.MyCb(id=self.salon.id, action="open"), self.user, self.bot)
        ((chat_id, card, markup),) = self.bot.sent
        self.assertEqual(chat_id, 8001)
        self.assertTrue(card.endswith(t("ru", "status_line", status=t("ru", "status_approved"))))
        self.assertIn(kb.MyCb(id=self.salon.id, action="edit").pack(), data_of(markup))
        self.assertIn(kb.MyCb(id=self.salon.id, action="hide").pack(), data_of(markup))

        stranger_chat, stranger = self.person(8031)
        bot = Telegram()
        run(my_business.on_open, stranger_chat.press(), kb.MyCb(id=self.salon.id, action="open"), stranger, bot)
        self.assertEqual((stranger_chat.last[1], bot.sent), (t("ru", "business_unavailable"), []))

    def test_hide_and_show(self):
        hide, show = kb.MyCb(id=self.salon.id, action="hide"), kb.MyCb(id=self.salon.id, action="show")
        run(my_business.on_visibility, self.chat.press(), hide, self.user)
        self.salon.refresh_from_db()
        self.assertEqual((self.salon.status, self.chat.last[1]), ("hidden", t("ru", "hidden_ok")))
        run(my_business.on_visibility, self.chat.press(), show, self.user)
        self.salon.refresh_from_db()
        self.assertEqual((self.salon.status, self.chat.last[1]), ("approved", t("ru", "shown_ok")))

        # объявление на проверке нельзя ни скрыть, ни показать в обход модератора
        Business.objects.filter(pk=self.salon.pk).update(status="pending")
        for action in (hide, show):
            run(my_business.on_visibility, self.chat.press(), action, self.user)
            self.assertEqual(self.chat.last[1], t("ru", "status_line", status=t("ru", "status_pending")))
        self.salon.refresh_from_db()
        self.assertEqual(self.salon.status, "pending")

        stranger_chat, stranger = self.person(8032)
        Business.objects.filter(pk=self.salon.pk).update(status="approved")
        run(my_business.on_visibility, stranger_chat.press(), hide, stranger)
        self.salon.refresh_from_db()
        self.assertEqual((self.salon.status, stranger_chat.last[1]), ("approved", t("ru", "business_unavailable")))

    def test_edit_offers_six_fields_and_asks_for_the_value(self):
        run(my_business.on_edit, self.chat.press(), kb.MyCb(id=self.salon.id, action="edit"), self.user)
        self.assertEqual(self.chat.last[1], t("ru", "choose_field"))
        self.assertEqual(
            data_of(self.chat.last[2]),
            [kb.EditCb(id=self.salon.id, field=field).pack() for field in kb.EDITABLE_FIELDS],
        )
        for field, extra in (("phone", ""), ("links", "ask_links"), ("description", "ask_description")):
            state = Form()
            run(my_business.on_field, self.chat.press(), kb.EditCb(id=self.salon.id, field=field), self.user, state)
            hint = t("ru", "ask_new_value", field=t("ru", "field_" + field))
            self.assertEqual(self.chat.last[1], hint + ("\n\n" + t("ru", extra) if extra else ""))
            self.assertEqual(
                (state.state, state.data), (EditForm.value, {"edit_id": self.salon.id, "edit_field": field})
            )

        # поля, которого в списке нет (владельца, статус), кнопкой не поменять
        state, seen = Form(), len(self.chat.log)
        run(my_business.on_field, self.chat.press(), kb.EditCb(id=self.salon.id, field="status"), self.user, state)
        self.assertEqual((state.state, len(self.chat.log)), (None, seen))

    def test_edited_listing_goes_back_to_the_moderator(self):
        self.edit("phone", "+36 70 555 12 12")
        self.assertEqual((self.salon.phone, self.salon.status), ("+36 70 555 12 12", "pending"))
        self.assertEqual((self.state.state, self.state.data), (None, {}))
        self.assertEqual(self.chat.last[1], t("ru", "edited"))
        self.assertEqual([chat_id for chat_id, _text, _markup in self.bot.sent], [ADMIN_ID])  # заявка админу

    def test_request_that_did_not_reach_the_admins_is_queued_for_the_worker(self):
        Business.objects.filter(pk=self.salon.pk).update(admin_notified=True)
        self.bot = Offline()
        with self.assertLogs("bot.sender", level="WARNING"):
            self.edit("phone", "+36 70 555 12 12")
        self.assertEqual(self.chat.last[1], t("ru", "edited"))  # владельцу ответ уже дан
        # отметка снята — воркер отправит заявку админам ещё раз
        self.assertEqual((self.salon.status, self.salon.admin_notified), ("pending", False))

    def test_every_field_is_saved_in_its_place(self):
        Business.objects.filter(pk=self.salon.pk).update(name_en="Oksana Salon", description_en="Haircuts")
        self.edit("name", "Салон «Мрія»")
        self.assertEqual((self.salon.name, self.salon.name_en), ("Салон «Мрія»", ""))  # старый перевод сброшен
        self.edit("address", "Király utca 10")
        self.edit("hours", "Пн–Пт 9–18")
        self.assertEqual((self.salon.address, self.salon.hours), ("Király utca 10", "Пн–Пт 9–18"))
        self.edit("links", "@mriya_salon\ninstagram.com/mriya.salon\nmriya.hu")
        self.assertEqual(
            (self.salon.telegram, self.salon.instagram, self.salon.website),
            ("mriya_salon", "mriya.salon", "https://mriya.hu"),
        )
        self.edit("description", "Стрижки, окрашивание и укладка каждый день")
        self.assertEqual(self.salon.description_ru, "Стрижки, окрашивание и укладка каждый день")
        self.assertEqual(self.salon.description_en, "")  # перевод старого текста больше не годится

    def test_bad_value_is_explained_and_the_step_stays(self):
        cases = (
            ("name", "Я", t("ru", "err_name")),
            ("description", "Коротко", t("ru", "err_description", length=7)),
            ("phone", "позвоните мне", t("ru", "err_phone")),
            ("links", "просто слова", t("ru", "err_links")),
            ("address", "у" * 256, t("ru", "err_too_long", limit=255)),
            ("hours", "у" * 256, t("ru", "err_too_long", limit=255)),
        )
        for field, value, error in cases:
            state = Form()
            self.edit(field, value, state)
            self.assertEqual(self.chat.last[1], error, field)
            self.assertEqual(state.state, EditForm.value, field)
        self.assertEqual((self.salon.status, self.bot.sent), ("approved", []))
        run(my_business.on_value_not_text, self.chat.message(), self.user)
        self.assertEqual(self.chat.last[1], t("ru", "err_text"))

    def test_lost_session_and_foreign_listing(self):
        run(my_business.on_value, self.chat.message("+36 70 555 12 12"), self.user, self.state, self.bot)
        self.assertEqual(self.chat.last[1], t("ru", "err_session"))

        stranger_chat, stranger = self.person(8033)
        state = Form()
        run(state.set_state, EditForm.value)
        run(state.update_data, edit_id=self.salon.id, edit_field="phone")
        run(my_business.on_value, stranger_chat.message("+36 70 555 12 12"), stranger, state, self.bot)
        self.salon.refresh_from_db()
        self.assertEqual(stranger_chat.last[1], t("ru", "business_unavailable"))
        self.assertEqual((self.salon.phone, self.salon.status, self.bot.sent), ("+36 30 123 4567", "approved", []))


class AddFormTest(FullBotCase):
    def setUp(self):
        self.chat, self.user = self.person()
        self.state, self.bot = Form(), Telegram()

    def say(self, handler, text):
        run(handler, self.chat.message(text), self.user, self.state)
        return self.chat.last

    def press(self, handler, callback_data=None, *extra):
        args = (callback_data,) if callback_data is not None else ()
        run(handler, self.chat.press(), *args, self.user, self.state, *extra)
        return self.chat.last

    def to_step(self, step):
        """Доводит анкету до шага step правильными ответами — с того шага, на котором она сейчас."""
        if self.state.state is None:
            run(add_business.start, self.chat.message("Добавить заведение"), self.user, self.state)
        done = kb.ServedCb(code="done")
        route = (
            (AddForm.name, lambda: self.say(add_business.on_name, "Салон «Мрія»")),
            (AddForm.category, lambda: self.press(add_business.on_category, kb.CatCb(id=self.hair.id, ctx="a"))),
            (AddForm.city, lambda: self.press(add_business.on_city, kb.CityCb(id=self.budapest.id, ctx="add"))),
            (AddForm.address, lambda: self.say(add_business.on_address, "Király utca 10")),
            (AddForm.phone, lambda: self.say(add_business.on_phone, "+36 30 123 45 67")),
            (AddForm.links, lambda: self.say(add_business.on_links, "@mriya_salon\ninstagram.com/mriya.salon")),
            (AddForm.languages, lambda: self.press(add_business.on_served_language, done)),
            (AddForm.hours, lambda: self.say(add_business.on_hours, "Пн–Пт 9–18")),
            (AddForm.description, lambda: self.say(add_business.on_description, DESCRIPTION)),
            (AddForm.photos, lambda: run(add_business.on_photos_done, self.chat.press(), self.user, self.state)),
            (AddForm.consent, lambda: run(add_business.on_consent, self.chat.press(), self.user, self.state, self.bot)),
        )
        for current, answer in route:
            if self.state.state == step:
                return
            if self.state.state == current:
                answer()
        self.assertEqual(self.state.state, step)

    def photo(self, file_id, album=None):
        message = self.chat.message()
        message.photo, message.media_group_id = [SimpleNamespace(file_id=file_id)], album
        run(add_business.on_photo, message, self.user, self.state)

    def video(self, file_id, album=None):
        message = self.chat.message()
        message.video, message.media_group_id = SimpleNamespace(file_id=file_id), album
        run(add_business.on_video, message, self.user, self.state)

    def test_whole_form_creates_a_listing_for_the_moderator(self):
        self.to_step(AddForm.photos)
        self.photo("photo-1")
        self.assertEqual(self.chat.last[1], t("ru", "photo_added", count=1))
        self.to_step(AddForm.preview)
        self.assertTrue(self.state.data["consent"])
        self.assertIn(t("ru", "preview_title"), self.answers(self.chat))
        chat_id, card, markup = self.bot.sent[-1]
        self.assertEqual(chat_id, 8001)
        for part in ("Салон «Мрія»", DESCRIPTION, "Király utca 10"):
            self.assertIn(part, card)
        actions = data_of(markup)
        self.assertEqual(actions[-2:], [kb.AddCb(action="submit").pack(), kb.AddCb(action="restart").pack()])

        self.bot = Telegram()
        run(add_business.on_submit, self.chat.press(), self.user, self.state, self.bot)
        business = Business.objects.get(name="Салон «Мрія»")
        self.assertEqual((business.owner_id, business.status), (self.user.id, "pending"))
        self.assertEqual((business.city_id, business.category_id), (self.budapest.id, self.hair.id))
        self.assertEqual((business.address, business.hours), ("Király utca 10", "Пн–Пт 9–18"))
        self.assertEqual((business.telegram, business.instagram), ("mriya_salon", "mriya.salon"))
        self.assertEqual((business.description_ru, business.source_language), (DESCRIPTION, "ru"))
        self.assertEqual(business.languages, ["ru"])
        self.assertTrue(business.phone.startswith("+36"))
        self.assertEqual(
            list(BusinessPhoto.objects.filter(business=business).values_list("file_id", flat=True)), ["photo-1"]
        )
        self.assertEqual((self.state.state, self.state.data), (None, {}))
        self.assertEqual(self.chat.last[1], t("ru", "submitted"))
        self.assertEqual({chat_id for chat_id, _text, _markup in self.bot.sent}, {ADMIN_ID})  # заявка ушла админу

    def test_form_starts_with_the_language_of_the_author_selected(self):
        run(add_business.start, self.chat.message("Добавить заведение"), self.user, self.state)
        self.assertEqual(self.state.state, AddForm.name)
        self.assertEqual(self.state.data, {"languages": ["ru"], "photos": [], "videos": []})
        self.assertEqual(self.answers(self.chat), [t("ru", "add_intro"), t("ru", "ask_name")])

    def test_category_is_chosen_from_the_group_down(self):
        self.to_step(AddForm.category)
        self.assertIn(kb.CatCb(id=-self.group.id, ctx="a").pack(), data_of(self.chat.last[2]))
        what, _text, markup = self.press(add_business.on_category, kb.CatCb(id=-self.group.id, ctx="a"))
        self.assertEqual(what, "edit")
        self.assertIn(kb.CatCb(id=self.section.id, ctx="a").pack(), data_of(markup))
        self.assertEqual(self.state.state, AddForm.category)  # надраздел — ещё не выбор

        what, text, _markup = self.press(add_business.on_category, kb.CatCb(id=0, ctx="a"))
        self.assertEqual((what, text), ("edit", t("ru", "ask_category")))
        seen = len(self.chat.log)
        self.press(add_business.on_category, kb.CatCb(id=NOWHERE, ctx="a"))
        self.assertEqual((len(self.chat.log), self.state.state), (seen, AddForm.category))

        self.press(add_business.on_category, kb.CatCb(id=self.hair.id, ctx="a"))
        self.assertEqual((self.state.state, self.state.data["category_id"]), (AddForm.city, self.hair.id))
        self.assertIn(kb.CityCb(id=self.budapest.id, ctx="add").pack(), data_of(self.chat.last[2]))

    def test_listing_may_be_in_another_country_than_its_author(self):
        self.to_step(AddForm.city)
        what, text, markup = self.press_country(0)
        self.assertEqual((what, text), ("edit", t("ru", "country_prompt")))
        self.assertIn(kb.CountryCb(id=self.hungary.id, ctx="add").pack(), data_of(markup))
        what, _text, markup = self.press_country(self.hungary.id)
        self.assertEqual(what, "edit")
        self.assertIn(kb.CityCb(id=self.budapest.id, ctx="add").pack(), data_of(markup))
        self.assertEqual(TelegramUser.objects.get(pk=self.user.id).country_id, self.hungary.id)

    def press_country(self, country_id):
        run(add_business.on_country, self.chat.press(), kb.CountryCb(id=country_id, ctx="add"), self.user)
        return self.chat.last

    def test_other_city_is_typed_in_and_created_with_the_listing(self):
        other = City.objects.get(country=self.hungary, slug="other")
        self.to_step(AddForm.city)
        self.press(add_business.on_city, kb.CityCb(id=other.id, ctx="add"))
        self.assertEqual((self.state.state, self.chat.last[1]), (AddForm.city_name, t("ru", "ask_city_name")))
        self.say(add_business.on_city_name, "12345")
        self.assertEqual((self.state.state, self.chat.last[1]), (AddForm.city_name, t("ru", "err_city_name")))
        self.say(add_business.on_city_name, "  шопрон ")
        self.assertEqual((self.state.state, self.state.data["city_name"]), (AddForm.address, "Шопрон"))

        self.to_step(AddForm.preview)
        self.assertIn("Шопрон", self.bot.sent[-1][1])
        run(add_business.on_submit, self.chat.press(), self.user, self.state, self.bot)
        business = Business.objects.get(name="Салон «Мрія»")
        self.assertEqual((business.city.name_ru, business.city.country_id), ("Шопрон", self.hungary.id))
        self.assertNotEqual(business.city_id, other.id)

    def test_unknown_city_is_ignored(self):
        self.to_step(AddForm.city)
        seen = len(self.chat.log)
        self.press(add_business.on_city, kb.CityCb(id=NOWHERE, ctx="add"))
        self.assertEqual((len(self.chat.log), self.state.state), (seen, AddForm.city))

    def test_wrong_answers_are_explained_and_the_step_stays(self):
        run(add_business.start, self.chat.message(), self.user, self.state)
        self.assertEqual(self.say(add_business.on_name, "Я")[1], t("ru", "err_name"))
        self.assertEqual(self.state.state, AddForm.name)

        self.to_step(AddForm.address)
        self.assertEqual(self.say(add_business.on_address, "у" * 256)[1], t("ru", "err_too_long", limit=255))
        self.to_step(AddForm.phone)
        self.assertEqual(self.say(add_business.on_phone, "позвоните мне")[1], t("ru", "err_phone"))
        self.to_step(AddForm.links)
        self.assertEqual(self.say(add_business.on_links, "просто слова")[1], t("ru", "err_links"))
        self.assertEqual(self.state.state, AddForm.links)
        self.to_step(AddForm.hours)
        self.assertEqual(self.say(add_business.on_hours, "у" * 256)[1], t("ru", "err_too_long", limit=255))
        self.to_step(AddForm.description)
        self.assertEqual(self.say(add_business.on_description, "Коротко")[1], t("ru", "err_description", length=7))
        self.assertEqual(self.state.state, AddForm.description)

    def test_optional_steps_can_be_skipped_but_one_contact_is_required(self):
        self.to_step(AddForm.address)
        skip = kb.AddCb(action="skip")
        self.assertEqual(data_of(self.chat.last[2]), [skip.pack()])
        run(add_business.on_skip, self.chat.press(), self.user, self.state)
        self.assertEqual((self.state.state, self.chat.last[1]), (AddForm.phone, t("ru", "ask_phone")))
        run(add_business.on_skip, self.chat.press(), self.user, self.state)
        self.assertEqual((self.state.state, self.chat.last[1]), (AddForm.links, t("ru", "ask_links")))

        # ни телефона, ни ссылок: связаться с заведением было бы нельзя
        self.chat.log.clear()
        run(add_business.on_skip, self.chat.press(), self.user, self.state)
        self.assertEqual(self.answers(self.chat), [t("ru", "err_no_contacts"), t("ru", "ask_phone")])
        self.assertEqual(self.state.state, AddForm.phone)

        self.say(add_business.on_phone, "+36 30 123 45 67")
        run(add_business.on_skip, self.chat.press(), self.user, self.state)  # ссылки пропущены, телефон есть
        self.assertEqual(self.state.state, AddForm.languages)
        self.to_step(AddForm.hours)
        run(add_business.on_skip, self.chat.press(), self.user, self.state)
        self.assertEqual((self.state.state, self.chat.last[1]), (AddForm.description, t("ru", "ask_description")))
        self.assertNotIn("address", self.state.data)

    def test_served_languages_are_toggled_and_at_least_one_is_needed(self):
        self.to_step(AddForm.languages)
        self.press(add_business.on_served_language, kb.ServedCb(code="hu"))
        self.assertEqual(self.state.data["languages"], ["ru", "hu"])
        self.assertEqual(self.chat.last[0], "markup")  # галочки обновились на месте
        self.press(add_business.on_served_language, kb.ServedCb(code="ru"))
        self.press(add_business.on_served_language, kb.ServedCb(code="hu"))
        self.assertEqual(self.state.data["languages"], [])

        self.press(add_business.on_served_language, kb.ServedCb(code="done"))
        self.assertEqual(self.chat.last, ("alert", t("ru", "err_languages"), None))
        self.assertEqual(self.state.state, AddForm.languages)

        self.press(add_business.on_served_language, kb.ServedCb(code="xx"))  # кода нет — выбор не меняется
        self.assertEqual(self.state.data["languages"], [])
        self.press(add_business.on_served_language, kb.ServedCb(code="uk"))
        self.press(add_business.on_served_language, kb.ServedCb(code="done"))
        self.assertEqual((self.state.state, self.chat.last[1]), (AddForm.hours, t("ru", "ask_hours")))

    def test_photos_and_videos_are_counted_up_to_the_limit(self):
        self.to_step(AddForm.photos)
        for number in range(MAX_PHOTOS):
            self.photo(f"photo-{number}")
        self.assertEqual(self.chat.last[1], t("ru", "photo_added", count=MAX_PHOTOS))
        self.photo("one-too-many")
        self.assertEqual(self.chat.last[1], t("ru", "photo_limit"))
        seen = len(self.chat.log)
        self.photo("from-an-album", album="album-1")  # лишние фото из альбома — без десяти одинаковых ответов
        self.assertEqual(len(self.chat.log), seen)
        self.assertEqual(self.state.data["photos"], [f"photo-{number}" for number in range(MAX_PHOTOS)])

        for number in range(MAX_VIDEOS):
            self.video(f"video-{number}")
        self.assertEqual(self.chat.last[1], t("ru", "video_added", count=MAX_VIDEOS))
        self.video("one-too-many")
        self.assertEqual(self.chat.last[1], t("ru", "video_limit"))
        self.assertEqual(len(self.state.data["videos"]), MAX_VIDEOS)

    def test_consent_is_asked_with_the_privacy_policy_when_there_is_one(self):
        self.to_step(AddForm.consent)
        self.assertEqual(self.chat.last[1], t("ru", "ask_consent"))
        self.assertEqual(data_of(self.chat.last[2]), [kb.AddCb(action="agree").pack()])
        with override_settings(PRIVACY_URL=f"{SITE}/privacy/"):
            run(add_business.on_photos_done, self.chat.press(), self.user, self.state)
            self.assertEqual(self.chat.last[1], t("ru", "ask_consent") + "\n\n" + privacy_text("ru"))
            self.assertIn(f"{SITE}/privacy/", self.chat.last[1])

    def test_nothing_is_created_without_consent_or_after_a_lost_session(self):
        # бот перезапустили: шаг помнит Telegram, а данных анкеты уже нет
        for handler in (add_business.on_consent, add_business.on_submit):
            state = Form()
            run(state.set_state, AddForm.preview)
            run(handler, self.chat.press(), self.user, state, self.bot)
            self.assertEqual((self.chat.last[1], state.state), (t("ru", "err_session"), None))

        self.to_step(AddForm.preview)
        run(self.state.update_data, consent=False)
        run(add_business.on_submit, self.chat.press(), self.user, self.state, self.bot)
        self.assertEqual(self.chat.last[1], t("ru", "err_session"))
        self.assertFalse(Business.objects.exists())

    def test_start_over_from_the_preview(self):
        self.to_step(AddForm.preview)
        run(add_business.on_restart, self.chat.press(), self.user, self.state)
        self.assertEqual(self.state.state, AddForm.name)
        self.assertEqual(self.state.data, {"languages": ["ru"], "photos": [], "videos": []})
        self.assertFalse(Business.objects.exists())

    def test_wrong_kind_of_message_gets_a_hint(self):
        run(add_business.on_expect_buttons, self.chat.message("текст вместо кнопки"), self.user)
        self.assertEqual(self.chat.last[1], t("ru", "err_buttons"))
        run(add_business.on_expect_photo, self.chat.message("текст вместо фото"), self.user)
        self.assertEqual(self.chat.last[1], t("ru", "err_photo"))
        self.assertEqual(data_of(self.chat.last[2]), [kb.AddCb(action="done").pack()])
        run(add_business.on_expect_text, self.chat.message(), self.user)
        self.assertEqual(self.chat.last[1], t("ru", "err_text"))

    def test_without_admins_the_listing_is_still_created(self):
        self.to_step(AddForm.preview)
        self.bot = Telegram()
        with override_settings(TELEGRAM_ADMIN_IDS=[]), self.assertLogs("bot.sender", level="WARNING"):
            run(add_business.on_submit, self.chat.press(), self.user, self.state, self.bot)
        business = Business.objects.get()
        self.assertEqual((business.status, self.bot.sent), ("pending", []))
        self.assertEqual(self.chat.last[1], t("ru", "submitted"))
