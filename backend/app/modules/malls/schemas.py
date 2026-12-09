from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, computed_field

from app.common import PatchModel
from app.modules.categories.schemas import CategoryBrief
from app.modules.malls.models import MallKind
from app.storage import media_url

Lat = Field(default=None, ge=-90, le=90, max_digits=9, decimal_places=6)
Lng = Field(default=None, ge=-180, le=180, max_digits=9, decimal_places=6)


class MallCreate(BaseModel):
    kind: MallKind = MallKind.mall
    name_ru: str = Field(min_length=1, max_length=100)
    name_tk: str = Field(min_length=1, max_length=100)
    subtitle_ru: str | None = Field(default=None, max_length=100)
    subtitle_tk: str | None = Field(default=None, max_length=100)
    address_ru: str = Field(min_length=1, max_length=255)
    address_tk: str = Field(min_length=1, max_length=255)
    hours_ru: str | None = Field(default=None, max_length=100)
    hours_tk: str | None = Field(default=None, max_length=100)
    photo: str | None = None
    lat: Decimal | None = Lat
    lng: Decimal | None = Lng
    is_active: bool = True
    sort_order: int = 0


class MallUpdate(PatchModel):
    non_nullable = frozenset(
        {"kind", "name_ru", "name_tk", "address_ru", "address_tk", "is_active", "sort_order"}
    )

    kind: MallKind | None = None
    name_ru: str | None = Field(default=None, min_length=1, max_length=100)
    name_tk: str | None = Field(default=None, min_length=1, max_length=100)
    subtitle_ru: str | None = Field(default=None, max_length=100)
    subtitle_tk: str | None = Field(default=None, max_length=100)
    address_ru: str | None = Field(default=None, min_length=1, max_length=255)
    address_tk: str | None = Field(default=None, min_length=1, max_length=255)
    hours_ru: str | None = Field(default=None, max_length=100)
    hours_tk: str | None = Field(default=None, max_length=100)
    photo: str | None = None
    lat: Decimal | None = Lat
    lng: Decimal | None = Lng
    is_active: bool | None = None
    sort_order: int | None = None


class MallRef(BaseModel):
    """Enough to label a shop's place: "Беркарар · 2 этаж" or "Толкучка · ряд 12"."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    kind: MallKind
    name_ru: str
    name_tk: str
    lat: float | None
    lng: float | None


class MallListItem(MallRef):
    subtitle_ru: str | None
    subtitle_tk: str | None
    address_ru: str
    address_tk: str
    hours_ru: str | None
    hours_tk: str | None
    photo: str | None
    shop_count: int = 0

    @computed_field
    @property
    def photo_url(self) -> str | None:
        return media_url(self.photo)


class MallAdminOut(MallListItem):
    is_active: bool
    sort_order: int


class MallDetail(MallListItem):
    # Roots of the categories its shops sell: "Что есть".
    root_categories: list[CategoryBrief] = []
    is_saved: bool = False
