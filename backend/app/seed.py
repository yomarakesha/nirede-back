"""Demo data for local development: python -m app.cli seed

Idempotent: every record is looked up by a natural key (mall name, category slug, shop name,
user phone, promotion description, review author) and created only when missing, so the
command can run again on a database that already holds data. On records that already exist it
only fills empty fields (texts, logo, icon, photo) and adds a gallery and videos when there
are none, so admin edits are kept.

Pictures and videos are placeholders drawn by app.seed_images and saved through the media storage.
"""

import asyncio
from datetime import timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app import seed_images
from app.enums import ModerationStatus, PromotionKind, UserRole
from app.modules.categories.models import Category
from app.modules.malls.models import Mall
from app.modules.promotions.models import Promotion
from app.modules.reviews.models import ShopReview
from app.modules.shops.models import Shop, ShopLocation, ShopPhoto, Subscription, shop_categories
from app.modules.users.models import User, favorite_shops, user_malls
from app.modules.videos.models import ShopVideo
from app.storage import Storage, get_storage
from app.timeutil import utcnow

MALLS = [
    {
        "name_ru": "Беркарар",
        "name_tk": "Berkarar",
        "address_ru": "ул. Ататюрка, 80",
        "address_tk": "Atatürk köçesi, 80",
        "hours_ru": "ежедневно 9:00–23:00",
        "hours_tk": "her gün 9:00–23:00",
        "lat": Decimal("37.913700"),
        "lng": Decimal("58.379700"),
    },
    {
        "name_ru": "Аркач",
        "name_tk": "Arkaç",
        "address_ru": "пр. Махтумкули, 35",
        "address_tk": "Magtymguly şaýoly, 35",
        "hours_ru": "ежедневно 10:00–22:00",
        "hours_tk": "her gün 10:00–22:00",
        "lat": Decimal("37.898500"),
        "lng": Decimal("58.361800"),
    },
    {
        "name_ru": "Ашхабад Молл",
        "name_tk": "Aşgabat Mall",
        "address_ru": "ул. Тегеранская",
        "address_tk": "Tähran köçesi",
        "hours_ru": "ежедневно 10:00–22:00",
        "hours_tk": "her gün 10:00–22:00",
        "lat": Decimal("37.930200"),
        "lng": Decimal("58.385000"),
    },
    {
        "name_ru": "Толкучка",
        "name_tk": "Tolkuçka",
        "subtitle_ru": "Рынок «Алтын Асыр»",
        "subtitle_tk": "«Altyn Asyr» bazary",
        "address_ru": "Рынок «Алтын Асыр»",
        "address_tk": "«Altyn Asyr» bazary",
        "hours_ru": "вс, ср, чт",
        "hours_tk": "ýb, çb, pb",
        "lat": Decimal("37.880600"),
        "lng": Decimal("58.476600"),
    },
    {
        "name_ru": "Чандыбиль",
        "name_tk": "Çandybil",
        "address_ru": "пр. Чандыбиль",
        "address_tk": "Çandybil şaýoly",
        "hours_ru": "ежедневно 8:00–18:00",
        "hours_tk": "her gün 8:00–18:00",
        "lat": Decimal("37.943600"),
        "lng": Decimal("58.326800"),
    },
]


def _cat(slug, name_ru, name_tk, *, aliases_ru=None, aliases_tk=None, children=()):
    """A category node."""
    return {
        "slug": slug,
        "name_ru": name_ru,
        "name_tk": name_tk,
        "search_aliases_ru": aliases_ru,
        "search_aliases_tk": aliases_tk,
        "children": list(children),
    }


# Mirrors the "Каталог" screens of the 2.0 redesign; roots in catalog order.
CATEGORIES = [
    _cat(
        "clothes",
        "Одежда",
        "Eşik",
        children=[
            _cat(
                "clothes-women",
                "Женщинам",
                "Aýallara",
                aliases_ru="женская женское женские",
                aliases_tk="aýal",
                children=[
                    _cat("women-coats", "Пальто", "Palto", aliases_ru="верхняя одежда"),
                    _cat("women-dresses", "Платья", "Köýnekler", aliases_ru="платье"),
                    _cat("women-blouses", "Блузки и рубашки", "Bluzkalar we köýnekler"),
                    _cat("women-trousers", "Джинсы и брюки", "Jinsiler we balaklar"),
                    _cat("women-shoes", "Обувь", "Aýakgap"),
                    _cat("women-bags", "Сумки", "Sumkalar", aliases_ru="сумка"),
                    _cat("women-scarves", "Платки и шарфы", "Ýaglyklar we şarflar"),
                ],
            ),
            _cat(
                "clothes-men",
                "Мужчинам",
                "Erkeklere",
                aliases_ru="мужская мужское мужские",
                aliases_tk="erkek",
                children=[
                    _cat("men-suits", "Костюмы", "Kostýumlar", aliases_ru="пиджак брюки"),
                    _cat("men-shirts", "Рубашки", "Köýnekler"),
                    _cat("men-outerwear", "Верхняя одежда", "Daşky eşik", aliases_ru="куртки"),
                ],
            ),
            _cat("clothes-kids", "Детям", "Çagalara", aliases_ru="детская детское"),
            _cat("clothes-sport", "Спорт", "Sport", aliases_ru="спортивная"),
        ],
    ),
    _cat(
        "shoes",
        "Обувь",
        "Aýakgap",
        children=[
            _cat(
                "shoes-women",
                "Женская",
                "Aýal",
                aliases_ru="женская обувь",
                children=[
                    _cat("shoes-women-heels", "Туфли", "Tufliler"),
                    _cat("shoes-women-boots", "Сапоги и ботфорты", "Ädikler"),
                    _cat("shoes-women-sneakers", "Кроссовки", "Krossowkalar"),
                    _cat("shoes-women-ankle", "Ботильоны", "Botilonlar"),
                    _cat("shoes-women-flats", "Балетки и мокасины", "Baletkalar we mokasinler"),
                ],
            ),
            _cat("shoes-men", "Мужская", "Erkek", aliases_ru="мужская обувь ботинки кроссовки"),
            _cat("shoes-kids", "Детская", "Çaga", aliases_ru="детская обувь"),
            _cat("shoes-winter", "Зимняя", "Gyşky", aliases_ru="сапоги валенки"),
        ],
    ),
    _cat(
        "electronics",
        "Электроника",
        "Elektronika",
        aliases_ru="техника",
        aliases_tk="tehnika",
        children=[
            _cat("tv", "Телевизоры", "Telewizorlar", aliases_ru="телевизор"),
            _cat("audio", "Аудио", "Audio", aliases_ru="колонки"),
            _cat("photo-video", "Фото и видео", "Surat we wideo", aliases_ru="фотоаппарат"),
            _cat("games", "Игры", "Oýunlar", aliases_ru="приставка консоль"),
        ],
    ),
    _cat(
        "gadgets",
        "Смартфоны и гаджеты",
        "Smartfonlar we gajetler",
        aliases_ru="телефоны",
        aliases_tk="telefonlar",
        children=[
            _cat("smartphones", "Смартфоны", "Smartfonlar", aliases_ru="телефон айфон"),
            _cat("smartwatches", "Умные часы", "Akylly sagatlar"),
            _cat("headphones", "Наушники", "Nauşnikler", aliases_ru="наушники"),
            _cat("gadget-accessories", "Аксессуары", "Aksessuarlar", aliases_ru="чехол зарядка"),
        ],
    ),
    _cat(
        "beauty",
        "Косметика и уход",
        "Kosmetika we ideg",
        children=[
            _cat("makeup", "Макияж", "Makiýaž", aliases_ru="помада тушь"),
            _cat("skincare", "Уход за кожей", "Deri ideg", aliases_ru="крем"),
            _cat("perfume", "Парфюмерия", "Atyrlar", aliases_ru="духи", aliases_tk="atyr"),
            _cat("hygiene", "Гигиена", "Arassaçylyk"),
        ],
    ),
    _cat(
        "computers",
        "Компьютеры и ноутбуки",
        "Kompýuterler we noutbuklar",
        children=[
            _cat("laptops", "Ноутбуки", "Noutbuklar", aliases_ru="ноутбук"),
            _cat("desktops", "Компьютеры", "Kompýuterler", aliases_ru="компьютер пк"),
            _cat("peripherals", "Периферия", "Periferiýa", aliases_ru="мышь клавиатура"),
            _cat("office-equipment", "Оргтехника", "Ofis tehnikasy", aliases_ru="принтер"),
        ],
    ),
    _cat(
        "appliances",
        "Бытовая техника",
        "Öý tehnikasy",
        children=[
            _cat("large-appliances", "Крупная техника", "Iri tehnika", aliases_ru="холодильник"),
            _cat("kitchen-appliances", "Для кухни", "Aşhana üçin", aliases_ru="микроволновка"),
            _cat("cleaning", "Уборка и стирка", "Arassalamak we ýuwmak", aliases_ru="пылесос"),
            _cat("climate", "Климат", "Klimat", aliases_ru="кондиционер"),
        ],
    ),
    _cat(
        "kitchen",
        "Посуда и кухня",
        "Gap-gaç we aşhana",
        aliases_ru="посуда",
        aliases_tk="gap-gaç",
        children=[
            _cat("cookware", "Для готовки", "Bişirmek üçin", aliases_ru="кастрюли сковороды"),
            _cat("tableware", "Сервировка", "Saçak bezegi", aliases_ru="тарелки"),
            _cat("tea-coffee", "Чай и кофе", "Çaý we kofe", aliases_ru="чайник"),
            _cat("storage", "Хранение", "Saklamak"),
        ],
    ),
    _cat(
        "food",
        "Продукты питания",
        "Azyk önümleri",
        children=[
            _cat("fruits-vegetables", "Фрукты и овощи", "Miweler we gök önümler"),
            _cat("meat", "Мясо и птица", "Et we guş eti"),
            _cat("dairy", "Молочное", "Süýt önümleri"),
            _cat("sweets", "Сладости", "Süýjülikler"),
        ],
    ),
    _cat(
        "stationery",
        "Канцелярия",
        "Kanselýariýa",
        children=[
            _cat("writing", "Письмо", "Ýazuw", aliases_ru="ручки карандаши"),
            _cat("paper", "Бумага", "Kagyz", aliases_ru="тетради"),
            _cat("school", "В школу", "Mekdep üçin", aliases_ru="рюкзак"),
            _cat("office", "Офис", "Ofis"),
        ],
    ),
    _cat(
        "pets",
        "Для питомцев",
        "Öý haýwanlary üçin",
        children=[
            _cat("pets-cats", "Кошкам", "Pişiklere"),
            _cat("pets-dogs", "Собакам", "Itlere"),
            _cat("pets-birds", "Птицам", "Guşlara"),
            _cat("pets-fish", "Рыбкам", "Balyklara"),
        ],
    ),
]


# Map pins of the root categories.
CATEGORY_COLORS = {
    "clothes": "#E4572E",
    "shoes": "#A0522D",
    "electronics": "#2E86AB",
    "gadgets": "#5B5FC7",
    "beauty": "#D6478F",
    "computers": "#3D5A80",
    "appliances": "#1B998B",
    "kitchen": "#E0A100",
    "food": "#4C9F38",
    "stationery": "#8E44AD",
    "pets": "#B5651D",
}


# Location: ("mall", mall name_ru, floor, number) in a mall
#        or ("address", address, lat, lng) for a standalone shop
SHOPS = [
    {
        "name": "Lady Style",
        "phones": ["+99365100001"],
        "description": (
            "Женская одежда из Турции и Италии: пальто, платья и деловые костюмы. "
            "Новые коллекции каждый сезон."
        ),
        "instagram": "ladystyle.ashgabat",
        "tiktok": "ladystyle.tm",
        "categories": ["women-coats", "women-dresses"],
        "locations": [("mall", "Беркарар", 1, "12"), ("mall", "Ашхабад Молл", 2, "5")],
        "premium": True,
    },
    {
        "name": "Shoe Point",
        "phones": ["+99365100002"],
        "description": (
            "Туфли, сапоги и кроссовки известных брендов. Женская и мужская обувь "
            "на каждый день и на выход."
        ),
        "instagram": "shoepoint.tm",
        "categories": ["shoes-women-heels", "shoes-women-boots", "shoes-men"],
        "locations": [("mall", "Беркарар", 1, "18")],
    },
    {
        "name": "Gentleman",
        "phones": ["+99365100003"],
        "description": (
            "Классические и приталенные костюмы, рубашки и галстуки. Подгонка по "
            "фигуре за один день."
        ),
        "instagram": "gentleman.ashgabat",
        "categories": ["men-suits", "men-shirts"],
        "locations": [("mall", "Ашхабад Молл", 2, "14")],
    },
    {
        "name": "Bäbek",
        "phones": ["+99365100004"],
        "description": (
            "Детская одежда и обувь от рождения до 12 лет. Игрушки и подарки к праздникам."
        ),
        "instagram": "babek.kids",
        "tiktok": "babek.kids",
        "categories": ["clothes-kids", "shoes-kids"],
        "locations": [("mall", "Беркарар", 3, "3")],
        "premium": True,
    },
    {
        "name": "Mobile World",
        "phones": ["+99365100005"],
        "description": (
            "Смартфоны, наушники и аксессуары. Официальная гарантия, обмен старого "
            "телефона на новый."
        ),
        "instagram": "mobileworld.tm",
        "tiktok": "mobileworld.tm",
        "categories": ["smartphones", "headphones", "gadget-accessories"],
        "locations": [
            ("mall", "Беркарар", 2, "7"),
            ("address", "ул. Битарап Туркменистан, 54", 37.9361, 58.3872),
            ("mall", "Аркач", 2, "2"),
        ],
        "premium": True,
    },
    {
        "name": "TechnoLand",
        "phones": ["+99365100006"],
        "description": (
            "Ноутбуки, мониторы и периферия для работы и игр. Сборка компьютеров на"
            " заказ и рассрочка."
        ),
        "instagram": "technoland.tm",
        "categories": ["laptops", "peripherals", "smartphones"],
        "locations": [("mall", "Беркарар", 2, "21")],
    },
    {
        "name": "Gözel",
        "phones": ["+99365100007"],
        "description": (
            "Декоративная косметика, уход за кожей и парфюмерия. Бесплатная консультация визажиста."
        ),
        "instagram": "gozel.beauty",
        "tiktok": "gozel.beauty",
        "categories": ["makeup", "skincare", "perfume"],
        "locations": [("mall", "Ашхабад Молл", 1, "9")],
    },
    {
        "name": "Atyr House",
        "phones": ["+99365100008"],
        "description": (
            "Восточные и европейские ароматы, масляные духи на розлив. Подберём аромат в подарок."
        ),
        "instagram": "atyrhouse",
        "categories": ["perfume"],
        "locations": [("address", "пр. Махтумкули, 77", 37.9318, 58.3804)],
    },
    {
        "name": "Ýüpek Mata",
        "phones": ["+99365100009"],
        "description": "Шёлковые платки, шарфы и национальные ткани ручной работы.",
        "categories": ["women-scarves"],
        "locations": [("mall", "Толкучка", 1, "A-15")],
    },
    {
        "name": "Öý Goşlary",
        "phones": ["+99365100010"],
        "description": (
            "Кастрюли, сервизы и всё для хранения. Подарочные наборы посуды к свадьбе и новоселью."
        ),
        "instagram": "oygoslary.tm",
        "categories": ["cookware", "tableware", "storage"],
        "locations": [("mall", "Толкучка", 1, "C-4"), ("mall", "Ашхабад Молл", 3, "1")],
    },
    {
        "name": "Moda Mary",
        "phones": ["+99365100011"],
        "description": "Платья, мужские костюмы и детская одежда в Мары. Новинки каждую неделю.",
        "instagram": "modamary",
        "tiktok": "modamary",
        "categories": ["women-dresses", "men-suits", "clothes-kids"],
        "locations": [("mall", "Аркач", 1, "6")],
    },
    {
        "name": "Sport Life",
        "phones": ["+99365100012"],
        "description": "Одежда и кроссовки для бега, зала и прогулок. Инвентарь для фитнеса.",
        "instagram": "sportlife.tm",
        "tiktok": "sportlife.tm",
        "categories": ["clothes-sport", "shoes-women-sneakers", "shoes-men"],
        "locations": [
            ("address", "ул. Шабендэ, 12", 37.9213, 58.3651),
            ("mall", "Толкучка", 1, "B-8"),
        ],
    },
    {
        "name": "Ak Pamyk",
        "phones": ["+99365100100"],
        "description": "Платки, шарфы и лёгкие блузки из туркменского хлопка.",
        "categories": ["women-scarves", "women-blouses"],
        "locations": [("mall", "Беркарар", 3, "24")],
        "premium": True,
    },
    {
        "name": "Kids City",
        "phones": ["+99365100101"],
        "description": "Одежда и обувь для детей от 0 до 12 лет.",
        "categories": ["clothes-kids", "shoes-kids"],
        "locations": [("mall", "Аркач", 2, "11")],
        "premium": True,
    },
    {
        "name": "Altyn Köwüş",
        "phones": ["+99365100102"],
        "description": "Мужская и женская обувь из натуральной кожи.",
        "categories": ["shoes-men", "shoes-women-boots"],
        "locations": [("mall", "Ашхабад Молл", 1, "8")],
        "premium": True,
    },
    {
        "name": "Sagat Studio",
        "phones": ["+99365100103"],
        "description": "Умные часы, наушники и аксессуары к ним.",
        "categories": ["smartwatches", "headphones"],
        "locations": [("mall", "Беркарар", 2, "33"), ("mall", "Ашхабад Молл", 2, "4")],
        "premium": True,
    },
    {
        "name": "Tehno Öý",
        "phones": ["+99365100104"],
        "description": "Бытовая техника для дома: холодильники, стиральные машины, кондиционеры.",
        "categories": ["large-appliances", "cleaning", "climate"],
        "locations": [("address", "пр. Гарашсызлык, 48", 37.9105, 58.392)],
        "premium": True,
    },
    {
        "name": "Miwe Bagy",
        "phones": ["+99365100105"],
        "description": "Свежие фрукты, овощи и сухофрукты каждый день.",
        "categories": ["fruits-vegetables"],
        "locations": [("address", "ул. Гёроглы, 31", 37.9432, 58.3761)],
    },
    {
        "name": "Süýji Dünýä",
        "phones": ["+99365100106"],
        "description": "Торты, восточные сладости и шоколад.",
        "categories": ["sweets"],
        "locations": [("mall", "Аркач", 1, "3")],
        "premium": True,
    },
    {
        "name": "Mekdep",
        "phones": ["+99365100107"],
        "description": "Тетради, ручки, рюкзаки и всё для школы.",
        "categories": ["school", "writing", "paper"],
        "locations": [("mall", "Чандыбиль", 1, "17")],
        "premium": True,
    },
    {
        "name": "Dostum",
        "phones": ["+99365100108"],
        "description": "Корма и товары для кошек, собак, птиц и рыбок.",
        "categories": ["pets-cats", "pets-dogs", "pets-birds", "pets-fish"],
        "locations": [("address", "ул. Андалиб, 90", 37.9268, 58.3557)],
    },
    {
        "name": "Gamer Zone",
        "phones": ["+99365100109"],
        "description": "Приставки, игры и игровая периферия.",
        "categories": ["games", "peripherals"],
        "locations": [("mall", "Ашхабад Молл", 3, "15")],
        "premium": True,
    },
    {
        "name": "Bahar Beauty",
        "phones": ["+99365100110"],
        "description": "Корейская косметика и уход за кожей.",
        "categories": ["skincare", "makeup"],
        "locations": [("mall", "Беркарар", 1, "27")],
        "premium": True,
    },
    {
        "name": "Çaý Köşgi",
        "phones": ["+99365100111"],
        "description": "Чай, кофе, чайники и сервизы.",
        "categories": ["tea-coffee", "tableware"],
        "locations": [("mall", "Аркач", 1, "14")],
    },
]

SHOP_TEXT_FIELDS = ("description", "instagram", "tiktok")

# (shop, kind, percent, category slug, title, description, starts in days, lasts days, status)
PROMOTIONS = [
    (
        "Lady Style",
        PromotionKind.discount,
        30,
        "women-coats",
        "Зимняя распродажа",
        "Зимняя распродажа: скидка 30% на все пальто и куртки новой коллекции.",
        -2,
        14,
        ModerationStatus.approved,
    ),
    (
        "Mobile World",
        PromotionKind.promo,
        None,
        "smartphones",
        "Чехол в подарок",
        "При покупке любого смартфона — чехол в подарок.",
        -1,
        7,
        ModerationStatus.approved,
    ),
    (
        "Bäbek",
        PromotionKind.discount,
        50,
        "clothes-kids",
        "К Новому году",
        "Скидки до 50% на детскую одежду к Новому году.",
        3,
        10,
        ModerationStatus.approved,
    ),
    (
        "Gözel",
        PromotionKind.discount,
        20,
        "perfume",
        "Неделя парфюмерии",
        "Неделя парфюмерии: скидка 20% на все ароматы.",
        0,
        7,
        ModerationStatus.pending,
    ),
    (
        "TechnoLand",
        PromotionKind.promo,
        None,
        "laptops",
        "Рассрочка без переплаты",
        "Ноутбуки в рассрочку без переплаты на 6 месяцев.",
        -30,
        10,
        ModerationStatus.approved,
    ),
    (
        "Ak Pamyk",
        PromotionKind.discount,
        25,
        "women-scarves",
        "Платки из хлопка",
        "Скидка на платки и шарфы из хлопка.",
        -1,
        22,
        ModerationStatus.approved,
    ),
    (
        "Kids City",
        PromotionKind.discount,
        40,
        "clothes-kids",
        "Тёплая зима",
        "Скидка на зимние комбинезоны и куртки.",
        -1,
        22,
        ModerationStatus.approved,
    ),
    (
        "Altyn Köwüş",
        PromotionKind.discount,
        35,
        "shoes-women-boots",
        "Зимние сапоги",
        "Скидка на зимние сапоги.",
        -1,
        22,
        ModerationStatus.approved,
    ),
    (
        "Sagat Studio",
        PromotionKind.discount,
        15,
        "headphones",
        "Беспроводные наушники",
        "Скидка на беспроводные наушники.",
        -1,
        22,
        ModerationStatus.approved,
    ),
    (
        "Tehno Öý",
        PromotionKind.promo,
        None,
        "climate",
        "Установка бесплатно",
        "При покупке кондиционера установка бесплатно.",
        -1,
        22,
        ModerationStatus.approved,
    ),
    (
        "Süýji Dünýä",
        PromotionKind.discount,
        20,
        "sweets",
        "Новогодние наборы",
        "Скидка на новогодние подарочные наборы.",
        -1,
        22,
        ModerationStatus.approved,
    ),
    (
        "Mekdep",
        PromotionKind.promo,
        None,
        "school",
        "Пенал в подарок",
        "При покупке рюкзака пенал в подарок.",
        -1,
        22,
        ModerationStatus.approved,
    ),
    (
        "Gamer Zone",
        PromotionKind.discount,
        10,
        "games",
        "Игры дешевле",
        "Скидка на игры для приставок.",
        -1,
        22,
        ModerationStatus.approved,
    ),
    (
        "Bahar Beauty",
        PromotionKind.discount,
        30,
        "skincare",
        "Уход за кожей",
        "Скидка на кремы и сыворотки.",
        -1,
        22,
        ModerationStatus.approved,
    ),
]

SELLER_PHONE = "+99365200001"
SELLER_SHOP = "Lady Style"
DEMO_USER_PHONE = "+99365200002"
DEMO_USER_NAME = "Мерген"
DEMO_USER_FAVORITES = ["Lady Style", "Mobile World", "Gözel"]
DEMO_USER_MALLS = ["Беркарар"]

# Shop -> captions of its videos, newest first.
VIDEOS = {
    "Lady Style": ["Новая коллекция", "Пальто сезона", "Платья на праздник"],
    "Mobile World": ["Новые смартфоны", "Обзор недели"],
    "Kids City": ["Зимняя одежда для детей", "Комбинезоны"],
    "Ak Pamyk": ["Платки из хлопка"],
    "Süýji Dünýä": ["Новогодние наборы", "Торты на заказ"],
    "Bahar Beauty": ["Уход за кожей зимой"],
    "Gamer Zone": ["Игры месяца", "Новые приставки"],
    "Altyn Köwüş": ["Зимние сапоги"],
}

# Users who only write reviews: phone -> name.
REVIEWERS = {
    "+99365300001": "Огулджан",
    "+99365300002": "Батыр",
    "+99365300003": "Джерен",
    "+99365300004": "Сердар",
    "+99365300005": "Майса",
    "+99365300006": "Арслан",
}

# (shop, author's phone, stars, text), newest first.
REVIEWS = [
    ("Lady Style", "+99365300001", 5, "Очень красивые пальто, качество отличное."),
    ("Lady Style", "+99365300003", 4, "Хороший выбор, но в выходные очередь на примерку."),
    ("Lady Style", "+99365300005", 5, "Продавцы помогли подобрать размер, спасибо!"),
    ("Mobile World", "+99365300002", 5, "Купил телефон, всё работает, гарантию дали."),
    ("Mobile World", "+99365300004", 3, "Цены нормальные, но нужного цвета не было."),
    ("Mobile World", DEMO_USER_PHONE, 4, "Быстро наклеили стекло и всё настроили."),
    ("Kids City", "+99365300003", 5, "Тёплый комбинезон, ребёнок доволен."),
    ("Kids City", "+99365300001", 4, "Много размеров, удобно выбирать."),
    ("Ak Pamyk", "+99365300005", 5, "Платок мягкий, после стирки не линяет."),
    ("Ak Pamyk", "+99365300001", 5, "Шарфы очень хорошие, взяла ещё один в подарок."),
    ("Süýji Dünýä", DEMO_USER_PHONE, 5, "Торт на день рождения был очень вкусный."),
    ("Süýji Dünýä", "+99365300006", 4, "Вкусный шоколад, красивая упаковка."),
    ("Süýji Dünýä", "+99365300003", 2, "Заказ пришлось ждать дольше, чем обещали."),
    ("Bahar Beauty", "+99365300001", 5, "Крем подошёл, кожа стала мягче."),
    ("Bahar Beauty", "+99365300005", 4, "Большой выбор косметики, есть пробники."),
    ("Gamer Zone", "+99365300004", 5, "Нашёл игру, которую давно искал."),
    ("Gamer Zone", "+99365300006", 4, "Можно попробовать приставку перед покупкой."),
    ("Altyn Köwüş", "+99365300002", 4, "Крепкая обувь, ношу вторую зиму."),
    ("Altyn Köwüş", "+99365300005", 1, "Молния сломалась через неделю, меняли долго."),
    ("Tehno Öý", "+99365300004", 5, "Привезли холодильник в тот же день."),
    ("Tehno Öý", "+99365300002", 3, "Доставка хорошая, установку пришлось ждать."),
    ("Gözel", "+99365300003", 5, "Любимый магазин, всегда свежий товар."),
    ("Dostum", DEMO_USER_PHONE, 5, "Всегда есть корм для нашей кошки."),
    ("Sagat Studio", "+99365300006", 4, "Хорошие часы, ремешок поменяли на месте."),
]


async def _get_or_add(session: AsyncSession, model, lookup: dict, **values):
    obj = await session.scalar(select(model).filter_by(**lookup))
    if obj is None:
        obj = model(**lookup, **values)
        session.add(obj)
        await session.flush()
    return obj


def _fill_missing(obj, values: dict) -> None:
    """Set the fields that are still empty; leave values someone already entered."""
    for key, value in values.items():
        if value is not None and getattr(obj, key) is None:
            setattr(obj, key, value)


async def _has_rows(session: AsyncSession, model, **filters) -> bool:
    return await session.scalar(select(model.id).filter_by(**filters).limit(1)) is not None


SHOP_GALLERY_SIZE = 3


async def _seed_videos(session: AsyncSession, storage: Storage, shops: dict[str, Shop]) -> None:
    now = utcnow()
    missing = [
        (shop_name, caption)
        for shop_name, captions in VIDEOS.items()
        if not await _has_rows(session, ShopVideo, shop_id=shops[shop_name].id)
        for caption in captions
    ]
    clips = await asyncio.gather(*(asyncio.to_thread(seed_images.clip, *job) for job in missing))
    for order, ((shop_name, _), clip) in enumerate(zip(missing, clips, strict=True)):
        session.add(
            ShopVideo(
                shop_id=shops[shop_name].id,
                path=await storage.save(clip.video, "mp4"),
                cover=await storage.save(clip.cover, "webp"),
                duration_seconds=seed_images.CLIP_SECONDS,
                status=ModerationStatus.approved,
                created_at=now - timedelta(hours=5 * order),
            )
        )


async def _seed_reviews(session: AsyncSession, shops: dict[str, Shop]) -> None:
    now = utcnow()
    authors = {
        phone: await _get_or_add(session, User, {"phone": phone}, name=name)
        for phone, name in {DEMO_USER_PHONE: DEMO_USER_NAME, **REVIEWERS}.items()
    }
    for days, (shop_name, phone, rating, text) in enumerate(REVIEWS):
        await _get_or_add(
            session,
            ShopReview,
            {"shop_id": shops[shop_name].id, "user_id": authors[phone].id},
            rating=rating,
            text=text,
            written_at=now - timedelta(days=days),
        )


async def seed(session: AsyncSession, storage: Storage | None = None) -> None:
    now = utcnow()
    storage = storage or get_storage()

    async def save(image: bytes) -> str:
        return await storage.save(image, "webp")

    malls = {}
    for sort_order, data in enumerate(MALLS):
        data = dict(data)
        mall = await _get_or_add(
            session, Mall, {"name_ru": data.pop("name_ru")}, sort_order=sort_order, **data
        )
        if mall.photo is None:
            mall.photo = await save(
                seed_images.cover(mall.name_tk, mall.name_tk, mall.address_tk, 0)
            )
        malls[mall.name_ru] = mall

    categories: dict[str, Category] = {}

    async def add_category(node: dict, parent: Category | None, order: int) -> None:
        values = {k: v for k, v in node.items() if k not in ("slug", "children")}
        cat = await _get_or_add(
            session,
            Category,
            {"slug": node["slug"]},
            parent_id=parent.id if parent else None,
            sort_order=order,
            **values,
        )
        _fill_missing(cat, values)
        if parent is None and cat.icon is None:
            cat.icon = await save(seed_images.icon(cat.slug, cat.name_ru))
        if parent is None and cat.color is None:
            cat.color = CATEGORY_COLORS.get(cat.slug)
        categories[cat.slug] = cat
        for child_order, child in enumerate(node["children"]):
            await add_category(child, cat, child_order)

    for root_order, root in enumerate(CATEGORIES):
        await add_category(root, None, root_order)

    shops = {}
    for data in SHOPS:
        shop = await session.scalar(select(Shop).where(Shop.name == data["name"]))
        if shop is None:
            shop = Shop(
                name=data["name"],
                phones=data["phones"],
                **{field: data.get(field) for field in SHOP_TEXT_FIELDS},
            )
            session.add(shop)
            await session.flush()
            for position, loc in enumerate(data["locations"]):
                if loc[0] == "mall":
                    _, mall_name, floor, number = loc
                    location = ShopLocation(mall_id=malls[mall_name].id, floor=floor, number=number)
                else:
                    _, address, lat, lng = loc
                    location = ShopLocation(
                        address=address, lat=Decimal(str(lat)), lng=Decimal(str(lng))
                    )
                location.shop_id, location.position = shop.id, position
                session.add(location)
            await session.execute(
                shop_categories.insert(),
                [{"shop_id": shop.id, "category_id": categories[s].id} for s in data["categories"]],
            )
            if data.get("premium"):
                session.add(
                    Subscription(
                        shop_id=shop.id,
                        starts_at=now - timedelta(days=1),
                        ends_at=now + timedelta(days=29),
                        amount=Decimal("30"),
                        note="seed",
                    )
                )
            await session.flush()
        else:
            _fill_missing(shop, {field: data.get(field) for field in SHOP_TEXT_FIELDS})
        if shop.logo is None:
            shop.logo = await save(seed_images.logo(shop.name))
        if not await _has_rows(session, ShopPhoto, shop_id=shop.id):
            for position in range(SHOP_GALLERY_SIZE):
                image = seed_images.cover(shop.name, shop.name, None, position)
                session.add(ShopPhoto(shop_id=shop.id, path=await save(image), position=position))
        shops[shop.name] = shop

    for shop_name, kind, percent, category, title, description, start, days, status in PROMOTIONS:
        starts_at = now + timedelta(days=start)
        await _get_or_add(
            session,
            Promotion,
            {"shop_id": shops[shop_name].id, "description": description},
            kind=kind,
            discount_percent=percent,
            title=title,
            category_id=categories[category].id,
            starts_at=starts_at,
            ends_at=starts_at + timedelta(days=days),
            status=status,
            # Already-running promotions are marked announced so seeding sends no pushes.
            announced_at=now if starts_at <= now else None,
        )

    seller = await _get_or_add(
        session, User, {"phone": SELLER_PHONE}, name="Айна (продавец)", role=UserRole.seller
    )
    shops[SELLER_SHOP].owner_id = seller.id

    user = await _get_or_add(session, User, {"phone": DEMO_USER_PHONE}, name=DEMO_USER_NAME)
    for name in DEMO_USER_FAVORITES:
        await session.execute(
            insert(favorite_shops)
            .values(user_id=user.id, shop_id=shops[name].id)
            .on_conflict_do_nothing()
        )
    for name in DEMO_USER_MALLS:
        await session.execute(
            insert(user_malls)
            .values(user_id=user.id, mall_id=malls[name].id)
            .on_conflict_do_nothing()
        )

    await _seed_videos(session, storage, shops)
    await _seed_reviews(session, shops)

    await session.commit()
