from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import AfterValidator, BaseModel, BeforeValidator, ConfigDict, Field, computed_field

from app.common import PatchModel, PhotoOut
from app.enums import ModerationStatus, PromotionKind
from app.modules.categories.schemas import CategoryBrief
from app.modules.malls.schemas import Lat, Lng, MallRef
from app.phone import normalize_phone
from app.storage import media_url

BRIEF_CATEGORIES = 3
HANDLE_MAX = 30
MAX_PHONES = 5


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


def _handle_or_phone(value: str | None) -> str | None:
    """Telegram: "@nick" or a phone number."""
    if value is None:
        return None
    if value.lstrip("+").replace(" ", "").isdigit():
        return normalize_phone(value)
    return _check_handle(value)


def _blank_to_none(value: object) -> object:
    return value.strip() or None if isinstance(value, str) else value


Phone = Annotated[str, AfterValidator(normalize_phone)]
# Instagram / TikTok username, stored without "@".
Handle = Annotated[str | None, BeforeValidator(_strip_at), AfterValidator(_check_handle)]
Telegram = Annotated[str | None, BeforeValidator(_strip_at), AfterValidator(_handle_or_phone)]
OptionalPhone = Annotated[
    str | None,
    BeforeValidator(_blank_to_none),
    AfterValidator(lambda v: normalize_phone(v) if v else None),
]


class ShopFields(PatchModel):
    """What the owner edits from the app (and the admin too); all optional."""

    model_config = ConfigDict(extra="forbid")
    non_nullable = frozenset({"name", "category_ids", "photos", "phones"})

    name: str | None = Field(default=None, min_length=1, max_length=100)
    logo: str | None = None
    description: str | None = Field(default=None, max_length=5000)
    # "Дополнительная информация": how to find the entrance.
    additional_info: Annotated[str | None, BeforeValidator(_blank_to_none)] = Field(
        default=None, max_length=1000
    )
    phones: list[Phone] | None = Field(default=None, max_length=MAX_PHONES)
    instagram: Handle = None
    tiktok: Handle = None
    telegram: Telegram = None
    imo: OptionalPhone = None
    category_ids: list[int] | None = None
    # A root above one of the shop's categories; null: the root of the first one.
    main_category_id: int | None = None
    # Gallery in order; a path ending in a video extension is a video.
    photos: list[str] | None = None


class LocationIn(BaseModel):
    """A place in a mall (floor + number) or a standalone address.

    A standalone shop needs its pin (lat and lng).
    """

    model_config = ConfigDict(extra="forbid")

    mall_id: int | None = None
    floor: int | None = Field(default=None, ge=0, le=500)
    number: str | None = Field(default=None, max_length=16)
    address: str | None = Field(default=None, max_length=255)
    lat: Decimal | None = Lat
    lng: Decimal | None = Lng


class SellerShopUpdate(ShopFields):
    """PATCH /seller/shops/{id}: the owner's fields plus the places (address and pin)."""

    non_nullable = ShopFields.non_nullable | {"locations"}

    # Replaces all locations of the shop.
    locations: list[LocationIn] | None = Field(default=None, min_length=1)


class ShopUpdate(SellerShopUpdate):
    non_nullable = SellerShopUpdate.non_nullable | {"is_active"}

    is_active: bool | None = None


class ShopCreate(ShopUpdate):
    name: str = Field(min_length=1, max_length=100)
    category_ids: list[int] = []
    photos: list[str] = []
    phones: list[Phone] = Field(default=[], max_length=MAX_PHONES)
    is_active: bool = True
    locations: list[LocationIn] = Field(min_length=1)


class ShopApplication(ShopFields):
    """ "Добавить магазин" from the app: one place; the admin approves it."""

    name: str = Field(min_length=1, max_length=100)
    category_ids: list[int] = Field(min_length=1)
    photos: list[str] = []
    phones: list[Phone] = Field(min_length=1, max_length=MAX_PHONES)
    location: LocationIn


class ReviewIn(BaseModel):
    comment: str = Field(min_length=1, max_length=1000)


class SubscriptionIn(BaseModel):
    amount: Decimal = Field(default=Decimal("30"), ge=0, max_digits=10, decimal_places=2)
    days: int = Field(default=30, ge=1, le=366)
    note: str | None = Field(default=None, max_length=500)


class SubscriptionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    shop_id: int
    starts_at: datetime
    ends_at: datetime
    amount: Decimal
    activated_by: int | None
    note: str | None


class ApproveIn(BaseModel):
    """Optionally start the first subscription in the same call."""

    model_config = ConfigDict(extra="forbid")

    subscription: SubscriptionIn | None = None


class LocationOut(BaseModel):
    id: int
    mall: MallRef | None
    floor: int | None
    number: str | None
    address: str | None
    # The pin: the shop's own for a standalone shop, the mall's for a place in a mall.
    lat: float | None
    lng: float | None


class PromotionBadge(BaseModel):
    """ "−30%" or "Акция" next to the shop name."""

    id: int
    kind: PromotionKind
    discount_percent: int | None


class ShopBrief(BaseModel):
    id: int
    name: str
    logo: str | None
    locations: list[LocationOut]
    is_premium: bool
    categories: list[CategoryBrief]
    # A root category ("Одежда"): the group in favorites, the map marker.
    main_category: CategoryBrief | None
    promotion: PromotionBadge | None = None
    # Average of the approved reviews (1.0–5.0), null without reviews.
    rating: float | None = None
    reviews_count: int = 0

    @computed_field
    @property
    def logo_url(self) -> str | None:
        return media_url(self.logo)


class ShopDetail(ShopBrief):
    description: str | None
    additional_info: str | None
    phones: list[str]
    instagram: str | None
    tiktok: str | None
    telegram: str | None
    imo: str | None
    photos: list[PhotoOut]
    is_saved: bool = False


class ShopAdminOut(ShopDetail):
    is_active: bool
    owner_id: int | None
    status: ModerationStatus
    admin_comment: str | None
    reviewed_at: datetime | None


class MallMarker(BaseModel):
    """A mall's pin with the number of its shops that match the filters."""

    id: int
    name_ru: str
    name_tk: str
    lat: float
    lng: float
    shop_count: int


class ShopMarker(BaseModel):
    """The pin of one standalone address; a shop with two addresses has two."""

    location_id: int
    shop_id: int
    name: str
    lat: float
    lng: float
    is_premium: bool
    # The color and the icon of the pin: `color`, `marker_icon_url` in `GET /categories`.
    main_category_id: int | None


class MarkersOut(BaseModel):
    malls: list[MallMarker]
    shops: list[ShopMarker]


class MallShopsOut(BaseModel):
    total: int
    items: list[ShopBrief]
