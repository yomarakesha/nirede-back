from datetime import datetime

from app.enums import ModerationStatus
from app.modules.shops.schemas import ShopBrief


class MyShopOut(ShopBrief):
    """A shop of the current user: an application under review or a live shop."""

    status: ModerationStatus
    admin_comment: str | None
    subscription_ends_at: datetime | None
