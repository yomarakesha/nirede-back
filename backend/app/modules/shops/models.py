from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Table,
    Text,
    and_,
    exists,
    select,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base, TimestampMixin, str_enum
from app.enums import ModerationStatus
from app.modules.categories.models import Category

shop_categories = Table(
    "shop_categories",
    Base.metadata,
    Column("shop_id", BigInteger, ForeignKey("shops.id", ondelete="CASCADE"), primary_key=True),
    Column(
        "category_id",
        BigInteger,
        ForeignKey("categories.id", ondelete="RESTRICT"),
        primary_key=True,
        index=True,
    ),
)


class Shop(TimestampMixin, Base):
    __tablename__ = "shops"
    __table_args__ = (
        Index("ix_shops_name_trgm", text("lower(name) gin_trgm_ops"), postgresql_using="gin"),
    )

    name: Mapped[str] = mapped_column(String(100))
    logo: Mapped[str | None] = mapped_column(String(255))
    # Written by the owner from their phone, in one language.
    description: Mapped[str | None] = mapped_column(Text)
    # "Дополнительная информация": how to find the entrance.
    additional_info: Mapped[str | None] = mapped_column(Text)
    phones: Mapped[list[str]] = mapped_column(ARRAY(String(16)), default=list)
    instagram: Mapped[str | None] = mapped_column(String(64))
    tiktok: Mapped[str | None] = mapped_column(String(64))
    telegram: Mapped[str | None] = mapped_column(String(64))
    imo: Mapped[str | None] = mapped_column(String(16))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    # A shop added by a seller from the app is an application until an admin approves it.
    status: Mapped[ModerationStatus] = mapped_column(
        str_enum(ModerationStatus), default=ModerationStatus.approved, index=True
    )
    admin_comment: Mapped[str | None] = mapped_column(Text)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    owner_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="SET NULL"), index=True
    )

    # Root category ("Одежда"): the owner's choice, else the root of the first category.
    main_category_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("categories.id", ondelete="SET NULL"), index=True
    )

    photos: Mapped[list["ShopPhoto"]] = relationship(
        order_by="ShopPhoto.position", cascade="all, delete-orphan", lazy="raise"
    )
    categories: Mapped[list[Category]] = relationship(secondary=shop_categories, lazy="raise")
    locations: Mapped[list["ShopLocation"]] = relationship(
        order_by="ShopLocation.position", cascade="all, delete-orphan", lazy="raise"
    )


class ShopLocation(TimestampMixin, Base):
    """One point of sale: a place in a mall or a standalone shop."""

    __tablename__ = "shop_locations"
    __table_args__ = (
        CheckConstraint(
            "(mall_id IS NOT NULL AND floor IS NOT NULL AND number IS NOT NULL"
            " AND address IS NULL AND lat IS NULL AND lng IS NULL)"
            " OR (mall_id IS NULL AND address IS NOT NULL"
            " AND floor IS NULL AND number IS NULL)",
            name="ck_shop_location",
        ),
    )

    shop_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("shops.id", ondelete="CASCADE"), index=True
    )
    position: Mapped[int] = mapped_column(Integer)
    mall_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("malls.id", ondelete="RESTRICT"), index=True
    )
    # In a mall: floor + number.
    floor: Mapped[int | None] = mapped_column(Integer)
    number: Mapped[str | None] = mapped_column(String(16))
    # Standalone shop: address and the pin on the map. A place in a mall uses the mall's pin.
    address: Mapped[str | None] = mapped_column(String(255))
    lat: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    lng: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))


class ShopPhoto(TimestampMixin, Base):
    __tablename__ = "shop_photos"

    shop_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("shops.id", ondelete="CASCADE"), index=True
    )
    path: Mapped[str] = mapped_column(String(255))
    position: Mapped[int] = mapped_column(Integer)


class Subscription(TimestampMixin, Base):
    __tablename__ = "subscriptions"

    shop_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("shops.id", ondelete="CASCADE"), index=True
    )
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    activated_by: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="SET NULL")
    )
    note: Mapped[str | None] = mapped_column(Text)


def subscription_running(now: datetime):
    """SQL boolean: the subscription runs at `now`."""
    return and_(Subscription.starts_at <= now, Subscription.ends_at > now)


def premium_clause(now: datetime):
    """SQL boolean: the shop has a subscription active at `now`."""
    return exists(
        select(Subscription.id).where(Subscription.shop_id == Shop.id, subscription_running(now))
    )
