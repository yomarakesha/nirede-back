"""Texts built from a promotion's four fields: badge, card title, push line.

The owner enters only kind, percent, category and description, so every label the app shows
comes from here and reads the same in the feed, on the shop page and in pushes.
"""

from datetime import datetime
from zoneinfo import ZoneInfo

from app.config import get_settings
from app.enums import Language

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


def badge(kind: str, percent: int | None, lang: Language) -> str:
    """ "−30%" or "Акция"."""
    return f"−{percent}%" if kind == "discount" else _PROMO[lang]


def title(kind: str, percent: int | None, category: str, lang: Language) -> str:
    """ "Скидка −30% · Пальто" / "Акция · Пальто"."""
    head = f"{_DISCOUNT[lang]} −{percent}%" if kind == "discount" else _PROMO[lang]
    return f"{head} · {category}"


def until(ends_at: datetime, lang: Language) -> str:
    """ "до 31 декабря" / "31.12 çenli", in Ashgabat time."""
    local = ends_at.astimezone(ZoneInfo(get_settings().timezone))
    if lang == Language.ru:
        return f"до {local.day} {_MONTHS_RU[local.month - 1]}"
    return f"{local:%d.%m} çenli"


def push_body(
    shop: str, kind: str, percent: int | None, category: str, ends_at: datetime, lang: Language
) -> str:
    """ "Elegance: Скидка −30% · Пальто, до 31 декабря"."""
    return f"{shop}: {title(kind, percent, category, lang)}, {until(ends_at, lang)}"
