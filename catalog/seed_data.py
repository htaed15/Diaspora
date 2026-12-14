"""Стартовые данные: Венгрия, города, дерево категорий. Названия: (uk, ru, en)."""

COUNTRY_HU = {
    "code": "HU",
    "currency": "HUF",
    "names": ("Угорщина", "Венгрия", "Hungary"),
}

# (slug, uk, ru, en) — порядок списка = порядок в боте
CITIES_HU = [
    ("budapest", "Будапешт", "Будапешт", "Budapest"),
    ("debrecen", "Дебрецен", "Дебрецен", "Debrecen"),
    ("szeged", "Сегед", "Сегед", "Szeged"),
    ("miskolc", "Мішкольц", "Мишкольц", "Miskolc"),
    ("pecs", "Печ", "Печ", "Pécs"),
    ("gyor", "Дьйор", "Дьёр", "Győr"),
    ("nyiregyhaza", "Ньїредьгаза", "Ньиредьхаза", "Nyíregyháza"),
    ("kecskemet", "Кечкемет", "Кечкемет", "Kecskemét"),
    ("szekesfehervar", "Секешфегервар", "Секешфехервар", "Székesfehérvár"),
    ("szombathely", "Сомбатгей", "Сомбатхей", "Szombathely"),
    ("szolnok", "Сольнок", "Сольнок", "Szolnok"),
    ("tatabanya", "Татабанья", "Татабанья", "Tatabánya"),
    ("kaposvar", "Капошвар", "Капошвар", "Kaposvár"),
    ("eger", "Егер", "Эгер", "Eger"),
    ("veszprem", "Веспрем", "Веспрем", "Veszprém"),
    ("sopron", "Шопрон", "Шопрон", "Sopron"),
    ("other", "Інше місто", "Другой город", "Other city"),
]

# Каталог: надраздел → раздел → подкатегории. Порядок списков = порядок на сайте и в боте.
# Надраздел: (slug, emoji, (uk, ru, en), [раздел, ...])
# Раздел: (slug, emoji, (uk, ru, en), [(slug, (uk, ru, en)), ...]) — подкатегорий может не быть.
# Дерево утверждено 26.11.2026 (документ «Diasporain — структура каталога»). Слаги прежних разделов
# и подкатегорий не меняются, поэтому адреса их страниц остаются прежними.
# «Другое» в анкете — это сам раздел: объявление без подходящего подраздела стоит в разделе.
CATALOG = [
    (
        "venues",
        "🏪",
        ("Заклади", "Заведения", "Venues"),
        [
            (
                "cafes",
                "",
                ("Кафе й ресторани", "Кафе и рестораны", "Cafes & restaurants"),
                [
                    ("restaurants", ("Ресторани й кафе", "Рестораны и кафе", "Restaurants & cafes")),
                    (
                        "coffee-shops",
                        ("Кав'ярні й кондитерські", "Кофейни и кондитерские", "Coffee shops & patisseries"),
                    ),
                    (
                        "home-cooking",
                        (
                            "Домашня кухня: борщ, вареники, пельмені",
                            "Домашняя кухня: борщ, вареники, пельмени",
                            "Home cooking: borscht, varenyky, pelmeni",
                        ),
                    ),
                    (
                        "ethnic-cuisine",
                        (
                            "Грузинська, узбецька, східна кухня",
                            "Грузинская, узбекская, восточная кухня",
                            "Georgian, Uzbek & Eastern cuisine",
                        ),
                    ),
                    ("sushi-pizza", ("Суші й піца", "Суши и пицца", "Sushi & pizza")),
                    ("fast-food", ("Фастфуд і шаурма", "Фастфуд и шаурма", "Fast food & shawarma")),
                    ("bars", ("Бари, паби, кальянні", "Бары, пабы, кальянные", "Bars, pubs & hookah lounges")),
                    ("food-delivery", ("Доставка їжі", "Доставка еды", "Food delivery")),
                    ("canteens", ("Їдальні й обіди", "Столовые и обеды", "Canteens & set lunches")),
                ],
            ),
            (
                "food",
                "🍽",
                ("Продукти й їжа на замовлення", "Продукты и еда на заказ", "Groceries & food to order"),
                [
                    ("groceries", ("Продукти з дому", "Продукты из дома", "Food from home")),
                    (
                        "deli",
                        (
                            "М'ясо, риба, ікра, делікатеси",
                            "Мясо, рыба, икра, деликатесы",
                            "Meat, fish, caviar & delicacies",
                        ),
                    ),
                    ("bakery", ("Випічка й торти", "Выпечка и торты", "Bakery & cakes")),
                    (
                        "cakes-to-order",
                        ("Торти й десерти на замовлення", "Торты и десерты на заказ", "Cakes & desserts to order"),
                    ),
                    (
                        "homemade-food",
                        (
                            "Домашня їжа й напівфабрикати на замовлення",
                            "Домашняя еда и полуфабрикаты на заказ",
                            "Homemade meals & dumplings to order",
                        ),
                    ),
                    ("catering", ("Кейтеринг і фуршети", "Кейтеринг и фуршеты", "Catering & buffets")),
                    (
                        "farm-products",
                        ("Фермерські продукти й ринки", "Фермерские продукты и рынки", "Farm produce & markets"),
                    ),
                    ("sweets-tea", ("Солодощі, чай, кава", "Сладости, чай, кофе", "Sweets, tea & coffee")),
                ],
            ),
            (
                "shops",
                "🛍",
                ("Магазини", "Магазины", "Shops"),
                [
                    ("clothes", ("Одяг і взуття", "Одежда и обувь", "Clothes & shoes")),
                    ("kids-goods", ("Дитячі товари", "Детские товары", "Kids' goods")),
                    ("cosmetics", ("Косметика й парфумерія", "Косметика и парфюмерия", "Cosmetics & perfume")),
                    (
                        "beauty-supplies",
                        ("Матеріали для б'юті-майстрів", "Материалы для бьюти-мастеров", "Supplies for beauty pros"),
                    ),
                    ("flowers-gifts", ("Квіти й подарунки", "Цветы и подарки", "Flowers & gifts")),
                    ("home-goods", ("Дім, меблі, текстиль", "Дом, мебель, текстиль", "Home, furniture & textiles")),
                    ("electronics", ("Техніка й електроніка", "Техника и электроника", "Electronics")),
                    (
                        "books-toys",
                        ("Книги, іграшки, канцтовари", "Книги, игрушки, канцтовары", "Books, toys & stationery"),
                    ),
                    ("pet-shops", ("Зоотовари", "Зоотовары", "Pet supplies")),
                    (
                        "ukrainian-goods",
                        ("Українські товари й сувеніри", "Украинские товары и сувениры", "Ukrainian goods & souvenirs"),
                    ),
                    (
                        "second-hand",
                        ("Секонд-хенд і комісійні", "Секонд-хенд и комиссионные", "Second-hand & consignment"),
                    ),
                    (
                        "online-shops",
                        (
                            "Інтернет-магазини з доставкою",
                            "Интернет-магазины с доставкой",
                            "Online shops with delivery",
                        ),
                    ),
                    ("other-shops", ("Інші магазини", "Другие магазины", "Other shops")),
                ],
            ),
            (
                "leisure",
                "🎉",
                ("Відпочинок і розваги", "Отдых и развлечения", "Leisure & entertainment"),
                [
                    ("sauna", ("Сауни й лазні", "Сауны и бани", "Saunas & baths")),
                    ("spa", ("СПА й велнес", "СПА и велнес", "Spa & wellness")),
                    ("clubs-karaoke", ("Клуби й караоке", "Клубы и караоке", "Clubs & karaoke")),
                    (
                        "quests-bowling",
                        ("Квести, боулінг, більярд", "Квесты, боулинг, бильярд", "Escape rooms, bowling & billiards"),
                    ),
                    ("play-centers", ("Дитячі ігрові центри", "Детские игровые центры", "Kids' play centres")),
                    (
                        "recreation-fishing",
                        ("Бази відпочинку й риболовля", "Базы отдыха и рыбалка", "Holiday camps & fishing"),
                    ),
                    ("venue-rental", ("Оренда залів і лофтів", "Аренда залов и лофтов", "Halls & lofts for rent")),
                ],
            ),
            (
                "sport",
                "",
                ("Спорт і фітнес", "Спорт и фитнес", "Sport & fitness"),
                [
                    (
                        "gyms",
                        ("Фітнес-клуби й тренажерні зали", "Фитнес-клубы и тренажёрные залы", "Gyms & fitness clubs"),
                    ),
                    ("personal-trainers", ("Персональні тренери", "Персональные тренеры", "Personal trainers")),
                    ("yoga-pilates", ("Йога й пілатес", "Йога и пилатес", "Yoga & pilates")),
                    ("dance", ("Танці", "Танцы", "Dance")),
                    ("martial-arts", ("Єдиноборства й бокс", "Единоборства и бокс", "Martial arts & boxing")),
                    ("swimming", ("Плавання й басейни", "Плавание и бассейны", "Swimming & pools")),
                    (
                        "team-sports",
                        (
                            "Футбол, волейбол, командні ігри",
                            "Футбол, волейбол, командные игры",
                            "Football, volleyball & team sports",
                        ),
                    ),
                    ("kids-sport", ("Дитячі секції", "Детские секции", "Kids' sports clubs")),
                ],
            ),
            (
                "organizations",
                "",
                ("Громада й організації", "Сообщество и организации", "Community & organisations"),
                [
                    ("embassies", ("Посольства й консульства", "Посольства и консульства", "Embassies & consulates")),
                    (
                        "ngos",
                        ("Громадські організації й фонди", "Общественные организации и фонды", "NGOs & foundations"),
                    ),
                    (
                        "cultural-centers",
                        (
                            "Культурні центри й бібліотеки",
                            "Культурные центры и библиотеки",
                            "Cultural centres & libraries",
                        ),
                    ),
                    ("parishes", ("Храми й парафії", "Храмы и приходы", "Churches & parishes")),
                    (
                        "help-centers",
                        ("Центри допомоги й волонтери", "Центры помощи и волонтёры", "Help centres & volunteers"),
                    ),
                ],
            ),
        ],
    ),
    (
        "masters",
        "🛠",
        ("Майстри", "Мастера", "Specialists"),
        [
            (
                "beauty",
                "💇",
                ("Краса", "Красота", "Beauty"),
                [
                    ("hairdressers", ("Перукарі", "Парикмахеры", "Hairdressers")),
                    ("hair-coloring", ("Фарбування волосся", "Окрашивание волос", "Hair colouring")),
                    ("hair-treatment", ("Тритментологи", "Тритментологи", "Hair treatment specialists")),
                    ("hair-extensions", ("Нарощування волосся", "Наращивание волос", "Hair extensions")),
                    ("barbers", ("Барбери й барбершопи", "Барберы и барбершопы", "Barbers")),
                    ("nails", ("Манікюр і педикюр", "Маникюр и педикюр", "Nails")),
                    ("brows-lashes", ("Брови й вії", "Брови и ресницы", "Brows & lashes")),
                    ("sugaring-wax", ("Шугаринг і віск", "Шугаринг и воск", "Sugaring & waxing")),
                    (
                        "laser-hair-removal",
                        (
                            "Лазерна й електроепіляція",
                            "Лазерная и электроэпиляция",
                            "Laser hair removal & electrolysis",
                        ),
                    ),
                    ("cosmetology", ("Косметологи", "Косметологи", "Cosmetologists")),
                    ("makeup", ("Візажисти", "Визажисты", "Makeup artists")),
                    ("permanent-makeup", ("Перманентний макіяж", "Перманентный макияж", "Permanent makeup")),
                    ("tattoo", ("Тату й пірсинг", "Тату и пирсинг", "Tattoo & piercing")),
                    ("massage", ("Масаж", "Массаж", "Massage")),
                    ("beauty-salons", ("Салони краси", "Салоны красоты", "Beauty salons")),
                    ("beauty-models", ("Моделі для майстрів", "Модели для мастеров", "Models for beauty pros")),
                    ("beauty-courses", ("Курси для майстрів", "Курсы для мастеров", "Courses for beauty pros")),
                ],
            ),
            (
                "home",
                "🏠",
                ("Дім і ремонт", "Дом и ремонт", "Home & repair"),
                [
                    (
                        "renovation",
                        ("Ремонт квартир і оздоблення", "Ремонт квартир и отделка", "Renovation & finishing"),
                    ),
                    ("handyman", ("Майстер на годину", "Мастер на час", "Handyman")),
                    ("plumbers", ("Сантехніки", "Сантехники", "Plumbers")),
                    ("electricians", ("Електрики", "Электрики", "Electricians")),
                    (
                        "tiling-painting",
                        (
                            "Плитка, фарбування, штукатурка",
                            "Плитка, покраска, штукатурка",
                            "Tiling, painting & plastering",
                        ),
                    ),
                    ("floors-windows-doors", ("Підлога, вікна, двері", "Полы, окна, двери", "Floors, windows & doors")),
                    (
                        "furniture",
                        (
                            "Меблі: збирання й виготовлення",
                            "Мебель: сборка и изготовление",
                            "Furniture assembly & making",
                        ),
                    ),
                    ("hvac", ("Кондиціонери й опалення", "Кондиционеры и отопление", "Air conditioning & heating")),
                    ("cleaning", ("Прибирання й клінінг", "Уборка и клининг", "Cleaning")),
                    (
                        "upholstery-cleaning",
                        ("Хімчистка меблів і килимів", "Химчистка мебели и ковров", "Upholstery & carpet cleaning"),
                    ),
                    ("garden", ("Сад і двір", "Сад и двор", "Garden & yard")),
                    ("locksmiths", ("Замки й відкриття дверей", "Замки и вскрытие дверей", "Locksmiths")),
                    ("pest-control", ("Дезінсекція", "Дезинсекция", "Pest control")),
                ],
            ),
            (
                "tech-repair",
                "",
                ("Ремонт техніки", "Ремонт техники", "Device repair"),
                [
                    ("phone-repair", ("Телефони й планшети", "Телефоны и планшеты", "Phones & tablets")),
                    ("computer-repair", ("Комп'ютери й ноутбуки", "Компьютеры и ноутбуки", "Computers & laptops")),
                    ("appliance-repair", ("Побутова техніка", "Бытовая техника", "Home appliances")),
                    ("tv-repair", ("Телевізори й електроніка", "Телевизоры и электроника", "TVs & electronics")),
                    (
                        "internet-setup",
                        (
                            "Інтернет, Wi-Fi, ТБ: налаштування",
                            "Интернет, Wi-Fi, ТВ: настройка",
                            "Internet, Wi-Fi & TV setup",
                        ),
                    ),
                    ("bike-repair", ("Велосипеди й самокати", "Велосипеды и самокаты", "Bikes & scooters")),
                ],
            ),
            (
                "auto",
                "🚗",
                ("Авто", "Авто", "Cars"),
                [
                    ("car-service", ("Автосервіс і СТО", "Автосервис и СТО", "Car service & repair")),
                    (
                        "car-diagnostics",
                        ("Діагностика й автоелектрика", "Диагностика и автоэлектрика", "Diagnostics & auto electrics"),
                    ),
                    (
                        "body-repair",
                        ("Кузовний ремонт і фарбування", "Кузовной ремонт и покраска", "Body repair & paint"),
                    ),
                    ("tires", ("Шиномонтаж", "Шиномонтаж", "Tire service")),
                    ("car-wash", ("Автомийка й детейлінг", "Автомойка и детейлинг", "Car wash & detailing")),
                    (
                        "tow-truck",
                        ("Евакуатор і допомога на дорозі", "Эвакуатор и помощь на дороге", "Towing & roadside help"),
                    ),
                    (
                        "car-registration",
                        ("Техогляд і реєстрація", "Техосмотр и постановка на учёт", "Inspection & registration"),
                    ),
                    ("car-import", ("Підбір і пригін авто", "Подбор и пригон авто", "Car sourcing & import")),
                    ("car-parts", ("Автозапчастини", "Автозапчасти", "Car parts")),
                    (
                        "driving-school",
                        ("Автошколи й інструктори", "Автошколы и инструкторы", "Driving schools & instructors"),
                    ),
                ],
            ),
            (
                "clothing-services",
                "",
                ("Одяг і речі", "Одежда и вещи", "Clothes & belongings"),
                [
                    ("tailoring", ("Пошиття й ремонт одягу", "Пошив и ремонт одежды", "Tailoring & alterations")),
                    ("shoe-repair", ("Ремонт взуття й сумок", "Ремонт обуви и сумок", "Shoe & bag repair")),
                    ("dry-cleaning", ("Хімчистка й пральня", "Химчистка и прачечная", "Dry cleaning & laundry")),
                    ("jewelers", ("Ювеліри й ремонт годинників", "Ювелиры и ремонт часов", "Jewellers & watch repair")),
                    ("key-cutting", ("Виготовлення ключів", "Изготовление ключей", "Key cutting")),
                    ("handmade", ("Ручна робота на замовлення", "Ручная работа на заказ", "Handmade to order")),
                ],
            ),
            (
                "photo-video",
                "",
                ("Фото й відео", "Фото и видео", "Photo & video"),
                [
                    (
                        "portrait-photo",
                        ("Сімейна й портретна зйомка", "Семейная и портретная съёмка", "Family & portrait photography"),
                    ),
                    ("wedding-photo", ("Весілля й свята", "Свадьбы и праздники", "Weddings & celebrations")),
                    (
                        "business-photo",
                        (
                            "Зйомка для бізнесу й соцмереж",
                            "Съёмка для бизнеса и соцсетей",
                            "Business & social media shoots",
                        ),
                    ),
                    ("videography", ("Відеозйомка й монтаж", "Видеосъёмка и монтаж", "Video & editing")),
                    ("id-photos", ("Фото на документи", "Фото на документы", "ID & passport photos")),
                ],
            ),
            (
                "pets",
                "",
                ("Тварини", "Животные", "Pets"),
                [
                    ("grooming", ("Грумінг", "Груминг", "Grooming")),
                    ("vets", ("Ветеринари й ветклініки", "Ветеринары и ветклиники", "Vets & clinics")),
                    ("pet-sitting", ("Перетримка й вигул", "Передержка и выгул", "Pet sitting & walking")),
                    ("dog-training", ("Дресирування", "Дрессировка", "Dog training")),
                ],
            ),
        ],
    ),
    (
        "services",
        "💼",
        ("Послуги", "Услуги", "Services"),
        [
            (
                "documents",
                "",
                ("Документи й переклади", "Документы и переводы", "Documents & translation"),
                [
                    (
                        "residence-permit",
                        (
                            "Посвідка на проживання й дозвіл на роботу",
                            "ВНЖ и разрешение на работу",
                            "Residence & work permits",
                        ),
                    ),
                    ("temporary-protection", ("Тимчасовий захист", "Временная защита", "Temporary protection")),
                    (
                        "address-card-taj",
                        (
                            "Адресна картка, TAJ, податковий номер",
                            "Адресная карта, TAJ, налоговый номер",
                            "Address card, TAJ & tax number",
                        ),
                    ),
                    (
                        "permanent-residence",
                        (
                            "Постійне проживання й громадянство",
                            "ПМЖ и гражданство",
                            "Permanent residence & citizenship",
                        ),
                    ),
                    ("diploma-recognition", ("Визнання дипломів", "Подтверждение дипломов", "Diploma recognition")),
                    (
                        "license-exchange",
                        ("Обмін водійських прав", "Обмен водительских прав", "Driving licence exchange"),
                    ),
                    (
                        "ukraine-documents",
                        (
                            "Документи з України й консульські питання",
                            "Документы из Украины и консульские вопросы",
                            "Documents from Ukraine & consular matters",
                        ),
                    ),
                    (
                        "office-escort",
                        ("Супровід в установах", "Сопровождение в учреждениях", "Help at public offices"),
                    ),
                    ("translators", ("Перекладачі", "Переводчики", "Translators")),
                    ("certified-translation", ("Завірені переклади", "Заверенные переводы", "Certified translations")),
                ],
            ),
            (
                "services",
                "💼",
                ("Право, фінанси, бізнес", "Право, финансы, бизнес", "Law, finance & business"),
                [
                    ("lawyers", ("Юристи", "Юристы", "Lawyers")),
                    ("notaries", ("Нотаріуси", "Нотариусы", "Notaries")),
                    ("accountants", ("Бухгалтери", "Бухгалтеры", "Accountants")),
                    ("company-setup", ("Відкриття фірми й ФОП", "Открытие фирмы и ИП", "Company & sole trader setup")),
                    ("taxes", ("Податки й повернення податків", "Налоги и возврат налогов", "Taxes & tax refunds")),
                    ("insurance", ("Страхування", "Страхование", "Insurance")),
                    ("loans", ("Кредити й іпотека", "Кредиты и ипотека", "Loans & mortgages")),
                    ("real-estate", ("Рієлтори й нерухомість", "Риелторы и недвижимость", "Estate agents & property")),
                ],
            ),
            (
                "it-marketing",
                "",
                ("IT, реклама, дизайн", "IT, реклама, дизайн", "IT, marketing & design"),
                [
                    ("websites", ("Сайти й застосунки", "Сайты и приложения", "Websites & apps")),
                    ("smm", ("Реклама й SMM", "Реклама и SMM", "Advertising & SMM")),
                    ("design", ("Дизайн і логотипи", "Дизайн и логотипы", "Design & logos")),
                    ("copywriting", ("Тексти й копірайтинг", "Тексты и копирайтинг", "Copywriting")),
                ],
            ),
            (
                "health",
                "🩺",
                ("Здоров'я", "Здоровье", "Health"),
                [
                    ("doctors", ("Лікарі: терапевти й сімейні", "Врачи: терапевты и семейные", "GPs & family doctors")),
                    ("pediatricians", ("Педіатри", "Педиатры", "Paediatricians")),
                    ("gynecologists", ("Гінекологи", "Гинекологи", "Gynaecologists")),
                    ("dentists", ("Стоматологи", "Стоматологи", "Dentists")),
                    (
                        "psychologists",
                        ("Психологи й психотерапевти", "Психологи и психотерапевты", "Psychologists & therapists"),
                    ),
                    (
                        "speech-therapists",
                        ("Логопеди й дефектологи", "Логопеды и дефектологи", "Speech & special needs therapists"),
                    ),
                    (
                        "osteopaths",
                        ("Остеопати й реабілітація", "Остеопаты и реабилитация", "Osteopaths & rehabilitation"),
                    ),
                    ("ophthalmologists", ("Офтальмологи й оптики", "Офтальмологи и оптики", "Eye doctors & opticians")),
                    ("dermatologists", ("Дерматологи", "Дерматологи", "Dermatologists")),
                    (
                        "nutritionists",
                        ("Дієтологи й нутриціологи", "Диетологи и нутрициологи", "Dietitians & nutritionists"),
                    ),
                    ("home-care", ("Медсестри й догляд удома", "Медсёстры и уход на дому", "Nurses & home care")),
                    ("clinics", ("Клініки й медцентри", "Клиники и медцентры", "Clinics & medical centres")),
                    ("lab-tests", ("Аналізи й діагностика", "Анализы и диагностика", "Lab tests & diagnostics")),
                    ("pharmacies", ("Аптеки", "Аптеки", "Pharmacies")),
                    (
                        "doctor-booking",
                        (
                            "Запис до лікаря й переклад на прийомі",
                            "Запись к врачу и перевод на приёме",
                            "Doctor booking & interpreting",
                        ),
                    ),
                ],
            ),
            (
                "education",
                "📚",
                ("Освіта й курси", "Образование и курсы", "Education & courses"),
                [
                    ("hungarian-courses", ("Угорська мова", "Венгерский язык", "Hungarian lessons")),
                    (
                        "language-courses",
                        ("Англійська й інші мови", "Английский и другие языки", "English & other languages"),
                    ),
                    ("tutors", ("Репетитори", "Репетиторы", "Tutors")),
                    (
                        "exam-prep",
                        ("Підготовка до школи й іспитів", "Подготовка к школе и экзаменам", "School & exam prep"),
                    ),
                    ("weekend-schools", ("Школи вихідного дня", "Школы выходного дня", "Weekend schools")),
                    ("music-lessons", ("Музика й вокал", "Музыка и вокал", "Music & singing")),
                    ("art-lessons", ("Малювання й творчість", "Рисование и творчество", "Art & crafts")),
                    ("coding-courses", ("IT і програмування", "IT и программирование", "IT & coding")),
                    ("vocational-courses", ("Професійні курси", "Профессиональные курсы", "Vocational courses")),
                ],
            ),
            (
                "kids",
                "",
                ("Дітям", "Детям", "For children"),
                [
                    ("nannies", ("Няні", "Няни", "Nannies")),
                    ("kindergartens", ("Дитячі садки й ясла", "Детские сады и ясли", "Kindergartens & nurseries")),
                    (
                        "kids-clubs",
                        ("Гуртки й розвивальні центри", "Кружки и развивающие центры", "Clubs & learning centres"),
                    ),
                    (
                        "kids-sports-dance",
                        ("Спорт і танці для дітей", "Спорт и танцы для детей", "Sport & dance for kids"),
                    ),
                    ("kids-camps", ("Табори й канікули", "Лагеря и каникулы", "Camps & holidays")),
                ],
            ),
            (
                "celebrations",
                "",
                ("Свята й заходи", "Праздники и мероприятия", "Celebrations & events"),
                [
                    (
                        "events",
                        ("Організація свят і весіль", "Организация праздников и свадеб", "Party & wedding planning"),
                    ),
                    ("hosts-animators", ("Ведучі й аніматори", "Ведущие и аниматоры", "Hosts & entertainers")),
                    ("musicians-djs", ("Музиканти й діджеї", "Музыканты и диджеи", "Musicians & DJs")),
                    (
                        "decor",
                        ("Оформлення, кульки, флористика", "Оформление, шары, флористика", "Decor, balloons & flowers"),
                    ),
                    (
                        "equipment-rental",
                        (
                            "Оренда апаратури й фотозон",
                            "Аренда аппаратуры и фотозон",
                            "Sound gear & photo booth rental",
                        ),
                    ),
                ],
            ),
        ],
    ),
    (
        "transport",
        "🚌",
        ("Перевезення", "Перевозки", "Transport"),
        [
            (
                "to-ukraine",
                "🚌",
                ("Пасажирські перевезення", "Пассажирские перевозки", "Passenger trips"),
                [
                    ("trips-ukraine", ("В Україну й назад", "В Украину и обратно", "To Ukraine & back")),
                    ("trips-europe", ("У країни Європи", "В страны Европы", "To other European countries")),
                    ("trips-border", ("До кордону й від кордону", "До границы и от границы", "To & from the border")),
                    ("bus-tickets", ("Автобусні рейси й квитки", "Автобусные рейсы и билеты", "Bus routes & tickets")),
                    ("trips-other", ("Інші напрямки", "Другие направления", "Other destinations")),
                ],
            ),
            (
                "rideshare",
                "🧭",
                ("Попутники", "Попутчики", "Rideshare"),
                [
                    ("rideshare-offer", ("Беру попутників", "Беру попутчиков", "Offering a ride")),
                    ("rideshare-request", ("Шукаю машину", "Ищу машину", "Looking for a ride")),
                    (
                        "rideshare-parcels",
                        ("Передам або візьму передачу", "Передам или возьму передачу", "Sending or carrying a package"),
                    ),
                ],
            ),
            (
                "parcels",
                "📦",
                ("Посилки й передачі", "Посылки и передачи", "Parcels & packages"),
                [
                    ("parcels-ukraine", ("В Україну й з України", "В Украину и из Украины", "To & from Ukraine")),
                    ("parcels-hungary", ("По Угорщині", "По Венгрии", "Within Hungary")),
                    ("parcels-world", ("По Європі й світу", "По Европе и миру", "Europe & worldwide")),
                    (
                        "post-services",
                        (
                            "Поштові сервіси й пункти видачі",
                            "Почтовые сервисы и пункты выдачи",
                            "Postal services & pickup points",
                        ),
                    ),
                    ("pet-transport", ("Перевезення тварин", "Перевозка животных", "Pet transport")),
                ],
            ),
            (
                "taxi-transfer",
                "🚕",
                ("Таксі й трансфер", "Такси и трансфер", "Taxi & transfer"),
                [
                    ("airport-transfer", ("Трансфер в аеропорт", "Трансфер в аэропорт", "Airport transfer")),
                    ("taxi", ("Таксі й водій з авто", "Такси и водитель с авто", "Taxi & driver with car")),
                    ("intercity-trips", ("Поїздки між містами", "Поездки между городами", "Intercity trips")),
                    ("minibus-driver", ("Мікроавтобус з водієм", "Микроавтобус с водителем", "Minibus with driver")),
                ],
            ),
            (
                "moving",
                "🚚",
                ("Переїзди й вантажі", "Переезды и грузоперевозки", "Moving & freight"),
                [
                    ("moving-local", ("Переїзди містом", "Переезды по городу", "Moves within the city")),
                    ("movers", ("Вантажники", "Грузчики", "Movers")),
                    (
                        "freight-hungary",
                        ("Вантажоперевезення Угорщиною", "Грузоперевозки по Венгрии", "Freight within Hungary"),
                    ),
                    (
                        "freight-international",
                        (
                            "Міжнародні переїзди й вантажі",
                            "Международные переезды и грузы",
                            "International moves & freight",
                        ),
                    ),
                    (
                        "junk-removal",
                        ("Вивезення меблів і сміття", "Вывоз мебели и мусора", "Furniture & junk removal"),
                    ),
                    ("car-transport", ("Перевезення авто", "Перевозка авто", "Car transport")),
                ],
            ),
            (
                "vehicle-rental",
                "",
                ("Оренда транспорту", "Аренда транспорта", "Vehicle rental"),
                [
                    ("car-rental", ("Прокат авто", "Прокат авто", "Car rental")),
                    ("van-rental", ("Мікроавтобуси й фургони", "Микроавтобусы и фургоны", "Minibuses & vans")),
                    ("bike-rental", ("Велосипеди й самокати", "Велосипеды и самокаты", "Bikes & scooters")),
                ],
            ),
        ],
    ),
    (
        "places",
        "📍",
        ("Місця", "Места", "Places"),
        [
            # туристические места: что посмотреть и куда сходить
            (
                "attractions",
                "🏛",
                ("Визначні пам'ятки", "Достопримечательности", "Sights"),
                [
                    (
                        "architecture",
                        ("Архітектура й пам'ятники", "Архитектура и памятники", "Architecture & monuments"),
                    ),
                    ("castles", ("Замки й палаци", "Замки и дворцы", "Castles & palaces")),
                    ("churches-cathedrals", ("Храми й собори", "Храмы и соборы", "Churches & cathedrals")),
                    ("bridges-squares", ("Мости й площі", "Мосты и площади", "Bridges & squares")),
                    ("viewpoints", ("Оглядові майданчики", "Смотровые площадки", "Viewpoints")),
                    ("unusual-places", ("Незвичайні місця", "Необычные места", "Unusual places")),
                ],
            ),
            (
                "museums",
                "🖼",
                ("Музеї та культура", "Музеи и культура", "Museums & culture"),
                [
                    ("museums-general", ("Музеї", "Музеи", "Museums")),
                    ("galleries", ("Галереї й виставки", "Галереи и выставки", "Galleries & exhibitions")),
                    ("theatres", ("Театри й концертні зали", "Театры и концертные залы", "Theatres & concert halls")),
                    ("interactive-museums", ("Інтерактивні музеї", "Интерактивные музеи", "Interactive museums")),
                ],
            ),
            (
                "baths",
                "♨️",
                ("Купальні й вода", "Купальни и вода", "Baths & water"),
                [
                    ("thermal-baths", ("Термальні купальні", "Термальные купальни", "Thermal baths")),
                    ("water-parks", ("Аквапарки", "Аквапарки", "Water parks")),
                    ("beaches-lakes", ("Пляжі й озера", "Пляжи и озёра", "Beaches & lakes")),
                ],
            ),
            (
                "parks",
                "🌳",
                ("Парки й природа", "Парки и природа", "Parks & nature"),
                [
                    ("parks-gardens", ("Парки й сади", "Парки и сады", "Parks & gardens")),
                    ("hiking", ("Гори й пішохідні маршрути", "Горы и пешие маршруты", "Hills & hiking trails")),
                    ("caves", ("Печери", "Пещеры", "Caves")),
                    (
                        "zoos-botanical",
                        ("Зоопарки й ботанічні сади", "Зоопарки и ботанические сады", "Zoos & botanical gardens"),
                    ),
                    ("islands-embankments", ("Острови й набережні", "Острова и набережные", "Islands & riverbanks")),
                ],
            ),
            (
                "with-kids",
                "🎠",
                ("Куди піти з дітьми", "Куда пойти с детьми", "Places for kids"),
                [
                    ("amusement-parks", ("Парки розваг", "Парки развлечений", "Amusement parks")),
                    ("zoos-aquariums", ("Зоопарки й океанаріуми", "Зоопарки и океанариумы", "Zoos & aquariums")),
                    ("kids-museums", ("Дитячі музеї", "Детские музеи", "Museums for kids")),
                    ("playgrounds", ("Ігрові майданчики", "Игровые площадки", "Playgrounds")),
                ],
            ),
            (
                "day-trips",
                "",
                ("Поїздки на день", "Поездки на день", "Day trips"),
                [
                    ("hungarian-towns", ("Міста Угорщини", "Города Венгрии", "Hungarian towns")),
                    ("balaton", ("Балатон", "Балатон", "Lake Balaton")),
                    ("wine-regions", ("Винні регіони", "Винные регионы", "Wine regions")),
                    ("neighbor-countries", ("Сусідні країни", "Соседние страны", "Neighbouring countries")),
                ],
            ),
            (
                "markets-food",
                "",
                ("Ринки й гастрономія", "Рынки и гастрономия", "Markets & food"),
                [
                    ("markets", ("Ринки й ярмарки", "Рынки и ярмарки", "Markets & fairs")),
                    ("christmas-markets", ("Різдвяні ярмарки", "Рождественские ярмарки", "Christmas markets")),
                    (
                        "wine-cellars",
                        ("Винні погреби й дегустації", "Винные погреба и дегустации", "Wine cellars & tastings"),
                    ),
                    (
                        "iconic-cafes",
                        ("Знакові кафе й руїн-бари", "Знаковые кафе и руин-бары", "Iconic cafés & ruin bars"),
                    ),
                ],
            ),
            (
                "tours",
                "🧭",
                ("Екскурсії та гіди", "Экскурсии и гиды", "Tours & guides"),
                [
                    ("city-tours", ("Оглядові екскурсії", "Обзорные экскурсии", "City tours")),
                    (
                        "tours-ru-uk",
                        (
                            "Екскурсії російською й українською",
                            "Экскурсии на русском и украинском",
                            "Tours in Russian & Ukrainian",
                        ),
                    ),
                    ("boat-tours", ("Прогулянки на кораблику", "Прогулки на кораблике", "Boat trips")),
                    ("hungary-tours", ("Тури Угорщиною", "Туры по Венгрии", "Tours around Hungary")),
                    ("food-tours", ("Гастротури", "Гастротуры", "Food tours")),
                ],
            ),
        ],
    ),
    (
        "events",
        "📅",
        ("Події", "События", "Events"),
        [
            (
                "concerts",
                "🎶",
                ("Концерти й вечірки", "Концерты и вечеринки", "Concerts & parties"),
                [
                    ("concerts-live", ("Концерти", "Концерты", "Concerts")),
                    ("standup", ("Стендап і гумор", "Стендап и юмор", "Stand-up & comedy")),
                    ("theatre-shows", ("Театр і вистави", "Театр и спектакли", "Theatre & plays")),
                    ("parties", ("Вечірки", "Вечеринки", "Parties")),
                    ("film-screenings", ("Кіно й покази", "Кино и показы", "Films & screenings")),
                ],
            ),
            (
                "meetups",
                "☕",
                ("Зустрічі й знайомства", "Встречи и знакомства", "Meetups"),
                [
                    ("community-meetups", ("Зустрічі громади", "Встречи сообщества", "Community meetups")),
                    ("speaking-clubs", ("Розмовні клуби", "Разговорные клубы", "Speaking clubs")),
                    ("board-games", ("Настільні ігри й квізи", "Настольные игры и квизы", "Board games & quizzes")),
                    ("dating", ("Знайомства", "Знакомства", "Dating & new friends")),
                    ("moms-meetups", ("Зустрічі для мам", "Встречи для мам", "Meetups for mums")),
                    (
                        "networking",
                        (
                            "Нетворкінг і бізнес-зустрічі",
                            "Нетворкинг и бизнес-встречи",
                            "Networking & business meetups",
                        ),
                    ),
                ],
            ),
            (
                "kids-events",
                "🧸",
                ("Для дітей", "Для детей", "For kids"),
                [
                    ("kids-shows", ("Вистави й ялинки", "Спектакли и ёлки", "Shows & New Year parties")),
                    ("kids-workshops", ("Майстер-класи для дітей", "Мастер-классы для детей", "Workshops for kids")),
                    ("family-events", ("Сімейні свята", "Семейные праздники", "Family celebrations")),
                    ("kids-camps-events", ("Табори й канікули", "Лагеря и каникулы", "Camps & holidays")),
                ],
            ),
            (
                "workshops",
                "🎓",
                ("Майстер-класи й лекції", "Мастер-классы и лекции", "Workshops & talks"),
                [
                    ("master-classes", ("Майстер-класи", "Мастер-классы", "Workshops")),
                    ("lectures", ("Лекції й семінари", "Лекции и семинары", "Talks & seminars")),
                    ("intensives", ("Курси й інтенсиви", "Курсы и интенсивы", "Courses & intensives")),
                    (
                        "beauty-training",
                        ("Навчання для б'юті-майстрів", "Обучение для бьюти-мастеров", "Training for beauty pros"),
                    ),
                    ("online-events", ("Онлайн", "Онлайн", "Online")),
                ],
            ),
            (
                "sport-events",
                "",
                ("Спорт і активний відпочинок", "Спорт и активный отдых", "Sport & outdoors"),
                [
                    ("runs-workouts", ("Тренування й забіги", "Тренировки и забеги", "Workouts & runs")),
                    ("tournaments", ("Турніри й ігри", "Турниры и игры", "Tournaments & games")),
                    ("hikes-trips", ("Походи й поїздки", "Походы и поездки", "Hikes & trips")),
                    ("yoga-dance-events", ("Йога й танці", "Йога и танцы", "Yoga & dance")),
                ],
            ),
            (
                "festivals",
                "",
                ("Свята й фестивалі", "Праздники и фестивали", "Holidays & festivals"),
                [
                    ("national-holidays", ("Національні свята", "Национальные праздники", "National holidays")),
                    ("festivals-fairs", ("Фестивалі й ярмарки", "Фестивали и ярмарки", "Festivals & fairs")),
                    (
                        "religious-holidays",
                        ("Релігійні свята й служби", "Религиозные праздники и службы", "Religious holidays & services"),
                    ),
                ],
            ),
            (
                "charity",
                "💙",
                ("Благодійність і волонтерство", "Благотворительность и волонтёрство", "Charity & volunteering"),
                [
                    ("fundraising", ("Збір допомоги", "Сбор помощи", "Fundraising & aid drives")),
                    ("charity-evenings", ("Благодійні вечори", "Благотворительные вечера", "Charity evenings")),
                    ("volunteering", ("Волонтерські акції", "Волонтёрские акции", "Volunteering")),
                ],
            ),
            (
                "clubs",
                "🤝",
                ("Клуби та спільноти", "Клубы и сообщества", "Clubs & communities"),
                [
                    ("hobby-clubs", ("Клуби за інтересами", "Клубы по интересам", "Hobby clubs")),
                    ("choirs-dance", ("Хори, танці, творчість", "Хоры, танцы, творчество", "Choirs, dance & crafts")),
                    ("church-communities", ("Церковні громади", "Церковные общины", "Church communities")),
                    (
                        "diaspora-groups",
                        ("Земляцтва й організації", "Землячества и организации", "Hometown & diaspora groups"),
                    ),
                ],
            ),
        ],
    ),
    (
        "jobs",
        "👷",
        ("Вакансії", "Вакансии", "Jobs"),
        [
            (
                "jobs-factory",
                "🏭",
                ("Завод і склад", "Завод и склад", "Factory & warehouse"),
                [
                    (
                        "job-operators",
                        ("Оператори ліній і верстатів", "Операторы линий и станков", "Line & machine operators"),
                    ),
                    (
                        "job-assemblers",
                        ("Складальники й пакувальники", "Сборщики и упаковщики", "Assemblers & packers"),
                    ),
                    (
                        "job-warehouse",
                        ("Комірники й комплектувальники", "Кладовщики и комплектовщики", "Warehouse & order pickers"),
                    ),
                    ("job-forklift", ("Водії навантажувача", "Водители погрузчика", "Forklift drivers")),
                    (
                        "job-welders",
                        ("Зварювальники, слюсарі, токарі", "Сварщики, слесари, токари", "Welders, fitters & turners"),
                    ),
                    (
                        "job-factory-electricians",
                        ("Електрики й налагоджувальники", "Электрики и наладчики", "Electricians & technicians"),
                    ),
                    ("job-quality", ("Контроль якості", "Контроль качества", "Quality control")),
                    ("job-food-production", ("Харчове виробництво", "Пищевое производство", "Food production")),
                    ("job-factory-laborers", ("Різноробочі", "Разнорабочие", "General workers")),
                ],
            ),
            (
                "jobs-construction",
                "🧱",
                ("Будівництво й ремонт", "Стройка и ремонт", "Construction"),
                [
                    ("job-construction-laborers", ("Різноробочі", "Разнорабочие", "General labourers")),
                    ("job-finishers", ("Оздоблювальники", "Отделочники", "Finishers")),
                    ("job-masons", ("Муляри й бетонники", "Каменщики и бетонщики", "Masons & concrete workers")),
                    ("job-installers", ("Монтажники й зварювальники", "Монтажники и сварщики", "Installers & welders")),
                    ("job-electricians", ("Електрики", "Электрики", "Electricians")),
                    ("job-plumbers", ("Сантехніки", "Сантехники", "Plumbers")),
                    (
                        "job-roofers",
                        ("Покрівельники й фасадники", "Кровельщики и фасадчики", "Roofers & facade workers"),
                    ),
                    ("job-foremen", ("Виконроби й інженери", "Прорабы и инженеры", "Foremen & engineers")),
                ],
            ),
            (
                "jobs-food",
                "🍳",
                ("Кафе, ресторани, готелі", "Кафе, рестораны, отели", "Cafes, restaurants & hotels"),
                [
                    ("job-cooks", ("Кухарі", "Повара", "Cooks")),
                    (
                        "job-kitchen-help",
                        (
                            "Помічники кухаря й посудомийники",
                            "Помощники повара и посудомойщики",
                            "Kitchen helpers & dishwashers",
                        ),
                    ),
                    ("job-waiters", ("Офіціанти й бармени", "Официанты и бармены", "Waiters & bartenders")),
                    ("job-bakers", ("Пекарі й кондитери", "Пекари и кондитеры", "Bakers & pastry cooks")),
                    ("job-housekeeping", ("Покоївки", "Горничные", "Housekeepers")),
                    ("job-hotel-admins", ("Адміністратори", "Администраторы", "Front desk & managers")),
                ],
            ),
            (
                "jobs-retail",
                "",
                ("Торгівля", "Торговля", "Retail"),
                [
                    ("job-cashiers", ("Продавці й касири", "Продавцы и кассиры", "Sales assistants & cashiers")),
                    (
                        "job-store-workers",
                        ("Працівники залу й складу", "Работники зала и склада", "Shop floor & stock workers"),
                    ),
                    ("job-sales-consultants", ("Продавці-консультанти", "Продавцы-консультанты", "Sales consultants")),
                ],
            ),
            (
                "jobs-beauty",
                "",
                ("Краса й сервіс", "Красота и сервис", "Beauty & services"),
                [
                    ("job-salon-masters", ("Майстри в салон", "Мастера в салон", "Salon specialists")),
                    ("job-salon-admins", ("Адміністратори салонів", "Администраторы салонов", "Salon receptionists")),
                    ("job-massage", ("Масажисти", "Массажисты", "Massage therapists")),
                    ("job-apprentices", ("Учні й помічники", "Ученики и помощники", "Apprentices & assistants")),
                ],
            ),
            (
                "jobs-cleaning",
                "🧹",
                ("Прибирання й догляд", "Уборка и уход", "Cleaning & care"),
                [
                    (
                        "job-cleaning",
                        ("Прибирання офісів і будинків", "Уборка офисов и домов", "Office & home cleaning"),
                    ),
                    ("job-housekeepers", ("Хатні робітниці", "Домработницы", "Domestic helpers")),
                    ("job-nannies", ("Няні", "Няни", "Nannies")),
                    ("job-caregivers", ("Доглядальниці", "Сиделки", "Caregivers")),
                ],
            ),
            (
                "jobs-drivers",
                "🚚",
                ("Водії й доставка", "Водители и доставка", "Drivers & delivery"),
                [
                    ("job-couriers", ("Кур'єри", "Курьеры", "Couriers")),
                    ("job-drivers-b", ("Водії категорії B", "Водители категории B", "Category B drivers")),
                    ("job-drivers-c", ("Водії C і CE", "Водители C и CE", "C & CE drivers")),
                    ("job-bus-drivers", ("Водії автобусів", "Водители автобусов", "Bus drivers")),
                    ("job-taxi", ("Таксисти", "Таксисты", "Taxi drivers")),
                ],
            ),
            (
                "jobs-agro",
                "",
                (
                    "Сільське господарство й сезонна робота",
                    "Сельское хозяйство и сезонная работа",
                    "Farming & seasonal work",
                ),
                [
                    ("job-greenhouses", ("Теплиці й поля", "Теплицы и поля", "Greenhouses & fields")),
                    ("job-farms", ("Ферми", "Фермы", "Farms")),
                    ("job-harvest", ("Збір урожаю", "Сбор урожая", "Harvesting")),
                    ("job-seasonal", ("Сезонна робота", "Сезонная работа", "Seasonal work")),
                ],
            ),
            (
                "jobs-office",
                "💻",
                ("Офіс та IT", "Офис и IT", "Office & IT"),
                [
                    ("job-it", ("IT і розробка", "IT и разработка", "IT & development")),
                    (
                        "job-customer-support",
                        (
                            "Підтримка клієнтів зі знанням мов",
                            "Поддержка клиентов со знанием языков",
                            "Multilingual customer support",
                        ),
                    ),
                    ("job-finance", ("Бухгалтерія й фінанси", "Бухгалтерия и финансы", "Accounting & finance")),
                    ("job-sales", ("Продажі й маркетинг", "Продажи и маркетинг", "Sales & marketing")),
                    (
                        "job-assistants",
                        ("Адміністратори й асистенти", "Администраторы и ассистенты", "Administrators & assistants"),
                    ),
                    ("job-translators", ("Перекладачі", "Переводчики", "Translators")),
                    ("job-logistics", ("Логісти й диспетчери", "Логисты и диспетчеры", "Logistics & dispatch")),
                ],
            ),
            (
                "jobs-education-medicine",
                "",
                ("Освіта й медицина", "Образование и медицина", "Education & healthcare"),
                [
                    ("job-teachers", ("Вчителі й вихователі", "Учителя и воспитатели", "Teachers & childcare workers")),
                    ("job-doctors", ("Лікарі", "Врачи", "Doctors")),
                    ("job-nurses", ("Медсестри й санітари", "Медсёстры и санитары", "Nurses & orderlies")),
                ],
            ),
            (
                "jobs-side",
                "",
                ("Підробіток і віддалена робота", "Подработка и удалёнка", "Side jobs & remote work"),
                [
                    ("job-one-off", ("Разовий підробіток", "Разовая подработка", "One-off gigs")),
                    ("job-weekends", ("Робота на вихідні", "Работа на выходные", "Weekend work")),
                    ("job-students", ("Для студентів", "Для студентов", "For students")),
                    ("job-remote", ("Віддалена робота", "Удалённая работа", "Remote work")),
                ],
            ),
            ("jobs-other", "📌", ("Інша робота", "Другая работа", "Other jobs"), []),
        ],
    ),
    (
        "housing",
        "🔑",
        ("Житло", "Жильё", "Housing"),
        [
            (
                "rent-flats",
                "🏢",
                ("Оренда квартир і будинків", "Аренда квартир и домов", "Flats & houses for rent"),
                [
                    ("rent-apartments", ("Квартири", "Квартиры", "Flats")),
                    ("rent-studios", ("Студії", "Студии", "Studios")),
                    ("rent-houses", ("Будинки й частини будинків", "Дома и части домов", "Houses & part-houses")),
                ],
            ),
            (
                "rooms",
                "🛏",
                ("Кімнати й ліжко-місця", "Комнаты и койко-места", "Rooms & beds"),
                [
                    ("rooms-in-flat", ("Кімнати в квартирі", "Комнаты в квартире", "Rooms in a flat")),
                    ("room-share", ("Підселення", "Подселение", "Shared rooms")),
                    (
                        "worker-hostels",
                        (
                            "Хостели й гуртожитки для робітників",
                            "Хостелы и общежития для рабочих",
                            "Hostels & worker dorms",
                        ),
                    ),
                ],
            ),
            (
                "short-stay",
                "🧳",
                ("Подобово", "Посуточно", "Short stay"),
                [
                    ("short-stay-flats", ("Квартири", "Квартиры", "Flats")),
                    ("guesthouses", ("Гостьові будинки й готелі", "Гостевые дома и отели", "Guesthouses & hotels")),
                    ("hostels", ("Хостели", "Хостелы", "Hostels")),
                    (
                        "holiday-homes",
                        ("Для відпочинку й на Балатоні", "Для отдыха и на Балатоне", "Holiday homes & Balaton"),
                    ),
                ],
            ),
            (
                "sale",
                "🏡",
                ("Продаж", "Продажа", "For sale"),
                [
                    ("sale-flats", ("Квартири", "Квартиры", "Flats")),
                    ("sale-houses", ("Будинки", "Дома", "Houses")),
                    ("sale-land", ("Ділянки", "Участки", "Land plots")),
                    ("new-builds", ("Новобудови", "Новостройки", "New builds")),
                ],
            ),
            (
                "looking-for",
                "🔎",
                ("Шукаю житло", "Ищу жильё", "Looking for housing"),
                [
                    ("want-flat", ("Зніму квартиру", "Сниму квартиру", "Want to rent a flat")),
                    ("want-room", ("Зніму кімнату", "Сниму комнату", "Want to rent a room")),
                    ("want-flatmate", ("Шукаю сусіда", "Ищу соседа", "Looking for a flatmate")),
                    ("want-buy", ("Куплю", "Куплю", "Want to buy")),
                ],
            ),
            (
                "commercial",
                "",
                ("Комерційна нерухомість", "Коммерческая недвижимость", "Commercial property"),
                [
                    (
                        "chair-rental",
                        (
                            "Крісло й кабінет для майстра",
                            "Кресло и кабинет для мастера",
                            "Chair & room for beauty pros",
                        ),
                    ),
                    ("offices", ("Офіси", "Офисы", "Offices")),
                    (
                        "retail-space",
                        ("Торгові приміщення й кафе", "Торговые помещения и кафе", "Retail & café premises"),
                    ),
                    ("storage-garages", ("Склади й гаражі", "Склады и гаражи", "Storage & garages")),
                ],
            ),
        ],
    ),
]

# Версия дерева. Когда она больше записанной в базе, seed_hu один раз переписывает названия, порядок и место
# разделов и подкатегорий по этому файлу (обычно он не трогает то, что поправили в админке) и делает переносы ниже.
CATALOG_REVISION = 2

# Разовые переносы при переходе на новую версию дерева (только в том запуске, когда версия меняется):
# объявления, стоящие прямо в разделе, который получил подразделы, — в подраздел.
SECTION_MOVES = {
    "jobs-factory": "job-operators",
}
# Отдельные объявления: (подраздел сейчас, начало названия, куда перенести).
LISTING_MOVES = [
    ("hairdressers", "Danich Olha", "hair-treatment"),
]

# Тип анкеты у надраздела (catalog/kinds.py). Остальные надразделы — обычные заведения и услуги.
GROUP_KINDS = {"places": "place", "events": "event", "jobs": "job", "housing": "housing"}

# Надразделы, убранные из каталога целиком. Разделы без объявлений удаляются, с объявлениями — скрываются.
# Торговая площадка убрана 24.11.2026 («пока уберём»): чтобы вернуть, верни её в CATALOG и убери отсюда.
REMOVED_GROUPS = ["market"]

# Разделы, которых больше нет в каталоге: {старый слаг: куда перенести его заведения и рекламу}.
# «Перевозки» стали надразделом, их подкатегории — разделами.
# «Места» стали туристическими: прежние разделы убраны, клубы и сообщества переехали в «События».
RETIRED = {
    "transport": "to-ukraine",
    "sights": "attractions",
    "community": "clubs",
    "churches": "clubs",
    "official": "clubs",
}


# Демо-заведения (`seed_hu --demo`): чтобы сразу было видно, как выглядит наполненный каталог.
# Ключ `key` — имя файлов в catalog/demo_media: <key>-1.jpg, <key>-2.jpg и, если есть, <key>.mp4.
# Картинки и видео нарисованы (это не фотографии реальных мест), их создаёт tools/make_demo_media.py.
def _demo(key, category, city, name, description, lang, phone, telegram, languages, hours, address, lat, lng):
    return {
        "key": key,
        "category": category,
        "city": city,
        "name": name,
        "description": description,
        "lang": lang,
        "phone": phone,
        "telegram": telegram,
        "languages": languages,
        "hours": hours,
        "address": address,
        "latitude": lat,
        "longitude": lng,
    }


DEMO_BUSINESSES = [
    # --- Заведения ---
    _demo(
        "cafe",
        "restaurants",
        "budapest",
        "Демо: Кафе «Варенична»",
        "Домашні вареники, борщ, деруни та сирники. Є дитяче меню й комплексні обіди в будні.",
        "uk",
        "+36 30 000 0002",
        "",
        ["uk", "ru", "en", "hu"],
        "Щодня 11:00–22:00",
        "Andrássy út 1",
        47.4984,
        19.0553,
    ),
    _demo(
        "sushi",
        "food-delivery",
        "budapest",
        "Демо: Доставка суші Kyoto",
        "Роли, сети й поке з доставкою по Будапешту. Безкоштовна доставка від 10 000 HUF.",
        "uk",
        "+36 30 000 0004",
        "demo_sushi",
        ["uk", "ru", "en"],
        "Щодня 12:00–23:00",
        "Király utca 20",
        47.4995,
        19.0603,
    ),
    _demo(
        "cakes",
        "bakery",
        "budapest",
        "Демо: Домашние торты от Марии",
        "Торты и капкейки на заказ: медовик, наполеон, бенто-торты. Заказ за 3 дня, доставка по городу.",
        "ru",
        "+36 30 000 0007",
        "demo_cakes",
        ["uk", "ru"],
        "Заказы ежедневно 9:00–20:00",
        "",
        47.5150,
        19.0790,
    ),
    _demo(
        "grocery",
        "groceries",
        "budapest",
        "Демо: Магазин «Продукты из дома»",
        "Гречка, сгущёнка, пельмени, квас, конфеты и селёдка. Больше 400 товаров, свежий завоз по четвергам.",
        "ru",
        "+36 30 000 0008",
        "",
        ["uk", "ru", "hu"],
        "Пн–Сб 9:00–20:00",
        "Rákóczi út 12",
        47.4958,
        19.0655,
    ),
    # --- Мастера ---
    _demo(
        "salon",
        "hairdressers",
        "budapest",
        "Демо: Перукарня «Оксана»",
        "Жіночі та чоловічі стрижки, фарбування, укладки. Працюємо українською та російською. Запис у Telegram.",
        "uk",
        "+36 30 000 0001",
        "demo_salon",
        ["uk", "ru"],
        "Пн–Сб 9:00–19:00",
        "Váci utca 15",
        47.4925,
        19.0530,
    ),
    _demo(
        "nails",
        "nails",
        "budapest",
        "Демо: Маникюр Nail Room",
        "Маникюр, педикюр, покрытие гель-лаком, укрепление. Стерильные инструменты, запись онлайн.",
        "ru",
        "+36 30 000 0009",
        "demo_nails",
        ["uk", "ru", "en"],
        "Вт–Вс 10:00–20:00",
        "Teréz körút 8",
        47.5040,
        19.0630,
    ),
    _demo(
        "massage",
        "massage",
        "budapest",
        "Демо: Массаж и восстановление",
        "Классический, спортивный и расслабляющий массаж. Сертифицированный мастер, 10 лет практики.",
        "ru",
        "+36 30 000 0010",
        "",
        ["ru", "uk", "en"],
        "Пн–Пт 10:00–19:00",
        "Bartók Béla út 30",
        47.4780,
        19.0470,
    ),
    _demo(
        "plumber",
        "plumbers",
        "budapest",
        "Демо: Сантехник Игорь",
        "Устранение протечек, замена смесителей и бойлеров, подключение стиральных машин. Выезд в день обращения.",
        "ru",
        "+36 30 000 0011",
        "demo_plumber",
        ["ru", "uk", "hu"],
        "Ежедневно 8:00–21:00",
        "",
        47.5300,
        19.0400,
    ),
    _demo(
        "cleaning",
        "cleaning",
        "budapest",
        "Демо: Клининг «Чисто»",
        "Уборка квартир и офисов, генеральная уборка, уборка после ремонта и перед сдачей жилья.",
        "ru",
        "+36 30 000 0012",
        "demo_clean",
        ["uk", "ru", "en"],
        "Пн–Сб 8:00–18:00",
        "",
        47.5100,
        19.0300,
    ),
    _demo(
        "auto",
        "car-service",
        "debrecen",
        "Демо: Автосервіс «Майстер»",
        "Діагностика, ремонт ходової, заміна мастила, підготовка авто до техогляду.",
        "uk",
        "+36 30 000 0005",
        "",
        ["uk", "ru", "hu"],
        "Пн–Пт 8:00–18:00",
        "Kassai út 26",
        47.5390,
        21.6390,
    ),
    # --- Услуги ---
    _demo(
        "dentist",
        "dentists",
        "budapest",
        "Демо: Стоматолог Андрій",
        "Лікування, чищення, протезування. Консультація українською, допомога з документами для страховки.",
        "uk",
        "+36 30 000 0003",
        "",
        ["uk", "ru", "hu"],
        "Пн–Пт 8:00–17:00",
        "Margit körút 5",
        47.5125,
        19.0370,
    ),
    _demo(
        "translator",
        "translators",
        "budapest",
        "Демо: Переводчик Анна (венгерский)",
        "Устный перевод у врача, в банке и в госучреждениях. Письменный перевод документов с заверением.",
        "ru",
        "+36 30 000 0013",
        "demo_translator",
        ["ru", "uk", "hu", "en"],
        "Пн–Пт 9:00–18:00",
        "",
        47.5000,
        19.0450,
    ),
    _demo(
        "accountant",
        "accountants",
        "budapest",
        "Демо: Бухгалтер для предпринимателей",
        "Регистрация ИП (egyéni vállalkozó), ведение учёта, налоговые декларации, консультации по KATA и ÁFA.",
        "ru",
        "+36 30 000 0014",
        "",
        ["ru", "uk", "hu"],
        "Пн–Пт 9:00–17:00",
        "Váci út 45",
        47.5290,
        19.0680,
    ),
    _demo(
        "courses",
        "language-courses",
        "budapest",
        "Демо: Курсы венгерского «Szia!»",
        "Венгерский с нуля для русскоязычных и украиноязычных. Группы до 6 человек, вечером и по субботам.",
        "ru",
        "+36 30 000 0015",
        "demo_szia",
        ["ru", "uk", "hu"],
        "Пн–Сб 9:00–20:00",
        "Múzeum körút 10",
        47.4905,
        19.0610,
    ),
    _demo(
        "kids",
        "kids-clubs",
        "szeged",
        "Демо: Детская студия «Сонечко»",
        "Рисование, лепка и подготовка к школе для детей 4–10 лет. Занятия на украинском и русском.",
        "ru",
        "+36 30 000 0016",
        "",
        ["uk", "ru"],
        "Пн–Пт 15:00–19:00, Сб 10:00–14:00",
        "Kárász utca 6",
        46.2530,
        20.1480,
    ),
    _demo(
        "photo",
        "portrait-photo",
        "budapest",
        "Демо: Фотограф Елена",
        "Семейные и индивидуальные съёмки, фото на документы, прогулки по Будапешту с фотографом.",
        "ru",
        "+36 30 000 0017",
        "demo_photo",
        ["ru", "uk", "en"],
        "По записи",
        "",
        47.4970,
        19.0400,
    ),
    # --- Перевозки ---
    _demo(
        "bus",
        "trips-ukraine",
        "budapest",
        "Демо: Перевезення Будапешт — Київ",
        "Мікроавтобус двічі на тиждень, посилки та документи. Виїзд з центру Будапешта.",
        "uk",
        "+36 30 000 0006",
        "demo_bus",
        ["uk", "ru"],
        "Виїзди: вт і пт",
        "Népliget autóbusz-állomás",
        47.4750,
        19.0980,
    ),
    _demo(
        "parcels",
        "parcels-ukraine",
        "budapest",
        "Демо: Посылки Венгрия — Украина",
        "Доставка посылок до отделения или до двери за 3–5 дней. Приём в Будапеште и Дебрецене.",
        "ru",
        "+36 30 000 0018",
        "demo_parcels",
        ["uk", "ru"],
        "Пн–Сб 10:00–18:00",
        "Thököly út 40",
        47.5060,
        19.0900,
    ),
    _demo(
        "transfer",
        "airport-transfer",
        "budapest",
        "Демо: Трансфер в аэропорт",
        "Встреча в аэропорту с табличкой, детское кресло, фиксированная цена. Поездки в Вену и Братиславу.",
        "ru",
        "+36 30 000 0019",
        "demo_transfer",
        ["ru", "uk", "en"],
        "Круглосуточно",
        "",
        47.4400,
        19.2500,
    ),
    # --- Места (туристические) ---
    _demo(
        "bastion",
        "viewpoints",
        "budapest",
        "Демо: Рыбацкий бастион",
        "Белые башни и террасы на Будайском холме с лучшим видом на Парламент и Дунай. Приходите на рассвете "
        "или вечером, когда меньше людей.",
        "ru",
        "",
        "",
        ["en", "hu"],
        "Открыт круглосуточно",
        "Szentháromság tér",
        47.5022,
        19.0348,
    ),
    _demo(
        "baths",
        "thermal-baths",
        "budapest",
        "Демо: Купальня Сечени",
        "Одна из самых больших купален Европы: открытые термальные бассейны работают и зимой. "
        "Возьмите с собой шлёпанцы и полотенце.",
        "ru",
        "",
        "",
        ["en", "hu"],
        "Ежедневно, с утра до вечера",
        "Állatkerti körút 9-11",
        47.5186,
        19.0823,
    ),
    _demo(
        "island",
        "islands-embankments",
        "budapest",
        "Демо: Остров Маргит",
        "Зелёный остров посреди Дуная без машин: беговая дорожка вокруг острова, музыкальный фонтан, "
        "японский сад и прокат велосипедов.",
        "ru",
        "",
        "",
        ["en", "hu"],
        "Открыт круглосуточно",
        "Margit-sziget",
        47.5270,
        19.0470,
    ),
    # --- События ---
    _demo(
        "club",
        "speaking-clubs",
        "budapest",
        "Демо: Разговорный клуб по четвергам",
        "Встречаемся каждый четверг: знакомимся, делимся опытом переезда, играем в настольные игры. Вход свободный.",
        "ru",
        "",
        "demo_club",
        ["ru", "uk", "en"],
        "Каждый четверг, 19:00–22:00",
        "Kazinczy utca 14",
        47.4975,
        19.0625,
    ),
    _demo(
        "concert",
        "concerts-live",
        "budapest",
        "Демо: Вечер живой музыки",
        "Акустический концерт: песни на украинском и русском, каверы и авторские. Количество мест ограничено.",
        "ru",
        "+36 30 000 0020",
        "demo_music",
        ["uk", "ru"],
        "",
        "Dob utca 30",
        47.4990,
        19.0650,
    ),
    _demo(
        "party",
        "kids-shows",
        "budapest",
        "Демо: Новогодний утренник для детей",
        "Спектакль, хоровод с Дедом Морозом, подарки. Для детей 3–9 лет, билеты по предварительной записи.",
        "ru",
        "+36 30 000 0021",
        "demo_kids_party",
        ["uk", "ru"],
        "",
        "Városligeti fasor 12",
        47.5090,
        19.0760,
    ),
    # --- Вакансии ---
    _demo(
        "factory",
        "job-operators",
        "gyor",
        "Демо: Оператор линии на завод",
        "Сборка автокомпонентов, 3 смены. Официальное оформление, жильё и доставка на работу за счёт работодателя.",
        "ru",
        "+36 30 000 0022",
        "demo_job",
        ["ru", "uk"],
        "5/2, три смены",
        "Ipari Park",
        47.6740,
        17.6680,
    ),
    _demo(
        "cook",
        "job-cooks",
        "budapest",
        "Демо: Повар в кафе",
        "Ищем повара горячего цеха. Опыт от года, знание венгерского не обязательно. Питание и униформа.",
        "ru",
        "+36 30 000 0023",
        "",
        ["ru", "uk"],
        "2/2, 11:00–23:00",
        "Andrássy út 1",
        47.4988,
        19.0560,
    ),
    # --- Жильё ---
    _demo(
        "flat",
        "rent-apartments",
        "budapest",
        "Демо: Квартира, 2 комнаты, VII район",
        "52 м², 3 этаж с лифтом, мебель и техника, рядом метро. Можно с ребёнком, на длительный срок.",
        "ru",
        "+36 30 000 0024",
        "demo_flat",
        ["ru", "uk", "en"],
        "Показы по договорённости",
        "Wesselényi utca 25",
        47.4985,
        19.0660,
    ),
    _demo(
        "room",
        "rooms-in-flat",
        "debrecen",
        "Демо: Комната для студента",
        "Светлая комната в трёхкомнатной квартире рядом с университетом. Коммунальные включены, интернет.",
        "ru",
        "+36 30 000 0025",
        "",
        ["ru", "uk"],
        "Звонить после 17:00",
        "Egyetem tér 1",
        47.5540,
        21.6210,
    ),
]

# Поля анкеты по типу у демо: зарплата, цена, дата события (через сколько дней и в котором часу), вход.
DEMO_DETAILS = {
    "factory": {
        "details": {
            "employer": "Завод автокомпонентов",
            "salary_from": 320000,
            "salary_currency": "HUF",
            "salary_period": "month",
            "employment": "shift",
            "housing_provided": True,
            "no_language_ok": True,
        }
    },
    "cook": {
        "details": {
            "salary_from": 400000,
            "salary_to": 480000,
            "salary_currency": "HUF",
            "salary_period": "month",
            "employment": "full",
            "no_language_ok": True,
        }
    },
    "flat": {
        "details": {
            "price": 280000,
            "price_currency": "HUF",
            "price_period": "month",
            "deposit": "2 месяца",
            "rooms": 2,
            "area": 52,
            "floor": "3, есть лифт",
            "utilities": "≈ 35 000 Ft",
            "furnished": True,
            "kids_ok": True,
        }
    },
    "room": {
        "details": {
            "price": 95000,
            "price_currency": "HUF",
            "price_period": "month",
            "deposit": "1 месяц",
            "rooms": 1,
            "utilities": "включены",
            "furnished": True,
        }
    },
    "concert": {"details": {"price": "5 000 Ft"}, "event_in_days": 18, "event_hour": 19},
    "party": {"details": {"price": "8 000 Ft, с подарком"}, "event_in_days": 26, "event_hour": 11},
    "club": {"details": {"is_free": True}},
    "bastion": {
        "details": {
            "price": "Нижние террасы — бесплатно",
            "how_to_get": "Автобус 16 от Deák tér",
            "duration": "Около часа",
        }
    },
    "baths": {"details": {"how_to_get": "Метро M1, станция Széchenyi fürdő", "duration": "2–3 часа"}},
    "island": {
        "details": {
            "is_free": True,
            "how_to_get": "Трамваи 4 и 6, остановка Margit híd",
            "duration": "2–3 часа",
        }
    },
}

# Демо-заведения с коротким видео (<key>.mp4)
DEMO_VIDEOS = {"cafe", "sushi", "salon", "auto", "courses", "bus", "concert", "flat"}

# Партнёрство, знак «Проверено» и отзывы у демо-заведений — чтобы сразу увидеть, как это выглядит.
DEMO_EXTRAS = {
    "Демо: Кафе «Варенична»": {
        "is_partner": True,
        "partner_offer": "−10% на первый заказ для клиентов Diasporain",
        "is_verified": True,
        "admin_review": "Проверили лично: вареники домашние, порции большие, обслуживают по-украински и по-русски.",
    },
    "Демо: Стоматолог Андрій": {
        "is_verified": True,
        "admin_review": "Были на консультации: всё объяснили по-русски, цена совпала с прайсом.",
    },
    "Демо: Курсы венгерского «Szia!»": {
        "is_partner": True,
        "partner_offer": "Первый пробный урок бесплатно для клиентов Diasporain",
    },
    "Демо: Клининг «Чисто»": {
        "is_verified": True,
        "admin_review": "Заказывали уборку двухкомнатной квартиры: приехали вовремя, убрали за три часа, цена как в прайсе.",
    },
}

# (имя заведения, telegram_id демо-автора, имя автора, оценка, текст)
DEMO_REVIEWS = [
    ("Демо: Кафе «Варенична»", -1, "Демо-гость 1", 5, "Очень вкусно, как дома. Возьмём ещё."),
    ("Демо: Кафе «Варенична»", -2, "Демо-гость 2", 4, "Вкусно, но в обед пришлось подождать."),
    ("Демо: Стоматолог Андрій", -1, "Демо-гость 1", 5, "Всё объяснили на понятном языке, не больно."),
    (
        "Демо: Перукарня «Оксана»",
        -2,
        "Демо-гость 2",
        5,
        "Постригли именно так, как просила. Запись через Telegram удобная.",
    ),
    ("Демо: Перукарня «Оксана»", -3, "Демо-гость 3", 4, "Хороший мастер, но свободное время пришлось ждать неделю."),
    ("Демо: Курсы венгерского «Szia!»", -3, "Демо-гость 3", 5, "За два месяца заговорила в магазине и у врача."),
    ("Демо: Клининг «Чисто»", -1, "Демо-гость 1", 5, "Квартиру после ремонта отмыли до блеска."),
    ("Демо: Сантехник Игорь", -2, "Демо-гость 2", 5, "Приехал через час, починил бойлер, взял как договаривались."),
    ("Демо: Посылки Венгрия — Украина", -3, "Демо-гость 3", 4, "Посылка дошла за четыре дня, упаковка целая."),
    ("Демо: Доставка суші Kyoto", -1, "Демо-гость 1", 4, "Роллы свежие, доставка заняла 50 минут."),
    ("Демо: Трансфер в аэропорт", -2, "Демо-гость 2", 5, "Встретили ночью с табличкой, детское кресло было."),
]
