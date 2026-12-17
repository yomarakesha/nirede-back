from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, TimestampMixin


class SearchHistory(TimestampMixin, Base):
    """What a signed-in user searched for. A guest's history stays on the phone."""

    __tablename__ = "search_history"
    __table_args__ = (UniqueConstraint("user_id", "query", name="uq_search_history_user_query"),)

    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"))
    # Normalised like the search itself: lower case, single spaces.
    query: Mapped[str] = mapped_column(String(100))
    searched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
