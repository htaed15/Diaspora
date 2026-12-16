"""Все тексты бота на трёх языках. Без зависимостей от Django и aiogram.

Тексты отправляются с parse_mode=HTML: пользовательские данные экранируются в cards.py,
а здесь допустимы только теги <b>, <i>, <a>.
"""

LANG_PROMPT = "Оберіть мову\nВыберите язык\nChoose your language"

TEXTS = {
    # --- старт, язык, город, меню ---
    "lang_saved": {
        "uk": "Мову змінено: українська.",
        "ru": "Язык изменён: русский.",
        "en": "Language set: English.",
    },
    "welcome": {
        "uk": "Привіт! Це {name} — заклади й послуги поруч, де вас зрозуміють вашою мовою, "
        "від перукаря до доставки суші.\nЩо вміє бот — /help.",
        "ru": "Привет! Это {name} — заведения и услуги рядом, где вас поймут на вашем языке, "
        "от парикмахера до доставки суши.\nЧто умеет бот — /help.",
        "en": "Hi! This is {name} — places and services nearby that speak your language, "
        "from hairdressers to sushi delivery.\nWhat the bot can do: /help.",
    },
    # /help полного бота: названия кнопок подставляются из самих кнопок, чтобы подсказка не расходилась с меню
    "help_full": {
        "uk": "Що вміє бот {name}:\n"
        "• «{search}» — знайти заклад чи послугу у вашому місті;\n"
        "• «{add}» — розмістити своє оголошення, це безкоштовно;\n"
        "• «{my}» — ваші оголошення та відгуки на них;\n"
        "• «{city}» і «{language}» — змінити місто та мову.\n\n"
        "/cancel перериває анкету, /privacy — політика конфіденційності.",
        "ru": "Что умеет бот {name}:\n"
        "• «{search}» — найти заведение или услугу в вашем городе;\n"
        "• «{add}» — разместить своё объявление, это бесплатно;\n"
        "• «{my}» — ваши объявления и отзывы на них;\n"
        "• «{city}» и «{language}» — сменить город и язык.\n\n"
        "/cancel прерывает анкету, /privacy — политика конфиденциальности.",
        "en": "What the {name} bot can do:\n"
        "• “{search}” — find a place or a service in your city;\n"
        "• “{add}” — post your own listing, it is free;\n"
        "• “{my}” — your listings and their reviews;\n"
        "• “{city}” and “{language}” — change the city and the language.\n\n"
        "/cancel stops a form, /privacy shows the privacy policy.",
    },
    "cmd_help": {"uk": "Що вміє бот", "ru": "Что умеет бот", "en": "What the bot can do"},
    # Описание бота в Telegram: первое видно в пустом чате до кнопки «Старт» (до 512 знаков),
    # второе — в профиле бота и в ссылках на него (до 120). Без смайликов (решение от 26.11.2026).
    "bot_description": {
        "uk": "{name} — каталог закладів, послуг, роботи та житла для тих, хто переїхав.\n\n"
        "Бот відкриває каталог просто в Telegram, виконує вхід на сайт без пароля, повідомляє про відгуки "
        "та строки ваших оголошень і надсилає нове з розділів, на які ви підписані.",
        "ru": "{name} — каталог заведений, услуг, работы и жилья для тех, кто переехал.\n\n"
        "Бот открывает каталог прямо в Telegram, выполняет вход на сайт без пароля, сообщает об отзывах "
        "и сроках ваших объявлений и присылает новое из разделов, на которые вы подписаны.",
        "en": "{name} is a directory of places, services, jobs and housing for people who have moved abroad.\n\n"
        "The bot opens the directory right in Telegram, signs you in to the website without a password, "
        "tells you about reviews and expiry dates of your listings and sends what is new in the sections you follow.",
    },
    "bot_short_description": {
        "uk": "{name}: заклади, послуги, робота й житло поруч — вашою мовою.",
        "ru": "{name}: заведения, услуги, работа и жильё рядом — на вашем языке.",
        "en": "{name}: places, services, jobs and housing nearby, in your language.",
    },
    "country_prompt": {"uk": "Оберіть країну:", "ru": "Выберите страну:", "en": "Choose your country:"},
    "country_saved": {"uk": "Країна: {country}", "ru": "Страна: {country}", "en": "Country: {country}"},
    "btn_other_country": {"uk": "Інша країна", "ru": "Другая страна", "en": "Another country"},
    "no_countries": {
        "uk": "Каталог ще не відкрито. Зазирніть трохи пізніше!",
        "ru": "Каталог ещё не открыт. Загляните чуть позже!",
        "en": "The directory isn't open yet. Please check back soon!",
    },
    "city_prompt": {
        "uk": "Оберіть ваше місто:",
        "ru": "Выберите ваш город:",
        "en": "Choose your city:",
    },
    "city_saved": {
        "uk": "Місто: {city}",
        "ru": "Город: {city}",
        "en": "City: {city}",
    },
    "menu_hint": {
        "uk": "Оберіть дію в меню нижче або просто напишіть, що шукаєте, — наприклад, «перукар» або «суші».",
        "ru": "Выберите действие в меню ниже или просто напишите, что ищете, — например, «парикмахер» или «суши».",
        "en": "Pick an action below or just type what you are looking for, e.g. “hairdresser” or “sushi”.",
    },
    "btn_search": {"uk": "Знайти", "ru": "Найти", "en": "Search"},
    "btn_add": {"uk": "Додати заклад", "ru": "Добавить заведение", "en": "Add a business"},
    "btn_my": {"uk": "Мої заклади", "ru": "Мои заведения", "en": "My businesses"},
    "btn_city": {"uk": "Місто", "ru": "Город", "en": "City"},
    "btn_lang": {"uk": "Мова", "ru": "Язык", "en": "Language"},
    "cmd_start": {"uk": "Головне меню", "ru": "Главное меню", "en": "Main menu"},
    # --- бот-помощник сайта (BOT_MODE=auth); остальные его тексты — в конце файла ---
    "cmd_start_auth": {"uk": "Меню бота", "ru": "Меню бота", "en": "Bot menu"},
    "auth_only_short": {
        "uk": "Ця кнопка більше не працює: усе тепер на сайті.",
        "ru": "Эта кнопка больше не работает: всё теперь на сайте.",
        "en": "This button no longer works: everything is on the website now.",
    },
    "btn_open_site": {"uk": "Відкрити сайт", "ru": "Открыть сайт", "en": "Open the website"},
    "cmd_cancel": {"uk": "Скасувати поточну дію", "ru": "Отменить текущее действие", "en": "Cancel current action"},
    "cmd_privacy": {"uk": "Конфіденційність", "ru": "Конфиденциальность", "en": "Privacy"},
    "privacy_link": {
        "uk": "Політика конфіденційності: {url}",
        "ru": "Политика конфиденциальности: {url}",
        "en": "Privacy policy: {url}",
    },
    "privacy_contact": {
        "uk": "Питання щодо ваших даних, видалення картки чи акаунта: {contact}",
        "ru": "Вопросы о ваших данных, удаление карточки или аккаунта: {contact}",
        "en": "Questions about your data, or to delete a listing or your account: {contact}",
    },
    "privacy_not_ready": {
        "uk": "Політика конфіденційності скоро з'явиться тут.",
        "ru": "Политика конфиденциальности скоро появится здесь.",
        "en": "The privacy policy will be available here soon.",
    },
    "cancelled": {"uk": "Скасовано.", "ru": "Отменено.", "en": "Cancelled."},
    "need_city": {
        "uk": "Спочатку оберіть місто.",
        "ru": "Сначала выберите город.",
        "en": "Please choose your city first.",
    },
    # --- поиск ---
    "choose_category": {"uk": "Оберіть категорію:", "ru": "Выберите категорию:", "en": "Choose a category:"},
    "choose_subcategory": {
        "uk": "{category} — оберіть розділ:",
        "ru": "{category} — выберите раздел:",
        "en": "{category} — choose a section:",
    },
    "all_in_category": {"uk": "Усе в розділі", "ru": "Всё в разделе", "en": "Everything in this section"},
    "results_title": {
        "uk": "{title} · {city}\nЗнайдено: {total}",
        "ru": "{title} · {city}\nНайдено: {total}",
        "en": "{title} · {city}\nFound: {total}",
    },
    "search_title": {"uk": "Пошук «{query}»", "ru": "Поиск «{query}»", "en": "Search “{query}”"},
    "nothing_found": {
        "uk": "Нічого не знайдено. Спробуйте інше слово або оберіть категорію через «Знайти».",
        "ru": "Ничего не найдено. Попробуйте другое слово или выберите категорию через «Найти».",
        "en": "Nothing found. Try another word or browse categories with “Search”.",
    },
    "query_too_short": {
        "uk": "Напишіть щонайменше 2 літери.",
        "ru": "Напишите хотя бы 2 буквы.",
        "en": "Please type at least 2 letters.",
    },
    "btn_back": {"uk": "Назад", "ru": "Назад", "en": "Back"},
    "business_unavailable": {
        "uk": "Заклад не знайдено або його приховано.",
        "ru": "Заведение не найдено или скрыто.",
        "en": "This business was not found or is hidden.",
    },
    "label_languages": {"uk": "Мови:", "ru": "Языки:", "en": "Languages:"},
    "label_address": {"uk": "Адреса:", "ru": "Адрес:", "en": "Address:"},
    "label_phone": {"uk": "Телефон:", "ru": "Телефон:", "en": "Phone:"},
    "label_hours": {"uk": "Години роботи:", "ru": "Часы работы:", "en": "Hours:"},
    "label_photo": {"uk": "Фото:", "ru": "Фото:", "en": "Photo:"},
    "label_no_language": {"uk": "Без знання мови:", "ru": "Без знания языка:", "en": "Without the language:"},
    "label_offer": {"uk": "Пропозиція:", "ru": "Предложение:", "en": "Offer:"},
    "label_place": {"uk": "Місце:", "ru": "Место:", "en": "Place:"},
    "mark_partner": {"uk": "Партнер", "ru": "Партнёр", "en": "Partner"},
    "mark_verified": {"uk": "Перевірено", "ru": "Проверено", "en": "Verified"},
    "btn_unsub_item": {"uk": "Відписатися: {label}", "ru": "Отписаться: {label}", "en": "Unfollow: {label}"},
    "btn_telegram": {"uk": "Telegram", "ru": "Telegram", "en": "Telegram"},
    "btn_instagram": {"uk": "Instagram", "ru": "Instagram", "en": "Instagram"},
    "btn_website": {"uk": "Сайт", "ru": "Сайт", "en": "Website"},
    "btn_route": {"uk": "Маршрут", "ru": "Маршрут", "en": "Directions"},
    # --- добавление заведения ---
    "add_intro": {
        "uk": "Додамо ваш заклад у каталог — це 2–3 хвилини. Скасувати можна будь-коли командою /cancel.",
        "ru": "Добавим ваше заведение в каталог — это 2–3 минуты. Отменить можно в любой момент командой /cancel.",
        "en": "Let's add your business to the directory — it takes 2–3 minutes. Send /cancel at any time to stop.",
    },
    "ask_name": {
        "uk": "Як називається заклад або ваша послуга?",
        "ru": "Как называется заведение или ваша услуга?",
        "en": "What is the name of your business or service?",
    },
    "ask_category": {"uk": "Оберіть категорію:", "ru": "Выберите категорию:", "en": "Choose a category:"},
    "ask_city": {
        "uk": "У якому місті ви працюєте?",
        "ru": "В каком городе вы работаете?",
        "en": "Which city do you work in?",
    },
    "ask_city_name": {
        "uk": "Напишіть назву міста.",
        "ru": "Напишите название города.",
        "en": "Type the name of the city.",
    },
    "err_city_name": {
        "uk": "Назва міста — лише літери, від 2 до 60 символів. Спробуйте ще раз.",
        "ru": "Название города — только буквы, от 2 до 60 символов. Попробуйте ещё раз.",
        "en": "A city name is letters only, 2 to 60 characters. Please try again.",
    },
    "ask_address": {
        "uk": "Вкажіть адресу (вулиця, будинок). Якщо адреси немає — натисніть «Пропустити».",
        "ru": "Укажите адрес (улица, дом). Если адреса нет — нажмите «Пропустить».",
        "en": "Enter the address (street, number). No address? Tap “Skip”.",
    },
    "ask_phone": {
        "uk": "Вкажіть телефон для клієнтів, наприклад +36 30 123 4567. Або натисніть «Пропустити».",
        "ru": "Укажите телефон для клиентов, например +36 30 123 4567. Или нажмите «Пропустить».",
        "en": "Enter a phone number for customers, e.g. +36 30 123 4567. Or tap “Skip”.",
    },
    "ask_links": {
        "uk": "Надішліть посилання одним повідомленням, кожне з нового рядка: Telegram (@username), Instagram, сайт. Або натисніть «Пропустити».",
        "ru": "Отправьте ссылки одним сообщением, каждую с новой строки: Telegram (@username), Instagram, сайт. Или нажмите «Пропустить».",
        "en": "Send your links in one message, one per line: Telegram (@username), Instagram, website. Or tap “Skip”.",
    },
    "ask_languages": {
        "uk": "Якими мовами ви обслуговуєте клієнтів? Позначте потрібні й натисніть «Готово».",
        "ru": "На каких языках вы обслуживаете клиентов? Отметьте нужные и нажмите «Готово».",
        "en": "Which languages do you serve customers in? Select them and tap “Done”.",
    },
    "ask_hours": {
        "uk": "Вкажіть години роботи, наприклад «Пн–Пт 9:00–18:00, Сб 10:00–14:00». Або натисніть «Пропустити».",
        "ru": "Укажите часы работы, например «Пн–Пт 9:00–18:00, Сб 10:00–14:00». Или нажмите «Пропустить».",
        "en": "Enter your opening hours, e.g. “Mon–Fri 9:00–18:00, Sat 10:00–14:00”. Or tap “Skip”.",
    },
    "ask_description": {
        "uk": "Коротко опишіть заклад або послугу: що пропонуєте, особливості, ціни. Від 20 до 1000 символів.",
        "ru": "Коротко опишите заведение или услугу: что предлагаете, особенности, цены. От 20 до 1000 символов.",
        "en": "Briefly describe your business: what you offer, what makes it special, prices. 20 to 1000 characters.",
    },
    "ask_photos": {
        "uk": "Надішліть до 5 фото і до 2 коротких відео (до 20 МБ). Коли закінчите — натисніть «Готово». Без фото — теж «Готово».",
        "ru": "Отправьте до 5 фото и до 2 коротких видео (до 20 МБ). Когда закончите — нажмите «Готово». Без фото — тоже «Готово».",
        "en": "Send up to 5 photos and up to 2 short videos (up to 20 MB), then tap “Done”. No photos? Tap “Done” as well.",
    },
    "video_added": {
        "uk": "Відео додано ({count}/2).",
        "ru": "Видео добавлено ({count}/2).",
        "en": "Video added ({count}/2).",
    },
    "video_limit": {"uk": "Максимум 2 відео.", "ru": "Максимум 2 видео.", "en": "2 videos maximum."},
    "photo_added": {
        "uk": "Фото додано ({count}/5).",
        "ru": "Фото добавлено ({count}/5).",
        "en": "Photo added ({count}/5).",
    },
    "photo_limit": {"uk": "Максимум 5 фото.", "ru": "Максимум 5 фото.", "en": "5 photos maximum."},
    "ask_consent": {
        "uk": "Назва, контакти, опис, фото й відео будуть опубліковані в каталозі, на сайті та в наших каналах. Ви погоджуєтеся на публікацію й обробку цих даних?",
        "ru": "Название, контакты, описание, фото и видео будут опубликованы в каталоге, на сайте и в наших каналах. Вы согласны на публикацию и обработку этих данных?",
        "en": "The name, contacts, description, photos and videos will be published in the directory, on the website and in our channels. Do you agree to the publication and processing of this data?",
    },
    "preview_title": {
        "uk": "Перевірте картку перед відправкою:",
        "ru": "Проверьте карточку перед отправкой:",
        "en": "Check the listing before sending:",
    },
    "btn_skip": {"uk": "Пропустити", "ru": "Пропустить", "en": "Skip"},
    "btn_done": {"uk": "Готово", "ru": "Готово", "en": "Done"},
    "btn_agree": {"uk": "Погоджуюся", "ru": "Согласен", "en": "I agree"},
    "btn_submit": {"uk": "Надіслати на модерацію", "ru": "Отправить на модерацию", "en": "Send for review"},
    "btn_restart": {"uk": "Почати заново", "ru": "Начать заново", "en": "Start over"},
    "submitted": {
        "uk": "Дякуємо! Заявку надіслано на модерацію. Ми повідомимо вас про рішення.",
        "ru": "Спасибо! Заявка отправлена на модерацию. Мы сообщим вам о решении.",
        "en": "Thank you! Your listing has been sent for review. We will let you know the decision.",
    },
    "err_name": {
        "uk": "Назва має бути від 2 до 150 символів.",
        "ru": "Название должно быть от 2 до 150 символов.",
        "en": "The name must be 2 to 150 characters long.",
    },
    "err_too_long": {
        "uk": "Занадто довго — максимум {limit} символів.",
        "ru": "Слишком длинно — максимум {limit} символов.",
        "en": "Too long — {limit} characters maximum.",
    },
    "err_description": {
        "uk": "Опис має бути від 20 до 1000 символів. Зараз: {length}.",
        "ru": "Описание должно быть от 20 до 1000 символов. Сейчас: {length}.",
        "en": "The description must be 20 to 1000 characters long. Now: {length}.",
    },
    "err_phone": {
        "uk": "Схоже, це не номер телефону. Спробуйте ще раз або натисніть «Пропустити».",
        "ru": "Похоже, это не номер телефона. Попробуйте ещё раз или нажмите «Пропустить».",
        "en": "That doesn't look like a phone number. Try again or tap “Skip”.",
    },
    "err_links": {
        "uk": "Не вдалося розпізнати посилання. Приклад:\n@my_salon\ninstagram.com/my_salon\nhttps://mysalon.hu",
        "ru": "Не удалось распознать ссылки. Пример:\n@my_salon\ninstagram.com/my_salon\nhttps://mysalon.hu",
        "en": "Couldn't recognise the links. Example:\n@my_salon\ninstagram.com/my_salon\nhttps://mysalon.hu",
    },
    "err_no_contacts": {
        "uk": "Потрібен хоча б один контакт: телефон або посилання. Почнімо з телефону ще раз.",
        "ru": "Нужен хотя бы один контакт: телефон или ссылка. Давайте ещё раз, начиная с телефона.",
        "en": "At least one contact is needed: a phone number or a link. Let's try again, starting with the phone.",
    },
    "err_languages": {
        "uk": "Позначте хоча б одну мову.",
        "ru": "Отметьте хотя бы один язык.",
        "en": "Select at least one language.",
    },
    "err_text": {"uk": "Будь ласка, надішліть текст.", "ru": "Пожалуйста, отправьте текст.", "en": "Please send text."},
    "err_photo": {
        "uk": "Надішліть фото чи відео або натисніть «Готово».",
        "ru": "Отправьте фото или видео или нажмите «Готово».",
        "en": "Send a photo or video, or tap “Done”.",
    },
    "err_buttons": {
        "uk": "Скористайтеся кнопками вище.",
        "ru": "Воспользуйтесь кнопками выше.",
        "en": "Please use the buttons above.",
    },
    "err_session": {
        "uk": "Сесію втрачено, почніть заново.",
        "ru": "Сессия потеряна, начните заново.",
        "en": "Session expired, please start again.",
    },
    # --- значки, рейтинг и отзывы ---
    "badge_partner": {"uk": "Партнер {brand}", "ru": "Партнёр {brand}", "en": "{brand} partner"},
    "badge_verified": {"uk": "Перевірено {brand}", "ru": "Проверено {brand}", "en": "Verified by {brand}"},
    "rating_line": {
        "uk": "{stars} {avg} · відгуків: {count}",
        "ru": "{stars} {avg} · отзывов: {count}",
        "en": "{stars} {avg} · reviews: {count}",
    },
    "label_admin_review": {"uk": "Відгук {brand}:", "ru": "Отзыв {brand}:", "en": "{brand} review:"},
    "btn_review": {"uk": "Залишити відгук", "ru": "Оставить отзыв", "en": "Leave a review"},
    "btn_reviews": {"uk": "Відгуки ({count})", "ru": "Отзывы ({count})", "en": "Reviews ({count})"},
    "btn_on_site": {"uk": "На сайті", "ru": "На сайте", "en": "On the website"},
    "review_ask_stars": {
        "uk": "Оцініть «{name}» від 1 до 5:",
        "ru": "Оцените «{name}» от 1 до 5:",
        "en": "Rate “{name}” from 1 to 5:",
    },
    "review_replace_note": {
        "uk": "Ви вже оцінювали цей заклад — нова оцінка замінить попередню.",
        "ru": "Вы уже оценивали это заведение — новая оценка заменит прежнюю.",
        "en": "You have already rated this business — the new rating will replace the old one.",
    },
    "review_ask_text": {
        "uk": "Напишіть кілька слів про свій досвід (до 1000 символів) або натисніть «Пропустити».",
        "ru": "Напишите пару слов о своём опыте (до 1000 символов) или нажмите «Пропустить».",
        "en": "Write a few words about your experience (up to 1000 characters) or tap “Skip”.",
    },
    "review_thanks": {
        "uk": "Дякуємо за відгук! Він допоможе іншим обрати.",
        "ru": "Спасибо за отзыв! Он поможет другим с выбором.",
        "en": "Thank you for your review! It helps others choose.",
    },
    "review_own": {
        "uk": "Власний заклад оцінювати не можна.",
        "ru": "Своё заведение оценивать нельзя.",
        "en": "You can't review your own business.",
    },
    "reviews_title": {"uk": "Відгуки про «{name}»:", "ru": "Отзывы о «{name}»:", "en": "Reviews of “{name}”:"},
    "reviews_empty": {
        "uk": "Відгуків поки немає — станьте першим!",
        "ru": "Отзывов пока нет — станьте первым!",
        "en": "No reviews yet — be the first!",
    },
    "notify_review": {
        "uk": "Новий відгук про «{name}»: {stars}{text}",
        "ru": "Новый отзыв о «{name}»: {stars}{text}",
        "en": "New review of “{name}”: {stars}{text}",
    },
    "notify_expiring": {
        "uk": "Оголошення «{name}» показується в каталозі до {date}. "
        "Якщо воно ще актуальне, продовжте його на {days} днів у кабінеті на сайті.{link}",
        "ru": "Объявление «{name}» показывается в каталоге до {date}. "
        "Если оно ещё актуально, продлите его на {days} дней в кабинете на сайте.{link}",
        "en": "Your listing “{name}” is shown in the directory until {date}. "
        "If it is still relevant, renew it for {days} days in your account on the website.{link}",
    },
    "ad_prefix": {"uk": "Реклама", "ru": "Реклама", "en": "Ad"},
    "login_ok": {
        "uk": "Готово! Ви увійшли на сайт — поверніться в браузер.",
        "ru": "Готово! Вы вошли на сайт — вернитесь в браузер.",
        "en": "Done! You are signed in on the website — go back to your browser.",
    },
    "login_confirm": {
        "uk": "Увійти на сайт {name}?\n\nПідтверджуйте, лише якщо ви самі щойно натиснули «Увійти» на сайті. "
        "Якщо це посилання вам хтось надіслав — натисніть «Ні».",
        "ru": "Войти на сайт {name}?\n\nПодтверждайте, только если вы сами только что нажали «Войти» на сайте. "
        "Если эту ссылку вам кто-то прислал — нажмите «Нет».",
        "en": "Sign in to the {name} website?\n\nConfirm only if you have just pressed “Sign in” on the website yourself. "
        "If someone sent you this link, press “No”.",
    },
    "btn_login_yes": {"uk": "Так, це я", "ru": "Да, это я", "en": "Yes, it's me"},
    "btn_login_no": {"uk": "Ні", "ru": "Нет", "en": "No"},
    "login_cancelled": {"uk": "Вхід скасовано.", "ru": "Вход отменён.", "en": "Sign-in cancelled."},
    "login_expired": {
        "uk": "Посилання для входу застаріло. Натисніть «Увійти» на сайті ще раз.",
        "ru": "Ссылка для входа устарела. Нажмите «Войти» на сайте ещё раз.",
        "en": "This sign-in link has expired. Press “Sign in” on the website again.",
    },
    # --- мои заведения ---
    "my_empty": {
        "uk": "У вас ще немає закладів. Натисніть «Додати заклад».",
        "ru": "У вас ещё нет заведений. Нажмите «Добавить заведение».",
        "en": "You have no businesses yet. Tap “Add a business”.",
    },
    "my_title": {"uk": "Ваші заклади:", "ru": "Ваши заведения:", "en": "Your businesses:"},
    "status_pending": {"uk": "на модерації", "ru": "на модерации", "en": "under review"},
    "status_approved": {"uk": "опубліковано", "ru": "опубликовано", "en": "published"},
    "status_rejected": {"uk": "відхилено", "ru": "отклонено", "en": "rejected"},
    "status_hidden": {"uk": "приховано", "ru": "скрыто", "en": "hidden"},
    "status_closed": {"uk": "закрито", "ru": "закрыто", "en": "closed"},
    "status_line": {"uk": "Статус: {status}", "ru": "Статус: {status}", "en": "Status: {status}"},
    "btn_edit": {"uk": "Редагувати", "ru": "Редактировать", "en": "Edit"},
    "btn_hide": {"uk": "Приховати", "ru": "Скрыть", "en": "Hide"},
    "btn_show": {"uk": "Показати знову", "ru": "Показать снова", "en": "Show again"},
    "choose_field": {"uk": "Що змінити?", "ru": "Что изменить?", "en": "What do you want to change?"},
    "field_name": {"uk": "Назва", "ru": "Название", "en": "Name"},
    "field_address": {"uk": "Адреса", "ru": "Адрес", "en": "Address"},
    "field_phone": {"uk": "Телефон", "ru": "Телефон", "en": "Phone"},
    "field_links": {"uk": "Посилання", "ru": "Ссылки", "en": "Links"},
    "field_hours": {"uk": "Години роботи", "ru": "Часы работы", "en": "Opening hours"},
    "field_description": {"uk": "Опис", "ru": "Описание", "en": "Description"},
    "ask_new_value": {
        "uk": "Надішліть нове значення для поля «{field}».",
        "ru": "Отправьте новое значение для поля «{field}».",
        "en": "Send the new value for “{field}”.",
    },
    "edited": {
        "uk": "Зміни збережено й надіслано на повторну модерацію.",
        "ru": "Изменения сохранены и отправлены на повторную модерацию.",
        "en": "Changes saved and sent for review again.",
    },
    "hidden_ok": {
        "uk": "Заклад приховано з каталогу.",
        "ru": "Заведение скрыто из каталога.",
        "en": "The business is hidden from the directory.",
    },
    "shown_ok": {
        "uk": "Заклад знову видно в каталозі.",
        "ru": "Заведение снова видно в каталоге.",
        "en": "The business is visible again.",
    },
    "shown_pending": {
        "uk": "Заклад надіслано на модерацію.",
        "ru": "Заведение отправлено на модерацию.",
        "en": "The business has been sent for review.",
    },
    # --- уведомления владельцу ---
    "notify_approved": {
        "uk": "«{name}» опубліковано в каталозі!{link}",
        "ru": "«{name}» опубликовано в каталоге!{link}",
        "en": "“{name}” is now published in the directory!{link}",
    },
    "notify_rejected": {
        "uk": "Заявку «{name}» відхилено.{reason}\n{where}",
        "ru": "Заявка «{name}» отклонена.{reason}\n{where}",
        "en": "Your listing “{name}” was rejected.{reason}\n{where}",
    },
    "fix_in_bot": {
        "uk": "Виправити її можна в «Мої заклади».",
        "ru": "Исправить её можно в «Мои заведения».",
        "en": "You can fix it in “My businesses”.",
    },
    "fix_on_site": {
        "uk": "Виправити її можна в кабінеті на сайті: {url}",
        "ru": "Исправить её можно в кабинете на сайте: {url}",
        "en": "You can fix it in your account on the website: {url}",
    },
    "reason": {"uk": "\nПричина: {reason}", "ru": "\nПричина: {reason}", "en": "\nReason: {reason}"},
    "owner_report": {
        "uk": "Звіт за {days} днів: картку «{name}» переглянули {views} раз. Усього переглядів: {total}.",
        "ru": "Отчёт за {days} дней: карточку «{name}» посмотрели {views} раз. Всего просмотров: {total}.",
        "en": "{days}-day report: “{name}” was viewed {views} times. Total views: {total}.",
    },
    "owner_report_upsell": {
        "uk": "Хочете більше клієнтів? Ми можемо перевірити ваш сервіс і поставити знак «Перевірено» або зробити вас партнером — завжди вгорі списку й виділено кольором. Напишіть нам: {contact}",
        "ru": "Хотите больше клиентов? Мы можем проверить ваш сервис и поставить знак «Проверено» или сделать вас партнёром — всегда вверху списка и с выделением. Напишите нам: {contact}",
        "en": "Want more customers? We can check your service and give you the “Verified” badge, or make you a partner — always at the top of the list and highlighted. Message us: {contact}",
    },
    # --- модерация (для админов) ---
    "mod_new": {"uk": "Нова заявка #{id}", "ru": "Новая заявка #{id}", "en": "New listing #{id}"},
    "mod_edited": {"uk": "Заявку #{id} змінено", "ru": "Заявка #{id} изменена", "en": "Listing #{id} edited"},
    # проверка до публикации выключена (PREMODERATION=0): объявление уже на сайте, карточка — для сведения
    "mod_new_live": {
        "uk": "Нове оголошення #{id} — уже на сайті",
        "ru": "Новое объявление #{id} — уже на сайте",
        "en": "New listing #{id} — already live",
    },
    "mod_edited_live": {
        "uk": "Оголошення #{id} змінено — уже на сайті",
        "ru": "Объявление #{id} изменено — уже на сайте",
        "en": "Listing #{id} edited — already live",
    },
    "mod_keep": {"uk": "Залишити", "ru": "Оставить", "en": "Keep"},
    "mod_take_down": {"uk": "Зняти із сайту", "ru": "Снять с сайта", "en": "Take down"},
    "mod_kept": {
        "uk": "Залишено на сайті ({admin})",
        "ru": "Оставлено на сайте ({admin})",
        "en": "Kept on the site ({admin})",
    },
    "mod_from": {"uk": "Від: {owner}", "ru": "От: {owner}", "en": "From: {owner}"},
    "mod_approve": {"uk": "Схвалити", "ru": "Одобрить", "en": "Approve"},
    "mod_reject": {"uk": "Відхилити", "ru": "Отклонить", "en": "Reject"},
    "mod_approved": {"uk": "Схвалено ({admin})", "ru": "Одобрено ({admin})", "en": "Approved ({admin})"},
    "mod_rejected": {"uk": "Відхилено ({admin})", "ru": "Отклонено ({admin})", "en": "Rejected ({admin})"},
    "mod_already": {
        "uk": "Цю заявку вже розглянуто.",
        "ru": "Эта заявка уже рассмотрена.",
        "en": "This listing has already been reviewed.",
    },
    "mod_not_admin": {"uk": "Лише для адмінів.", "ru": "Только для админов.", "en": "Admins only."},
    # --- посты в каналы ---
    "post_new_business": {
        "uk": "<b>Новий заклад у каталозі</b>\n\n{card}\n\nБільше закладів: {bot_link}",
        "ru": "<b>Новое заведение в каталоге</b>\n\n{card}\n\nБольше заведений: {bot_link}",
        "en": "<b>New in the directory</b>\n\n{card}\n\nMore businesses: {bot_link}",
    },
    "digest_title": {
        "uk": "<b>Нові заклади за тиждень</b>",
        "ru": "<b>Новые заведения за неделю</b>",
        "en": "<b>New this week</b>",
    },
    "digest_footer": {
        "uk": "Усі заклади — у боті: {bot_link}",
        "ru": "Все заведения — в боте: {bot_link}",
        "en": "All businesses are in the bot: {bot_link}",
    },
    # === бот-помощник сайта (BOT_MODE=auth): меню, объявления владельца, подписки, напоминания, оценки ===
    # /start: две-три строки и кнопки; подробности — по /help
    "companion_start": {
        "uk": "Це бот каталогу {name}: заклади, послуги, робота й житло поруч — вашою мовою.\n"
        "Тут вхід на сайт без пароля та сповіщення про ваші оголошення й підписки.\n"
        "Що вміє бот — /help.",
        "ru": "Это бот каталога {name}: заведения, услуги, работа и жильё рядом — на вашем языке.\n"
        "Здесь вход на сайт без пароля и уведомления о ваших объявлениях и подписках.\n"
        "Что умеет бот — /help.",
        "en": "This is the bot of the {name} directory: places, services, jobs and housing nearby, in your language.\n"
        "It signs you in to the website without a password and notifies you about your listings and subscriptions.\n"
        "What the bot can do: /help.",
    },
    "companion_help": {
        "uk": "Це бот сайту {name}.\n\nЩо він робить:\n"
        "• допомагає додати оголошення: кнопка «Додати оголошення» відкриє анкету просто в Telegram, без пароля;\n"
        "• підтверджує вхід на сайт;\n"
        "• повідомляє про ваші оголошення: опубліковано, відхилено, закінчується строк, новий відгук;\n"
        "• надсилає нові оголошення з розділів, на які ви підписані;\n"
        "• нагадує про події за день до початку.\n\n"
        "Команди: /my — мої оголошення, /subs — підписки, /lang — мова, /privacy — конфіденційність.\n\n"
        "Каталог і оголошення — на сайті.",
        "ru": "Это бот сайта {name}.\n\nЧто он делает:\n"
        "• помогает добавить объявление: кнопка «Добавить объявление» откроет анкету прямо в Telegram, без пароля;\n"
        "• подтверждает вход на сайт;\n"
        "• сообщает о ваших объявлениях: опубликовано, отклонено, кончается срок, новый отзыв;\n"
        "• присылает новые объявления из разделов, на которые вы подписаны;\n"
        "• напоминает о событиях за день до начала.\n\n"
        "Команды: /my — мои объявления, /subs — подписки, /lang — язык, /privacy — конфиденциальность.\n\n"
        "Каталог и объявления — на сайте.",
        "en": "This is the {name} website bot.\n\nWhat it does:\n"
        "• helps you add a listing: the “Add a listing” button opens the form right in Telegram, no password needed;\n"
        "• confirms your sign-in to the website;\n"
        "• tells you about your listings: published, rejected, about to expire, new review;\n"
        "• sends new listings from the sections you follow;\n"
        "• reminds you about events a day before they start.\n\n"
        "Commands: /my — my listings, /subs — subscriptions, /lang — language, /privacy — privacy.\n\n"
        "The directory and listings are on the website.",
    },
    "companion_add": {
        "uk": "Розміщення в {name} безкоштовне. Натисніть кнопку нижче — анкета відкриється просто в Telegram, "
        "вхід уже виконано, пароль не потрібен.\n\nПісля публікації я повідомлятиму про нові відгуки, "
        "а для вакансій і житла — нагадаю, коли закінчується строк.",
        "ru": "Размещение в {name} бесплатное. Нажмите кнопку ниже — анкета откроется прямо в Telegram, "
        "вход уже выполнен, пароль не нужен.\n\nПосле публикации я буду сообщать о новых отзывах, "
        "а для вакансий и жилья — напомню, когда кончается срок.",
        "en": "Listing on {name} is free. Press the button below and the form opens right in Telegram — "
        "you are already signed in, no password needed.\n\nOnce it is published I will tell you about new reviews "
        "and, for jobs and housing, remind you when the listing is about to expire.",
    },
    "companion_hint": {
        "uk": "Я не веду листування — лише сповіщення та вхід на сайт. Ось що можна зробити:",
        "ru": "Я не веду переписку — только уведомления и вход на сайт. Вот что можно сделать:",
        "en": "I don't chat — I only send notifications and sign you in. Here is what you can do:",
    },
    "btn_catalog": {"uk": "Відкрити каталог", "ru": "Открыть каталог", "en": "Open the directory"},
    "btn_my_listings": {"uk": "Мої оголошення", "ru": "Мои объявления", "en": "My listings"},
    "btn_my_subs": {"uk": "Мої підписки", "ru": "Мои подписки", "en": "My subscriptions"},
    "btn_language": {"uk": "Мова", "ru": "Язык", "en": "Language"},
    "menu_button": {"uk": "Каталог", "ru": "Каталог", "en": "Directory"},
    "cmd_my": {"uk": "Мої оголошення", "ru": "Мои объявления", "en": "My listings"},
    "cmd_subs": {"uk": "Мої підписки", "ru": "Мои подписки", "en": "My subscriptions"},
    "cmd_lang": {"uk": "Мова", "ru": "Язык", "en": "Language"},
    # --- мои объявления ---
    "my_none": {
        "uk": "У вас поки немає оголошень. Додати можна на сайті.",
        "ru": "У вас пока нет объявлений. Добавить можно на сайте.",
        "en": "You have no listings yet. You can add one on the website.",
    },
    "my_list_title": {
        "uk": "Ваші оголошення. Натисніть, щоб відкрити:",
        "ru": "Ваши объявления. Нажмите, чтобы открыть:",
        "en": "Your listings. Tap one to open it:",
    },
    "status_expired": {"uk": "строк показу минув", "ru": "срок показа истёк", "en": "expired"},
    "my_expires": {"uk": "Показується до {date}", "ru": "Показывается до {date}", "en": "Shown until {date}"},
    "my_expired": {
        "uk": "Строк показу закінчився {date}. Продовжте, щоб оголошення повернулося в каталог.",
        "ru": "Срок показа закончился {date}. Продлите, чтобы объявление вернулось в каталог.",
        "en": "It expired on {date}. Renew it to bring the listing back to the directory.",
    },
    "my_views": {"uk": "Переглядів: {views}", "ru": "Просмотров: {views}", "en": "Views: {views}"},
    "my_reason": {
        "uk": "Причина відмови: {reason}",
        "ru": "Причина отказа: {reason}",
        "en": "Rejection reason: {reason}",
    },
    "btn_renew": {"uk": "Продовжити на {days} днів", "ru": "Продлить на {days} дней", "en": "Renew for {days} days"},
    "btn_view_site": {"uk": "Відкрити на сайті", "ru": "Открыть на сайте", "en": "Open on the website"},
    "btn_edit_site": {"uk": "Змінити на сайті", "ru": "Изменить на сайте", "en": "Edit on the website"},
    "btn_back_list": {"uk": "До списку", "ru": "К списку", "en": "Back to the list"},
    "btn_add_site": {"uk": "Додати оголошення", "ru": "Добавить объявление", "en": "Add a listing"},
    "renewed_ok": {
        "uk": "Оголошення «{name}» продовжено до {date}.",
        "ru": "Объявление «{name}» продлено до {date}.",
        "en": "“{name}” is renewed until {date}.",
    },
    "renew_unavailable": {
        "uk": "Продовжити не вдалося: оголошення не опубліковане або в нього немає строку показу.",
        "ru": "Продлить не получилось: объявление не опубликовано или у него нет срока показа.",
        "en": "Could not renew: the listing is not published or has no expiry date.",
    },
    "listing_hidden": {
        "uk": "Оголошення приховано з каталогу.",
        "ru": "Объявление скрыто из каталога.",
        "en": "The listing is hidden from the directory.",
    },
    "listing_shown": {
        "uk": "Оголошення знову в каталозі.",
        "ru": "Объявление снова в каталоге.",
        "en": "The listing is back in the directory.",
    },
    "listing_gone": {"uk": "Оголошення не знайдено.", "ru": "Объявление не найдено.", "en": "Listing not found."},
    "notify_expiring_btn": {
        "uk": "Оголошення «{name}» показується в каталозі до {date}. "
        "Якщо воно ще актуальне, продовжте його на {days} днів — кнопкою нижче.",
        "ru": "Объявление «{name}» показывается в каталоге до {date}. "
        "Если оно ещё актуально, продлите его на {days} дней — кнопкой ниже.",
        "en": "Your listing “{name}” is shown in the directory until {date}. "
        "If it is still relevant, renew it for {days} days with the button below.",
    },
    # --- отклонение с причиной (кнопки — для админа, фразы reject_* — для владельца) ---
    "mod_pick_reason": {
        "uk": "Оберіть причину відмови",
        "ru": "Выберите причину отказа",
        "en": "Choose a rejection reason",
    },
    "mod_r_contacts": {"uk": "Немає контактів", "ru": "Нет контактов", "en": "No contacts"},
    "mod_r_details": {"uk": "Мало інформації", "ru": "Мало информации", "en": "Too little detail"},
    "mod_r_duplicate": {"uk": "Дубль", "ru": "Дубль", "en": "Duplicate"},
    "mod_r_category": {"uk": "Не той розділ", "ru": "Не тот раздел", "en": "Wrong section"},
    "mod_r_rules": {"uk": "Не за правилами", "ru": "Не по правилам", "en": "Against the rules"},
    "mod_r_custom": {"uk": "Своя причина", "ru": "Своя причина", "en": "Custom reason"},
    "mod_r_none": {"uk": "Без причини", "ru": "Без причины", "en": "No reason"},
    "mod_ask_reason": {
        "uk": "Напишіть причину відмови для заявки #{id} одним повідомленням — власник отримає її як є.",
        "ru": "Напишите причину отказа для заявки #{id} одним сообщением — владелец получит её как есть.",
        "en": "Send the rejection reason for listing #{id} in one message — the owner will get it as is.",
    },
    "reject_contacts": {
        "uk": "Немає контактів або вони не працюють. Додайте телефон, Telegram чи Instagram.",
        "ru": "Нет контактов или они не работают. Добавьте телефон, Telegram или Instagram.",
        "en": "Contacts are missing or do not work. Add a phone number, Telegram or Instagram.",
    },
    "reject_details": {
        "uk": "Замало інформації. Опишіть докладніше, що ви пропонуєте, ціни та умови.",
        "ru": "Мало информации. Опишите подробнее, что вы предлагаете, цены и условия.",
        "en": "Too little information. Describe what you offer, prices and terms in more detail.",
    },
    "reject_duplicate": {
        "uk": "Таке оголошення вже є в каталозі.",
        "ru": "Такое объявление уже есть в каталоге.",
        "en": "This listing is already in the directory.",
    },
    "reject_category": {
        "uk": "Обрано не той розділ. Виберіть відповідний і надішліть ще раз.",
        "ru": "Выбран не тот раздел. Выберите подходящий и отправьте ещё раз.",
        "en": "The wrong section is chosen. Pick the right one and submit again.",
    },
    "reject_rules": {
        "uk": "Оголошення не відповідає правилам майданчика.",
        "ru": "Объявление не подходит под правила площадки.",
        "en": "The listing does not follow the platform rules.",
    },
    # --- подписки на новое ---
    "sub_ok": {
        "uk": "Підписку оформлено: {label}.\nЩойно в цьому розділі з'явиться нове оголошення, я надішлю його сюди.",
        "ru": "Подписка оформлена: {label}.\nКак только в этом разделе появится новое объявление, я пришлю его сюда.",
        "en": "You are subscribed: {label}.\nAs soon as a new listing appears in this section, I will send it here.",
    },
    "sub_exists": {
        "uk": "Ви вже підписані: {label}.",
        "ru": "Вы уже подписаны: {label}.",
        "en": "You are already subscribed: {label}.",
    },
    "sub_limit": {
        "uk": "Забагато підписок (не більше {limit}). Скасуйте зайві в «Мої підписки».",
        "ru": "Слишком много подписок (не больше {limit}). Отмените лишние в «Мои подписки».",
        "en": "Too many subscriptions ({limit} at most). Remove some in “My subscriptions”.",
    },
    "sub_unknown": {
        "uk": "Такого розділу вже немає. Оберіть розділ на сайті й натисніть «Підписатися» ще раз.",
        "ru": "Такого раздела больше нет. Выберите раздел на сайте и нажмите «Подписаться» ещё раз.",
        "en": "This section no longer exists. Pick a section on the website and press “Subscribe” again.",
    },
    "subs_title": {
        "uk": "Ваші підписки. Натисніть на підписку, щоб скасувати її:",
        "ru": "Ваши подписки. Нажмите на подписку, чтобы отменить её:",
        "en": "Your subscriptions. Tap one to cancel it:",
    },
    "subs_empty": {
        "uk": "У вас поки немає підписок. Підпишіться на розділ — і нові оголошення з нього приходитимуть сюди.",
        "ru": "У вас пока нет подписок. Подпишитесь на раздел — и новые объявления из него будут приходить сюда.",
        "en": "You have no subscriptions yet. Follow a section and its new listings will arrive here.",
    },
    "btn_sub_add": {"uk": "Підписатися на розділ", "ru": "Подписаться на раздел", "en": "Follow a section"},
    "sub_pick_group": {
        "uk": "На який розділ підписатися?",
        "ru": "На какой раздел подписаться?",
        "en": "Which section do you want to follow?",
    },
    "sub_pick_city": {
        "uk": "«{group}»: у якому місті?",
        "ru": "«{group}»: в каком городе?",
        "en": "“{group}”: in which city?",
    },
    "btn_all_cities": {"uk": "{country}: усі міста", "ru": "{country}: все города", "en": "{country}: all cities"},
    "sub_removed": {
        "uk": "Підписку скасовано: {label}.",
        "ru": "Подписка отменена: {label}.",
        "en": "Subscription cancelled: {label}.",
    },
    "sub_not_found": {
        "uk": "Цієї підписки вже немає.",
        "ru": "Этой подписки уже нет.",
        "en": "This subscription no longer exists.",
    },
    "sub_new_item": {"uk": "Нове в розділі «{label}»", "ru": "Новое в разделе «{label}»", "en": "New in “{label}”"},
    "btn_unsubscribe": {"uk": "Відписатися", "ru": "Отписаться", "en": "Unsubscribe"},
    "btn_open_listing": {"uk": "Відкрити оголошення", "ru": "Открыть объявление", "en": "Open the listing"},
    # --- напоминание о событии ---
    "rem_ok": {
        "uk": "Нагадаю за день до початку: «{name}», {when}.",
        "ru": "Напомню за день до начала: «{name}», {when}.",
        "en": "I will remind you a day before: “{name}”, {when}.",
    },
    "rem_exists": {
        "uk": "Нагадування вже стоїть: «{name}», {when}.",
        "ru": "Напоминание уже стоит: «{name}», {when}.",
        "en": "The reminder is already set: “{name}”, {when}.",
    },
    "rem_soon": {
        "uk": "«{name}» почнеться вже скоро — {when}. Нагадувати пізно, просто не пропустіть.",
        "ru": "«{name}» начнётся уже скоро — {when}. Напоминать поздно, просто не пропустите.",
        "en": "“{name}” starts soon — {when}. It is too late for a reminder, just don't miss it.",
    },
    "rem_past": {"uk": "«{name}» вже минуло.", "ru": "«{name}» уже прошло.", "en": "“{name}” is already over."},
    "rem_nodate": {
        "uk": "У події «{name}» немає точної дати, тому нагадати не зможу.",
        "ru": "У события «{name}» нет точной даты, поэтому напомнить не смогу.",
        "en": "“{name}” has no exact date, so I cannot remind you.",
    },
    "rem_none": {
        "uk": "Подію не знайдено: можливо, її вже зняли з публікації.",
        "ru": "Событие не найдено: возможно, его уже сняли с публикации.",
        "en": "Event not found: it may have been unpublished.",
    },
    "rem_notice": {
        "uk": "Нагадування: «{name}» — {when}.{place}",
        "ru": "Напоминание: «{name}» — {when}.{place}",
        "en": "Reminder: “{name}” — {when}.{place}",
    },
    # --- оценка после обращения ---
    "rate_ask": {
        "uk": "Тиждень тому ви дивилися контакти «{name}» ({category}). Якщо зверталися — як усе пройшло? "
        "Оцінка допоможе іншим.",
        "ru": "Неделю назад вы смотрели контакты «{name}» ({category}). Если обращались — как всё прошло? "
        "Оценка поможет другим.",
        "en": "A week ago you looked at the contacts of “{name}” ({category}). If you got in touch, how did it go? "
        "Your rating helps others.",
    },
    "btn_rate_skip": {"uk": "Я не звертався(лась)", "ru": "Я не обращался(ась)", "en": "I didn't contact them"},
    "rate_saved": {
        "uk": "Дякую! Оцінку {stars} для «{name}» збережено.\nХочете додати кілька слів? Напишіть їх наступним повідомленням.",
        "ru": "Спасибо! Оценка {stars} для «{name}» сохранена.\nХотите добавить пару слов? Напишите их следующим сообщением.",
        "en": "Thank you! Your {stars} rating for “{name}” is saved.\nWant to add a few words? Send them as your next message.",
    },
    "btn_rate_no_text": {"uk": "Без коментаря", "ru": "Без комментария", "en": "No comment"},
    "rate_text_saved": {
        "uk": "Дякую, відгук доповнено!",
        "ru": "Спасибо, отзыв дополнен!",
        "en": "Thanks, your review is updated!",
    },
    "rate_done": {"uk": "Готово, дякую!", "ru": "Готово, спасибо!", "en": "Done, thank you!"},
    "rate_skipped": {
        "uk": "Зрозуміло, дякую за відповідь.",
        "ru": "Понятно, спасибо за ответ.",
        "en": "Got it, thanks for letting me know.",
    },
    "rate_failed": {
        "uk": "Не вдалося зберегти оцінку: оголошення вже зняли або воно ваше.",
        "ru": "Не получилось сохранить оценку: объявление уже сняли или оно ваше.",
        "en": "Could not save the rating: the listing is gone or it is yours.",
    },
    # --- поиск из любого чата ---
    "btn_open_bot": {"uk": "Відкрити бота {name}", "ru": "Открыть бота {name}", "en": "Open the {name} bot"},
    "inline_empty_title": {"uk": "Нічого не знайдено", "ru": "Ничего не найдено", "en": "Nothing found"},
    # --- админу: сводка, жалобы, заявки на продвижение ---
    "stats_title": {"uk": "Зведення за {days} днів", "ru": "Сводка за {days} дней", "en": "{days}-day summary"},
    "stats_body": {
        "uk": "Нових оголошень: {new_listings} (опубліковано: {published}, чекають модерації: {pending})\n"
        "Усього в каталозі: {total}\nВідгуків: {reviews}\nВходів на сайт: {logins}\nНових користувачів: {new_users}\n"
        "Підписок на розділи: {subscriptions}\nСкарг: {complaints} (не розглянуто: {complaints_open})\n"
        "Заявок на просування: {promo}",
        "ru": "Новых объявлений: {new_listings} (опубликовано: {published}, ждут модерации: {pending})\n"
        "Всего в каталоге: {total}\nОтзывов: {reviews}\nВходов на сайт: {logins}\nНовых пользователей: {new_users}\n"
        "Подписок на разделы: {subscriptions}\nЖалоб: {complaints} (не разобрано: {complaints_open})\n"
        "Заявок на продвижение: {promo}",
        "en": "New listings: {new_listings} (published: {published}, awaiting review: {pending})\n"
        "In the directory: {total}\nReviews: {reviews}\nWebsite sign-ins: {logins}\nNew users: {new_users}\n"
        "Section subscriptions: {subscriptions}\nComplaints: {complaints} (open: {complaints_open})\n"
        "Promotion requests: {promo}",
    },
    "stats_popular": {"uk": "Найчастіше переглядали:", "ru": "Самые просматриваемые:", "en": "Most viewed:"},
    "stats_no_views": {
        "uk": "Переглядів за цей час ще не було.",
        "ru": "Просмотров за это время пока не было.",
        "en": "No views in this period yet.",
    },
    "cmp_new": {
        "uk": "Скарга #{id} на оголошення «{name}»",
        "ru": "Жалоба #{id} на объявление «{name}»",
        "en": "Complaint #{id} about the listing “{name}”",
    },
    "cmp_new_review": {
        "uk": "Скарга #{id} на відгук до «{name}»",
        "ru": "Жалоба #{id} на отзыв к «{name}»",
        "en": "Complaint #{id} about a review of “{name}”",
    },
    "cmp_review_quote": {
        "uk": "Відгук {stars} від {author}: «{text}»",
        "ru": "Отзыв {stars} от {author}: «{text}»",
        "en": "Review {stars} by {author}: “{text}”",
    },
    "cmp_reason": {"uk": "Причина: {reason}", "ru": "Причина: {reason}", "en": "Reason: {reason}"},
    "cmp_spam": {"uk": "спам або обман", "ru": "спам или обман", "en": "spam or scam"},
    "cmp_wrong": {"uk": "неправильні дані", "ru": "неверные данные", "en": "wrong information"},
    "cmp_closed": {
        "uk": "не працює або неактуально",
        "ru": "не работает или неактуально",
        "en": "closed or out of date",
    },
    "cmp_offensive": {"uk": "образи", "ru": "оскорбления", "en": "offensive content"},
    "cmp_other": {"uk": "інше", "ru": "другое", "en": "other"},
    "btn_cmp_hide": {"uk": "Приховати", "ru": "Скрыть", "en": "Hide"},
    "btn_cmp_keep": {"uk": "Залишити", "ru": "Оставить", "en": "Keep"},
    "cmp_hidden": {"uk": "Приховано ({admin})", "ru": "Скрыто ({admin})", "en": "Hidden ({admin})"},
    "cmp_kept": {"uk": "Залишено ({admin})", "ru": "Оставлено ({admin})", "en": "Kept ({admin})"},
    "cmp_already": {
        "uk": "Цю скаргу вже розглянуто.",
        "ru": "Эту жалобу уже рассмотрели.",
        "en": "This complaint has already been handled.",
    },
    "hidden_by_complaint": {
        "uk": "Приховано за скаргою: {reason}. Виправте оголошення й надішліть його знову.",
        "ru": "Скрыто по жалобе: {reason}. Исправьте объявление и отправьте его снова.",
        "en": "Hidden after a complaint: {reason}. Fix the listing and submit it again.",
    },
    "promo_new": {
        "uk": "Заявка на просування #{id}: {kind}\nОголошення: «{name}», {city}\nВід: {user}",
        "ru": "Заявка на продвижение #{id}: {kind}\nОбъявление: «{name}», {city}\nОт: {user}",
        "en": "Promotion request #{id}: {kind}\nListing: “{name}”, {city}\nFrom: {user}",
    },
    "promo_verified": {"uk": "знак «Перевірено»", "ru": "знак «Проверено»", "en": "the “Verified” badge"},
    "promo_partner": {"uk": "партнерство", "ru": "партнёрство", "en": "partnership"},
    "promo_ad": {"uk": "реклама", "ru": "реклама", "en": "advertising"},
    "btn_write_owner": {"uk": "Написати власнику", "ru": "Написать владельцу", "en": "Message the owner"},
    "partner_ending_owner": {
        "uk": "Партнерство «{name}» діє до {date}. Щоб продовжити його, напишіть нам{contact}.",
        "ru": "Партнёрство «{name}» действует до {date}. Чтобы продлить его, напишите нам{contact}.",
        "en": "The partnership for “{name}” runs until {date}. To extend it, message us{contact}.",
    },
    "verified_ending_owner": {
        "uk": "Знак «Перевірено» для «{name}» діє до {date}. Щоб зберегти його, можна пройти повторну перевірку — напишіть нам{contact}.",
        "ru": "Знак «Проверено» для «{name}» действует до {date}. Чтобы сохранить его, можно пройти повторную проверку — напишите нам{contact}.",
        "en": "The “Verified” badge for “{name}” is valid until {date}. To keep it, you can book a repeat check — message us{contact}.",
    },
    "verified_ending_admin": {
        "uk": "Знак «Перевірено» #{id} «{name}» — рік мине {date}. Власник: {owner}. Повторна перевірка або зняти знак в адмінці.",
        "ru": "Знак «Проверено» #{id} «{name}» — год исполнится {date}. Владелец: {owner}. Повторная проверка или снять знак в админке.",
        "en": "“Verified” badge #{id} “{name}” turns one year old on {date}. Owner: {owner}. Re-check it or remove the badge in the admin.",
    },
    "notify_reply": {
        "uk": "Власник «{name}» відповів на ваш відгук:\n«{reply}»",
        "ru": "Владелец «{name}» ответил на ваш отзыв:\n«{reply}»",
        "en": "The owner of “{name}” replied to your review:\n“{reply}”",
    },
    "partner_ending_admin": {
        "uk": "Партнерство #{id} «{name}» закінчується {date}. Власник: {owner}.",
        "ru": "Партнёрство #{id} «{name}» заканчивается {date}. Владелец: {owner}.",
        "en": "Partnership #{id} “{name}” ends on {date}. Owner: {owner}.",
    },
}


def t(lang, key, **kwargs):
    """Текст по ключу на нужном языке (запасной — украинский)."""
    variants = TEXTS[key]
    text = variants.get(lang) or variants["uk"]
    return text.format(**kwargs) if kwargs else text


def variants(key):
    """Все языковые варианты текста — для кнопок меню, которые нужно узнать на любом языке."""
    return frozenset(TEXTS[key].values())
