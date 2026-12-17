from datetime import datetime
from typing import Annotated

from pydantic import AwareDatetime, BaseModel, BeforeValidator, ConfigDict, Field

from app.enums import ModerationStatus


def _blank_to_none(value: object) -> object:
    return value.strip() or None if isinstance(value, str) else value


class ShopReviewIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rating: int = Field(ge=1, le=5)
    text: Annotated[str | None, BeforeValidator(_blank_to_none)] = Field(
        default=None, max_length=2000
    )


class ReviewApproveIn(BaseModel):
    """`written_at` of the review the admin read, sent back exactly as received."""

    model_config = ConfigDict(extra="forbid")

    written_at: AwareDatetime


class ShopReviewOut(BaseModel):
    id: int
    shop_id: int
    # Null when the author has not set a name; the app shows "Пользователь". Never the phone.
    author_name: str | None
    rating: int
    text: str | None
    written_at: datetime


class MyReviewOut(ShopReviewOut):
    """The user's own review with its moderation status; also what admins see."""

    shop_name: str
    status: ModerationStatus
    admin_comment: str | None
