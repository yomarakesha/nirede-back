from sqlalchemy import BigInteger, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, TimestampMixin


class ShopVideo(TimestampMixin, Base):
    """A short vertical video in the "Видео" feed; public as soon as the owner posts it.

    Separate from the shop gallery (`shop_photos`), which may hold videos too.
    """

    __tablename__ = "shop_videos"
    # The feed: newest first.
    __table_args__ = (Index("ix_shop_videos_created_at_id", "created_at", "id"),)

    shop_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("shops.id", ondelete="CASCADE"), index=True
    )
    path: Mapped[str] = mapped_column(String(255))
    # The first frame, shown in "Мои видео" and while the video loads.
    cover: Mapped[str] = mapped_column(String(255))
    duration_seconds: Mapped[int] = mapped_column(Integer)
