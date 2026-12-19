"""Тексты сайта на трёх языках. Без зависимостей от Django.
{brand} подставляется автоматически (название платформы)."""

TEXTS = {
    "hero_title": {
        "uk": "Заклади й послуги поруч — вашою мовою",
        "ru": "Заведения и услуги рядом — на вашем языке",
        "en": "Places and services nearby — in your language",
    },
    "hero_sub": {
        "uk": "Перукарі, лікарі, перевізники, майстри, кафе й не тільки. Справжні відгуки та перевірені місця.",
        "ru": "Парикмахеры, врачи, перевозчики, мастера, кафе и не только. Настоящие отзывы и проверенные места.",
        "en": "Hairdressers, doctors, movers, repair pros, cafés and more. Real reviews and verified places.",
    },
    "search_placeholder": {
        "uk": "Що шукаєте? Наприклад, перукар",
        "ru": "Что ищете? Например, парикмахер",
        "en": "What are you looking for? E.g. hairdresser",
    },
    "btn_search": {"uk": "Знайти", "ru": "Найти", "en": "Search"},
    "city_all": {"uk": "Усі міста", "ru": "Все города", "en": "All cities"},
    "loc_country": {"uk": "Країна", "ru": "Страна", "en": "Country"},
    "loc_city": {"uk": "Місто", "ru": "Город", "en": "City"},
    "loc_search": {"uk": "Знайти місто", "ru": "Найти город", "en": "Find a city"},
    "loc_nothing": {"uk": "Місто не знайдено", "ru": "Город не найден", "en": "No city found"},
    "loc_soon": {
        "uk": "Інші країни з'являться тут, щойно в них додадуть перше оголошення",
        "ru": "Другие страны появятся здесь, когда в них добавят первое объявление",
        "en": "Other countries appear here once they get their first listing",
    },
    "sections_title": {"uk": "Розділи", "ru": "Разделы", "en": "Categories"},
    "catalog": {"uk": "Каталог", "ru": "Каталог", "en": "Categories"},
    "video": {"uk": "Відео", "ru": "Видео", "en": "Video"},
    "photo_credit": {"uk": "Фото:", "ru": "Фото:", "en": "Photo:"},
    "cat_other": {"uk": "Інше", "ru": "Другое", "en": "Other"},
    "partners_title": {
        "uk": "Партнери зі спецпропозиціями",
        "ru": "Партнёры со спецпредложениями",
        "en": "Partners with special offers",
    },
    "new_title": {"uk": "Нові в каталозі", "ru": "Новые в каталоге", "en": "New in the directory"},
    # числа под заголовком главной — в форме «Объявлений: 12», чтобы не склонять
    "stat_listings": {"uk": "Оголошень", "ru": "Объявлений", "en": "Listings"},
    "stat_cities": {"uk": "Міст", "ru": "Городов", "en": "Cities"},
    "stat_sections": {"uk": "Розділів", "ru": "Разделов", "en": "Sections"},
    "how_title": {"uk": "Як це працює", "ru": "Как это работает", "en": "How it works"},
    "how_1_title": {"uk": "Знайдіть", "ru": "Найдите", "en": "Find"},
    "how_1_text": {
        "uk": "Оберіть розділ і місто або скористайтеся пошуком.",
        "ru": "Выберите раздел и город или воспользуйтесь поиском.",
        "en": "Pick a section and a city, or use the search.",
    },
    "how_2_title": {"uk": "Зв'яжіться напряму", "ru": "Свяжитесь напрямую", "en": "Contact directly"},
    "how_2_text": {
        "uk": "Телефон, Telegram, WhatsApp — без посередників і без реєстрації.",
        "ru": "Телефон, Telegram, WhatsApp — без посредников и без регистрации.",
        "en": "Phone, Telegram, WhatsApp — no middlemen and no sign-up.",
    },
    "how_3_title": {"uk": "Залиште відгук", "ru": "Оставьте отзыв", "en": "Leave a review"},
    "how_3_text": {
        "uk": "Оцініть місце після візиту — це допоможе іншим.",
        "ru": "Оцените место после визита — это поможет другим.",
        "en": "Rate the place after your visit — it helps others.",
    },
    "cta_title": {"uk": "У вас свій бізнес?", "ru": "У вас свой бизнес?", "en": "Own a business?"},
    "cta_text": {
        "uk": "Додайте його в каталог безкоштовно — за 3 хвилини, просто на сайті. Так само — вакансію, подію чи оголошення про житло.",
        "ru": "Добавьте его в каталог бесплатно — за 3 минуты, прямо на сайте. Так же — вакансию, событие или объявление о жилье.",
        "en": "List it for free in 3 minutes, right here on the website. Jobs, events and housing listings are free too.",
    },
    "cta_btn": {"uk": "Додати безкоштовно", "ru": "Добавить бесплатно", "en": "Add for free"},
    "found": {"uk": "Знайдено: {count}", "ru": "Найдено: {count}", "en": "Found: {count}"},
    "nothing": {
        "uk": "Тут поки нікого немає. Знаєте хорошого майстра? Розкажіть йому про {brand}!",
        "ru": "Здесь пока никого нет. Знаете хорошего мастера? Расскажите ему о {brand}!",
        "en": "Nobody here yet. Know someone good? Tell them about {brand}!",
    },
    # пустой раздел каталога (не поиск): приглашаем добавить страницу первым
    "nothing_first": {
        "uk": "Тут поки нікого немає. Працюєте в цій сфері? Додайте свою сторінку першим — це безкоштовно. "
        "А якщо знаєте хорошого майстра, розкажіть йому про {brand}.",
        "ru": "Здесь пока никого нет. Работаете в этой сфере? Добавьте свою страницу первым — это бесплатно. "
        "А если знаете хорошего мастера, расскажите ему о {brand}.",
        "en": "Nobody here yet. Is this your line of work? Be the first to add your page — it's free. "
        "And if you know someone good, tell them about {brand}.",
    },
    "nothing_job": {
        "uk": "Вакансій тут поки немає. Шукаєте працівника? Додайте вакансію — це безкоштовно.",
        "ru": "Вакансий здесь пока нет. Ищете сотрудника? Добавьте вакансию — это бесплатно.",
        "en": "No jobs here yet. Hiring? Post a vacancy — it's free.",
    },
    "nothing_event": {
        "uk": "Подій тут поки немає. Проводите зустріч, концерт чи майстер-клас? Додайте подію — це безкоштовно.",
        "ru": "Событий здесь пока нет. Проводите встречу, концерт или мастер-класс? Добавьте событие — это бесплатно.",
        "en": "No events here yet. Hosting a meetup, a concert or a workshop? Add it — it's free.",
    },
    "nothing_housing": {
        "uk": "Оголошень про житло тут поки немає. Здаєте квартиру чи кімнату? Додайте оголошення — це безкоштовно.",
        "ru": "Объявлений о жилье здесь пока нет. Сдаёте квартиру или комнату? Добавьте объявление — это бесплатно.",
        "en": "No housing here yet. Renting out a flat or a room? Add a listing — it's free.",
    },
    "nothing_place": {
        "uk": "Місць тут поки немає. Знаєте місце, яке варто побачити? Додайте його.",
        "ru": "Мест здесь пока нет. Знаете место, которое стоит увидеть? Добавьте его.",
        "en": "No places here yet. Know a place worth seeing? Add it.",
    },
    "nothing_in_city": {
        "uk": "{city}: тут поки порожньо. В інших містах оголошень: {count}.",
        "ru": "{city}: здесь пока пусто. В других городах объявлений: {count}.",
        "en": "Nothing in {city} yet. Listings in other cities: {count}.",
    },
    "show_all_cities": {"uk": "Показати всі міста", "ru": "Показать все города", "en": "Show all cities"},
    "all_in_section": {"uk": "Усе в розділі", "ru": "Всё в разделе", "en": "Everything"},
    "search_title": {"uk": "Пошук «{query}»", "ru": "Поиск «{query}»", "en": "Search “{query}”"},
    "reviews_title": {"uk": "Відгуки", "ru": "Отзывы", "en": "Reviews"},
    "reviews_empty": {
        "uk": "Відгуків поки немає — станьте першим!",
        "ru": "Отзывов пока нет — станьте первым!",
        "en": "No reviews yet — be the first!",
    },
    "reviews_count": {"uk": "відгуків: {count}", "ru": "отзывов: {count}", "en": "reviews: {count}"},
    "btn_review": {
        "uk": "Залишити відгук у Telegram",
        "ru": "Оставить отзыв в Telegram",
        "en": "Leave a review in Telegram",
    },
    "btn_open_bot": {"uk": "Відкрити в Telegram", "ru": "Открыть в Telegram", "en": "Open in Telegram"},
    "contacts": {"uk": "Контакти", "ru": "Контакты", "en": "Contacts"},
    "phone": {"uk": "Телефон", "ru": "Телефон", "en": "Phone"},
    "call": {"uk": "Подзвонити", "ru": "Позвонить", "en": "Call"},
    "address": {"uk": "Адреса", "ru": "Адрес", "en": "Address"},
    "hours": {"uk": "Години роботи", "ru": "Часы работы", "en": "Opening hours"},
    "languages": {"uk": "Мови обслуговування", "ru": "Языки обслуживания", "en": "Languages spoken"},
    "website": {"uk": "Сайт", "ru": "Сайт", "en": "Website"},
    "route": {"uk": "Маршрут", "ru": "Маршрут", "en": "Directions"},
    "offer_title": {
        "uk": "Пропозиція для клієнтів {brand}",
        "ru": "Предложение для клиентов {brand}",
        "en": "Offer for {brand} customers",
    },
    "admin_review_title": {
        "uk": "Відгук {brand} після перевірки",
        "ru": "Отзыв {brand} после проверки",
        "en": "{brand} review after a visit",
    },
    "no_language_title": {
        "uk": "Як обслуговують без угорської",
        "ru": "Как обслуживают без венгерского",
        "en": "Getting served without Hungarian",
    },
    "badge_partner": {"uk": "Партнер", "ru": "Партнёр", "en": "Partner"},
    "badge_verified": {"uk": "Перевірено {brand}", "ru": "Проверено {brand}", "en": "Verified by {brand}"},
    "verified_hint": {
        "uk": "Ми самі скористалися послугою й залишили чесний відгук.",
        "ru": "Мы сами воспользовались услугой и оставили честный отзыв.",
        "en": "We used the service ourselves and left an honest review.",
    },
    "page_prev": {"uk": "← Назад", "ru": "← Назад", "en": "← Back"},
    "page_next": {"uk": "Далі →", "ru": "Дальше →", "en": "Next →"},
    "ad_label": {"uk": "Реклама", "ru": "Реклама", "en": "Ad"},
    "footer_text": {
        "uk": "{brand} — каталог закладів і послуг для тих, хто переїхав.",
        "ru": "{brand} — каталог заведений и услуг для тех, кто переехал.",
        "en": "{brand} — a directory of places and services for people who moved abroad.",
    },
    "footer_ads": {
        "uk": "Реклама й партнерство",
        "ru": "Реклама и партнёрство",
        "en": "Advertising & partnership",
    },
    "footer_privacy": {"uk": "Конфіденційність", "ru": "Конфиденциальность", "en": "Privacy"},
    "not_found": {"uk": "Сторінку не знайдено", "ru": "Страница не найдена", "en": "Page not found"},
    "back_home": {"uk": "На головну", "ru": "На главную", "en": "Back to home"},
    # --- навигация и вход ---
    "nav_map": {"uk": "Карта", "ru": "Карта", "en": "Map"},
    "nav_for_business": {"uk": "Для бізнесу", "ru": "Для бизнеса", "en": "For business"},
    "nav_about": {"uk": "Про проєкт", "ru": "О проекте", "en": "About"},
    "nav_login": {"uk": "Увійти", "ru": "Войти", "en": "Sign in"},
    "nav_logout": {"uk": "Вийти", "ru": "Выйти", "en": "Sign out"},
    "nav_cabinet": {"uk": "Мій кабінет", "ru": "Мой кабинет", "en": "My account"},
    "nav_cabinet_short": {"uk": "Кабінет", "ru": "Кабинет", "en": "Account"},  # в шапке на телефоне
    "skip_to_content": {"uk": "Перейти до вмісту", "ru": "Перейти к содержимому", "en": "Skip to content"},
    "login_title": {"uk": "Вхід", "ru": "Вход", "en": "Sign in"},
    "login_tg_title": {"uk": "Через Telegram", "ru": "Через Telegram", "en": "With Telegram"},
    "login_text": {
        "uk": "Натисніть кнопку — відкриється наш бот у Telegram. Натисніть у ньому «Start», і ця сторінка сама вас впустить. Пароль не потрібен.",
        "ru": "Нажмите кнопку — откроется наш бот в Telegram. Нажмите в нём «Start», и эта страница сама вас впустит. Пароль не нужен.",
        "en": "Press the button to open our Telegram bot. Press “Start” there and this page will sign you in automatically. No password needed.",
    },
    "login_button": {"uk": "Відкрити Telegram", "ru": "Открыть Telegram", "en": "Open Telegram"},
    "login_waiting": {
        "uk": "Чекаємо підтвердження в Telegram…",
        "ru": "Ждём подтверждения в Telegram…",
        "en": "Waiting for confirmation in Telegram…",
    },
    "login_expired": {
        "uk": "Час на вхід минув. Оновіть сторінку й спробуйте ще раз.",
        "ru": "Время на вход истекло. Обновите страницу и попробуйте ещё раз.",
        "en": "The sign-in link expired. Refresh the page and try again.",
    },
    "login_unavailable": {
        "uk": "Вхід тимчасово недоступний. Спробуйте пізніше.",
        "ru": "Вход временно недоступен. Попробуйте позже.",
        "en": "Sign-in is temporarily unavailable. Please try again later.",
    },
    # --- вход через Google и по коду из письма ---
    "login_or": {"uk": "або", "ru": "или", "en": "or"},
    "login_google": {"uk": "Увійти через Google", "ru": "Войти через Google", "en": "Sign in with Google"},
    "login_google_inapp": {
        "uk": "Вхід через Google не працює у вбудованому браузері застосунку (Instagram, Threads, Facebook). "
        "Відкрийте сторінку в Chrome чи Safari або увійдіть іншим способом.",
        "ru": "Вход через Google не работает во встроенном браузере приложения (Instagram, Threads, Facebook). "
        "Откройте страницу в Chrome или Safari или войдите другим способом.",
        "en": "Google sign-in does not work in an app's built-in browser (Instagram, Threads, Facebook). "
        "Open this page in Chrome or Safari, or sign in another way.",
    },
    "login_google_failed": {
        "uk": "Не вдалося увійти через Google. Спробуйте ще раз або оберіть інший спосіб.",
        "ru": "Не удалось войти через Google. Попробуйте ещё раз или выберите другой способ.",
        "en": "Google sign-in did not work. Try again or choose another way.",
    },
    "login_email_title": {"uk": "Через пошту", "ru": "По почте", "en": "By email"},
    "login_email_text": {
        "uk": "Надішлемо на пошту код із шести цифр. Пароль не потрібен.",
        "ru": "Пришлём на почту код из шести цифр. Пароль не нужен.",
        "en": "We will email you a six-digit code. No password needed.",
    },
    "login_email_label": {"uk": "Ваша пошта", "ru": "Ваша почта", "en": "Your email"},
    "login_email_button": {"uk": "Отримати код", "ru": "Получить код", "en": "Send me a code"},
    "login_email_bad": {
        "uk": "Перевірте адресу пошти.",
        "ru": "Проверьте адрес почты.",
        "en": "Please check the email address.",
    },
    "login_email_wait": {
        "uk": "Код уже надіслано. Новий можна запросити за хвилину.",
        "ru": "Код уже отправлен. Новый можно запросить через минуту.",
        "en": "A code has just been sent. You can ask for a new one in a minute.",
    },
    "login_email_many": {
        "uk": "Забагато запитів коду. Спробуйте за годину або увійдіть іншим способом.",
        "ru": "Слишком много запросов кода. Попробуйте через час или войдите другим способом.",
        "en": "Too many code requests. Try again in an hour or sign in another way.",
    },
    "login_email_off": {
        "uk": "Вхід через пошту зараз недоступний. Увійдіть іншим способом.",
        "ru": "Вход по почте сейчас недоступен. Войдите другим способом.",
        "en": "Email sign-in is unavailable right now. Please sign in another way.",
    },
    "login_email_failed": {
        "uk": "Не вдалося надіслати лист. Спробуйте ще раз або увійдіть іншим способом.",
        "ru": "Не удалось отправить письмо. Попробуйте ещё раз или войдите другим способом.",
        "en": "We could not send the email. Try again or sign in another way.",
    },
    "login_code_title": {"uk": "Код із листа", "ru": "Код из письма", "en": "Code from the email"},
    "login_code_text": {
        "uk": "Ми надіслали код на {email}. Він діє 15 хвилин. Якщо листа немає, перевірте папку «Спам».",
        "ru": "Мы отправили код на {email}. Он действует 15 минут. Если письма нет, проверьте папку «Спам».",
        "en": "We sent a code to {email}. It is valid for 15 minutes. If there is no email, check your spam folder.",
    },
    "login_code_label": {"uk": "Шість цифр", "ru": "Шесть цифр", "en": "Six digits"},
    "login_code_button": {"uk": "Увійти", "ru": "Войти", "en": "Sign in"},
    "login_code_wrong": {
        "uk": "Код не підходить. Залишилось спроб: {left}.",
        "ru": "Код не подходит. Осталось попыток: {left}.",
        "en": "That code is not right. Attempts left: {left}.",
    },
    "login_code_expired": {
        "uk": "Код більше не діє. Запросіть новий.",
        "ru": "Код больше не действует. Запросите новый.",
        "en": "That code is no longer valid. Please ask for a new one.",
    },
    "login_code_again": {"uk": "Запросити код ще раз", "ru": "Запросить код ещё раз", "en": "Ask for a new code"},
    "login_blocked": {
        "uk": "Цей акаунт заблоковано.",
        "ru": "Этот аккаунт заблокирован.",
        "en": "This account is blocked.",
    },
    "mail_code_subject": {
        "uk": "{code} — код для входу на {brand}",
        "ru": "{code} — код для входа на {brand}",
        "en": "{code} is your {brand} sign-in code",
    },
    "mail_code_text": {
        "uk": "Ваш код для входу на {brand}: {code}\n\nКод діє 15 хвилин. Якщо ви його не запитували, просто не зважайте на цей лист.",
        "ru": "Ваш код для входа на {brand}: {code}\n\nКод действует 15 минут. Если вы его не запрашивали, просто не обращайте внимания на это письмо.",
        "en": "Your {brand} sign-in code: {code}\n\nThe code is valid for 15 minutes. If you did not ask for it, just ignore this email.",
    },
    # --- кабинет: способы входа ---
    "methods_title": {"uk": "Способи входу", "ru": "Способы входа", "en": "Sign-in methods"},
    # кабинет: тема оформления
    "theme_title": {"uk": "Оформлення", "ru": "Оформление", "en": "Appearance"},
    "theme_auto": {"uk": "Як у системі", "ru": "Как в системе", "en": "System"},
    "theme_light": {"uk": "Світла", "ru": "Светлая", "en": "Light"},
    "theme_dark": {"uk": "Темна", "ru": "Тёмная", "en": "Dark"},
    "theme_note": {
        "uk": "Вибір запам'ятовується на цьому пристрої.",
        "ru": "Выбор запоминается на этом устройстве.",
        "en": "The choice is remembered on this device.",
    },
    "methods_note": {
        "uk": "Сповіщення про ваші оголошення надходять у Telegram, а якщо його не прив'язано — на пошту.",
        "ru": "Уведомления о ваших объявлениях приходят в Telegram, а если он не привязан — на почту.",
        "en": "Notifications about your listings go to Telegram or, if it is not linked, to your email.",
    },
    "methods_note_tg": {
        "uk": "Сповіщення про ваші оголошення та відгуки надходять у Telegram.",
        "ru": "Уведомления о ваших объявлениях и отзывах приходят в Telegram.",
        "en": "Notifications about your listings and reviews go to Telegram.",
    },
    "methods_need_tg": {
        "uk": "Сповіщення про нові відгуки й закінчення терміну показу оголошень надходять лише в Telegram, а його ще не прив'язано.",
        "ru": "Уведомления о новых отзывах и об окончании срока показа объявлений приходят только в Telegram, а он ещё не привязан.",
        "en": "Notifications about new reviews and expiring listings go only to Telegram, and it is not linked yet.",
    },
    "methods_add": {"uk": "Додати", "ru": "Добавить", "en": "Add"},
    "methods_email_button": {"uk": "Додати пошту", "ru": "Добавить почту", "en": "Add email"},
    "methods_on": {"uk": "прив'язано", "ru": "привязан", "en": "linked"},
    "link_tg_title": {"uk": "Прив'язати Telegram", "ru": "Привязать Telegram", "en": "Link Telegram"},
    "link_tg_text": {
        "uk": "Натисніть кнопку й підтвердьте в боті. Telegram буде прив'язано до цього акаунта: сповіщення надходитимуть туди, "
        "а оголошення, додані через Telegram, з'являться в цьому кабінеті.",
        "ru": "Нажмите кнопку и подтвердите в боте. Telegram будет привязан к этому аккаунту: уведомления будут приходить туда, "
        "а объявления, добавленные через Telegram, появятся в этом кабинете.",
        "en": "Press the button and confirm in the bot. Telegram will be linked to this account: notifications will go there, "
        "and listings you added through Telegram will appear in this account.",
    },
    "link_ok": {"uk": "Спосіб входу додано.", "ru": "Способ входа добавлен.", "en": "Sign-in method added."},
    "link_merged": {
        "uk": "Готово: тепер усе в одному акаунті, увійти можна будь-яким із прив'язаних способів.",
        "ru": "Готово: теперь всё в одном аккаунте, войти можно любым из привязанных способов.",
        "en": "Done: everything is in one account now, and you can sign in with any linked method.",
    },
    "link_taken": {
        "uk": "Цей спосіб входу вже належить іншому акаунту з оголошеннями. Напишіть нам — об'єднаємо вручну.",
        "ru": "Этот способ входа уже принадлежит другому аккаунту с объявлениями. Напишите нам — объединим вручную.",
        "en": "This sign-in method already belongs to another account with listings. Write to us and we will merge them by hand.",
    },
    "link_has": {
        "uk": "До цього акаунта вже прив'язано інший такий спосіб входу.",
        "ru": "К этому аккаунту уже привязан другой такой способ входа.",
        "en": "Another sign-in method of this kind is already linked to this account.",
    },
    "cabinet_other_account": {
        "uk": "Не бачите своїх оголошень? Імовірно, ви додавали їх, увійшовши через Telegram. "
        "Прив'яжіть Telegram нижче — і вони з'являться тут.",
        "ru": "Не видите своих объявлений? Вероятно, вы добавляли их, войдя через Telegram. "
        "Привяжите Telegram ниже — и они появятся здесь.",
        "en": "Can't see your listings? You probably added them while signed in with Telegram. "
        "Link Telegram below and they will appear here.",
    },
    "logged_in_as": {"uk": "Ви увійшли як {name}", "ru": "Вы вошли как {name}", "en": "Signed in as {name}"},
    # --- отзывы на сайте ---
    "review_form_title": {"uk": "Ваш відгук", "ru": "Ваш отзыв", "en": "Your review"},
    "review_form_rating": {"uk": "Оцінка", "ru": "Оценка", "en": "Rating"},
    "review_form_text": {
        "uk": "Кілька слів про ваш досвід (необов'язково)",
        "ru": "Пара слов о вашем опыте (необязательно)",
        "en": "A few words about your experience (optional)",
    },
    "review_form_submit": {"uk": "Надіслати відгук", "ru": "Отправить отзыв", "en": "Submit review"},
    "review_form_replace": {
        "uk": "Ви вже оцінювали цей заклад — новий відгук замінить попередній.",
        "ru": "Вы уже оценивали это заведение — новый отзыв заменит прежний.",
        "en": "You have already reviewed this business — a new review replaces the old one.",
    },
    "review_login": {
        "uk": "Увійдіть, щоб залишити відгук",
        "ru": "Войдите, чтобы оставить отзыв",
        "en": "Sign in to leave a review",
    },
    "review_saved": {
        "uk": "Дякуємо! Відгук опубліковано.",
        "ru": "Спасибо! Отзыв опубликован.",
        "en": "Thank you! Your review is published.",
    },
    "review_own": {
        "uk": "Власний заклад оцінювати не можна.",
        "ru": "Своё заведение оценивать нельзя.",
        "en": "You can't review your own business.",
    },
    "review_error": {
        "uk": "Оберіть оцінку від 1 до 5.",
        "ru": "Выберите оценку от 1 до 5.",
        "en": "Choose a rating from 1 to 5.",
    },
    # --- кабинет ---
    "cabinet_title": {"uk": "Мої оголошення", "ru": "Мои объявления", "en": "My listings"},
    "cabinet_empty": {
        "uk": "У вас ще немає оголошень. Додайте перше — це безкоштовно.",
        "ru": "У вас ещё нет объявлений. Добавьте первое — это бесплатно.",
        "en": "You have no listings yet. Add your first one — it's free.",
    },
    "cabinet_add": {"uk": "Додати оголошення", "ru": "Добавить объявление", "en": "Add a listing"},
    "cabinet_add_short": {"uk": "Додати", "ru": "Добавить", "en": "Add"},  # в кабинете на телефоне
    "cabinet_expires": {"uk": "Показується до {date}", "ru": "Показывается до {date}", "en": "Shown until {date}"},
    "cabinet_expired": {
        "uk": "Термін показу минув {date} — продовжте, щоб оголошення знову було видно.",
        "ru": "Срок показа истёк {date} — продлите, чтобы объявление снова было видно.",
        "en": "It stopped showing on {date} — renew it to make it visible again.",
    },
    "cabinet_event_over": {
        "uk": "Подія минула {date}, тому оголошення приховано. Щоб показати його знову, змініть дату.",
        "ru": "Событие прошло {date}, поэтому объявление скрыто. Чтобы показать его снова, измените дату.",
        "en": "The event took place on {date}, so the listing is hidden. Change the date to show it again.",
    },
    "cabinet_renew": {"uk": "Продовжити", "ru": "Продлить", "en": "Renew"},
    "renewed": {
        "uk": "Показ продовжено на {days} днів.",
        "ru": "Показ продлён на {days} дней.",
        "en": "Renewed for {days} days.",
    },
    "status_expired": {"uk": "Термін минув", "ru": "Срок истёк", "en": "Expired"},
    "kind_choose_title": {
        "uk": "Що ви хочете додати?",
        "ru": "Что вы хотите добавить?",
        "en": "What would you like to add?",
    },
    "kind_choose_note": {
        "uk": "Від цього залежать поля анкети. Розміщення безкоштовне.",
        "ru": "От этого зависят поля анкеты. Размещение бесплатное.",
        "en": "The form fields depend on it. Listing is free.",
    },
    "cabinet_edit": {"uk": "Редагувати", "ru": "Редактировать", "en": "Edit"},
    # подсказки владельцу в кабинете: чего объявлению не хватает
    "hint_add_photo": {
        "uk": "Додайте фото — з ним оголошення помітніше у списку.",
        "ru": "Добавьте фото — с ним объявление заметнее в списке.",
        "en": "Add a photo — it makes the listing stand out in the list.",
    },
    "hint_describe": {
        "uk": "Розкажіть докладніше: за словами з опису оголошення знаходять у пошуку.",
        "ru": "Расскажите подробнее: по словам из описания объявление находят в поиске.",
        "en": "Tell more: people find the listing by the words in its description.",
    },
    "cabinet_open": {"uk": "Відкрити", "ru": "Открыть", "en": "Open"},
    "cabinet_hide": {"uk": "Приховати", "ru": "Скрыть", "en": "Hide"},
    "cabinet_show": {"uk": "Показати знову", "ru": "Показать снова", "en": "Show again"},
    "cabinet_views": {"uk": "Переглядів: {count}", "ru": "Просмотров: {count}", "en": "Views: {count}"},
    "cabinet_reason": {"uk": "Причина: {reason}", "ru": "Причина: {reason}", "en": "Reason: {reason}"},
    "status_pending": {"uk": "На модерації", "ru": "На модерации", "en": "Under review"},
    "status_approved": {"uk": "Опубліковано", "ru": "Опубликовано", "en": "Published"},
    "status_rejected": {"uk": "Відхилено", "ru": "Отклонено", "en": "Rejected"},
    "status_hidden": {"uk": "Приховано", "ru": "Скрыто", "en": "Hidden"},
    "status_closed": {"uk": "Закрито", "ru": "Закрыто", "en": "Closed"},
    "cabinet_upsell": {
        "uk": "Хочете більше клієнтів? Знак «Перевірено», партнерство й реклама — дивіться «Для бізнесу».",
        "ru": "Хотите больше клиентов? Знак «Проверено», партнёрство и реклама — смотрите «Для бизнеса».",
        "en": "Want more customers? Verified badge, partnership and ads — see “For business”.",
    },
    "form_edit_title": {"uk": "Редагування: {name}", "ru": "Редактирование: {name}", "en": "Editing: {name}"},
    "form_moderation_note": {
        "uk": "Після збереження картка піде на перевірку — зазвичай це кілька годин.",
        "ru": "После сохранения карточка уйдёт на проверку — обычно это несколько часов.",
        "en": "After saving, the listing goes to review — usually a few hours.",
    },
    "f_name": {
        "uk": "Назва закладу або послуги",
        "ru": "Название заведения или услуги",
        "en": "Business or service name",
    },
    "f_name_error": {
        "uk": "Замало або забагато символів: потрібно від {min} до {max}.",
        "ru": "Слишком коротко или длинно: нужно от {min} до {max} символов.",
        "en": "Too short or too long: {min} to {max} characters are needed.",
    },
    "f_category": {"uk": "Категорія", "ru": "Категория", "en": "Category"},
    "f_section": {"uk": "Розділ", "ru": "Раздел", "en": "Section"},
    "f_section_pick": {"uk": "— виберіть розділ —", "ru": "— выберите раздел —", "en": "— choose a section —"},
    "f_subcats": {
        "uk": "Підрозділ: можна до {max}",
        "ru": "Подраздел: можно до {max}",
        "en": "Subsection: up to {max}",
    },
    "f_subcats_pick_section": {
        "uk": "Спочатку виберіть розділ — тут з'являться його підрозділи.",
        "ru": "Сначала выберите раздел — здесь появятся его подразделы.",
        "en": "Choose a section first — its subsections will appear here.",
    },
    "f_subcat_other": {"uk": "Інше (немає потрібного)", "ru": "Другое (нет подходящего)", "en": "Other (none fits)"},
    "f_subcats_error": {
        "uk": "Відмітьте підрозділ або «Інше»",
        "ru": "Отметьте подраздел или «Другое»",
        "en": "Tick a subsection or “Other”",
    },
    "f_subcats_max": {
        "uk": "Можна відмітити не більше {max} підрозділів, зараз {count}",
        "ru": "Можно отметить не больше {max} подразделов, сейчас {count}",
        "en": "You can tick at most {max} subsections, now {count}",
    },
    "f_city": {"uk": "Місто", "ru": "Город", "en": "City"},
    "f_country": {"uk": "Країна", "ru": "Страна", "en": "Country"},
    "f_city_pick": {"uk": "Виберіть місто", "ru": "Выберите город", "en": "Choose a city"},
    "f_address": {
        "uk": "Адреса: вулиця, будинок (необов'язково)",
        "ru": "Адрес: улица, дом (необязательно)",
        "en": "Address: street, number (optional)",
    },
    "f_city_name": {"uk": "Назва міста", "ru": "Название города", "en": "City name"},
    "f_city_name_hint": {"uk": "Наприклад, Вечеш", "ru": "Например, Вечеш", "en": "For example, Vecsés"},
    "f_city_name_note": {
        "uk": "Місто з'явиться в списку, коли оголошення опублікують.",
        "ru": "Город появится в списке, когда объявление опубликуют.",
        "en": "The city will appear in the list once the listing is published.",
    },
    "f_city_name_error": {
        "uk": "Впишіть назву міста — лише літери, від 2 символів.",
        "ru": "Впишите название города — только буквы, от 2 символов.",
        "en": "Enter the city name — letters only, at least 2 characters.",
    },
    "f_location_ok": {
        "uk": "Так, мітка стоїть у правильному місці",
        "ru": "Да, метка стоит в правильном месте",
        "en": "Yes, the pin is in the right place",
    },
    "f_location_country": {
        "uk": "Мітка на карті стоїть за межами країни «{country}». Поставте її всередині країни або виберіть іншу країну.",
        "ru": "Метка на карте стоит за пределами страны «{country}». Поставьте её внутри страны или выберите другую страну.",
        "en": "The pin on the map is outside {country}. Place it inside the country or choose another country.",
    },
    "loc_outside": {
        "uk": "Мітку можна поставити лише всередині країни «{country}». Поставте її ще раз.",
        "ru": "Метку можно поставить только внутри страны «{country}». Поставьте её ещё раз.",
        "en": "The pin can only be placed inside {country}. Please place it again.",
    },
    "f_location_error": {
        "uk": "Знайдіть адресу на карті та підтвердіть, що мітка стоїть правильно.",
        "ru": "Найдите адрес на карте и подтвердите, что метка стоит правильно.",
        "en": "Find the address on the map and confirm that the pin is in the right place.",
    },
    "loc_title": {"uk": "Місце на карті", "ru": "Место на карте", "en": "Place on the map"},
    "loc_find": {"uk": "Знайти на карті", "ru": "Найти на карте", "en": "Find on the map"},
    "loc_no_map": {
        "uk": "Карта зараз не завантажилася — нічого страшного: точку за адресою ми знайдемо самі.",
        "ru": "Карта сейчас не загрузилась — ничего страшного: точку по адресу мы найдём сами.",
        "en": "The map didn't load right now — no problem: we'll find the spot from the address ourselves.",
    },
    "loc_searching": {"uk": "Шукаємо адресу…", "ru": "Ищем адрес…", "en": "Looking up the address…"},
    "loc_found": {
        "uk": "Перевірте мітку. Якщо вона стоїть не там — перетягніть її або натисніть на потрібне місце.",
        "ru": "Проверьте метку. Если она стоит не там — перетащите её или нажмите на нужное место.",
        "en": "Check the pin. If it is in the wrong place, drag it or click the right spot.",
    },
    "loc_street": {
        "uk": "Знайшли вулицю, але не будинок. Перетягніть мітку на потрібний будинок або натисніть на нього.",
        "ru": "Нашли улицу, но не дом. Перетащите метку на нужный дом или нажмите на него.",
        "en": "We found the street but not the building. Drag the pin to the right building or click it.",
    },
    "loc_city_only": {
        "uk": "Вулицю знайти не вдалося, мітка стоїть у центрі міста. Перетягніть її на потрібне місце або натисніть на нього.",
        "ru": "Улицу найти не удалось, метка стоит в центре города. Перетащите её на нужное место или нажмите на него.",
        "en": "The street was not found, so the pin is in the city centre. Drag it to the right place or click it.",
    },
    "loc_manual": {
        "uk": "Адресу знайти не вдалося. Наблизьте карту й натисніть на потрібне місце.",
        "ru": "Адрес найти не удалось. Приблизьте карту и нажмите на нужное место.",
        "en": "The address was not found. Zoom in and click the right spot on the map.",
    },
    "loc_changed": {
        "uk": "Адресу змінено — знайдіть її на карті ще раз.",
        "ru": "Адрес изменился — найдите его на карте ещё раз.",
        "en": "The address has changed — find it on the map again.",
    },
    "f_contacts_note": {
        "uk": "Контакти: заповніть хоча б одне з чотирьох полів, решту можна залишити порожніми.",
        "ru": "Контакты: заполните хотя бы одно из четырёх полей, остальные можно оставить пустыми.",
        "en": "Contacts: fill in at least one of the four fields; the rest can stay empty.",
    },
    "f_contacts_optional": {
        "uk": "Контакти: необов'язково. Заповніть, якщо в місця є телефон чи сайт.",
        "ru": "Контакты: необязательно. Заполните, если у места есть телефон или сайт.",
        "en": "Contacts: optional. Fill them in if the place has a phone or a website.",
    },
    "f_phone": {"uk": "Телефон", "ru": "Телефон", "en": "Phone"},
    "f_messengers": {
        "uk": "На цьому номері є (на сторінці з'являться кнопки)",
        "ru": "На этом номере есть (на странице появятся кнопки)",
        "en": "This number is on (buttons will appear on the page)",
    },
    "f_phone_code": {
        "uk": "Щоб кнопки WhatsApp і Viber працювали, напишіть номер з кодом країни. Приклад: +36 30 123 4567.",
        "ru": "Чтобы кнопки WhatsApp и Viber работали, напишите номер с кодом страны. Пример: +36 30 123 4567.",
        "en": "For the WhatsApp and Viber buttons to work, write the number with the country code. Example: +36 30 123 4567.",
    },
    "f_telegram": {"uk": "Telegram (@username)", "ru": "Telegram (@username)", "en": "Telegram (@username)"},
    "f_instagram": {"uk": "Instagram", "ru": "Instagram", "en": "Instagram"},
    "f_website": {"uk": "Сайт", "ru": "Сайт", "en": "Website"},
    "f_bad_telegram": {
        "uk": "Це не схоже на ім'я в Telegram. Приклад: @salon_oksana. Якщо Telegram немає — залиште поле порожнім.",
        "ru": "Это не похоже на имя в Telegram. Пример: @salon_oksana. Если Telegram нет — оставьте поле пустым.",
        "en": "That doesn't look like a Telegram username. Example: @salon_oksana. No Telegram? Leave the field empty.",
    },
    "f_bad_instagram": {
        "uk": "Це не схоже на Instagram. Приклад: salon.oksana. Якщо Instagram немає — залиште поле порожнім.",
        "ru": "Это не похоже на Instagram. Пример: salon.oksana. Если Instagram нет — оставьте поле пустым.",
        "en": "That doesn't look like an Instagram account. Example: salon.oksana. No Instagram? Leave the field empty.",
    },
    "f_bad_website": {
        "uk": "Це не схоже на адресу сайту. Приклад: salon-oksana.hu. Якщо сайту немає — залиште поле порожнім.",
        "ru": "Это не похоже на адрес сайта. Пример: salon-oksana.hu. Если сайта нет — оставьте поле пустым.",
        "en": "That doesn't look like a website address. Example: salon-oksana.hu. No website? Leave the field empty.",
    },
    "f_languages": {"uk": "Мови обслуговування", "ru": "Языки обслуживания", "en": "Languages you serve in"},
    "f_hours": {
        "uk": "Години роботи (необов'язково)",
        "ru": "Часы работы (необязательно)",
        "en": "Opening hours (optional)",
    },
    "f_description": {
        "uk": "Опис: що пропонуєте, особливості, ціни (20–1000 символів)",
        "ru": "Описание: что предлагаете, особенности, цены (20–1000 символов)",
        "en": "Description: what you offer, what's special, prices (20–1000 characters)",
    },
    "f_no_language": {
        "uk": "Як клієнт отримає послугу без угорської (необов'язково)",
        "ru": "Как клиент получит услугу без венгерского (необязательно)",
        "en": "How a customer can be served without Hungarian (optional)",
    },
    "f_photos": {
        "uk": "Фото (JPG або PNG, до 5 штук, до 10 МБ)",
        "ru": "Фото (JPG или PNG, до 5 штук, до 10 МБ)",
        "en": "Photos (JPG or PNG, up to 5, up to 10 MB)",
    },
    "f_videos": {
        "uk": "Відео (MP4 або MOV, до 2 штук, до 20 МБ)",
        "ru": "Видео (MP4 или MOV, до 2 штук, до 20 МБ)",
        "en": "Videos (MP4 or MOV, up to 2, up to 20 MB)",
    },
    "f_remove": {"uk": "Видалити", "ru": "Удалить", "en": "Remove"},
    "f_consent_error": {
        "uk": "Щоб опублікувати оголошення, поставте позначку згоди внизу анкети.",
        "ru": "Чтобы опубликовать объявление, поставьте отметку согласия внизу анкеты.",
        "en": "To publish the listing, tick the consent box at the bottom of the form.",
    },
    "f_description_error": {
        "uk": "Опис має бути від {min} до {max} символів, зараз {count}.",
        "ru": "Описание должно быть от {min} до {max} символов, сейчас {count}.",
        "en": "The description must be {min} to {max} characters long; it is {count} now.",
    },
    "f_consent": {
        "uk": "Я погоджуюся на публікацію цих даних у каталозі, на сайті та в каналах {brand}",
        "ru": "Я согласен на публикацию этих данных в каталоге, на сайте и в каналах {brand}",
        "en": "I agree to publish this data in the {brand} directory, website and channels",
    },
    "f_save": {
        "uk": "Зберегти й надіслати на перевірку",
        "ru": "Сохранить и отправить на проверку",
        "en": "Save and send for review",
    },
    "f_need_contact": {
        "uk": "Потрібен хоча б один контакт: телефон, Telegram, Instagram або сайт.",
        "ru": "Нужен хотя бы один контакт: телефон, Telegram, Instagram или сайт.",
        "en": "At least one contact is needed: phone, Telegram, Instagram or website.",
    },
    "f_two_phones": {
        "uk": "Тут поміщається один номер. Другий можна написати в описі.",
        "ru": "Здесь помещается один номер. Второй можно написать в описании.",
        "en": "This field takes one number. Add the second one to the description.",
    },
    "f_bad_phone": {
        "uk": "Це не схоже на номер телефону. Приклад: +36 30 123 4567. Якщо телефону немає — залиште поле порожнім.",
        "ru": "Это не похоже на номер телефона. Пример: +36 30 123 4567. Если телефона нет — оставьте поле пустым.",
        "en": "That doesn't look like a phone number. Example: +36 30 123 4567. No phone? Leave the field empty.",
    },
    # отправка анкеты со страницы (form.js): {n}, {name}, {size}, {limit}, {code} подставляет страница
    "send_preparing": {"uk": "Готуємо фото…", "ru": "Готовим фото…", "en": "Preparing photos…"},
    "send_progress": {"uk": "Надсилаємо… {n}%", "ru": "Отправляем… {n}%", "en": "Sending… {n}%"},
    "send_saving": {"uk": "Зберігаємо…", "ru": "Сохраняем…", "en": "Saving…"},
    "send_retry": {
        "uk": "Зв'язок перервався, пробуємо ще раз…",
        "ru": "Связь прервалась, пробуем ещё раз…",
        "en": "The connection dropped, trying again…",
    },
    "send_lost": {
        "uk": "Не вдалося надіслати: немає зв'язку із сайтом. Усе, що ви ввели, на місці — перевірте інтернет і натисніть кнопку ще раз.",
        "ru": "Не получилось отправить: нет связи с сайтом. Всё, что вы ввели, на месте — проверьте интернет и нажмите кнопку ещё раз.",
        "en": "Could not send: no connection to the site. Everything you entered is still here — check your internet and press the button again.",
    },
    "send_failed": {
        "uk": "Сайт відповів помилкою ({code}). Усе, що ви ввели, на місці — спробуйте ще раз за хвилину.",
        "ru": "Сайт ответил ошибкой ({code}). Всё, что вы ввели, на месте — попробуйте ещё раз через минуту.",
        "en": "The site answered with an error ({code}). Everything you entered is still here — try again in a minute.",
    },
    "send_fix": {"uk": "Виправте, будь ласка:", "ru": "Исправьте, пожалуйста:", "en": "Please fix:"},
    "send_big_photo": {
        "uk": "Фото «{name}» завелике: {size} МБ, а можна до {limit} МБ.",
        "ru": "Фото «{name}» слишком большое: {size} МБ, а можно до {limit} МБ.",
        "en": "Photo “{name}” is too large: {size} MB, the limit is {limit} MB.",
    },
    "send_big_video": {
        "uk": "Відео «{name}» важить {size} МБ, а можна до {limit} МБ. Обріжте його або виберіть коротше.",
        "ru": "Видео «{name}» весит {size} МБ, а можно до {limit} МБ. Обрежьте его или выберите покороче.",
        "en": "Video “{name}” is {size} MB, the limit is {limit} MB. Trim it or pick a shorter one.",
    },
    "send_unreadable": {
        "uk": "Браузер втратив доступ до файлу «{name}». Виберіть фото та відео ще раз.",
        "ru": "Браузер потерял доступ к файлу «{name}». Выберите фото и видео заново.",
        "en": "The browser lost access to the file “{name}”. Please choose the photos and videos again.",
    },
    "f_too_many_photos": {"uk": "Максимум 5 фото.", "ru": "Максимум 5 фото.", "en": "5 photos maximum."},
    "f_too_many_videos": {"uk": "Максимум 2 відео.", "ru": "Максимум 2 видео.", "en": "2 videos maximum."},
    "f_bad_photo": {
        "uk": "Файл «{name}» — не фото JPG/PNG або більший за 10 МБ.",
        "ru": "Файл «{name}» — не фото JPG/PNG или больше 10 МБ.",
        "en": "“{name}” is not a JPG/PNG photo or is larger than 10 MB.",
    },
    "f_bad_video": {
        "uk": "Файл «{name}» — не відео MP4/MOV або більший за 20 МБ.",
        "ru": "Файл «{name}» — не видео MP4/MOV или больше 20 МБ.",
        "en": "“{name}” is not an MP4/MOV video or is larger than 20 MB.",
    },
    "form_live_note": {
        "uk": "Після збереження оголошення одразу з'явиться на сайті.",
        "ru": "После сохранения объявление сразу появится на сайте.",
        "en": "After saving, the listing appears on the site right away.",
    },
    "f_save_live": {"uk": "Зберегти й опублікувати", "ru": "Сохранить и опубликовать", "en": "Save and publish"},
    "published_new": {
        "uk": "Оголошення опубліковано.",
        "ru": "Объявление опубликовано.",
        "en": "Your listing is published.",
    },
    "published_edit": {
        "uk": "Зміни збережено й опубліковано.",
        "ru": "Изменения сохранены и опубликованы.",
        "en": "Changes saved and published.",
    },
    "saved_new": {
        "uk": "Оголошення надіслано на перевірку. Ми повідомимо вас у Telegram.",
        "ru": "Объявление отправлено на проверку. Мы сообщим вам в Telegram.",
        "en": "Your listing was sent for review. We'll let you know in Telegram.",
    },
    "saved_edit": {
        "uk": "Зміни збережено й надіслано на перевірку.",
        "ru": "Изменения сохранены и отправлены на проверку.",
        "en": "Changes saved and sent for review.",
    },
    "visibility_hidden": {"uk": "Картку приховано.", "ru": "Карточка скрыта.", "en": "The listing is hidden."},
    "visibility_shown": {
        "uk": "Картку знову видно.",
        "ru": "Карточка снова видна.",
        "en": "The listing is visible again.",
    },
    # --- фильтры и карта ---
    "filter_speaks": {"uk": "Говорять", "ru": "Говорят", "en": "Speaks"},
    "filter_any": {"uk": "Будь-яка мова", "ru": "Любой язык", "en": "Any language"},
    "filter_any_value": {"uk": "Не важливо", "ru": "Не важно", "en": "Any"},
    "filter_verified": {"uk": "Лише перевірені", "ru": "Только проверенные", "en": "Verified only"},
    "filter_rating": {"uk": "Рейтинг від 4★", "ru": "Рейтинг от 4★", "en": "Rating 4★+"},
    "filter_apply": {"uk": "Застосувати", "ru": "Применить", "en": "Apply"},
    "filter_reset": {"uk": "Скинути", "ru": "Сбросить", "en": "Reset"},
    "map_title": {"uk": "Карта закладів", "ru": "Карта заведений", "en": "Map of businesses"},
    "map_hint": {
        "uk": "На карті — заклади з адресою. Майстри без адреси (виїзд, онлайн) є в розділах каталогу.",
        "ru": "На карте — заведения с адресом. Мастера без адреса (выезд, онлайн) есть в разделах каталога.",
        "en": "The map shows businesses with an address. Mobile and online services are in the catalogue sections.",
    },
    "map_all_sections": {"uk": "Усі розділи", "ru": "Все разделы", "en": "All categories"},
    "map_empty": {
        "uk": "Поки немає закладів з адресою на карті.",
        "ru": "Пока нет заведений с адресом на карте.",
        "en": "No businesses with an address on the map yet.",
    },
    "photo_alt": {"uk": "Фото: {name}", "ru": "Фото: {name}", "en": "Photo: {name}"},
    # --- бот-помощник: подписка на раздел, напоминание о событии, жалобы, заявки, вход из Telegram ---
    "subscribe_btn": {"uk": "Підписатися на нові", "ru": "Подписаться на новые", "en": "Follow new listings"},
    "subscribe_hint": {
        "uk": "Нові оголошення цього розділу приходитимуть вам у Telegram",
        "ru": "Новые объявления этого раздела будут приходить вам в Telegram",
        "en": "New listings from this section will be sent to you on Telegram",
    },
    "remind_btn": {"uk": "Нагадати в Telegram", "ru": "Напомнить в Telegram", "en": "Remind me on Telegram"},
    "complain": {"uk": "Поскаржитися на оголошення", "ru": "Пожаловаться на объявление", "en": "Report this listing"},
    "complain_review": {"uk": "Поскаржитися", "ru": "Пожаловаться", "en": "Report"},
    "complain_reason": {"uk": "Що не так?", "ru": "Что не так?", "en": "What is wrong?"},
    "complain_spam": {"uk": "Спам або обман", "ru": "Спам или обман", "en": "Spam or scam"},
    "complain_wrong": {"uk": "Неправильні дані", "ru": "Неверные данные", "en": "Wrong information"},
    "complain_closed": {
        "uk": "Більше не працює / неактуально",
        "ru": "Больше не работает / неактуально",
        "en": "Closed / out of date",
    },
    "complain_offensive": {"uk": "Образи", "ru": "Оскорбления", "en": "Offensive content"},
    "complain_other": {"uk": "Інше", "ru": "Другое", "en": "Other"},
    "complain_text": {
        "uk": "Кілька слів, якщо хочете",
        "ru": "Пара слов, если хотите",
        "en": "A few words, if you like",
    },
    "complain_send": {"uk": "Надіслати", "ru": "Отправить", "en": "Send"},
    "complain_sent": {
        "uk": "Дякуємо! Скаргу надіслано модератору.",
        "ru": "Спасибо! Жалоба отправлена модератору.",
        "en": "Thank you! Your report was sent to a moderator.",
    },
    "complain_error": {
        "uk": "Не вдалося надіслати скаргу.",
        "ru": "Не удалось отправить жалобу.",
        "en": "Could not send the report.",
    },
    "promo_verified_btn": {
        "uk": "Хочу знак «Перевірено»",
        "ru": "Хочу знак «Проверено»",
        "en": "I want the “Verified” badge",
    },
    "promo_partner_btn": {"uk": "Хочу партнерство", "ru": "Хочу партнёрство", "en": "I want a partnership"},
    "promo_sent": {
        "uk": "Заявку надіслано. Ми напишемо вам у Telegram.",
        "ru": "Заявка отправлена. Мы напишем вам в Telegram.",
        "en": "Your request is sent. We will message you on Telegram.",
    },
    "promo_waiting": {
        "uk": "Заявку на просування надіслано — напишемо вам у Telegram.",
        "ru": "Заявка на продвижение отправлена — напишем вам в Telegram.",
        "en": "Your promotion request is sent — we will message you on Telegram.",
    },
    "app_wait": {
        "uk": "Входимо через Telegram…",
        "ru": "Входим через Telegram…",
        "en": "Signing you in with Telegram…",
    },
    "app_fallback": {
        "uk": "Не вдалося увійти автоматично. Сайт можна відкрити у браузері:",
        "ru": "Не получилось войти автоматически. Сайт можно открыть в браузере:",
        "en": "Could not sign you in automatically. You can open the website in your browser:",
    },
    "app_open": {"uk": "Відкрити сайт", "ru": "Открыть сайт", "en": "Open the website"},
    # --- снятое объявление, лимит, превью ---
    "gone_job_closed": {
        "uk": "Вакансію закрито: роботодавець уже знайшов людину.",
        "ru": "Вакансия закрыта: работодатель уже нашёл человека.",
        "en": "This job is closed: the employer has already found someone.",
    },
    "gone_housing_closed": {
        "uk": "Житло вже здано або продано.",
        "ru": "Жильё уже сдано или продано.",
        "en": "This place has already been let or sold.",
    },
    "gone_closed": {
        "uk": "Власник закрив оголошення.",
        "ru": "Владелец закрыл объявление.",
        "en": "The owner has closed this listing.",
    },
    "gone_event_over": {"uk": "Подія вже минула.", "ru": "Событие уже прошло.", "en": "This event is over."},
    "gone_expired": {
        "uk": "Строк показу оголошення минув.",
        "ru": "Срок показа объявления истёк.",
        "en": "This listing has expired.",
    },
    "gone_updating": {
        "uk": "Оголошення оновлюється і скоро повернеться після перевірки.",
        "ru": "Объявление обновляется и скоро вернётся после проверки.",
        "en": "This listing is being updated and will be back after review.",
    },
    "gone_removed": {
        "uk": "Оголошення знято з каталогу.",
        "ru": "Объявление снято с каталога.",
        "en": "This listing has been removed from the directory.",
    },
    "gone_back": {"uk": "Інші в розділі", "ru": "Другие в разделе", "en": "More in"},
    "similar_title": {"uk": "Схожі оголошення", "ru": "Похожие объявления", "en": "Similar listings"},
    "limit_per_day": {
        "uk": "За добу можна додати не більше {count} оголошень. Спробуйте завтра або напишіть нам.",
        "ru": "За сутки можно добавить не больше {count} объявлений. Попробуйте завтра или напишите нам.",
        "en": "You can add up to {count} listings a day. Try again tomorrow or contact us.",
    },
    # визитка сайта (картинка-превью ссылки): строка под заголовком и приглашение бизнесу.
    # Числа страниц и городов на визитке не показываем (решение от 9 декабря 2026).
    "og_site_langs": {
        "uk": "Українською, російською та англійською",
        "ru": "На украинском, русском и английском",
        "en": "In Ukrainian, Russian and English",
    },
    "og_site_cta": {
        "uk": "Додати свій бізнес — безкоштовно",
        "ru": "Добавить свой бизнес — бесплатно",
        "en": "Add your business — it's free",
    },
    "list_description": {
        "uk": "{title} · {place} — оголошень: {count}. Контакти, адреси, ціни й відгуки українською, російською та англійською.",
        "ru": "{title} · {place} — объявлений: {count}. Контакты, адреса, цены и отзывы на русском, украинском и английском.",
        "en": "{title} · {place} — {count} listings. Contacts, addresses, prices and reviews in English, Ukrainian and Russian.",
    },
    # --- главная: ряды по типам ---
    "home_events": {"uk": "Найближчі події", "ru": "Ближайшие события", "en": "Upcoming events"},
    "new_title_rest": {
        "uk": "Нові заклади й послуги",
        "ru": "Новые заведения и услуги",
        "en": "New places and services",
    },
    "see_all": {"uk": "Усі", "ru": "Все", "en": "See all"},
    "offers_all": {"uk": "Усі пропозиції", "ru": "Все предложения", "en": "All offers"},
    # --- фильтры и сортировка ---
    "filter_salary": {"uk": "Зарплата від", "ru": "Зарплата от", "en": "Salary from"},
    "filter_nolang": {"uk": "Без знання мови", "ru": "Без знания языка", "en": "No language needed"},
    "filter_with_housing": {"uk": "З житлом", "ru": "С жильём", "en": "Housing provided"},
    "filter_price_max": {"uk": "Ціна до", "ru": "Цена до", "en": "Price up to"},
    "filter_rooms": {"uk": "Кімнат", "ru": "Комнат", "en": "Rooms"},
    "rooms_min": {"uk": "від {n}", "ru": "от {n}", "en": "{n}+"},
    "filter_kids": {"uk": "Можна з дітьми", "ru": "Можно с детьми", "en": "Kids welcome"},
    "filter_pets": {"uk": "Можна з тваринами", "ru": "Можно с животными", "en": "Pets allowed"},
    "filter_furnished": {"uk": "З меблями", "ru": "С мебелью", "en": "Furnished"},
    "filter_when": {"uk": "Коли", "ru": "Когда", "en": "When"},
    "when_today": {"uk": "Сьогодні", "ru": "Сегодня", "en": "Today"},
    "when_weekend": {"uk": "На вихідних", "ru": "На выходных", "en": "This weekend"},
    "when_week": {"uk": "Цього тижня", "ru": "На этой неделе", "en": "Next 7 days"},
    "filter_free": {"uk": "Безкоштовно", "ru": "Бесплатно", "en": "Free"},
    "filter_sort": {"uk": "Сортування", "ru": "Сортировка", "en": "Sort"},
    "sort_rating": {"uk": "За рейтингом", "ru": "По рейтингу", "en": "Top rated"},
    "sort_new": {"uk": "Спочатку нові", "ru": "Сначала новые", "en": "Newest"},
    "sort_date": {"uk": "За датою", "ru": "По дате", "en": "By date"},
    "sort_salary": {"uk": "Вища зарплата", "ru": "Выше зарплата", "en": "Highest salary"},
    "sort_cheap": {"uk": "Спочатку дешевші", "ru": "Сначала дешевле", "en": "Cheapest first"},
    "sort_expensive": {"uk": "Спочатку дорожчі", "ru": "Сначала дороже", "en": "Most expensive first"},
    # --- сохранённые ---
    "share_btn": {"uk": "Поділитися", "ru": "Поделиться", "en": "Share"},
    "share_copied": {"uk": "Посилання скопійовано", "ru": "Ссылка скопирована", "en": "Link copied"},
    "save_btn": {"uk": "Зберегти", "ru": "Сохранить", "en": "Save"},
    "saved_btn": {"uk": "Збережено", "ru": "Сохранено", "en": "Saved"},
    "saved_ok": {
        "uk": "Збережено. Список — у кабінеті.",
        "ru": "Сохранено. Список — в кабинете.",
        "en": "Saved. Find it in your account.",
    },
    "saved_title": {"uk": "Збережені", "ru": "Сохранённые", "en": "Saved"},
    "saved_empty": {
        "uk": "Тут з'являться оголошення, які ви збережете кнопкою «☆ Зберегти».",
        "ru": "Здесь появятся объявления, которые вы сохраните кнопкой «☆ Сохранить».",
        "en": "Listings you save with “☆ Save” will appear here.",
    },
    # --- статистика ---
    "cabinet_month": {"uk": "За 30 днів переглядів", "ru": "За 30 дней просмотров", "en": "Views in 30 days"},
    "cabinet_contacts": {"uk": "відкрили контакти", "ru": "открыли контакты", "en": "contact clicks"},
    "stats_link": {"uk": "Статистика", "ru": "Статистика", "en": "Statistics"},
    "stats_title": {"uk": "Статистика", "ru": "Статистика", "en": "Statistics"},
    "stats_views_12": {"uk": "переглядів за 12 тижнів", "ru": "просмотров за 12 недель", "en": "views in 12 weeks"},
    "stats_contacts_12": {
        "uk": "разів відкрили контакти",
        "ru": "раз открыли контакты",
        "en": "contact clicks in 12 weeks",
    },
    "stats_views_all": {"uk": "переглядів за весь час", "ru": "просмотров за всё время", "en": "views in total"},
    "stats_week": {"uk": "Тиждень з", "ru": "Неделя с", "en": "Week of"},
    "stats_views": {"uk": "Перегляди", "ru": "Просмотры", "en": "Views"},
    "stats_contacts": {"uk": "Відкрили контакти", "ru": "Открыли контакты", "en": "Contact clicks"},
    "stats_note": {
        "uk": "«Відкрили контакти» — скільки разів відвідувачі натиснули на телефон, Telegram, Instagram, сайт чи маршрут. Пошукові роботи не враховуються. Щоденний облік — з 25 листопада 2026.",
        "ru": "«Открыли контакты» — сколько раз посетители нажали на телефон, Telegram, Instagram, сайт или маршрут. Поисковые роботы не учитываются. Подневной учёт — с 25 ноября 2026.",
        "en": "“Contact clicks” counts how often visitors tapped the phone, Telegram, Instagram, website or directions. Search engine robots are not counted. Daily records start on 25 November 2026.",
    },
    # --- закрыть вакансию / жильё ---
    "close_job": {"uk": "Вакансію закрито", "ru": "Вакансия закрыта", "en": "Job filled"},
    "close_housing": {"uk": "Здано / продано", "ru": "Сдано / продано", "en": "Let / sold"},
    "closed_job": {
        "uk": "Вакансію закрито. Відвідувачі за старим посиланням побачать, що її закрито.",
        "ru": "Вакансия закрыта. Посетители по старой ссылке увидят, что она закрыта.",
        "en": "The job is closed. Visitors with an old link will see that it's filled.",
    },
    "closed_housing": {
        "uk": "Оголошення закрито: житло здано або продано.",
        "ru": "Объявление закрыто: жильё сдано или продано.",
        "en": "The listing is closed: the place is let or sold.",
    },
    "reopen": {"uk": "Відкрити знову", "ru": "Открыть снова", "en": "Reopen"},
    "reopened": {
        "uk": "Оголошення знову в каталозі на {days} днів.",
        "ru": "Объявление снова в каталоге на {days} дней.",
        "en": "The listing is back in the directory for {days} days.",
    },
    # --- ответ владельца на отзыв ---
    "reply_title": {"uk": "Відповідь власника", "ru": "Ответ владельца", "en": "Owner's reply"},
    "reply_btn": {"uk": "Відповісти", "ru": "Ответить", "en": "Reply"},
    "reply_edit": {"uk": "Змінити відповідь", "ru": "Изменить ответ", "en": "Edit reply"},
    "reply_placeholder": {
        "uk": "Подякуйте або поясніть. Щоб прибрати відповідь, зітріть текст.",
        "ru": "Поблагодарите или поясните. Чтобы убрать ответ, сотрите текст.",
        "en": "Say thanks or explain. To remove the reply, clear the text.",
    },
    "reply_send": {"uk": "Надіслати відповідь", "ru": "Отправить ответ", "en": "Post reply"},
    "reply_saved": {
        "uk": "Відповідь опубліковано. Автору відгуку повідомимо в Telegram.",
        "ru": "Ответ опубликован. Автору отзыва сообщим в Telegram.",
        "en": "Reply posted. We'll let the reviewer know on Telegram.",
    },
    "reply_removed": {"uk": "Відповідь прибрано.", "ru": "Ответ убран.", "en": "Reply removed."},
    # --- предложения партнёров ---
    "offers_title": {"uk": "Пропозиції партнерів", "ru": "Предложения партнёров", "en": "Partner offers"},
    "offers_lead": {
        "uk": "Знижки й подарунки, які партнери дають клієнтам {brand}. Скажіть, що знайшли їх тут.",
        "ru": "Скидки и подарки, которые партнёры дают клиентам {brand}. Скажите, что нашли их здесь.",
        "en": "Discounts and gifts our partners give {brand} customers. Mention you found them here.",
    },
    "offers_empty": {
        "uk": "Тут поки немає пропозицій. Хочете стати першим партнером?",
        "ru": "Здесь пока нет предложений. Хотите стать первым партнёром?",
        "en": "No offers here yet. Want to be the first partner?",
    },
    # --- заявка со страницы «Для бизнеса» ---
    "promo_form_title": {"uk": "Залишити заявку", "ru": "Оставить заявку", "en": "Send a request"},
    "promo_form_login": {
        "uk": "Увійдіть, щоб надіслати заявку: відповімо вам у Telegram.",
        "ru": "Войдите, чтобы отправить заявку: ответим вам в Telegram.",
        "en": "Sign in to send a request: we'll reply on Telegram.",
    },
    "promo_form_what": {"uk": "Що вас цікавить?", "ru": "Что вас интересует?", "en": "What are you interested in?"},
    "promo_kind_verified": {"uk": "Знак «Перевірено»", "ru": "Знак «Проверено»", "en": "Verified badge"},
    "promo_kind_partner": {"uk": "Партнерство", "ru": "Партнёрство", "en": "Partnership"},
    "promo_kind_ad": {"uk": "Реклама", "ru": "Реклама", "en": "Advertising"},
    "promo_form_listing": {"uk": "Для якого оголошення", "ru": "Для какого объявления", "en": "For which listing"},
    "promo_form_no_listing": {
        "uk": "Без оголошення (лише реклама)",
        "ru": "Без объявления (только реклама)",
        "en": "No listing (advertising only)",
    },
    "promo_form_send": {"uk": "Надіслати заявку", "ru": "Отправить заявку", "en": "Send request"},
    "promo_form_hint": {
        "uk": "Заявка прийде нам у Telegram, а ми напишемо вам і домовимося про деталі.",
        "ru": "Заявка придёт нам в Telegram, а мы напишем вам и договоримся о деталях.",
        "en": "The request reaches us on Telegram; we'll message you to agree on the details.",
    },
    "promo_need_listing": {
        "uk": "Для знаку «Перевірено» й партнерства оберіть своє оголошення.",
        "ru": "Для знака «Проверено» и партнёрства выберите своё объявление.",
        "en": "For the Verified badge or a partnership, choose your listing.",
    },
    # --- правила ---
    "rules_title": {"uk": "Правила розміщення", "ru": "Правила размещения", "en": "Listing rules"},
}


def tr(lang, key, **kwargs):
    variants = TEXTS[key]
    text = variants.get(lang) or variants["ru"]
    return text.format(**kwargs) if kwargs else text


def all_texts(lang, brand):
    """Все тексты на языке — для шаблонов ({{ T.hero_title }}). {brand} подставлен."""
    result = {}
    for key, variants in TEXTS.items():
        text = variants.get(lang) or variants["ru"]
        result[key] = text.replace("{brand}", brand)
    return result
