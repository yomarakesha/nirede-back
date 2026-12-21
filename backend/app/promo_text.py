"""Labels built from a promotion's kind, percent and category: badge, label, push line.

The owner writes only the title and the description, in one language; every label in both
languages comes from here and reads the same in the feed, on the shop page and in pushes.
"""

from datetime import datetime
from zoneinfo import ZoneInfo

from app.config import get_settings
from app.enums import Language, PromotionKind
from app.modules.promotions.models import Promotion

_MONTHS_RU = (
    "января",
    "февраля",
    "марта",
    "апреля",
    "мая",
    "июня",
    "июля",
    "августа",
    "сентября",
    "октября",
    "ноября",
    "декабря",
)
_PROMO = {Language.ru: "Акция", Language.tk: "Aksiýa"}
_DISCOUNT = {Language.ru: "Скидка", Language.tk: "Arzanladyş"}


def badge(promo: Promotion, lang: Language) -> str:
    """ "−30%" or "Акция"."""
    if promo.kind == PromotionKind.discount:
        return f"−{promo.discount_percent}%"
    return _PROMO[lang]


def _head(promo: Promotion, lang: Language) -> str:
    """ "Скидка −30%" / "Акция"."""
    if promo.kind == PromotionKind.discount:
        return f"{_DISCOUNT[lang]} {badge(promo, lang)}"
    return badge(promo, lang)


def label(promo: Promotion, category: str, lang: Language) -> str:
    """ "Скидка −30% · Пальто" / "Акция · Пальто"."""
    return f"{_head(promo, lang)} · {category}"


def until(ends_at: datetime, lang: Language) -> str:
    """ "до 31 декабря" / "31.12 çenli", in Ashgabat time."""
    local = ends_at.astimezone(ZoneInfo(get_settings().timezone))
    if lang == Language.ru:
        return f"до {local.day} {_MONTHS_RU[local.month - 1]}"
    return f"{local:%d.%m} çenli"


def push_body(shop: str, promo: Promotion, lang: Language) -> str:
    """ "Elegance: Скидка −30% · Зимняя коллекция, до 31 декабря", with the owner's title."""
    return f"{shop}: {_head(promo, lang)} · {promo.title}, {until(promo.ends_at, lang)}"
