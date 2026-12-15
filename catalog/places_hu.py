"""Туристические места Венгрии для надраздела «Места» — их ставит на сайт команда import_places.

Список утверждён владельцем (таблица «Туристические места Венгрии для каталога», решение «Оставить»).
Закрытые купальни Геллерт, Кирай и Рац пока не добавлены — вернуть, когда откроются.

Описания написаны для сайта на трёх языках. Фото — с Викисклада (Wikimedia Commons) под свободными
лицензиями: в подписи к фото обязательно указываются автор и лицензия, поэтому они хранятся рядом с файлом.
Координаты — из Викиданных, адрес — для карточки и ссылки на карту."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Place:
    key: str  # постоянный ключ: по нему команда понимает, что место уже добавлено
    category: str  # слаг подраздела из seed_data.CATALOG
    city: str  # слаг города: из CITIES_HU или из NEW_CITIES ниже
    name: str
    address: str
    lat: float
    lng: float
    photo: tuple  # (файл на Викискладе, автор, лицензия)
    uk: str
    ru: str
    en: str
    extra: tuple = ()  # ещё до двух подразделов того же раздела
    free: bool = False  # «Вход свободный»
    website: str = ""
    details: dict = field(default_factory=dict)


# Города, которых нет в списке CITIES_HU: заводятся как добавленные пользователями —
# в фильтре города появляются, только пока в них есть опубликованные объявления.
NEW_CITIES = {
    "visegrad": ("Вишеград", "Вишеград", "Visegrád"),
    "tata": ("Тата", "Тата", "Tata"),
    "komarom": ("Комаром", "Комаром", "Komárom"),
    "fertod": ("Фертед", "Фертёд", "Fertőd"),
    "nagycenk": ("Надьценк", "Надьценк", "Nagycenk"),
    "szigliget": ("Сіглігет", "Сиглигет", "Szigliget"),
    "sumeg": ("Шюмег", "Шюмег", "Sümeg"),
    "nagyvazsony": ("Надьвазшонь", "Надьвазшонь", "Nagyvázsony"),
    "vac": ("Вац", "Вац", "Vác"),
    "tapolca": ("Тапольца", "Тапольца", "Tapolca"),
    "balatonfured": ("Балатонфюред", "Балатонфюред", "Balatonfüred"),
    "siofok": ("Шіофок", "Шиофок", "Siófok"),
}


PLACES = [
    # --- Достопримечательности › Архитектура и памятники ---
    Place(
        "parliament",
        "architecture",
        "budapest",
        "Будівля парламенту (Országház)",
        "Kossuth Lajos tér 1-3",
        47.50694,
        19.04556,
        ("Budapest-Parliament-0001.jpg", "Godot13, MathKnight", "CC BY-SA 4.0"),
        uk="Символ Будапешта на березі Дунаю: неоготична будівля, зведена в 1885–1904 роках за проєктом Імре Штейндля, — "
        "одна з найбільших будівель парламенту в Європі. Усередині зберігається Свята корона Угорщини.\n\n"
        "Потрапити всередину можна лише з екскурсією — квитки краще брати заздалегідь, екскурсії проводять кількома мовами. "
        "Як дістатися: метро M2 або трамвай 2, зупинка Kossuth Lajos tér.",
        ru="Символ Будапешта на берегу Дуная: неоготическое здание, построенное в 1885–1904 годах по проекту Имре Штейндля, — "
        "одно из самых больших зданий парламента в Европе. Внутри хранится Святая корона Венгрии.\n\n"
        "Попасть внутрь можно только с экскурсией — билеты лучше брать заранее, экскурсии проходят на нескольких языках. "
        "Как добраться: метро M2 или трамвай 2, остановка Kossuth Lajos tér.",
        en="Budapest's landmark on the Danube: a neo-Gothic building completed in 1904 to a design by Imre Steindl and one "
        "of the largest parliament buildings in Europe. The Holy Crown of Hungary is kept inside.\n\n"
        "You can only go in on a guided tour; tours run in several languages, so book tickets in advance. "
        "Getting there: metro M2 or tram 2 to Kossuth Lajos tér.",
        website="https://www.parlament.hu/web/orszaghaz/latogatas",
    ),
    Place(
        "andrassy",
        "architecture",
        "budapest",
        "Проспект Андраші (Andrássy út)",
        "Andrássy út",
        47.51056,
        19.0713,
        ("Budapest, Andrássy út, 2.jpg", "Christo", "CC BY-SA 4.0"),
        uk="Головний бульвар Пешта завдовжки близько 2,5 км веде від центру до площі Героїв. Уздовж нього — Опера, "
        "особняки XIX століття, Будинок терору й дорогі бутики; проспект разом із лінією метро під ним внесений до списку ЮНЕСКО.\n\n"
        "Під проспектом проходить M1 — найстаріше метро континентальної Європи (1896): зручно проїхати частину шляху "
        "на ньому, а назад пройтися пішки.",
        ru="Главный бульвар Пешта длиной около 2,5 км ведёт от центра к площади Героев. Вдоль него — Опера, особняки "
        "XIX века, Дом террора и дорогие бутики; проспект вместе с линией метро под ним внесён в список ЮНЕСКО.\n\n"
        "Под проспектом идёт M1 — старейшее метро континентальной Европы (1896): удобно проехать часть пути на нём, "
        "а обратно пройтись пешком.",
        en="Pest's grand boulevard runs for about 2.5 km from the centre to Heroes' Square, lined with the Opera House, "
        "19th-century mansions, the House of Terror and luxury shops. The avenue and the metro line beneath it are a "
        "UNESCO World Heritage site.\n\n"
        "Underneath runs the M1, the oldest metro line in continental Europe (1896): ride it one way and walk back.",
        free=True,
    ),
    Place(
        "castle-district",
        "architecture",
        "budapest",
        "Будайський замковий квартал (Budai Várnegyed)",
        "Szentháromság tér",
        47.5017,
        19.0333,
        ("Budapest. View to Buda Castle Hill and Buda Hills from Gellért Hill.jpg", "Balla Béla", "CC BY-SA 2.5 HU"),
        uk="Старе місто на Будайському пагорбі: бруковані вулички, середньовічні будинки, церква Матяша, Рибальський "
        "бастіон і Королівський палац. Квартал входить до списку світової спадщини ЮНЕСКО, гуляти ним можна безкоштовно.\n\n"
        "Нагору ведуть автобус 16 від площі Деак, фунікулер від площі Кларка Адама або пішохідні сходи.",
        ru="Старый город на Будайском холме: мощёные улочки, средневековые дома, церковь Матьяша, Рыбацкий бастион и "
        "Королевский дворец. Квартал входит в список всемирного наследия ЮНЕСКО, гулять по нему можно бесплатно.\n\n"
        "Наверх ведут автобус 16 от площади Деак, фуникулёр от площади Кларка Адама или пешие лестницы.",
        en="Buda's old town on Castle Hill: cobbled lanes, medieval houses, Matthias Church, Fisherman's Bastion and the "
        "Royal Palace. The quarter is a UNESCO World Heritage site and free to wander.\n\n"
        "Get up there by bus 16 from Deák tér, by the funicular from Clark Ádám tér or on foot by the stairs.",
        extra=("castles",),
        free=True,
    ),
    Place(
        "gresham",
        "architecture",
        "budapest",
        "Палац Грешем (Gresham-palota)",
        "Széchenyi István tér 5-6",
        47.49975,
        19.04798,
        ("Gresham palota.jpg", "michael clarke stuff", "CC BY-SA 2.0"),
        uk="Перлина угорського модерну біля Ланцюгового мосту, зведена 1906 року для лондонської страхової компанії "
        "«Грешем». Знамениті ковані ворота з павичами, мозаїки й скляний дах пасажу.\n\n"
        "Зараз тут готель Four Seasons, але фасадом і воротами можна милуватися з площі Сечені.",
        ru="Жемчужина венгерского модерна у Цепного моста, построенная в 1906 году для лондонской страховой компании "
        "«Грешем». Знаменитые кованые ворота с павлинами, мозаики и стеклянная крыша пассажа.\n\n"
        "Сейчас здесь отель Four Seasons, но фасадом и воротами можно любоваться с площади Сечени.",
        en="An Art Nouveau gem by the Chain Bridge, built in 1906 for the London-based Gresham insurance company and "
        "famous for its wrought-iron peacock gates, mosaics and glass-roofed arcade.\n\n"
        "Today it is the Four Seasons hotel, but the façade and gates can be admired from Széchenyi István tér.",
    ),
    Place(
        "varkert",
        "architecture",
        "budapest",
        "Варкерт Базар (Várkert Bazár)",
        "Ybl Miklós tér 2-6",
        47.4949,
        19.0426,
        ("Varkertbazar.JPG", "Katonams", "CC BY-SA 4.0"),
        uk="Ошатний комплекс у стилі неоренесансу біля підніжжя Будайського замку, збудований за проєктом Міклоша Ібля "
        "у 1870–1880-х і відреставрований 2014 року. Тут сади, тераси, виставкові зали й концерти.\n\n"
        "Звідси зручно піднятися садами до замку, а внизу — набережна Дунаю.",
        ru="Нарядный комплекс в стиле неоренессанса у подножия Будайского замка, построенный по проекту Миклоша Ибля "
        "в 1870–1880-х и отреставрированный в 2014 году. Здесь сады, террасы, выставочные залы и концерты.\n\n"
        "Отсюда удобно подняться через сады к замку, а внизу — набережная Дуная.",
        en="An elegant neo-Renaissance complex at the foot of Buda Castle, designed by Miklós Ybl in the 1870s–80s and "
        "restored in 2014, with gardens, terraces, exhibition halls and concerts.\n\n"
        "From here you can walk up through the gardens to the castle, with the Danube embankment right below.",
        free=True,
    ),
    Place(
        "sandor",
        "architecture",
        "budapest",
        "Палац Шандора (Sándor-palota)",
        "Szent György tér 1-2",
        47.4978,
        19.0382,
        ("Sándor-palota napsütésben.jpg", "Kontár Csaba Attila", "CC BY-SA 3.0"),
        uk="Класицистичний палац початку XIX століття поруч із Королівським палацом; з 2003 року — резиденція президента "
        "Угорщини.\n\n"
        "Перед входом удень відбувається урочиста зміна варти — подивитися можна безкоштовно. Усередину пускають "
        "лише зрідка, у дні відчинених дверей.",
        ru="Классический дворец начала XIX века рядом с Королевским дворцом; с 2003 года — резиденция президента Венгрии.\n\n"
        "Перед входом днём проходит торжественная смена караула — посмотреть можно бесплатно. Внутрь пускают лишь "
        "изредка, в дни открытых дверей.",
        en="A Neoclassical palace from the early 19th century next to the Royal Palace; since 2003 it has been the "
        "residence of the President of Hungary.\n\n"
        "During the day there is a ceremonial changing of the guard outside, free to watch. The interior opens only "
        "occasionally, on open days.",
    ),
    Place(
        "vaci-utca",
        "architecture",
        "budapest",
        "Вулиця Ваці (Váci utca)",
        "Váci utca",
        47.49417,
        19.0525,
        ("Budapest Vaci utca.jpg", "Csörföly D", "CC BY-SA 3.0"),
        uk="Головна пішохідна вулиця Пешта тягнеться від площі Верешмарті до Центрального ринку. Магазини, кав'ярні, "
        "сувеніри й вуличні музиканти; ціни тут туристичні, тож за покупками варто зазирнути й у сусідні вулиці.\n\n"
        "Як дістатися: метро M1, станція Vörösmarty tér, або M4, станція Fővám tér.",
        ru="Главная пешеходная улица Пешта тянется от площади Вёрёшмарти до Центрального рынка. Магазины, кафе, сувениры "
        "и уличные музыканты; цены здесь туристические, поэтому за покупками стоит заглянуть и в соседние улицы.\n\n"
        "Как добраться: метро M1, станция Vörösmarty tér, или M4, станция Fővám tér.",
        en="Pest's main pedestrian street runs from Vörösmarty tér to the Great Market Hall: shops, cafés, souvenirs and "
        "street musicians. Prices are aimed at tourists, so it pays to look in the side streets too.\n\n"
        "Getting there: metro M1 to Vörösmarty tér or M4 to Fővám tér.",
        free=True,
    ),
    Place(
        "academy",
        "architecture",
        "budapest",
        "Будівля Угорської академії наук (MTA székház)",
        "Széchenyi István tér 9",
        47.50111,
        19.04639,
        ("Budapest, Magyar Tudományos Akadémia 24.jpeg", "Aisano", "CC BY-SA 4.0"),
        uk="Палац у стилі неоренесансу на площі Сечені біля Ланцюгового мосту, зведений 1865 року. Академію заснував "
        "граф Іштван Сечені, пожертвувавши на неї річний дохід своїх маєтків.\n\n"
        "Будівлю зручно оглянути ззовні дорогою до мосту; усередину потрапляють на заходи та в дні відчинених дверей.",
        ru="Дворец в стиле неоренессанса на площади Сечени у Цепного моста, построенный в 1865 году. Академию основал "
        "граф Иштван Сечени, пожертвовав на неё годовой доход своих имений.\n\n"
        "Здание удобно осмотреть снаружи по пути к мосту; внутрь попадают на мероприятия и в дни открытых дверей.",
        en="A neo-Renaissance palace on Széchenyi István tér by the Chain Bridge, completed in 1865. The Academy was "
        "founded by Count István Széchenyi, who donated a year's income from his estates.\n\n"
        "See it from outside on your way to the bridge; the interior opens for events and on open days.",
        website="https://mta.hu",
    ),
    Place(
        "postal-savings",
        "architecture",
        "budapest",
        "Поштово-ощадна каса (Postatakarékpénztár)",
        "Hold utca 4",
        47.50417,
        19.05222,
        ("View of Hungarian State Treasury building (03).jpg", "Vasyatka1", "CC BY-SA 4.0"),
        uk="Одна з найкращих будівель угорського модерну, зведена Еденом Лехнером 1901 року. Дах укритий кольоровою "
        "керамікою Жолнаї, а на фасаді — бджоли й вулики, символи ощадливості.\n\n"
        "Будівля службова, тож її розглядають ззовні — з вулиці Голд.",
        ru="Одно из лучших зданий венгерского модерна, построенное Эдёном Лехнером в 1901 году. Крыша покрыта цветной "
        "керамикой Жолнаи, а на фасаде — пчёлы и ульи, символы бережливости.\n\n"
        "Здание служебное, поэтому его рассматривают снаружи — с улицы Хольд.",
        en="One of the finest Hungarian Art Nouveau buildings, designed by Ödön Lechner in 1901. The roof is covered in "
        "colourful Zsolnay ceramics, and the façade features bees and beehives, symbols of thrift.\n\n"
        "It is an office building, so admire it from outside on Hold utca.",
    ),
    Place(
        "gellert-statue",
        "architecture",
        "budapest",
        "Пам'ятник святому Геллерту (Szent Gellért-szobor)",
        "Szent Gellért lépcső",
        47.48953,
        19.04553,
        ("Szent Gellért szobra 4.jpeg", "Aisano", "CC BY-SA 4.0"),
        uk="Пам'ятник єпископу Геллерту на схилі гори Геллерт над мостом Ержебет, відкритий 1904 року. За легендою, "
        "саме тут 1046 року язичники скинули єпископа з гори.\n\n"
        "До статуї ведуть сходи з колонадою та штучним водоспадом, а згори відкривається вид на міст і Пешт.",
        ru="Памятник епископу Геллерту на склоне горы Геллерт над мостом Эржебет, открытый в 1904 году. По легенде, "
        "именно здесь в 1046 году язычники сбросили епископа с горы.\n\n"
        "К статуе ведут лестницы с колоннадой и искусственным водопадом, а сверху открывается вид на мост и Пешт.",
        en="A monument to Bishop Gellért on Gellért Hill above Elisabeth Bridge, unveiled in 1904. Legend has it that "
        "pagans threw the bishop down the hill at this spot in 1046.\n\n"
        "Stairs with a colonnade and an artificial waterfall lead up to the statue, which overlooks the bridge and Pest.",
        free=True,
    ),
    # --- Достопримечательности › Замки и дворцы ---
    Place(
        "buda-castle",
        "castles",
        "budapest",
        "Будайський замок — Королівський палац (Budavári Palota)",
        "Szent György tér 2",
        47.49611,
        19.03972,
        ("20190502 Zamek w Budapeszcie 0647 1862 DxO.jpg", "Jakub Hałun", "CC BY-SA 4.0"),
        uk="Величезний палацовий комплекс на Будайському пагорбі, резиденція угорських королів із XIII століття. Зараз тут "
        "Угорська національна галерея, Музей історії Будапешта й Національна бібліотека Сечені.\n\n"
        "Двори й тераси з видом на Дунай відкриті безкоштовно — зазирніть до фонтана Матяша й до птаха Турула біля воріт.",
        ru="Огромный дворцовый комплекс на Будайском холме, резиденция венгерских королей с XIII века. Сейчас здесь "
        "Венгерская национальная галерея, Музей истории Будапешта и Национальная библиотека Сечени.\n\n"
        "Дворы и террасы с видом на Дунай открыты бесплатно — загляните к фонтану Матьяша и к птице Турул у ворот.",
        en="A vast palace complex on Castle Hill and the seat of Hungarian kings since the 13th century. Today it houses "
        "the Hungarian National Gallery, the Budapest History Museum and the National Széchényi Library.\n\n"
        "The courtyards and terraces overlooking the Danube are free — look for the Matthias Fountain and the Turul "
        "bird by the gate.",
        free=True,
    ),
    Place(
        "vajdahunyad",
        "castles",
        "budapest",
        "Замок Вайдагуняд (Vajdahunyad vára)",
        "Vajdahunyad sétány, Városliget",
        47.51528,
        19.08194,
        ("Vajdahunyad vára Budapest September 2013.jpg", "Felix König", "CC BY 3.0"),
        uk="Казковий замок у Міському парку, збудований до святкування тисячоліття Угорщини 1896 року. Він складений "
        "із копій відомих будівель країни різних епох — від романських до барокових, зокрема замку Гуняді в Трансильванії.\n\n"
        "Усередині — Музей сільського господарства, довкола — ставок: улітку човни, узимку ковзанка.",
        ru="Сказочный замок в Городском парке, построенный к празднованию тысячелетия Венгрии в 1896 году. Он собран "
        "из копий знаменитых зданий страны разных эпох — от романских до барочных, в том числе замка Хуньяди в Трансильвании.\n\n"
        "Внутри — Музей сельского хозяйства, вокруг — пруд: летом лодки, зимой каток.",
        en="A fairy-tale castle in City Park, built for Hungary's millennium celebrations in 1896. It combines copies of "
        "famous Hungarian buildings from different eras, from Romanesque to Baroque, including Hunyad Castle in Transylvania.\n\n"
        "Inside is the Museum of Hungarian Agriculture; around it is a lake with boating in summer and skating in winter.",
    ),
    Place(
        "visegrad-citadel",
        "castles",
        "visegrad",
        "Вишеградська фортеця (Visegrádi Fellegvár)",
        "Fellegvár, Visegrád",
        47.79361,
        18.98056,
        ("Visegrád, Fellegvár, pohled z úpatí Nagy-Villám.JPG", "Aktron", "CC BY-SA 3.0"),
        uk="Фортеця XIII століття на вершині гори над Дунайським вигином, збудована після монгольської навали. Колись "
        "тут зберігали Святу корону Угорщини.\n\n"
        "З мурів відкривається один із найгарніших краєвидів країни на Дунай. Піднятися можна стежкою від центру "
        "Вишеграда або доїхати машиною.",
        ru="Крепость XIII века на вершине горы над Излучиной Дуная, построенная после монгольского нашествия. Когда-то "
        "здесь хранили Святую корону Венгрии.\n\n"
        "С крепостных стен открывается один из самых красивых видов страны на Дунай. Подняться можно по тропе от "
        "центра Вишеграда или доехать на машине.",
        en="A 13th-century fortress on a hilltop above the Danube Bend, built after the Mongol invasion. The Holy Crown "
        "of Hungary was once kept here.\n\n"
        "The walls offer one of the finest views of the Danube in the country. Walk up the trail from the centre of "
        "Visegrád or drive.",
    ),
    Place(
        "visegrad-palace",
        "castles",
        "visegrad",
        "Королівський палац у Вишеграді (Királyi palota)",
        "Fő utca 29",
        47.7922,
        18.9741,
        ("Királyi palota maradványai (7594. számú műemlék) 6.jpg", "Elamy", "CC BY-SA 2.5 HU"),
        uk="Залишки величезного королівського палацу, де жили королі Карл Роберт і Матяш Корвін. Частину залів і "
        "ренесансні фонтани — Геркулеса й Левовий — відновлено; улітку тут проходять середньовічні фестивалі.\n\n"
        "Палац стоїть унизу, біля Дунаю, — його зручно поєднати з фортецею.",
        ru="Остатки огромного королевского дворца, где жили короли Карл Роберт и Матьяш Корвин. Часть залов и "
        "ренессансные фонтаны — Геркулеса и Львиный — восстановлены; летом здесь проходят средневековые фестивали.\n\n"
        "Дворец стоит внизу, у Дуная, — его удобно совместить с крепостью.",
        en="The remains of a vast royal palace once home to Kings Charles Robert and Matthias Corvinus. Some halls and the "
        "Renaissance Hercules and Lion fountains have been restored, and medieval festivals are held here in summer.\n\n"
        "The palace sits down by the Danube, so it combines easily with the citadel.",
    ),
    Place(
        "tata-castle",
        "castles",
        "tata",
        "Замок Тата та Старе озеро (Tatai vár, Öreg-tó)",
        "Váralja utca 1-3",
        47.6489,
        18.3194,
        ("Tata castle 04.JPG", "Joxy", "CC BY 2.5"),
        uk="Середньовічний замок на березі Старого озера (Öreg-tó) у Таті — «місті вод». У замку працює музей, довкола "
        "озера — прогулянкова набережна, а пізньої осені й узимку тут зупиняються тисячі диких гусей.\n\n"
        "Із Будапешта — близько години поїздом.",
        ru="Средневековый замок на берегу Старого озера (Öreg-tó) в Тате — «городе вод». В замке работает музей, вокруг "
        "озера — прогулочная набережная, а поздней осенью и зимой здесь останавливаются тысячи диких гусей.\n\n"
        "Из Будапешта — около часа на поезде.",
        en="A medieval castle on the shore of the Old Lake (Öreg-tó) in Tata, the 'town of waters'. The castle houses a "
        "museum, a promenade runs around the lake, and thousands of wild geese stop here in late autumn and winter.\n\n"
        "About an hour from Budapest by train.",
    ),
    Place(
        "monostor",
        "castles",
        "komarom",
        "Фортеця Моностор (Monostori erőd)",
        "Duna-part 1",
        47.75083,
        18.09472,
        ("Komárom Fortress 03.jpg", "невідомий автор", "CC BY-SA 2.5"),
        uk="Одна з найбільших фортець XIX століття в Центральній Європі, збудована австрійцями на березі Дунаю. Сотні "
        "казематів і кілометри підземних ходів можна оглянути з екскурсією; через річку — Комарно у Словаччині.\n\n"
        "Усередині прохолодно навіть улітку.",
        ru="Одна из крупнейших крепостей XIX века в Центральной Европе, построенная австрийцами на берегу Дуная. Сотни "
        "казематов и километры подземных ходов можно осмотреть с экскурсией; через реку — Комарно в Словакии.\n\n"
        "Внутри прохладно даже летом.",
        en="One of the largest 19th-century fortresses in Central Europe, built by the Austrians on the Danube. Hundreds "
        "of casemates and kilometres of tunnels can be visited on a guided tour; across the river lies Komárno in Slovakia.\n\n"
        "It stays cool inside even in summer.",
    ),
    Place(
        "esterhazy-fertod",
        "castles",
        "fertod",
        "Палац Естергазі (Esterházy-kastély)",
        "Joseph Haydn utca 2",
        47.61944,
        16.87167,
        ("Aerial image of Esterházy Palace, Fertőd (view from the southeast).jpg", "Carsten Steger", "CC BY-SA 4.0"),
        uk="«Угорський Версаль» — пишний палац у стилі рококо, збудований у XVIII столітті князем Міклошем Естергазі. "
        "Майже 30 років тут працював композитор Йозеф Гайдн.\n\n"
        "Парадні зали оглядають з екскурсією, у французькому парку влітку відбуваються концерти. Від Шопрона — близько 30 км.",
        ru="«Венгерский Версаль» — пышный дворец в стиле рококо, построенный в XVIII веке князем Миклошем Эстерхази. "
        "Почти 30 лет здесь работал композитор Йозеф Гайдн.\n\n"
        "Парадные залы осматривают с экскурсией, во французском парке летом проходят концерты. От Шопрона — около 30 км.",
        en="The 'Hungarian Versailles': a lavish Rococo palace built in the 18th century by Prince Nikolaus Esterházy. "
        "The composer Joseph Haydn worked here for almost 30 years.\n\n"
        "The state rooms are shown on guided tours, and concerts are held in the French garden in summer. "
        "About 30 km from Sopron.",
    ),
    Place(
        "szechenyi-nagycenk",
        "castles",
        "nagycenk",
        "Палац Сечені в Надьценку (Széchenyi-kastély)",
        "Kiscenki utca 3",
        47.60736,
        16.70556,
        ("Nagycenki Széchenyi-kastély és parkja.jpg", "Pellinger Attila", "CC BY 3.0"),
        uk="Родовий маєток графів Сечені, де тепер меморіальний музей «найвеличнішого угорця» Іштвана Сечені.\n\n"
        "Перед палацом — довга липова алея, поруч кінний завод, а в сезон курсує музейна вузькоколійка. Неподалік Шопрона.",
        ru="Родовое имение графов Сечени, где теперь мемориальный музей «величайшего венгра» Иштвана Сечени.\n\n"
        "Перед дворцом — длинная липовая аллея, рядом конный завод, а в сезон ходит музейная узкоколейная железная "
        "дорога. Недалеко от Шопрона.",
        en="The family seat of the Counts Széchenyi, now a memorial museum to István Széchenyi, 'the greatest Hungarian'.\n\n"
        "A long lime-tree avenue leads to the mansion; there is a stud farm nearby and, in season, a narrow-gauge "
        "museum railway. Close to Sopron.",
    ),
    Place(
        "szigliget",
        "castles",
        "szigliget",
        "Замок Сіглігет (Szigligeti vár)",
        "Várhegy, Szigliget",
        46.80485,
        17.43623,
        ("Várrom (10376. számú műemlék).jpg", "Kontiki", "CC BY-SA 2.5 HU"),
        uk="Руїни замку XIII століття на вершині пагорба над північним берегом Балатону. Підйом займає хвилин 15–20, "
        "а нагорі — панорама озера, гори Бадачонь і виноградників.\n\n"
        "Унизу — мальовниче село з будинками під очеретяними дахами.",
        ru="Руины замка XIII века на вершине холма над северным берегом Балатона. Подъём занимает минут 15–20, а наверху — "
        "панорама озера, горы Бадачонь и виноградников.\n\n"
        "Внизу — живописная деревня с домами под тростниковыми крышами.",
        en="The ruins of a 13th-century castle on a hilltop above the north shore of Lake Balaton. The climb takes 15–20 "
        "minutes and rewards you with views of the lake, Badacsony hill and the vineyards.\n\n"
        "Below lies a pretty village of thatched houses.",
    ),
    Place(
        "sumeg",
        "castles",
        "sumeg",
        "Замок Шюмег (Sümegi vár)",
        "Várhegy, Sümeg",
        46.98222,
        17.28222,
        ("Hungary, Sümeg Castle.jpg", "Peter Stehlik", "CC BY 3.0"),
        uk="Один із найкраще збережених замків Угорщини — на вапняковому пагорбі над містечком Шюмег.\n\n"
        "Улітку тут лицарські турніри, кінні шоу й середньовічні бенкети. Пішки нагору — близько 15 хвилин.",
        ru="Один из лучше всего сохранившихся замков Венгрии — на известняковом холме над городком Шюмег.\n\n"
        "Летом здесь рыцарские турниры, конные шоу и средневековые пиры. Пешком наверх — около 15 минут.",
        en="One of the best-preserved castles in Hungary, on a limestone hill above the town of Sümeg.\n\n"
        "In summer it hosts knights' tournaments, horse shows and medieval feasts. The walk up takes about 15 minutes.",
        website="https://sumegvar.hu/",
    ),
    Place(
        "kinizsi",
        "castles",
        "nagyvazsony",
        "Замок Кініжі (Kinizsi-vár)",
        "Vár utca 9",
        46.98487,
        17.69568,
        ("Nagyvazsony Kinizsi var.JPG", "GaborLajos", "CC BY-SA 2.5"),
        uk="Замок XV століття в селищі Надьвазшонь, який король Матяш подарував своєму полководцю Палу Кініжі. Збереглася "
        "висока житлова вежа-донжон — з неї видно пагорби Балатонського нагір'я.\n\n"
        "Улітку тут проходять лицарські турніри й середньовічні свята.",
        ru="Замок XV века в посёлке Надьвазшонь, который король Матьяш подарил своему полководцу Палу Кинижи. Сохранилась "
        "высокая жилая башня-донжон — с неё видно холмы Балатонского нагорья.\n\n"
        "Летом здесь проходят рыцарские турниры и средневековые праздники.",
        en="A 15th-century castle in the village of Nagyvázsony, given by King Matthias to his general Pál Kinizsi. Its tall "
        "keep survives, with views over the Balaton Uplands.\n\n"
        "Knights' tournaments and medieval festivals take place here in summer.",
    ),
    # --- Достопримечательности › Храмы и соборы ---
    Place(
        "basilica",
        "churches-cathedrals",
        "budapest",
        "Базиліка Святого Іштвана (Szent István-bazilika)",
        "Szent István tér 1",
        47.50083,
        19.05389,
        ("HUN-2015-Budapest-St. Stephen's Basilica.jpg", "Godot13", "Attribution"),
        uk="Найбільший храм Будапешта, добудований 1905 року. Висота купола — 96 метрів, стільки ж, скільки в Парламенту. "
        "Тут зберігається головна реліквія країни — права рука святого Іштвана.\n\n"
        "На купол можна піднятися (платно) — звідти кругова панорама міста; бувають органні концерти. "
        "Метро M1, станція Bajcsy-Zsilinszky út.",
        ru="Крупнейший храм Будапешта, достроенный в 1905 году. Высота купола — 96 метров, столько же, сколько у Парламента. "
        "Здесь хранится главная реликвия страны — десница святого Иштвана.\n\n"
        "На купол можно подняться (платно) — оттуда круговая панорама города; бывают органные концерты. "
        "Метро M1, станция Bajcsy-Zsilinszky út.",
        en="Budapest's largest church, completed in 1905. Its dome rises to 96 metres, the same height as Parliament. "
        "It holds the country's most precious relic, the Holy Right Hand of St Stephen.\n\n"
        "You can climb to the dome (paid) for a 360° view of the city; organ concerts are held here too. "
        "Metro M1 to Bajcsy-Zsilinszky út.",
        website="http://www.bazilika.biz/",
    ),
    Place(
        "matthias",
        "churches-cathedrals",
        "budapest",
        "Церква Матяша (Mátyás-templom)",
        "Szentháromság tér 2",
        47.50194,
        19.03417,
        ("Matthias Church, Budapest, 2017.jpg", "Stefan Schäfer, Lich", "CC BY-SA 4.0"),
        uk="Готичний храм на Будайському пагорбі, де 1867 року коронували Франца Йосифа та Єлизавету (Сісі). Його "
        "впізнають за строкатою черепицею Жолнаї та стрункою дзвіницею; вигляд XIX століття йому надав архітектор "
        "Фрідєш Шулек.\n\n"
        "Вхід платний, у храмі бувають органні концерти.",
        ru="Готический храм на Будайском холме, где в 1867 году короновали Франца Иосифа и Елизавету (Сиси). Его узнают "
        "по пёстрой черепице Жолнаи и стройной колокольне; облик XIX века ему придал архитектор Фридьеш Шулек.\n\n"
        "Вход платный, в храме бывают органные концерты.",
        en="A Gothic church on Castle Hill where Franz Joseph and Elisabeth (Sisi) were crowned in 1867. It is known for "
        "its colourful Zsolnay roof tiles and slender bell tower; its 19th-century look is the work of architect "
        "Frigyes Schulek.\n\n"
        "Admission is paid; organ concerts are held here.",
        website="https://www.matyas-templom.hu/",
    ),
    Place(
        "dohany",
        "churches-cathedrals",
        "budapest",
        "Велика синагога на вулиці Догань (Dohány utcai zsinagóga)",
        "Dohány utca 2",
        47.4959,
        19.0607,
        ("Budapest - Dohány utcai Zsinagóga (38379870696).jpg", "Fred Romero", "CC BY 2.0"),
        uk="Найбільша синагога Європи, збудована 1859 року в мавританському стилі. До комплексу входять Єврейський музей, "
        "Храм героїв, кладовище та Меморіал жертвам Голокосту — металева плакуча верба з іменами загиблих.\n\n"
        "У суботу та на єврейські свята зачинено; чоловікам видають кіпу, на вході — огляд.",
        ru="Крупнейшая синагога Европы, построенная в 1859 году в мавританском стиле. В комплекс входят Еврейский музей, "
        "Храм героев, кладбище и Мемориал жертвам Холокоста — металлическая плакучая ива с именами погибших.\n\n"
        "По субботам и в еврейские праздники закрыто; мужчинам выдают кипу, на входе — досмотр.",
        en="Europe's largest synagogue, built in 1859 in the Moorish Revival style. The complex includes the Jewish Museum, "
        "the Heroes' Temple, a cemetery and the Holocaust Memorial, a metal weeping willow bearing victims' names.\n\n"
        "Closed on Saturdays and Jewish holidays; men are given a kippah, and there is a security check at the entrance.",
    ),
    Place(
        "cave-church",
        "churches-cathedrals",
        "budapest",
        "Печерна церква на горі Геллерт (Sziklatemplom)",
        "Szent Gellért rakpart 1",
        47.48492,
        19.05217,
        ("Rockchapel.JPG", "Ramirez HUN", "CC BY-SA 3.0"),
        uk="Каплиця в печері гори Геллерт навпроти купальні Геллерт, освячена 1926 року ченцями-павлінами. 1951 року "
        "комуністи замурували вхід і заарештували ченців; церкву повернули вірянам 1989-го.\n\n"
        "Вхід платний, є аудіогід. Як дістатися: метро M4 або трамвай, зупинка Szent Gellért tér.",
        ru="Часовня в пещере горы Геллерт напротив купальни Геллерт, освящённая в 1926 году монахами-паулинами. В 1951 году "
        "коммунисты замуровали вход и арестовали монахов; церковь вернули верующим в 1989-м.\n\n"
        "Вход платный, есть аудиогид. Как добраться: метро M4 или трамвай, остановка Szent Gellért tér.",
        en="A chapel in a cave on Gellért Hill opposite the Gellért Baths, consecrated by Pauline monks in 1926. In 1951 the "
        "communists walled up the entrance and arrested the monks; the church was returned to the faithful in 1989.\n\n"
        "Admission is paid, with an audio guide. Getting there: metro M4 or tram to Szent Gellért tér.",
    ),
    Place(
        "st-anne",
        "churches-cathedrals",
        "budapest",
        "Церква Святої Анни (Szent Anna-templom)",
        "Batthyány tér 7",
        47.5056,
        19.0384,
        (
            "Budapest, felsővízivárosi római katolikus templom 2021 01.jpg",
            "Pasztilla aka Attila Terbócs",
            "CC BY-SA 4.0",
        ),
        uk="Барокова церква середини XVIII століття з двома вежами на площі Баттяні. З площі відкривається один із "
        "найкращих видів на Парламент через Дунай.\n\n"
        "Поруч — станція метро M2 Batthyány tér і пристань річкових трамвайчиків.",
        ru="Барочная церковь середины XVIII века с двумя башнями на площади Баттьяни. С площади открывается один из лучших "
        "видов на Парламент через Дунай.\n\n"
        "Рядом — станция метро M2 Batthyány tér и пристань речных трамвайчиков.",
        en="A twin-towered Baroque church from the mid-18th century on Batthyány tér. The square offers one of the best "
        "views of Parliament across the Danube.\n\n"
        "Next to it are the M2 metro station Batthyány tér and a river-boat stop.",
        website="http://felsovizivaros.plebania.hu/",
    ),
    Place(
        "vac-cathedral",
        "churches-cathedrals",
        "vac",
        "Кафедральний собор у Ваці (Váci székesegyház)",
        "Konstantin tér 1",
        47.77594,
        19.13137,
        ("Vác Cathedral. - Hungary.JPG", "Globetrotter19", "CC BY-SA 3.0"),
        uk="Монументальний собор XVIII століття в стилі класицизму на площі Костянтина у Ваці — містечку на Дунайському "
        "вигині. Купол прикрашає фреска австрійського майстра Франца Антона Маульберча.\n\n"
        "Із Будапешта — близько 40 хвилин поїздом; собор зручно поєднати з прогулянкою набережною.",
        ru="Монументальный собор XVIII века в стиле классицизма на площади Константина в Ваце — городке на Излучине Дуная. "
        "Купол украшает фреска австрийского мастера Франца Антона Маульберча.\n\n"
        "Из Будапешта — около 40 минут на поезде; собор удобно совместить с прогулкой по набережной.",
        en="A monumental 18th-century Neoclassical cathedral on Konstantin tér in Vác, a small town on the Danube Bend. "
        "Its dome is decorated with a fresco by the Austrian painter Franz Anton Maulbertsch.\n\n"
        "About 40 minutes from Budapest by train; combine it with a stroll along the riverside.",
        website="http://vaci.szekesegyhaz.hu/",
    ),
    Place(
        "fehervar-cathedral",
        "churches-cathedrals",
        "szekesfehervar",
        "Собор Святого Іштвана (Szent István-székesegyház)",
        "Arany János utca 9",
        47.19054,
        18.41023,
        ("Saint Stephen's Basilica - panoramio - fabiolah (1).jpg", "fabiolah", "CC BY 3.0"),
        uk="Бароковий собор XVIII століття в центрі Секешфегервара — міста, де в середньовіччі коронували й ховали "
        "угорських королів.\n\n"
        "Поруч — Сад руїн із залишками середньовічної базиліки. Із Будапешта — близько години поїздом.",
        ru="Барочный собор XVIII века в центре Секешфехервара — города, где в Средние века короновали и хоронили "
        "венгерских королей.\n\n"
        "Рядом — Сад руин с остатками средневековой базилики. Из Будапешта — около часа на поезде.",
        en="An 18th-century Baroque cathedral in the centre of Székesfehérvár, the city where Hungarian kings were crowned "
        "and buried in the Middle Ages.\n\n"
        "Nearby is the Ruin Garden with the remains of the medieval basilica. About an hour from Budapest by train.",
    ),
    # --- Достопримечательности › Мосты и площади ---
    Place(
        "chain-bridge",
        "bridges-squares",
        "budapest",
        "Ланцюговий міст Сечені (Széchenyi lánchíd)",
        "Széchenyi lánchíd",
        47.49889,
        19.04361,
        ("Budapest - Chain Bridge - panoramio.jpg", "Alireza Javaheri", "CC BY 3.0"),
        uk="Перший постійний міст між Будою та Пештом, відкритий 1849 року за проєктом англійця Вільяма Кларка. Входи "
        "охороняють кам'яні леви.\n\n"
        "Після реставрації 2021–2023 років приватні авто мостом не їздять, тож ним приємно гуляти пішки — "
        "особливо ввечері, коли міст підсвічують.",
        ru="Первый постоянный мост между Будой и Пештом, открытый в 1849 году по проекту англичанина Уильяма Кларка. "
        "Входы охраняют каменные львы.\n\n"
        "После реставрации 2021–2023 годов частные машины по мосту не ездят, поэтому по нему приятно гулять пешком — "
        "особенно вечером, когда мост подсвечивают.",
        en="The first permanent bridge between Buda and Pest, opened in 1849 to a design by the Englishman William Tierney "
        "Clark and guarded by stone lions.\n\n"
        "Since its 2021–2023 restoration it has been closed to private cars, which makes it a pleasant walk — "
        "especially in the evening when it is lit up.",
        free=True,
    ),
    Place(
        "liberty-bridge",
        "bridges-squares",
        "budapest",
        "Міст Свободи (Szabadság híd)",
        "Szabadság híd",
        47.48556,
        19.055,
        ("Budapesti Szabadság híd Pestről 2014.JPG", "KovácsD", "CC BY-SA 4.0"),
        uk="Зелений міст у стилі модерну з міфічними птахами Турулами на вершинах, відкритий 1896 року до тисячоліття "
        "Угорщини. З'єднує Центральний ринок із купальнею Геллерт і підніжжям однойменної гори.\n\n"
        "Улітку на вихідних міст іноді закривають для машин, і містяни сидять просто на його балках.",
        ru="Зелёный мост в стиле модерна с мифическими птицами Турул на вершинах, открытый в 1896 году к тысячелетию "
        "Венгрии. Соединяет Центральный рынок с купальней Геллерт и подножием одноимённой горы.\n\n"
        "Летом по выходным мост иногда закрывают для машин, и горожане сидят прямо на его балках.",
        en="A green Art Nouveau bridge topped with mythical Turul birds, opened in 1896 for Hungary's millennium. It links "
        "the Great Market Hall with the Gellért Baths at the foot of Gellért Hill.\n\n"
        "On some summer weekends it is closed to traffic and locals sit right on its girders.",
        free=True,
    ),
    Place(
        "elisabeth-bridge",
        "bridges-squares",
        "budapest",
        "Міст Єлизавети (Erzsébet híd)",
        "Erzsébet híd",
        47.49083,
        19.04917,
        ("View from Citadella on Budapest 2005 154.jpg", "Norbert Aepli", "CC BY 2.5"),
        uk="Білий висячий міст, названий на честь імператриці Єлизавети — Сісі. Перший міст 1903 року підірвали 1945-го, "
        "а теперішній збудували 1964 року: це єдиний центральний міст, який не відновлювали в колишньому вигляді.\n\n"
        "Найкращий вид на нього — з гори Геллерт і від пам'ятника святому Геллерту.",
        ru="Белый висячий мост, названный в честь императрицы Елизаветы — Сиси. Первый мост 1903 года взорвали в 1945-м, "
        "а нынешний построили в 1964 году: это единственный центральный мост, который не восстанавливали в прежнем виде.\n\n"
        "Лучший вид на него — с горы Геллерт и от памятника святому Геллерту.",
        en="A white suspension bridge named after Empress Elisabeth, 'Sisi'. The original 1903 bridge was blown up in 1945, "
        "and the current one opened in 1964 — the only central bridge not rebuilt in its original form.\n\n"
        "The best view of it is from Gellért Hill and the St Gellért monument.",
        free=True,
    ),
    Place(
        "margaret-bridge",
        "bridges-squares",
        "budapest",
        "Міст Маргіт (Margit híd)",
        "Margit híd",
        47.51472,
        19.04361,
        ("A steel arch bridge over calm water (Unsplash).jpg", "Daniel Olah", "CC0"),
        uk="Другий постійний міст Будапешта (1876), спроєктований французьким інженером Ернестом Гуеном. Посередині міст "
        "заломлюється під кутом, і від нього відгалужується спуск на острів Маргіт.\n\n"
        "Мостом ходять трамваї 4 і 6, а з нього добре видно Парламент і Будайський пагорб.",
        ru="Второй постоянный мост Будапешта (1876), спроектированный французским инженером Эрнестом Гуэном. Посередине "
        "мост изгибается под углом, и от него ответвляется спуск на остров Маргит.\n\n"
        "По мосту ходят трамваи 4 и 6, а с него хорошо видны Парламент и Будайский холм.",
        en="Budapest's second permanent bridge (1876), designed by the French engineer Ernest Goüin. It bends at an angle "
        "in the middle, where a spur leads down to Margaret Island.\n\n"
        "Trams 4 and 6 cross it, and it offers fine views of Parliament and Castle Hill.",
        free=True,
    ),
    Place(
        "heroes-square",
        "bridges-squares",
        "budapest",
        "Площа Героїв (Hősök tere)",
        "Hősök tere",
        47.51528,
        19.07806,
        ("Heroes Square Budapest 2010 01.jpg", "Petr Šmerkl, Wikipedia", "CC BY-SA 3.0"),
        uk="Парадна площа в кінці проспекту Андраші з Монументом тисячоліття: архангел Гавриїл на 36-метровій колоні, "
        "довкола — вожді семи угорських племен, королі й герої країни.\n\n"
        "Обабіч — Музей образотворчих мистецтв і Кунстхалле, за площею починається Міський парк. "
        "Метро M1, станція Hősök tere.",
        ru="Парадная площадь в конце проспекта Андраши с Монументом тысячелетия: архангел Гавриил на 36-метровой колонне, "
        "вокруг — вожди семи венгерских племён, короли и герои страны.\n\n"
        "По бокам — Музей изобразительных искусств и Кунстхалле, за площадью начинается Городской парк. "
        "Метро M1, станция Hősök tere.",
        en="The grand square at the end of Andrássy út with the Millennium Monument: the Archangel Gabriel atop a 36-metre "
        "column, surrounded by the chieftains of the seven Magyar tribes and Hungary's kings and heroes.\n\n"
        "It is flanked by the Museum of Fine Arts and the Műcsarnok, with City Park just behind. Metro M1 to Hősök tere.",
        extra=("architecture",),
        free=True,
    ),
    # --- Достопримечательности › Смотровые площадки ---
    Place(
        "fishermens",
        "viewpoints",
        "budapest",
        "Рибальський бастіон (Halászbástya)",
        "Szentháromság tér 5",
        47.50222,
        19.03472,
        ("Halászbástya épülete díszlépcsővel (103. számú műemlék) 28.jpg", "TUX", "CC BY-SA 2.5 HU"),
        uk="Білі неороманські тераси із сімома вежами — за кількістю угорських племен, — збудовані в 1895–1902 роках "
        "за проєктом Фрідєша Шулека. Звідси найкращий вид на Парламент і Дунай.\n\n"
        "Нижні тераси безкоштовні, за верхні вдень у сезон беруть плату; приходьте на світанку або ввечері, коли менше людей.",
        ru="Белые неороманские террасы с семью башнями — по числу венгерских племён, — построенные в 1895–1902 годах по "
        "проекту Фридьеша Шулека. Отсюда лучший вид на Парламент и Дунай.\n\n"
        "Нижние террасы бесплатные, за верхние днём в сезон берут плату; приходите на рассвете или вечером, когда "
        "меньше людей.",
        en="White neo-Romanesque terraces with seven towers, one for each Magyar tribe, built in 1895–1902 to a design by "
        "Frigyes Schulek. This is the best viewpoint over Parliament and the Danube.\n\n"
        "The lower terraces are free; the upper ones charge a fee during the day in season. Come at sunrise or in the "
        "evening when it is quieter.",
        extra=("architecture",),
    ),
    Place(
        "citadella",
        "viewpoints",
        "budapest",
        "Цитадель на горі Геллерт (Citadella)",
        "Citadella sétány 1",
        47.48694,
        19.04639,
        ("Bastion of Hungarian Freedom 2026.jpg", "Elekes Andor", "CC BY 4.0"),
        uk="Фортеця на вершині гори Геллерт, яку австрійці збудували після революції 1848–1849 років, щоб тримати місто "
        "під прицілом. Поруч — Статуя Свободи, яку видно майже звідусіль.\n\n"
        "Після довгої реконструкції Цитадель знову відкрита з 2026 року, а панорама Дунаю й мостів звідси — одна з "
        "найкращих у місті. Піднятися можна пішки від мосту Ержебет або автобусом 27.",
        ru="Крепость на вершине горы Геллерт, которую австрийцы построили после революции 1848–1849 годов, чтобы держать "
        "город под прицелом. Рядом — Статуя Свободы, видная почти отовсюду.\n\n"
        "После долгой реконструкции Цитадель снова открыта с 2026 года, а панорама Дуная и мостов отсюда — одна из "
        "лучших в городе. Подняться можно пешком от моста Эржебет или на автобусе 27.",
        en="A fortress on top of Gellért Hill, built by the Austrians after the 1848–49 revolution to keep the city in "
        "check. Next to it stands the Liberty Statue, visible from almost everywhere.\n\n"
        "After a long reconstruction the Citadella reopened in 2026, and its view of the Danube and bridges is one of "
        "the best in the city. Walk up from Elisabeth Bridge or take bus 27.",
        website="https://citadella.hu",
    ),
    Place(
        "budapest-eye",
        "viewpoints",
        "budapest",
        "Колесо огляду Budapest Eye",
        "Erzsébet tér",
        47.49813,
        19.05201,
        ("Budapest, V. Erzsébet tér, Budapest Sziget Eye.JPG", "Globetrotter19", "CC BY-SA 4.0"),
        uk="Колесо огляду на площі Ержебет у самому центрі Пешта. З кабінки видно Базиліку, Парламент, Будайський пагорб "
        "і дахи міста; особливо гарно ввечері.\n\n"
        "Поруч — станція метро Deák Ferenc tér.",
        ru="Колесо обозрения на площади Эржебет в самом центре Пешта. Из кабинки видны Базилика, Парламент, Будайский холм "
        "и крыши города; особенно красиво вечером.\n\n"
        "Рядом — станция метро Deák Ferenc tér.",
        en="A Ferris wheel on Erzsébet tér in the very centre of Pest. From the cabin you can see the Basilica, Parliament, "
        "Castle Hill and the city's rooftops — especially lovely in the evening.\n\n"
        "Next to Deák Ferenc tér metro station.",
    ),
    # --- Достопримечательности › Необычные места ---
    Place(
        "labyrinth",
        "unusual-places",
        "budapest",
        "Лабіринт Будайської фортеці (Budavári Labirintus)",
        "Úri utca 9",
        47.50016,
        19.0341,
        ("Budapest Labyrinth.JPG", "Elelicht", "CC BY-SA 3.0"),
        uk="Мережа природних печер і підвалів під Будайським пагорбом, які століттями слугували погребами, сховищем і "
        "в'язницею. За легендою, тут тримали в полоні Влада Цепеша — того самого Дракулу.\n\n"
        "Усередині прохолодно й напівтемно, візьміть кофту; вхід із вулиці Урі, 9.",
        ru="Сеть природных пещер и подвалов под Будайским холмом, которые веками служили погребами, убежищем и тюрьмой. "
        "По легенде, здесь держали в плену Влада Цепеша — того самого Дракулу.\n\n"
        "Внутри прохладно и полутемно, возьмите кофту; вход с улицы Ури, 9.",
        en="A network of natural caves and cellars beneath Castle Hill, used for centuries as cellars, shelter and prison. "
        "Legend says Vlad the Impaler — the real Dracula — was held captive here.\n\n"
        "It is cool and dim inside, so bring a jumper; the entrance is at Úri utca 9.",
        website="http://labirintus.eu",
    ),
    # --- Музеи и культура ---
    Place(
        "national-museum",
        "museums-general",
        "budapest",
        "Угорський національний музей (Magyar Nemzeti Múzeum)",
        "Múzeum körút 14-16",
        47.49111,
        19.06278,
        ("Magyar Nemzeti Múzeum épülete.JPG", "EtelkaCsilla", "CC BY-SA 3.0"),
        uk="Головний історичний музей країни, заснований 1802 року. Класицистична будівля з колонадою зведена 1847 року, "
        "а з її сходами пов'язують початок революції 15 березня 1848 року.\n\n"
        "Експозиція — від давнини до XX століття, зокрема коронаційна мантія угорських королів. "
        "Метро M3 або M4, станція Kálvin tér.",
        ru="Главный исторический музей страны, основанный в 1802 году. Классическое здание с колоннадой построено в 1847 году, "
        "а с его ступенями связывают начало революции 15 марта 1848 года.\n\n"
        "Экспозиция — от древности до XX века, в том числе коронационная мантия венгерских королей. "
        "Метро M3 или M4, станция Kálvin tér.",
        en="The country's main history museum, founded in 1802. Its colonnaded Neoclassical building dates from 1847, and "
        "its steps are linked with the start of the revolution on 15 March 1848.\n\n"
        "The collection runs from prehistory to the 20th century and includes the coronation mantle of Hungarian kings. "
        "Metro M3 or M4 to Kálvin tér.",
        website="https://mnm.hu/",
    ),
    Place(
        "fine-arts",
        "museums-general",
        "budapest",
        "Музей образотворчих мистецтв (Szépművészeti Múzeum)",
        "Dózsa György út 41",
        47.51587,
        19.07678,
        ("Budapest Fine Arts Museum R01.jpg", "Marc Ryckaert (MJJR)", "CC BY 3.0"),
        uk="Музей на площі Героїв із колекцією європейського мистецтва від Стародавнього Єгипту й античності до XVIII "
        "століття. Серед перлин — одна з найкращих поза Іспанією колекцій Ель Греко, а також Рафаель, Брейгель, Гойя.\n\n"
        "Не пропустіть відреставрований Романський зал. Метро M1, станція Hősök tere.",
        ru="Музей на площади Героев с коллекцией европейского искусства от Древнего Египта и античности до XVIII века. "
        "Среди жемчужин — одна из лучших за пределами Испании коллекций Эль Греко, а также Рафаэль, Брейгель, Гойя.\n\n"
        "Не пропустите отреставрированный Романский зал. Метро M1, станция Hősök tere.",
        en="A museum on Heroes' Square with European art from ancient Egypt and classical antiquity to the 18th century. "
        "Highlights include one of the finest El Greco collections outside Spain, plus Raphael, Bruegel and Goya.\n\n"
        "Don't miss the restored Romanesque Hall. Metro M1 to Hősök tere.",
        website="https://www.szepmuveszeti.hu",
    ),
    Place(
        "ethnography",
        "museums-general",
        "budapest",
        "Етнографічний музей (Néprajzi Múzeum)",
        "Dózsa György út 35",
        47.51161,
        19.08094,
        ("Budapest, Néprajzi Múzeum 2022 01.jpg", "Pasztilla aka Attila Terbócs", "CC BY-SA 4.0"),
        uk="Музей народної культури Угорщини та всього світу в новій будівлі 2022 року в Міському парку.\n\n"
        "Сама будівля — пам'ятка: її вигнутий дах-сад схожий на трамплін, на нього можна піднятися й подивитися на "
        "парк згори. Метро M1, станція Hősök tere.",
        ru="Музей народной культуры Венгрии и всего мира в новом здании 2022 года в Городском парке.\n\n"
        "Само здание — достопримечательность: его изогнутая крыша-сад похожа на трамплин, на неё можно подняться и "
        "посмотреть на парк сверху. Метро M1, станция Hősök tere.",
        en="A museum of Hungarian and world folk culture in a new 2022 building in City Park.\n\n"
        "The building itself is a sight: its curved roof garden looks like a ski jump, and you can climb it for a view "
        "over the park. Metro M1 to Hősök tere.",
        website="https://www.neprajz.hu/",
    ),
    Place(
        "history-museum",
        "museums-general",
        "budapest",
        "Музей історії Будапешта — Замковий музей (Vármúzeum)",
        "Szent György tér 2",
        47.49528,
        19.04056,
        ("BTM1.jpg", "Vadaro", "Public domain"),
        uk="Музей у корпусі «E» Королівського палацу розповідає історію Будапешта від давнини до наших днів.\n\n"
        "Найцікавіше — зали середньовічного королівського палацу та готичні статуї, знайдені під час розкопок. "
        "Вхід із Левового двору (Oroszlános udvar).",
        ru="Музей в корпусе «E» Королевского дворца рассказывает историю Будапешта от древности до наших дней.\n\n"
        "Самое интересное — залы средневекового королевского дворца и готические статуи, найденные при раскопках. "
        "Вход со Львиного двора (Oroszlános udvar).",
        en="Housed in wing E of the Royal Palace, the museum tells the story of Budapest from prehistory to the present.\n\n"
        "Highlights are the halls of the medieval royal palace and the Gothic statues found during excavations. "
        "Enter from the Lion Courtyard (Oroszlános udvar).",
        website="http://www.btm.hu",
    ),
    Place(
        "terror",
        "museums-general",
        "budapest",
        "Будинок терору (Terror Háza)",
        "Andrássy út 60",
        47.50683,
        19.06514,
        ("Budapest - Terror Háza Múzeum (37766898364).jpg", "Fred Romero", "CC BY 2.0"),
        uk="Музей у будинку на проспекті Андраші, 60, де 1944 року був штаб угорських нацистів (партії «Схрещені стріли»), "
        "а потім — комуністичної таємної поліції. Експозиція розповідає про жертв обох диктатур, у підвалі збереглися "
        "тюремні камери.\n\n"
        "Справляє сильне враження — з маленькими дітьми краще не йти. Метро M1, станція Vörösmarty utca.",
        ru="Музей в доме на проспекте Андраши, 60, где в 1944 году был штаб венгерских нацистов (партии «Скрещённые стрелы»), "
        "а затем — коммунистической тайной полиции. Экспозиция рассказывает о жертвах обеих диктатур, в подвале "
        "сохранились тюремные камеры.\n\n"
        "Производит сильное впечатление — с маленькими детьми лучше не идти. Метро M1, станция Vörösmarty utca.",
        en="A museum at Andrássy út 60, the building that served as headquarters of the Hungarian Nazis (the Arrow Cross "
        "Party) in 1944 and then of the communist secret police. It tells the story of the victims of both "
        "dictatorships, and the prison cells in the basement survive.\n\n"
        "It is a powerful experience and not for small children. Metro M1 to Vörösmarty utca.",
        website="http://terrorhaza.hu/",
    ),
    Place(
        "aquincum",
        "museums-general",
        "budapest",
        "Аквінкум — музей і руїни римського міста (Aquincum)",
        "Szentendrei út 135",
        47.56563,
        19.04982,
        ("AquincM1.jpg", "Vadaro", "Public domain"),
        uk="Руїни римського міста Аквінкум — столиці провінції Нижня Паннонія — в Обуді. Просто неба збереглися вулиці, "
        "терми й житлові квартали, у музеї — мозаїки та реконструкція римського водяного органа.\n\n"
        "Відкриту частину краще оглядати в теплу пору року. Як дістатися: приміський поїзд HÉV H5, станція Aquincum.",
        ru="Руины римского города Аквинкум — столицы провинции Нижняя Паннония — в Обуде. Под открытым небом сохранились "
        "улицы, бани и жилые кварталы, в музее — мозаики и реконструкция римского водяного органа.\n\n"
        "Открытую часть лучше смотреть в тёплое время года. Как добраться: пригородный поезд HÉV H5, станция Aquincum.",
        en="The ruins of the Roman town of Aquincum, capital of the province of Pannonia Inferior, in Óbuda. Streets, baths "
        "and homes survive in the open air, and the museum shows mosaics and a reconstructed Roman water organ.\n\n"
        "The open-air part is best seen in the warmer months. Getting there: HÉV suburban train H5 to Aquincum.",
        website="http://www.aquincum.hu/",
    ),
    Place(
        "national-theatre",
        "theatres",
        "budapest",
        "Національний театр (Nemzeti Színház)",
        "Bajor Gizi park 1",
        47.47083,
        19.07083,
        ("National Theatre Budapest.jpg", "Yelkrokoyade", "CC BY-SA 3.0"),
        uk="Сучасна будівля театру 2002 року на березі Дунаю поруч із Палацом мистецтв MÜPA. Довкола — парк зі "
        "скульптурами й незвичними архітектурними деталями, де можна погуляти й без квитка.\n\n"
        "Вистави йдуть угорською. Як дістатися: трамвай 2 або HÉV H7, зупинка Müpa – Nemzeti Színház.",
        ru="Современное здание театра 2002 года на берегу Дуная рядом с Дворцом искусств MÜPA. Вокруг — парк со "
        "скульптурами и необычными архитектурными деталями, где можно погулять и без билета.\n\n"
        "Спектакли идут на венгерском. Как добраться: трамвай 2 или HÉV H7, остановка Müpa – Nemzeti Színház.",
        en="A modern theatre building from 2002 on the Danube next to the Müpa Palace of Arts, surrounded by a park with "
        "sculptures and unusual architectural features that you can explore without a ticket.\n\n"
        "Performances are in Hungarian. Getting there: tram 2 or HÉV H7 to Müpa – Nemzeti Színház.",
        website="http://www.nemzetiszinhaz.hu/",
    ),
    # --- Купальни и вода ---
    Place(
        "szechenyi-bath",
        "thermal-baths",
        "budapest",
        "Купальня Сечені (Széchenyi fürdő)",
        "Állatkerti körút 9-11",
        47.51833,
        19.08222,
        ("Budapest Széchenyi Baths R01.jpg", "Marc Ryckaert (MJJR)", "CC BY 3.0"),
        uk="Одна з найбільших купалень Європи, збудована 1913 року в стилі необароко. Знамениті відкриті басейни з "
        "термальною водою працюють цілий рік — навіть узимку люди плавають і грають у шахи просто у воді. Усередині — "
        "безліч басейнів, саун і парних.\n\n"
        "Візьміть шльопанці й рушник (можна взяти напрокат). Метро M1, станція Széchenyi fürdő.",
        ru="Одна из крупнейших купален Европы, построенная в 1913 году в стиле необарокко. Знаменитые открытые бассейны с "
        "термальной водой работают круглый год — даже зимой люди плавают и играют в шахматы прямо в воде. Внутри — "
        "множество бассейнов, саун и парных.\n\n"
        "Возьмите шлёпанцы и полотенце (можно взять напрокат). Метро M1, станция Széchenyi fürdő.",
        en="One of Europe's largest spa complexes, built in 1913 in neo-Baroque style. Its famous outdoor thermal pools are "
        "open all year — even in winter people swim and play chess in the water. Inside are many more pools, saunas "
        "and steam rooms.\n\n"
        "Bring flip-flops and a towel (both can be rented). Metro M1 to Széchenyi fürdő.",
        website="http://www.szechenyifurdo.hu/",
    ),
    Place(
        "lukacs",
        "thermal-baths",
        "budapest",
        "Купальня Лукач (Lukács fürdő)",
        "Frankel Leó út 25-29",
        47.5175,
        19.0372,
        ("Lukacs spa 3.jpg", "kallerna", "CC BY-SA 4.0"),
        uk="Купальня в Буді біля мосту Маргіт, яку дуже люблять місцеві: тут спокійніше, ніж у найвідоміших купальнях. "
        "Відкриті й криті термальні басейни, сауни та питний зал із мінеральною водою.\n\n"
        "Як дістатися: трамваї 4 і 6 до Margit híd, budai hídfő, далі 5 хвилин пішки.",
        ru="Купальня в Буде у моста Маргит, которую очень любят местные: здесь спокойнее, чем в самых знаменитых купальнях. "
        "Открытые и крытые термальные бассейны, сауны и питьевой зал с минеральной водой.\n\n"
        "Как добраться: трамваи 4 и 6 до Margit híd, budai hídfő, дальше 5 минут пешком.",
        en="A bath in Buda near Margaret Bridge, much loved by locals and calmer than the famous spas. Outdoor and indoor "
        "thermal pools, saunas and a drinking hall with mineral water.\n\n"
        "Getting there: tram 4 or 6 to Margit híd, budai hídfő, then a 5-minute walk.",
    ),
    Place(
        "rudas",
        "thermal-baths",
        "budapest",
        "Купальня Рудаш (Rudas fürdő)",
        "Döbrentei tér 9",
        47.48909,
        19.04787,
        ("Rudas Fürdő.jpg", "Elekes Andor", "CC BY-SA 4.0"),
        uk="Турецька лазня XVI століття з восьмикутним басейном під старовинним куполом, а на даху — панорамний басейн "
        "із видом на Дунай. У п'ятницю й суботу бувають нічні купання.\n\n"
        "У турецькій частині є окремі чоловічі й жіночі дні — уточнюйте розклад. Купальня біля будайського кінця "
        "мосту Ержебет.",
        ru="Турецкая баня XVI века с восьмиугольным бассейном под старинным куполом, а на крыше — панорамный бассейн с "
        "видом на Дунай. По пятницам и субботам бывают ночные купания.\n\n"
        "В турецкой части есть отдельные мужские и женские дни — уточняйте расписание. Купальня у будайского конца "
        "моста Эржебет.",
        en="A 16th-century Turkish bath with an octagonal pool under its ancient dome, plus a rooftop panorama pool "
        "overlooking the Danube. Night bathing is offered on Fridays and Saturdays.\n\n"
        "The Turkish section has men-only and women-only days, so check the schedule. At the Buda end of Elisabeth Bridge.",
        website="http://www.rudasfurdo.hu/",
    ),
    Place(
        "veli-bej",
        "thermal-baths",
        "budapest",
        "Купальня Велі Бей (Veli Bej fürdő)",
        "Árpád fejedelem útja 7",
        47.51905,
        19.03698,
        ("Budapest, Veli Bej fürdő.jpg", "Christo", "CC BY-SA 4.0"),
        uk="Одна з найстаріших турецьких лазень Будапешта, збудована в XVI столітті й після реставрації відкрита 2012 року. "
        "Восьмикутний басейн під куполом, маленькі басейни довкола, парна й сауна — і значно менше туристів, ніж у "
        "великих купальнях.\n\n"
        "Лазня розташована на території лікарні Irgalmasrendi Kórház, вхід із вулиці Árpád fejedelem útja, 7.",
        ru="Одна из старейших турецких бань Будапешта, построенная в XVI веке и после реставрации открытая в 2012 году. "
        "Восьмиугольный бассейн под куполом, маленькие бассейны вокруг, парная и сауна — и гораздо меньше туристов, "
        "чем в больших купальнях.\n\n"
        "Баня находится на территории больницы Irgalmasrendi Kórház, вход с улицы Árpád fejedelem útja, 7.",
        en="One of Budapest's oldest Turkish baths, built in the 16th century and reopened after restoration in 2012. "
        "An octagonal pool under the dome, small pools around it, a steam room and sauna — and far fewer tourists "
        "than the big spas.\n\n"
        "It is on the grounds of the Irgalmasrendi Hospital; enter from Árpád fejedelem útja 7.",
    ),
    Place(
        "dandar",
        "thermal-baths",
        "budapest",
        "Купальня Дандар (Dandár fürdő)",
        "Dandár utca 5-7",
        47.47637,
        19.07108,
        ("Dandár utcai gyógyfürdő épülete (Budapest).jpg", "Misibacsi", "CC BY-SA 3.0"),
        uk="Невелика районна купальня в IX районі, відкрита 1930 року. Термальні басейни й сауна; відвідувачі здебільшого "
        "місцеві, а ціни нижчі, ніж у знаменитих купальнях.\n\n"
        "Добрий варіант, якщо хочеться термальної води без натовпу туристів.",
        ru="Небольшая районная купальня в IX районе, открытая в 1930 году. Термальные бассейны и сауна; публика в основном "
        "местная, а цены ниже, чем в знаменитых купальнях.\n\n"
        "Хороший вариант, если хочется термальной воды без толпы туристов.",
        en="A small neighbourhood bath in District IX, opened in 1930. Thermal pools and a sauna, a mostly local crowd and "
        "lower prices than the famous spas.\n\n"
        "A good choice if you want thermal water without the tourist crowds.",
    ),
    Place(
        "dagaly",
        "thermal-baths",
        "budapest",
        "Купальня Дагай (Dagály fürdő)",
        "Népfürdő utca 36",
        47.53944,
        19.06139,
        ("Dagály medencéi.2082.jpg", "Padrag", "CC BY-SA 3.0"),
        uk="Велика купальня й пляж на березі Дунаю в XIII районі, поруч із Дунай-Ареною. Улітку працюють численні відкриті "
        "басейни й зелена зона для відпочинку, термальні басейни відкриті цілий рік.\n\n"
        "Метро M3, станція Árpád híd.",
        ru="Большая купальня и пляж на берегу Дуная в XIII районе, рядом с Дунай-Ареной. Летом работают многочисленные "
        "открытые бассейны и зелёная зона отдыха, термальные бассейны открыты круглый год.\n\n"
        "Метро M3, станция Árpád híd.",
        en="A large bath and lido on the Danube in District XIII, next to the Duna Aréna. In summer its many outdoor pools "
        "and lawns are open; the thermal pools operate all year.\n\n"
        "Metro M3 to Árpád híd.",
        extra=("beaches-lakes",),
    ),
    Place(
        "aquaworld",
        "water-parks",
        "budapest",
        "Аквапарк Aquaworld",
        "Íves út 16",
        47.60056,
        19.11389,
        ("Aquaworld Budapest hagyma csúszda.jpg", "Aquaworld Resort Budapest", "CC BY-SA 4.0"),
        uk="Один із найбільших критих аквапарків Європи — в районі Уйпешт, при готелі Aquaworld Resort. Під величезним "
        "куполом — гірки, басейн із хвилями, дитячі зони й сауни; працює цілий рік.\n\n"
        "Добрий варіант для родини на цілий день.",
        ru="Один из крупнейших крытых аквапарков Европы — в районе Уйпешт, при отеле Aquaworld Resort. Под огромным куполом — "
        "горки, волновой бассейн, детские зоны и сауны; работает круглый год.\n\n"
        "Хороший вариант для семьи на целый день.",
        en="One of Europe's largest indoor water parks, at the Aquaworld Resort hotel in Újpest. Under a huge dome you'll "
        "find slides, a wave pool, children's areas and saunas; it is open all year.\n\n"
        "A good full-day option for families.",
    ),
    Place(
        "palatinus",
        "beaches-lakes",
        "budapest",
        "Купальня Палатинус на острові Маргіт (Palatinus strand)",
        "Margitsziget",
        47.52806,
        19.04694,
        ("Margitsziget - Palatinus Strandfürdő - panoramio (1).jpg", "Mister No", "CC BY 3.0"),
        uk="Найбільша відкрита купальня-пляж Будапешта, що працює з 1921 року посеред острова Маргіт. Басейни з термальною "
        "водою, басейн із хвилями, гірки й дитячі басейни серед дерев.\n\n"
        "Працює лише влітку.",
        ru="Самая большая открытая купальня-пляж Будапешта, работающая с 1921 года посреди острова Маргит. Бассейны с "
        "термальной водой, волновой бассейн, горки и детские бассейны среди деревьев.\n\n"
        "Работает только летом.",
        en="Budapest's largest open-air lido, operating since 1921 in the middle of Margaret Island: thermal pools, a wave "
        "pool, slides and children's pools among the trees.\n\n"
        "Open in summer only.",
        extra=("thermal-baths",),
        website="https://www.palatinusstrand.hu",
    ),
    # --- Парки и природа ---
    Place(
        "city-park",
        "parks-gardens",
        "budapest",
        "Міський парк Варошлігет (Városliget)",
        "Városliget",
        47.51389,
        19.08472,
        ("Városligeti tó - panoramio.jpg", "77csoda", "CC BY-SA 3.0"),
        uk="Один із перших у світі громадських парків, площею близько 100 гектарів. Тут замок Вайдагуняд, ставок із "
        "човнами влітку та ковзанкою взимку, купальня Сечені, зоопарк, Етнографічний музей і Будинок угорської музики.\n\n"
        "Метро M1, станції Hősök tere та Széchenyi fürdő.",
        ru="Один из первых в мире общественных парков, площадью около 100 гектаров. Здесь замок Вайдахуняд, пруд с лодками "
        "летом и катком зимой, купальня Сечени, зоопарк, Этнографический музей и Дом венгерской музыки.\n\n"
        "Метро M1, станции Hősök tere и Széchenyi fürdő.",
        en="One of the world's first public parks, covering about 100 hectares. It is home to Vajdahunyad Castle, a lake "
        "with boating in summer and skating in winter, the Széchenyi Baths, the Zoo, the Museum of Ethnography and the "
        "House of Hungarian Music.\n\n"
        "Metro M1 to Hősök tere or Széchenyi fürdő.",
        free=True,
    ),
    Place(
        "japanese-garden",
        "parks-gardens",
        "budapest",
        "Японський сад на острові Маргіт (Japánkert)",
        "Margitsziget, Japánkert",
        47.5342,
        19.05122,
        ("Japán kert.jpg", "Rimanóczyjeno", "CC BY-SA 3.0"),
        uk="Тихий куточок у північній частині острова Маргіт: ставок із рибами й лататтям, кам'яні місточки, невеликий "
        "водоспад і японські рослини.\n\n"
        "Вхід вільний. Зручно поєднати з прогулянкою островом і музичним фонтаном.",
        ru="Тихий уголок в северной части острова Маргит: пруд с рыбами и кувшинками, каменные мостики, небольшой водопад и "
        "японские растения.\n\n"
        "Вход свободный. Удобно совместить с прогулкой по острову и музыкальным фонтаном.",
        en="A quiet corner at the northern end of Margaret Island: a pond with fish and water lilies, stone bridges, a "
        "small waterfall and Japanese plants.\n\n"
        "Free entry. Combine it with a walk around the island and the musical fountain.",
        free=True,
    ),
    Place(
        "normafa",
        "hiking",
        "budapest",
        "Нормафа (Normafa)",
        "Normafa",
        47.503,
        18.96639,
        ("Winter-in-Budapest-Hungary.jpg", "Nagy David", "CC BY 2.0"),
        uk="Улюблене місце відпочинку будапештців у Будайських горах: галявини, ліс, початок піших і велосипедних маршрутів, "
        "а взимку — невеликий гірськолижний схил і санки.\n\n"
        "Обов'язково скуштуйте штрудель у знаменитому кіоску. Як дістатися: автобус 21 або 21A від Széll Kálmán tér.",
        ru="Любимое место отдыха будапештцев в Будайских горах: поляны, лес, начало пеших и велосипедных маршрутов, "
        "а зимой — небольшой горнолыжный склон и санки.\n\n"
        "Обязательно попробуйте штрудель в знаменитом киоске. Как добраться: автобус 21 или 21A от Széll Kálmán tér.",
        en="A favourite escape for Budapest locals in the Buda Hills: meadows, woods, the start of hiking and cycling "
        "trails and, in winter, a small ski slope and sledging.\n\n"
        "Don't miss the strudel from the famous kiosk. Getting there: bus 21 or 21A from Széll Kálmán tér.",
        free=True,
    ),
    Place(
        "palvolgyi",
        "caves",
        "budapest",
        "Печера Палвйолдь (Pál-völgyi-barlang)",
        "Szépvölgyi út 162",
        47.53327,
        19.0159,
        ("Pál-völgyi-barlang, 38.jpg", "Christo", "CC BY-SA 4.0"),
        uk="Частина найдовшої печерної системи Угорщини з химерними сталактитами та вузькими проходами. Відвідування — "
        "лише з екскурсією, приблизно годину; на маршруті багато сходинок і драбин, усередині близько 11 °C — візьміть "
        "кофту та зручне взуття.\n\n"
        "Як дістатися: автобус 65 від Kolosy tér.",
        ru="Часть самой длинной пещерной системы Венгрии с причудливыми сталактитами и узкими проходами. Посещение — только "
        "с экскурсией, примерно час; на маршруте много ступенек и лестниц, внутри около 11 °C — возьмите кофту и удобную "
        "обувь.\n\n"
        "Как добраться: автобус 65 от Kolosy tér.",
        en="Part of Hungary's longest cave system, with striking dripstones and narrow passages. Visits are by guided tour "
        "only and take about an hour; there are many steps and ladders, and it is around 11 °C inside, so bring a "
        "jumper and good shoes.\n\n"
        "Getting there: bus 65 from Kolosy tér.",
    ),
    Place(
        "szemlohegyi",
        "caves",
        "budapest",
        "Печера Семльогедь (Szemlő-hegyi-barlang)",
        "Pusztaszeri út 35",
        47.52833,
        19.02583,
        ("Szemlő-hegyi-barlang, 14.jpg", "Christo", "CC BY-SA 4.0"),
        uk="Печера, знаменита мінеральними утвореннями, схожими на виноградні грона й цвітну капусту. Маршрут легкий, без "
        "крутих драбин, тож підходить родинам із дітьми; чисте повітря печери використовують для лікування дихальних шляхів.\n\n"
        "Відвідування — з екскурсією. Як дістатися: автобус 29.",
        ru="Пещера, знаменитая минеральными образованиями, похожими на виноградные гроздья и цветную капусту. Маршрут лёгкий, "
        "без крутых лестниц, поэтому подходит семьям с детьми; чистый воздух пещеры используют для лечения дыхательных путей.\n\n"
        "Посещение — с экскурсией. Как добраться: автобус 29.",
        en="A cave famous for mineral formations resembling bunches of grapes and cauliflower. The route is easy, with no "
        "steep ladders, so it suits families with children; its clean air is used to treat respiratory conditions.\n\n"
        "Visits are by guided tour. Getting there: bus 29.",
        website="https://www.dunaipoly.hu/hu/helyek/bemutatohelyek/szemlo-hegyi-barlang",
    ),
    Place(
        "matyas-hegyi",
        "caves",
        "budapest",
        "Печера Матяш-гедь (Mátyás-hegyi-barlang)",
        "Mátyáshegyi út",
        47.5337,
        19.01793,
        ("Mátyás-hegyi-barlang.jpg", "Szenti Tamás", "CC BY-SA 3.0"),
        uk="Справжній спелеотуризм: у цю печеру ходять не доріжками, а в касці, комбінезоні й із ліхтарем, пробираючись "
        "поповзом і протискуючись у вузькі щілини.\n\n"
        "Тури проводять спелеологічні клуби, потрібен запис заздалегідь; підійде підліткам і дорослим без клаустрофобії.",
        ru="Настоящий спелеотуризм: в эту пещеру ходят не по дорожкам, а в каске, комбинезоне и с фонарём, пробираясь ползком "
        "и протискиваясь в узкие щели.\n\n"
        "Туры проводят спелеологические клубы, нужна запись заранее; подойдёт подросткам и взрослым без клаустрофобии.",
        en="Real caving: instead of walkways you go in with a helmet, overalls and headlamp, crawling and squeezing through "
        "narrow gaps.\n\n"
        "Tours are run by caving clubs and must be booked in advance; suitable for teenagers and adults who are not "
        "claustrophobic.",
    ),
    Place(
        "tapolca-cave",
        "caves",
        "tapolca",
        "Озерна печера в Тапольці (Tavasbarlang)",
        "Kisfaludy Sándor utca 3",
        46.88321,
        17.44346,
        ("Lake Cave,Tapolca 2.jpg", "Shaambo.ghosh", "CC BY-SA 3.0"),
        uk="Печера просто під центром Тапольци, підземним озером якої пливуть на веслувальному човні. Вода кришталево "
        "прозора, а склепіння підсвічені.\n\n"
        "У центрі для відвідувачів розповідають про карстові печери; до Балатону звідси кілька кілометрів.",
        ru="Пещера прямо под центром Тапольцы, по подземному озеру которой плывут на вёсельной лодке. Вода кристально "
        "прозрачная, а своды подсвечены.\n\n"
        "В центре для посетителей рассказывают о карстовых пещерах; до Балатона отсюда несколько километров.",
        en="A cave right beneath the centre of Tapolca where you row a boat across an underground lake. The water is "
        "crystal clear and the vaults are lit.\n\n"
        "The visitor centre explains how karst caves form; Lake Balaton is a few kilometres away.",
    ),
    Place(
        "margaret-island",
        "islands-embankments",
        "budapest",
        "Острів Маргіт (Margitsziget)",
        "Margitsziget",
        47.5275,
        19.0475,
        ("19-10-03-Margarethenbrücke und Margaretheninsel-RalfR.jpg", "Ralf Roletschek", "CC BY-SA 1.0 FI"),
        uk="Зелений острів посеред Дунаю завдовжки близько 2,5 км — майже без машин. Довкола острова пролягає гумова бігова "
        "доріжка (5,3 км), у центрі — музичний фонтан, а ще японський сад, міні-зоопарк, руїни середньовічного монастиря "
        "й купальня Палатинус.\n\n"
        "Як дістатися: трамваї 4 і 6 до мосту Маргіт або автобус 26.",
        ru="Зелёный остров посреди Дуная длиной около 2,5 км — почти без машин. Вокруг острова идёт резиновая беговая "
        "дорожка (5,3 км), в центре — музыкальный фонтан, а ещё японский сад, мини-зоопарк, руины средневекового "
        "монастыря и купальня Палатинус.\n\n"
        "Как добраться: трамваи 4 и 6 до моста Маргит или автобус 26.",
        en="A green, almost car-free island in the Danube, about 2.5 km long. A rubber running track (5.3 km) circles it, "
        "and there is a musical fountain, a Japanese garden, a small zoo, the ruins of a medieval convent and the "
        "Palatinus lido.\n\n"
        "Getting there: tram 4 or 6 to Margaret Bridge, or bus 26.",
        extra=("parks-gardens",),
        free=True,
    ),
    # --- Поездки на день › Балатон ---
    Place(
        "balatonfured",
        "balaton",
        "balatonfured",
        "Балатонфюред — курорт на Балатоні",
        "Tagore sétány",
        46.95555,
        17.89922,
        ("Tagore sétány, Balatonfüred - 2013.08.06 (1).JPG", "Derzsi Elekes Andor", "CC BY-SA 3.0"),
        uk="Найстаріший курорт на північному березі Балатону: набережна Тагора з платанами, пристань із яхтами, пляжі та "
        "джерело мінеральної води Кошута, з якого воду можна набрати безкоштовно.\n\n"
        "Улітку звідси ходять кораблики до Тігані й Шіофока. Із Будапешта — близько двох годин поїздом.",
        ru="Старейший курорт на северном берегу Балатона: набережная Тагора с платанами, пристань с яхтами, пляжи и источник "
        "минеральной воды Кошута, из которого воду можно набрать бесплатно.\n\n"
        "Летом отсюда ходят кораблики в Тихань и Шиофок. Из Будапешта — около двух часов на поезде.",
        en="The oldest resort on the north shore of Lake Balaton: the plane-tree-lined Tagore promenade, a marina, beaches "
        "and the Kossuth mineral spring, where you can fill a bottle for free.\n\n"
        "In summer boats run to Tihany and Siófok. About two hours from Budapest by train.",
        free=True,
        website="http://www.balatonfured.hu",
    ),
    Place(
        "siofok",
        "balaton",
        "siofok",
        "Шіофок — курорт на Балатоні",
        "Petőfi sétány",
        46.91275,
        18.05932,
        ("View of Lake Balaton from Siófok 2010.jpg", "Gothika", "CC BY-SA 3.0"),
        uk="«Літня столиця» Балатону на південному березі: довгі пляжі, мілка тепла вода — зручно з дітьми, набережна, "
        "водонапірна вежа з оглядовим майданчиком і безліч фестивалів та нічних клубів.\n\n"
        "Сезон — із червня до серпня. Із Будапешта — близько півтори години поїздом.",
        ru="«Летняя столица» Балатона на южном берегу: длинные пляжи, мелкая тёплая вода — удобно с детьми, набережная, "
        "водонапорная башня со смотровой площадкой и множество фестивалей и ночных клубов.\n\n"
        "Сезон — с июня по август. Из Будапешта — около полутора часов на поезде.",
        en="The 'summer capital' of Lake Balaton on the south shore: long beaches, shallow warm water that suits children, "
        "a promenade, a water tower with a viewing deck and plenty of festivals and nightclubs.\n\n"
        "The season runs from June to August. About an hour and a half from Budapest by train.",
        free=True,
        website="http://www.siofok.hu",
    ),
]


# Как место называют по-русски и по-английски: название на сайте — украинское с венгерским в скобках,
# а искать будут по-разному. Хранится в details["aliases"], на странице не показывается (queries.text_search).
ALIASES = {
    "parliament": "Здание парламента; Парламент; Hungarian Parliament Building",
    "andrassy": "Проспект Андраши; Andrássy Avenue",
    "castle-district": "Будайский замковый квартал; Буда; Buda Castle District",
    "gresham": "Дворец Грешем; Gresham Palace",
    "varkert": "Варкерт Базар; Castle Garden Bazaar",
    "sandor": "Дворец Шандора; Sándor Palace",
    "vaci-utca": "Улица Ваци; Váci Street",
    "academy": "Венгерская академия наук; Hungarian Academy of Sciences",
    "postal-savings": "Почтово-сберегательная касса; Лехнер; Postal Savings Bank",
    "gellert-statue": "Памятник святому Геллерту; St. Gellért Monument",
    "buda-castle": "Будайский замок; Королевский дворец; Buda Castle; Royal Palace",
    "vajdahunyad": "Замок Вайдахуняд; Vajdahunyad Castle",
    "visegrad-citadel": "Вишеградская крепость; Visegrád Citadel",
    "visegrad-palace": "Королевский дворец Вишеград; Royal Palace of Visegrád",
    "tata-castle": "Замок Тата; Старое озеро; Tata Castle",
    "monostor": "Крепость Моностор; Fort Monostor",
    "esterhazy-fertod": "Дворец Эстерхази; Esterházy Palace",
    "szechenyi-nagycenk": "Дворец Сечени; Széchenyi Mansion",
    "szigliget": "Замок Сиглигет; Szigliget Castle",
    "sumeg": "Замок Шюмег; Sümeg Castle",
    "kinizsi": "Замок Кинижи; Kinizsi Castle",
    "basilica": "Базилика Святого Иштвана; St. Stephen's Basilica",
    "matthias": "Церковь Матьяша; Matthias Church",
    "dohany": "Большая синагога; Синагога на улице Дохань; Dohány Street Synagogue",
    "cave-church": "Пещерная церковь; Gellért Hill Cave Church",
    "st-anne": "Церковь Святой Анны; St. Anne's Church",
    "vac-cathedral": "Собор Ваца; Vác Cathedral",
    "fehervar-cathedral": "Собор Святого Иштвана Секешфехервар; St. Stephen's Cathedral",
    "chain-bridge": "Цепной мост; Széchenyi Chain Bridge",
    "liberty-bridge": "Мост Свободы; Liberty Bridge",
    "elisabeth-bridge": "Мост Эржебет; Мост Елизаветы; Elisabeth Bridge",
    "margaret-bridge": "Мост Маргит; Margaret Bridge",
    "heroes-square": "Площадь Героев; Heroes' Square",
    "fishermens": "Рыбацкий бастион; Fisherman's Bastion",
    "citadella": "Цитадель; Citadel",
    "budapest-eye": "Колесо обозрения; Ferris wheel",
    "labyrinth": "Лабиринт Будайской крепости; Buda Castle Labyrinth",
    "national-museum": "Венгерский национальный музей; Hungarian National Museum",
    "fine-arts": "Музей изобразительных искусств; Museum of Fine Arts",
    "ethnography": "Этнографический музей; Museum of Ethnography",
    "history-museum": "Музей истории Будапешта; Замковый музей; Budapest History Museum",
    "terror": "Дом террора; House of Terror",
    "aquincum": "Аквинкум; Aquincum Museum",
    "national-theatre": "Национальный театр; National Theatre",
    "szechenyi-bath": "Купальня Сечени; Széchenyi Thermal Bath",
    "lukacs": "Купальня Лукач; Lukács Thermal Bath",
    "rudas": "Купальня Рудаш; Rudas Thermal Bath",
    "veli-bej": "Купальня Вели Бей; Veli Bej Bath",
    "dandar": "Купальня Дандар; Dandár Thermal Bath",
    "dagaly": "Купальня Дагай; Dagály Thermal Bath",
    "aquaworld": "Аквапарк Аквауорлд; Aquaworld water park",
    "palatinus": "Купальня Палатинус; Palatinus Baths",
    "city-park": "Городской парк; Варошлигет; City Park",
    "japanese-garden": "Японский сад; Japanese Garden",
    "normafa": "Нормафа",
    "palvolgyi": "Пещера Пальвёлдь; Pálvölgyi Cave",
    "szemlohegyi": "Пещера Семлёхедь; Szemlőhegyi Cave",
    "matyas-hegyi": "Пещера Матьяш-хедь; Mátyáshegyi Cave",
    "tapolca-cave": "Озёрная пещера Тапольца; Tapolca Lake Cave",
    "margaret-island": "Остров Маргит; Margaret Island",
    "balatonfured": "Балатонфюред; Балатон",
    "siofok": "Шиофок; Балатон",
}


# Название места по-русски и по-английски — так же, как украинское: перевод и венгерское название в скобках.
# Переводчику названия достопримечательностей не отдаём (он оставляет имена собственные как есть, и выходит
# смесь языков): import_places ставит эти названия в Business.name_ru и name_en, украинское — в name_uk.
NAMES = {
    "parliament": ("Здание парламента (Országház)", "Hungarian Parliament Building (Országház)"),
    "andrassy": ("Проспект Андраши (Andrássy út)", "Andrássy Avenue (Andrássy út)"),
    "castle-district": ("Будайский замковый квартал (Budai Várnegyed)", "Buda Castle District (Budai Várnegyed)"),
    "gresham": ("Дворец Грешем (Gresham-palota)", "Gresham Palace (Gresham-palota)"),
    "varkert": ("Варкерт Базар (Várkert Bazár)", "Castle Garden Bazaar (Várkert Bazár)"),
    "sandor": ("Дворец Шандора (Sándor-palota)", "Sándor Palace (Sándor-palota)"),
    "vaci-utca": ("Улица Ваци (Váci utca)", "Váci Street (Váci utca)"),
    "academy": (
        "Здание Венгерской академии наук (MTA székház)",
        "Hungarian Academy of Sciences building (MTA székház)",
    ),
    "postal-savings": (
        "Почтово-сберегательная касса (Postatakarékpénztár)",
        "Postal Savings Bank (Postatakarékpénztár)",
    ),
    "gellert-statue": (
        "Памятник святому Геллерту (Szent Gellért-szobor)",
        "St. Gellért Monument (Szent Gellért-szobor)",
    ),
    "buda-castle": (
        "Будайский замок — Королевский дворец (Budavári Palota)",
        "Buda Castle — the Royal Palace (Budavári Palota)",
    ),
    "vajdahunyad": ("Замок Вайдахуняд (Vajdahunyad vára)", "Vajdahunyad Castle (Vajdahunyad vára)"),
    "visegrad-citadel": ("Вишеградская крепость (Visegrádi Fellegvár)", "Visegrád Citadel (Visegrádi Fellegvár)"),
    "visegrad-palace": ("Королевский дворец в Вишеграде (Királyi palota)", "Royal Palace of Visegrád (Királyi palota)"),
    "tata-castle": (
        "Замок Тата и Старое озеро (Tatai vár, Öreg-tó)",
        "Tata Castle and the Old Lake (Tatai vár, Öreg-tó)",
    ),
    "monostor": ("Крепость Моностор (Monostori erőd)", "Fort Monostor (Monostori erőd)"),
    "esterhazy-fertod": ("Дворец Эстерхази (Esterházy-kastély)", "Esterházy Palace (Esterházy-kastély)"),
    "szechenyi-nagycenk": (
        "Дворец Сечени в Надьценке (Széchenyi-kastély)",
        "Széchenyi Mansion in Nagycenk (Széchenyi-kastély)",
    ),
    "szigliget": ("Замок Сиглигет (Szigligeti vár)", "Szigliget Castle (Szigligeti vár)"),
    "sumeg": ("Замок Шюмег (Sümegi vár)", "Sümeg Castle (Sümegi vár)"),
    "kinizsi": ("Замок Кинижи (Kinizsi-vár)", "Kinizsi Castle (Kinizsi-vár)"),
    "basilica": ("Базилика Святого Иштвана (Szent István-bazilika)", "St. Stephen's Basilica (Szent István-bazilika)"),
    "matthias": ("Церковь Матьяша (Mátyás-templom)", "Matthias Church (Mátyás-templom)"),
    "dohany": (
        "Большая синагога на улице Дохань (Dohány utcai zsinagóga)",
        "Dohány Street Synagogue (Dohány utcai zsinagóga)",
    ),
    "cave-church": ("Пещерная церковь на горе Геллерт (Sziklatemplom)", "Gellért Hill Cave Church (Sziklatemplom)"),
    "st-anne": ("Церковь Святой Анны (Szent Anna-templom)", "St. Anne's Church (Szent Anna-templom)"),
    "vac-cathedral": ("Кафедральный собор в Ваце (Váci székesegyház)", "Vác Cathedral (Váci székesegyház)"),
    "fehervar-cathedral": (
        "Собор Святого Иштвана (Szent István-székesegyház)",
        "St. Stephen's Cathedral (Szent István-székesegyház)",
    ),
    "chain-bridge": ("Цепной мост Сечени (Széchenyi lánchíd)", "Széchenyi Chain Bridge (Széchenyi lánchíd)"),
    "liberty-bridge": ("Мост Свободы (Szabadság híd)", "Liberty Bridge (Szabadság híd)"),
    "elisabeth-bridge": ("Мост Елизаветы (Erzsébet híd)", "Elisabeth Bridge (Erzsébet híd)"),
    "margaret-bridge": ("Мост Маргит (Margit híd)", "Margaret Bridge (Margit híd)"),
    "heroes-square": ("Площадь Героев (Hősök tere)", "Heroes' Square (Hősök tere)"),
    "fishermens": ("Рыбацкий бастион (Halászbástya)", "Fisherman's Bastion (Halászbástya)"),
    "citadella": ("Цитадель на горе Геллерт (Citadella)", "Citadel on Gellért Hill (Citadella)"),
    "budapest-eye": ("Колесо обозрения Budapest Eye", "Budapest Eye Ferris wheel"),
    "labyrinth": ("Лабиринт Будайской крепости (Budavári Labirintus)", "Buda Castle Labyrinth (Budavári Labirintus)"),
    "national-museum": (
        "Венгерский национальный музей (Magyar Nemzeti Múzeum)",
        "Hungarian National Museum (Magyar Nemzeti Múzeum)",
    ),
    "fine-arts": (
        "Музей изобразительных искусств (Szépművészeti Múzeum)",
        "Museum of Fine Arts (Szépművészeti Múzeum)",
    ),
    "ethnography": ("Этнографический музей (Néprajzi Múzeum)", "Museum of Ethnography (Néprajzi Múzeum)"),
    "history-museum": (
        "Музей истории Будапешта — Замковый музей (Vármúzeum)",
        "Budapest History Museum — Castle Museum (Vármúzeum)",
    ),
    "terror": ("Дом террора (Terror Háza)", "House of Terror (Terror Háza)"),
    "aquincum": (
        "Аквинкум — музей и руины римского города (Aquincum)",
        "Aquincum — museum and ruins of a Roman town",
    ),
    "national-theatre": ("Национальный театр (Nemzeti Színház)", "National Theatre (Nemzeti Színház)"),
    "szechenyi-bath": ("Купальня Сечени (Széchenyi fürdő)", "Széchenyi Thermal Bath (Széchenyi fürdő)"),
    "lukacs": ("Купальня Лукач (Lukács fürdő)", "Lukács Thermal Bath (Lukács fürdő)"),
    "rudas": ("Купальня Рудаш (Rudas fürdő)", "Rudas Thermal Bath (Rudas fürdő)"),
    "veli-bej": ("Купальня Вели Бей (Veli Bej fürdő)", "Veli Bej Bath (Veli Bej fürdő)"),
    "dandar": ("Купальня Дандар (Dandár fürdő)", "Dandár Thermal Bath (Dandár fürdő)"),
    "dagaly": ("Купальня Дагай (Dagály fürdő)", "Dagály Thermal Bath (Dagály fürdő)"),
    "aquaworld": ("Аквапарк Aquaworld", "Aquaworld water park"),
    "palatinus": (
        "Купальня Палатинус на острове Маргит (Palatinus strand)",
        "Palatinus Baths on Margaret Island (Palatinus strand)",
    ),
    "city-park": ("Городской парк Варошлигет (Városliget)", "City Park (Városliget)"),
    "japanese-garden": ("Японский сад на острове Маргит (Japánkert)", "Japanese Garden on Margaret Island (Japánkert)"),
    "normafa": ("Нормафа (Normafa)", "Normafa"),
    "palvolgyi": ("Пещера Пальвёлдь (Pál-völgyi-barlang)", "Pálvölgyi Cave (Pál-völgyi-barlang)"),
    "szemlohegyi": ("Пещера Семлёхедь (Szemlő-hegyi-barlang)", "Szemlőhegyi Cave (Szemlő-hegyi-barlang)"),
    "matyas-hegyi": ("Пещера Матьяш-хедь (Mátyás-hegyi-barlang)", "Mátyáshegyi Cave (Mátyás-hegyi-barlang)"),
    "tapolca-cave": ("Озёрная пещера в Тапольце (Tavasbarlang)", "Tapolca Lake Cave (Tavasbarlang)"),
    "margaret-island": ("Остров Маргит (Margitsziget)", "Margaret Island (Margitsziget)"),
    "balatonfured": ("Балатонфюред — курорт на Балатоне", "Balatonfüred — a resort on Lake Balaton"),
    "siofok": ("Шиофок — курорт на Балатоне", "Siófok — a resort on Lake Balaton"),
}
# Увеличить, когда названия в NAMES меняются: import_places один раз перезапишет ими названия мест —
# и те, что успел вписать переводчик или админ. Между такими обновлениями он заполняет только пустые.
NAMES_VERSION = "1"
