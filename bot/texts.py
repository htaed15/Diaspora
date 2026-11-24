"""Все тексты бота на трёх языках. Без зависимостей от Django и aiogram.

Тексты отправляются с parse_mode=HTML: пользовательские данные экранируются в cards.py,
а здесь допустимы только теги <b>, <i>, <a>.
"""

LANG_PROMPT = "🇺🇦 Оберіть мову\n🌍 Выберите язык\n🇬🇧 Choose your language"

TEXTS = {
    # --- старт, язык, город, меню ---
    "lang_saved": {
        "uk": "Мову змінено: українська.",
        "ru": "Язык изменён: русский.",
        "en": "Language set: English.",
    },
    "welcome": {
        "uk": "Привіт! Це {name} — тут можна знайти заклади й послуги поруч, де вас зрозуміють вашою мовою, від перукаря до доставки суші.",
        "ru": "Привет! Это {name} — здесь можно найти заведения и услуги рядом, где вас поймут на вашем языке, от парикмахера до доставки суши.",
        "en": "Hi! This is {name} — find places and services nearby that speak your language, from hairdressers to sushi delivery.",
    },
    "country_prompt": {"uk": "Оберіть країну:", "ru": "Выберите страну:", "en": "Choose your country:"},
    "country_saved": {"uk": "Країна: {country}", "ru": "Страна: {country}", "en": "Country: {country}"},
    "btn_other_country": {"uk": "🌍 Інша країна", "ru": "🌍 Другая страна", "en": "🌍 Another country"},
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
    "btn_search": {"uk": "🔍 Знайти", "ru": "🔍 Найти", "en": "🔍 Search"},
    "btn_add": {"uk": "➕ Додати заклад", "ru": "➕ Добавить заведение", "en": "➕ Add a business"},
    "btn_my": {"uk": "📋 Мої заклади", "ru": "📋 Мои заведения", "en": "📋 My businesses"},
    "btn_city": {"uk": "🏙 Місто", "ru": "🏙 Город", "en": "🏙 City"},
    "btn_lang": {"uk": "🌐 Мова", "ru": "🌐 Язык", "en": "🌐 Language"},
    "cmd_start": {"uk": "Головне меню", "ru": "Главное меню", "en": "Main menu"},
    # --- режим «только вход на сайт» (BOT_MODE=auth) ---
    "cmd_start_auth": {"uk": "Вхід на сайт", "ru": "Вход на сайт", "en": "Sign in to the website"},
    "auth_only": {
        "uk": "Цей бот потрібен лише для входу на сайт {name}.\n\n"
              "Каталог, оголошення й відгуки — на сайті. Щоб увійти, натисніть там «Увійти»: "
              "сайт відкриє цей бот і попросить підтвердити вхід.",
        "ru": "Этот бот нужен только для входа на сайт {name}.\n\n"
              "Каталог, объявления и отзывы — на сайте. Чтобы войти, нажмите там «Войти»: "
              "сайт откроет этот бот и попросит подтвердить вход.",
        "en": "This bot is only for signing in to the {name} website.\n\n"
              "The directory, listings and reviews are on the website. To sign in, press “Sign in” there: "
              "the website opens this bot and asks you to confirm.",
    },
    "auth_only_short": {
        "uk": "Ця кнопка більше не працює: усе тепер на сайті.",
        "ru": "Эта кнопка больше не работает: всё теперь на сайте.",
        "en": "This button no longer works: everything is on the website now.",
    },
    "btn_open_site": {"uk": "Відкрити сайт", "ru": "Открыть сайт", "en": "Open the website"},
    "cmd_cancel": {"uk": "Скасувати поточну дію", "ru": "Отменить текущее действие", "en": "Cancel current action"},
    "cmd_privacy": {"uk": "Конфіденційність", "ru": "Конфиденциальность", "en": "Privacy"},
    "privacy_link": {
        "uk": "🔒 Політика конфіденційності: {url}",
        "ru": "🔒 Политика конфиденциальности: {url}",
        "en": "🔒 Privacy policy: {url}",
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
        "uk": "Нічого не знайдено. Спробуйте інше слово або оберіть категорію через «🔍 Знайти».",
        "ru": "Ничего не найдено. Попробуйте другое слово или выберите категорию через «🔍 Найти».",
        "en": "Nothing found. Try another word or browse categories with “🔍 Search”.",
    },
    "query_too_short": {
        "uk": "Напишіть щонайменше 2 літери.",
        "ru": "Напишите хотя бы 2 буквы.",
        "en": "Please type at least 2 letters.",
    },
    "btn_back": {"uk": "⬅️ Назад", "ru": "⬅️ Назад", "en": "⬅️ Back"},
    "business_unavailable": {
        "uk": "Заклад не знайдено або його приховано.",
        "ru": "Заведение не найдено или скрыто.",
        "en": "This business was not found or is hidden.",
    },
    "label_languages": {"uk": "Мови:", "ru": "Языки:", "en": "Languages:"},
    "btn_telegram": {"uk": "Telegram", "ru": "Telegram", "en": "Telegram"},
    "btn_instagram": {"uk": "Instagram", "ru": "Instagram", "en": "Instagram"},
    "btn_website": {"uk": "🌐 Сайт", "ru": "🌐 Сайт", "en": "🌐 Website"},
    "btn_route": {"uk": "📍 Маршрут", "ru": "📍 Маршрут", "en": "📍 Directions"},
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
    "video_added": {"uk": "Відео додано ({count}/2).", "ru": "Видео добавлено ({count}/2).", "en": "Video added ({count}/2)."},
    "video_limit": {"uk": "Максимум 2 відео.", "ru": "Максимум 2 видео.", "en": "2 videos maximum."},
    "photo_added": {"uk": "Фото додано ({count}/5).", "ru": "Фото добавлено ({count}/5).", "en": "Photo added ({count}/5)."},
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
    "btn_done": {"uk": "✅ Готово", "ru": "✅ Готово", "en": "✅ Done"},
    "btn_agree": {"uk": "✅ Погоджуюся", "ru": "✅ Согласен", "en": "✅ I agree"},
    "btn_submit": {"uk": "📨 Надіслати на модерацію", "ru": "📨 Отправить на модерацию", "en": "📨 Send for review"},
    "btn_restart": {"uk": "🔄 Почати заново", "ru": "🔄 Начать заново", "en": "🔄 Start over"},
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
    "badge_partner": {"uk": "⭐ Партнер {brand}", "ru": "⭐ Партнёр {brand}", "en": "⭐ {brand} partner"},
    "badge_verified": {"uk": "✅ Перевірено {brand}", "ru": "✅ Проверено {brand}", "en": "✅ Verified by {brand}"},
    "rating_line": {
        "uk": "{stars} {avg} · відгуків: {count}",
        "ru": "{stars} {avg} · отзывов: {count}",
        "en": "{stars} {avg} · reviews: {count}",
    },
    "label_admin_review": {"uk": "🛡 Відгук {brand}:", "ru": "🛡 Отзыв {brand}:", "en": "🛡 {brand} review:"},
    "btn_review": {"uk": "⭐ Залишити відгук", "ru": "⭐ Оставить отзыв", "en": "⭐ Leave a review"},
    "btn_reviews": {"uk": "💬 Відгуки ({count})", "ru": "💬 Отзывы ({count})", "en": "💬 Reviews ({count})"},
    "btn_on_site": {"uk": "🌐 На сайті", "ru": "🌐 На сайте", "en": "🌐 On the website"},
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
        "uk": "⭐ Новий відгук про «{name}»: {stars}{text}",
        "ru": "⭐ Новый отзыв о «{name}»: {stars}{text}",
        "en": "⭐ New review of “{name}”: {stars}{text}",
    },
    "notify_expiring": {
        "uk": "⏳ Оголошення «{name}» показується в каталозі до {date}. "
              "Якщо воно ще актуальне, продовжте його на {days} днів у кабінеті на сайті.{link}",
        "ru": "⏳ Объявление «{name}» показывается в каталоге до {date}. "
              "Если оно ещё актуально, продлите его на {days} дней в кабинете на сайте.{link}",
        "en": "⏳ Your listing “{name}” is shown in the directory until {date}. "
              "If it is still relevant, renew it for {days} days in your account on the website.{link}",
    },
    "ad_prefix": {"uk": "📢 Реклама", "ru": "📢 Реклама", "en": "📢 Ad"},
    "login_ok": {
        "uk": "✅ Готово! Ви увійшли на сайт — поверніться в браузер.",
        "ru": "✅ Готово! Вы вошли на сайт — вернитесь в браузер.",
        "en": "✅ Done! You are signed in on the website — go back to your browser.",
    },
    "login_confirm": {
        "uk": "Увійти на сайт {name}?\n\nПідтверджуйте, лише якщо ви самі щойно натиснули «Увійти» на сайті. "
              "Якщо це посилання вам хтось надіслав — натисніть «Ні».",
        "ru": "Войти на сайт {name}?\n\nПодтверждайте, только если вы сами только что нажали «Войти» на сайте. "
              "Если эту ссылку вам кто-то прислал — нажмите «Нет».",
        "en": "Sign in to the {name} website?\n\nConfirm only if you have just pressed “Sign in” on the website yourself. "
              "If someone sent you this link, press “No”.",
    },
    "btn_login_yes": {"uk": "✅ Так, це я", "ru": "✅ Да, это я", "en": "✅ Yes, it's me"},
    "btn_login_no": {"uk": "❌ Ні", "ru": "❌ Нет", "en": "❌ No"},
    "login_cancelled": {"uk": "Вхід скасовано.", "ru": "Вход отменён.", "en": "Sign-in cancelled."},
    "login_expired": {
        "uk": "Посилання для входу застаріло. Натисніть «Увійти» на сайті ще раз.",
        "ru": "Ссылка для входа устарела. Нажмите «Войти» на сайте ещё раз.",
        "en": "This sign-in link has expired. Press “Sign in” on the website again.",
    },
    # --- мои заведения ---
    "my_empty": {
        "uk": "У вас ще немає закладів. Натисніть «➕ Додати заклад».",
        "ru": "У вас ещё нет заведений. Нажмите «➕ Добавить заведение».",
        "en": "You have no businesses yet. Tap “➕ Add a business”.",
    },
    "my_title": {"uk": "Ваші заклади:", "ru": "Ваши заведения:", "en": "Your businesses:"},
    "status_pending": {"uk": "⏳ на модерації", "ru": "⏳ на модерации", "en": "⏳ under review"},
    "status_approved": {"uk": "✅ опубліковано", "ru": "✅ опубликовано", "en": "✅ published"},
    "status_rejected": {"uk": "❌ відхилено", "ru": "❌ отклонено", "en": "❌ rejected"},
    "status_hidden": {"uk": "🙈 приховано", "ru": "🙈 скрыто", "en": "🙈 hidden"},
    "status_line": {"uk": "Статус: {status}", "ru": "Статус: {status}", "en": "Status: {status}"},
    "btn_edit": {"uk": "✏️ Редагувати", "ru": "✏️ Редактировать", "en": "✏️ Edit"},
    "btn_hide": {"uk": "🙈 Приховати", "ru": "🙈 Скрыть", "en": "🙈 Hide"},
    "btn_show": {"uk": "👁 Показати знову", "ru": "👁 Показать снова", "en": "👁 Show again"},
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
    "hidden_ok": {"uk": "Заклад приховано з каталогу.", "ru": "Заведение скрыто из каталога.", "en": "The business is hidden from the directory."},
    "shown_ok": {"uk": "Заклад знову видно в каталозі.", "ru": "Заведение снова видно в каталоге.", "en": "The business is visible again."},
    "shown_pending": {
        "uk": "Заклад надіслано на модерацію.",
        "ru": "Заведение отправлено на модерацию.",
        "en": "The business has been sent for review.",
    },
    # --- уведомления владельцу ---
    "notify_approved": {
        "uk": "✅ «{name}» опубліковано в каталозі!{link}",
        "ru": "✅ «{name}» опубликовано в каталоге!{link}",
        "en": "✅ “{name}” is now published in the directory!{link}",
    },
    "notify_rejected": {
        "uk": "❌ Заявку «{name}» відхилено.{reason}\n{where}",
        "ru": "❌ Заявка «{name}» отклонена.{reason}\n{where}",
        "en": "❌ Your listing “{name}” was rejected.{reason}\n{where}",
    },
    "fix_in_bot": {
        "uk": "Виправити її можна в «📋 Мої заклади».",
        "ru": "Исправить её можно в «📋 Мои заведения».",
        "en": "You can fix it in “📋 My businesses”.",
    },
    "fix_on_site": {
        "uk": "Виправити її можна в кабінеті на сайті: {url}",
        "ru": "Исправить её можно в кабинете на сайте: {url}",
        "en": "You can fix it in your account on the website: {url}",
    },
    "reason": {"uk": "\nПричина: {reason}", "ru": "\nПричина: {reason}", "en": "\nReason: {reason}"},
    "owner_report": {
        "uk": "📊 Звіт за {days} днів: картку «{name}» переглянули {views} раз. Усього переглядів: {total}.",
        "ru": "📊 Отчёт за {days} дней: карточку «{name}» посмотрели {views} раз. Всего просмотров: {total}.",
        "en": "📊 {days}-day report: “{name}” was viewed {views} times. Total views: {total}.",
    },
    "owner_report_upsell": {
        "uk": "Хочете більше клієнтів? Ми можемо перевірити ваш сервіс і поставити знак «Перевірено» або зробити вас партнером — завжди вгорі списку й виділено кольором. Напишіть нам: {contact}",
        "ru": "Хотите больше клиентов? Мы можем проверить ваш сервис и поставить знак «Проверено» или сделать вас партнёром — всегда вверху списка и с выделением. Напишите нам: {contact}",
        "en": "Want more customers? We can check your service and give you the “Verified” badge, or make you a partner — always at the top of the list and highlighted. Message us: {contact}",
    },
    # --- модерация (для админов) ---
    "mod_new": {"uk": "🆕 Нова заявка #{id}", "ru": "🆕 Новая заявка #{id}", "en": "🆕 New listing #{id}"},
    "mod_edited": {"uk": "✏️ Заявку #{id} змінено", "ru": "✏️ Заявка #{id} изменена", "en": "✏️ Listing #{id} edited"},
    "mod_from": {"uk": "Від: {owner}", "ru": "От: {owner}", "en": "From: {owner}"},
    "mod_approve": {"uk": "✅ Схвалити", "ru": "✅ Одобрить", "en": "✅ Approve"},
    "mod_reject": {"uk": "❌ Відхилити", "ru": "❌ Отклонить", "en": "❌ Reject"},
    "mod_approved": {"uk": "✅ Схвалено ({admin})", "ru": "✅ Одобрено ({admin})", "en": "✅ Approved ({admin})"},
    "mod_rejected": {"uk": "❌ Відхилено ({admin})", "ru": "❌ Отклонено ({admin})", "en": "❌ Rejected ({admin})"},
    "mod_already": {
        "uk": "Цю заявку вже розглянуто.", "ru": "Эта заявка уже рассмотрена.", "en": "This listing has already been reviewed.",
    },
    "mod_not_admin": {"uk": "Лише для адмінів.", "ru": "Только для админов.", "en": "Admins only."},
    # --- посты в каналы ---
    "post_new_business": {
        "uk": "🆕 <b>Новий заклад у каталозі</b>\n\n{card}\n\n👉 Більше закладів: {bot_link}",
        "ru": "🆕 <b>Новое заведение в каталоге</b>\n\n{card}\n\n👉 Больше заведений: {bot_link}",
        "en": "🆕 <b>New in the directory</b>\n\n{card}\n\n👉 More businesses: {bot_link}",
    },
    "digest_title": {
        "uk": "📋 <b>Нові заклади за тиждень</b>",
        "ru": "📋 <b>Новые заведения за неделю</b>",
        "en": "📋 <b>New this week</b>",
    },
    "digest_footer": {
        "uk": "Усі заклади — у боті: {bot_link}",
        "ru": "Все заведения — в боте: {bot_link}",
        "en": "All businesses are in the bot: {bot_link}",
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
