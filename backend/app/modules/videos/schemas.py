from datetime import datetime

from pydantic import BaseModel, ConfigDict, computed_field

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


class ShopVideosOut(BaseModel):
    """One step of the feed: a swipe up or down changes the shop, left or right the video."""

    shop: ShopBrief
    videos: list[ShopVideoOut]
