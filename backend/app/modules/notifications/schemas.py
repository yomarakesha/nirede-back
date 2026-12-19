from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, computed_field

from app.enums import Language
from app.storage import media_url


class NotificationOut(BaseModel):
    """ "Elegance: Скидка −30% · Пальто, до 31 декабря" / "Беркарар · 10 мин назад"."""

    id: int
    promotion_id: int
    shop_id: int
    text_ru: str
    text_tk: str
    # Where the shop is: its mall, or none when it is in several places or standalone.
    place_ru: str | None
    place_tk: str | None
    image: str | None
    read_at: datetime | None
    created_at: datetime

    @computed_field
    @property
    def image_url(self) -> str | None:
        return media_url(self.image)


class UnreadCount(BaseModel):
    count: int


class DeviceIn(BaseModel):
    token: str = Field(min_length=1, max_length=512)
    platform: Literal["ios", "android"]


class GuestDeviceIn(DeviceIn):
    """A phone without sign-in: the push token with the settings kept in the app."""

    language: Language = Language.ru
    notify_promotions: bool = True
