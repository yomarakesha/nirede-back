from datetime import datetime

from pydantic import BaseModel, ConfigDict, computed_field

from app.enums import ModerationStatus
from app.modules.shops.schemas import ShopBrief
from app.storage import media_url


class ShopVideoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    shop_id: int
    path: str
    cover: str
    duration_seconds: int
    created_at: datetime

    @computed_field
    @property
    def url(self) -> str:
        return media_url(self.path) or ""

    @computed_field
    @property
    def cover_url(self) -> str:
        return media_url(self.cover) or ""


class ReviewedVideoOut(ShopVideoOut):
    """A video as its owner and the admin see it: with the review result."""

    status: ModerationStatus
    admin_comment: str | None


class AdminVideoOut(ReviewedVideoOut):
    shop: ShopBrief


class VideoFeedItem(ShopVideoOut):
    """One video of the feed with the shop it belongs to."""

    shop: ShopBrief


class ShopVideosItem(BaseModel):
    """One shop of the feed with all its videos, newest first: a swipe up or down goes to the
    next shop, a swipe left or right goes through `videos` ("1 / 3")."""

    shop: ShopBrief
    videos: list[ShopVideoOut]
