from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.enums import ModerationStatus
from app.pagination import Page


class ShopReviewIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rating: int = Field(ge=1, le=5)
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=10, max_length=1000)]


class ReviewFields(BaseModel):
    id: int
    shop_id: int
    # Null when the author has not set a name; the app shows "Пользователь". Never the phone.
    author_name: str | None
    rating: int
    # Null only in reviews written before the text became required.
    text: str | None
    written_at: datetime


class ShopReviewOut(ReviewFields):
    # "Ваш отзыв"; always false for a guest.
    is_mine: bool


class ShopReviewsOut(Page[ShopReviewOut]):
    """`rating_counts`: approved reviews per star, "1" to "5", whatever the filter."""

    rating_counts: dict[int, int]


class MyReviewOut(ReviewFields):
    """The user's own review with its status (`rejected`: hidden by an admin); also what
    admins see."""

    shop_name: str
    status: ModerationStatus
    admin_comment: str | None
