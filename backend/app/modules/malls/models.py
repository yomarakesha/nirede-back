from decimal import Decimal
from enum import StrEnum

from sqlalchemy import Boolean, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, TimestampMixin, str_enum


class MallKind(StrEnum):
    """A mall has floors and shop numbers; a bazaar has rows and places."""

    mall = "mall"
    bazaar = "bazaar"


class Mall(TimestampMixin, Base):
    """A place with many shops: a shopping mall or a bazaar."""

    __tablename__ = "malls"

    kind: Mapped[MallKind] = mapped_column(str_enum(MallKind), default=MallKind.mall)
    name_ru: Mapped[str] = mapped_column(String(100))
    name_tk: Mapped[str] = mapped_column(String(100))
    # Line under the name: "Рынок «Алтын Асыр»".
    subtitle_ru: Mapped[str | None] = mapped_column(String(100))
    subtitle_tk: Mapped[str | None] = mapped_column(String(100))
    address_ru: Mapped[str] = mapped_column(String(255))
    address_tk: Mapped[str] = mapped_column(String(255))
    # Free text: "ежедневно 9:00–23:00", "вс, ср, чт".
    hours_ru: Mapped[str | None] = mapped_column(String(100))
    hours_tk: Mapped[str | None] = mapped_column(String(100))
    photo: Mapped[str | None] = mapped_column(String(255))
    lat: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    lng: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
