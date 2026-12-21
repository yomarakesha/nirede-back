from datetime import datetime

from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, TimestampMixin

QUERY_MAX = 100


class SearchHistory(TimestampMixin, Base):
    """What a signed-in user searched for. A guest's history stays on the phone."""

    __tablename__ = "search_history"
    __table_args__ = (UniqueConstraint("user_id", "query", name="uq_search_history_user_query"),)

    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"))
    # Normalised like the search itself: lower case, single spaces.
    query: Mapped[str] = mapped_column(String(QUERY_MAX))
    searched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    # Brought from the phone after sign-in: when it was searched is unknown, so it does not
    # count in "Часто ищут" until the user searches it again.
    imported: Mapped[bool] = mapped_column(Boolean, default=False)
