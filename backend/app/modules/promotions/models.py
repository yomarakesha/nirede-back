from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    SmallInteger,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, TimestampMixin, str_enum
from app.enums import ModerationStatus, PromotionKind

TITLE_MAX = 40
DESCRIPTION_MAX = 500


class Promotion(TimestampMixin, Base):
    """A discount or a promo of a shop for one of its categories or a parent of one.

    The owner fills in kind, percent (discounts only), title and description; the category
    defaults to the shop's main one. The badge and the category label are built from them.
    """

    __tablename__ = "promotions"
    __table_args__ = (
        CheckConstraint("ends_at > starts_at", name="ck_promotion_period"),
        CheckConstraint(
            "(kind = 'discount' AND discount_percent BETWEEN 1 AND 99)"
            " OR (kind = 'promo' AND discount_percent IS NULL)",
            name="ck_promotion_discount",
        ),
    )

    shop_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("shops.id", ondelete="CASCADE"), index=True
    )
    category_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("categories.id", ondelete="RESTRICT"), index=True
    )
    kind: Mapped[PromotionKind] = mapped_column(str_enum(PromotionKind))
    discount_percent: Mapped[int | None] = mapped_column(SmallInteger)
    # The headline of the card, in the owner's language: "Зимняя коллекция".
    title: Mapped[str] = mapped_column(String(TITLE_MAX))
    description: Mapped[str] = mapped_column(Text)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    status: Mapped[ModerationStatus] = mapped_column(
        str_enum(ModerationStatus), default=ModerationStatus.pending, index=True
    )
    created_by: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="SET NULL")
    )
    admin_comment: Mapped[str | None] = mapped_column(Text)
    # Set once followers were notified, so a promotion is never announced twice.
    announced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


def discount_error(kind: PromotionKind, percent: int | None) -> str | None:
    """Why `kind` and `percent` do not fit together, or None. Same rule as ck_promotion_discount."""
    if kind == PromotionKind.discount and percent is None:
        return "discount_percent_required"
    if kind == PromotionKind.promo and percent is not None:
        return "discount_percent_not_allowed"
    return None


def active_clause(now: datetime):
    return (
        (Promotion.status == ModerationStatus.approved)
        & (Promotion.starts_at <= now)
        & (Promotion.ends_at > now)
    )
