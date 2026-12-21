from datetime import datetime
from typing import Annotated

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.common import PatchModel
from app.enums import ModerationStatus, PromotionKind
from app.modules.categories.schemas import CategoryBrief
from app.modules.promotions.models import DESCRIPTION_MAX, TITLE_MAX, discount_error
from app.modules.shops.schemas import ShopBrief

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=TITLE_MAX)]
Description = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=DESCRIPTION_MAX)
]


class PromotionFields(BaseModel):
    """What the owner fills in, plus the period."""

    model_config = ConfigDict(extra="forbid")

    kind: PromotionKind
    discount_percent: int | None = Field(default=None, ge=1, le=99)
    title: Title
    description: Description
    # One of the shop's own categories or a parent of one ("Пальто" or all "Одежда").
    # The app's form has no such field: then the shop's main category is taken.
    category_id: int | None = None
    starts_at: AwareDatetime
    ends_at: AwareDatetime

    @model_validator(mode="after")
    def _check_kind_and_period(self) -> "PromotionFields":
        if error := discount_error(self.kind, self.discount_percent):
            raise ValueError(error)
        if self.ends_at <= self.starts_at:
            raise ValueError("ends_at must be after starts_at")
        return self


class PromotionCreate(PromotionFields):
    shop_id: int


class PromotionUpdate(PatchModel):
    model_config = ConfigDict(extra="forbid")
    non_nullable = frozenset(
        {"kind", "category_id", "title", "description", "starts_at", "ends_at"}
    )

    kind: PromotionKind | None = None
    discount_percent: int | None = Field(default=None, ge=1, le=99)
    category_id: int | None = None
    title: Title | None = None
    description: Description | None = None
    starts_at: AwareDatetime | None = None
    ends_at: AwareDatetime | None = None


class PromotionOut(BaseModel):
    id: int
    kind: PromotionKind
    discount_percent: int | None
    category: CategoryBrief
    # Root of the category: the chip in "Скидки и акции" ("Одежда", "Обувь").
    root_category: CategoryBrief
    # The owner's headline, shown big on the card: "Зимняя коллекция".
    title: str
    description: str
    # Built from kind, percent and category: badge "−30%" / "Акция",
    # label "Скидка −30% · Пальто".
    badge_ru: str
    badge_tk: str
    title_ru: str
    title_tk: str
    starts_at: datetime
    ends_at: datetime
    status: ModerationStatus
    admin_comment: str | None
    shop: ShopBrief


class PromotionsFeed(BaseModel):
    featured: PromotionOut | None
    items: list[PromotionOut]
