from datetime import datetime

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from app.common import PatchModel
from app.enums import ModerationStatus
from app.modules.categories.schemas import CategoryBrief
from app.modules.promotions.models import PromotionKind
from app.modules.shops.schemas import ReviewIn, ShopBrief

__all__ = ["ReviewIn"]


def _check_discount(kind: PromotionKind | None, percent: int | None) -> None:
    if kind == PromotionKind.discount and percent is None:
        raise ValueError("discount_percent is required for a discount")
    if kind == PromotionKind.promo and percent is not None:
        raise ValueError("discount_percent is only for a discount")


class PromotionFields(BaseModel):
    """The four things the owner fills in, plus the period."""

    model_config = ConfigDict(extra="forbid")

    kind: PromotionKind
    discount_percent: int | None = Field(default=None, ge=1, le=99)
    # One of the shop's categories (any level: "Пальто" or "Одежда").
    category_id: int
    description: str = Field(min_length=1, max_length=2000)
    starts_at: AwareDatetime
    ends_at: AwareDatetime

    @model_validator(mode="after")
    def _valid(self) -> "PromotionFields":
        _check_discount(self.kind, self.discount_percent)
        if self.ends_at <= self.starts_at:
            raise ValueError("ends_at must be after starts_at")
        return self


class PromotionCreate(PromotionFields):
    shop_id: int


class PromotionUpdate(PatchModel):
    model_config = ConfigDict(extra="forbid")
    non_nullable = frozenset({"kind", "category_id", "description", "starts_at", "ends_at"})

    kind: PromotionKind | None = None
    discount_percent: int | None = Field(default=None, ge=1, le=99)
    category_id: int | None = None
    description: str | None = Field(default=None, min_length=1, max_length=2000)
    starts_at: AwareDatetime | None = None
    ends_at: AwareDatetime | None = None


class PromotionOut(BaseModel):
    id: int
    kind: PromotionKind
    discount_percent: int | None
    category: CategoryBrief
    # Root of the category: the chip in "Скидки и акции" ("Одежда", "Обувь").
    root_category: CategoryBrief
    description: str
    # Built from the fields above: "−30%" / "Акция", "Скидка −30% · Пальто".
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
