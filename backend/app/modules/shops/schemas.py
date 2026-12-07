from datetime import time
from typing import Annotated

from pydantic import AfterValidator, BaseModel, BeforeValidator, ConfigDict, Field, computed_field

from app.common import PatchModel, PhotoOut
from app.modules.categories.schemas import CategoryBrief
from app.modules.malls.schemas import MallRef
from app.storage import media_url

BRIEF_CATEGORIES = 3
HANDLE_MAX = 30


def _strip_at(value: object) -> object:
    """ "@elegance.tm" and "elegance.tm" are the same handle; blank means none."""
    if isinstance(value, str):
        value = value.strip().removeprefix("@")
        return value or None
    return value


def _check_handle(value: str | None) -> str | None:
    if value is None:
        return None
    if len(value) > HANDLE_MAX:
        raise ValueError(f"handle is longer than {HANDLE_MAX} characters")
    if not all(c.isascii() and (c.isalnum() or c in "._") for c in value):
        raise ValueError("handle may contain only latin letters, digits, '.' and '_'")
    return value


# Instagram / TikTok username, stored without "@".
Handle = Annotated[str | None, BeforeValidator(_strip_at), AfterValidator(_check_handle)]


class ShopFields(PatchModel):
    """Editable shop fields, all optional; shared by admin update and seller change requests."""

    model_config = ConfigDict(extra="forbid")
    non_nullable = frozenset({"name", "category_ids", "photos"})

    name: str | None = Field(default=None, min_length=1, max_length=100)
    logo: str | None = None
    tagline_ru: str | None = Field(default=None, max_length=100)
    tagline_tk: str | None = Field(default=None, max_length=100)
    description_ru: str | None = Field(default=None, max_length=5000)
    description_tk: str | None = Field(default=None, max_length=5000)
    phone: str | None = Field(default=None, max_length=32)
    instagram: Handle = None
    tiktok: Handle = None
    opens_at: time | None = None
    closes_at: time | None = None
    how_to_find_ru: str | None = None
    how_to_find_tk: str | None = None
    category_ids: list[int] | None = None
    # Gallery in order; a path ending in a video extension is a video.
    photos: list[str] | None = None


class LocationIn(BaseModel):
    """A place in a mall (`mall_id` + floor or row + number) or a city address."""

    model_config = ConfigDict(extra="forbid")

    mall_id: int | None = None
    city_id: int | None = None
    floor: int | None = Field(default=None, ge=0, le=500)
    row: str | None = Field(default=None, max_length=16)
    number: str | None = Field(default=None, max_length=16)
    address_ru: str | None = Field(default=None, max_length=255)
    address_tk: str | None = Field(default=None, max_length=255)


class ShopUpdate(ShopFields):
    non_nullable = ShopFields.non_nullable | {"is_active", "locations"}

    is_active: bool | None = None
    # Replaces all locations of the shop.
    locations: list[LocationIn] | None = Field(default=None, min_length=1)


class ShopCreate(ShopUpdate):
    name: str = Field(min_length=1, max_length=100)
    category_ids: list[int] = []
    photos: list[str] = []
    is_active: bool = True
    locations: list[LocationIn] = Field(min_length=1)


class LocationOut(BaseModel):
    id: int
    city_id: int
    mall: MallRef | None
    floor: int | None
    row: str | None
    number: str | None
    address_ru: str | None
    address_tk: str | None


class ShopBrief(BaseModel):
    id: int
    name: str
    logo: str | None
    tagline_ru: str | None
    tagline_tk: str | None
    locations: list[LocationOut]
    is_premium: bool
    categories: list[CategoryBrief]
    # Root of the shop's first category ("Одежда"); the label next to a promotion.
    main_category: CategoryBrief | None

    @computed_field
    @property
    def logo_url(self) -> str | None:
        return media_url(self.logo)


class ShopDetail(ShopBrief):
    description_ru: str | None
    description_tk: str | None
    phone: str | None
    instagram: str | None
    tiktok: str | None
    opens_at: time | None
    closes_at: time | None
    how_to_find_ru: str | None
    how_to_find_tk: str | None
    photos: list[PhotoOut]
    is_open_now: bool
    is_saved: bool = False


class ShopAdminOut(ShopDetail):
    is_active: bool
    owner_id: int | None


class MallShopsOut(BaseModel):
    total: int
    items: list[ShopBrief]
