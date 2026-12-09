from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.enums import ModerationStatus
from app.modules.shops.schemas import ShopBrief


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


class MyShopOut(ShopBrief):
    """A shop of the current user: an application under review or a live shop."""

    status: ModerationStatus
    admin_comment: str | None
    subscription_ends_at: datetime | None
