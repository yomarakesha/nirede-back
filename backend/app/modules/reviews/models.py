from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    SmallInteger,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, TimestampMixin, str_enum
from app.enums import ModerationStatus


class ShopReview(TimestampMixin, Base):
    """A user's rating of a shop, one per shop; public at once.

    An admin hides an abusive one (`rejected`) or deletes it.
    """

    __tablename__ = "shop_reviews"
    __table_args__ = (
        UniqueConstraint("shop_id", "user_id", name="uq_shop_reviews_shop_user"),
        CheckConstraint("rating BETWEEN 1 AND 5", name="ck_shop_review_rating"),
    )

    shop_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("shops.id", ondelete="CASCADE"))
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    rating: Mapped[int] = mapped_column(SmallInteger)
    text: Mapped[str | None] = mapped_column(Text)
    # When the user wrote or last changed it.
    written_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[ModerationStatus] = mapped_column(
        str_enum(ModerationStatus), default=ModerationStatus.approved, index=True
    )
    admin_comment: Mapped[str | None] = mapped_column(Text)
