from decimal import Decimal
from enum import StrEnum

from sqlalchemy import Boolean, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, TimestampMixin, str_enum


class MallKind(StrEnum):
    """How shops inside are addressed: see PLACE_FIELD."""

    mall = "mall"
    bazaar = "bazaar"
    jygyldyk = "jygyldyk"  # Толкучка: a flea market split into sectors


# ShopLocation field that, together with `number`, addresses a shop in each kind of place:
# mall: floor 2, shop 214; bazaar: row 14, place 32; jygyldyk: sector B, place 12.
PLACE_FIELD: dict[MallKind, str] = {
    MallKind.mall: "floor",
    MallKind.bazaar: "row",
    MallKind.jygyldyk: "sector",
}


class Mall(TimestampMixin, Base):
    """A place with many shops: a shopping mall, a bazaar or a jygyldyk (толкучка)."""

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
