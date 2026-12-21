"""Search history of a signed-in user: the last HISTORY_LIMIT different queries."""

from datetime import datetime, timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.modules.search.models import QUERY_MAX, SearchHistory
from app.modules.search.schemas import HISTORY_LIMIT
from app.modules.users.models import User
from app.timeutil import utcnow

_NEWEST_FIRST = (SearchHistory.searched_at.desc(), SearchHistory.id.desc())


async def list_history(session: AsyncSession, user: User) -> list[SearchHistory]:
    stmt = (
        select(SearchHistory)
        .where(SearchHistory.user_id == user.id)
        .order_by(*_NEWEST_FIRST)
        .limit(HISTORY_LIMIT)
    )
    return list(await session.scalars(stmt, execution_options={"populate_existing": True}))


def _rows(
    user: User, queries: list[str], newest: datetime, *, imported: bool = False
) -> list[dict]:
    """Rows for `queries` (newest first), a microsecond apart to keep their order."""
    # Lower-casing can lengthen a string ("İ"), so cut to the column size, then drop repeats:
    # ON CONFLICT cannot touch one row twice.
    unique = dict.fromkeys(q[:QUERY_MAX] for q in queries)
    return [
        {
            "user_id": user.id,
            "query": q,
            "searched_at": newest - timedelta(microseconds=i),
            "imported": imported,
        }
        for i, q in enumerate(unique)
    ]


async def _trim(session: AsyncSession, user: User) -> None:
    keep = (
        select(SearchHistory.id)
        .where(SearchHistory.user_id == user.id)
        .order_by(*_NEWEST_FIRST)
        .limit(HISTORY_LIMIT)
    )
    await session.execute(
        delete(SearchHistory)
        .where(SearchHistory.user_id == user.id, SearchHistory.id.not_in(keep))
        .execution_options(synchronize_session=False)
    )


async def add_queries(session: AsyncSession, user: User, queries: list[str]) -> None:
    """Put `queries` (newest first) on top; the oldest entries over the limit are dropped."""
    stmt = insert(SearchHistory).values(_rows(user, queries, utcnow()))
    await session.execute(
        stmt.on_conflict_do_update(
            index_elements=["user_id", "query"],
            # An upsert bypasses the ORM's onupdate.
            set_={
                "searched_at": stmt.excluded.searched_at,
                "imported": False,
                "updated_at": func.now(),
            },
        )
    )
    await _trim(session, user)
    await session.commit()


async def import_queries(session: AsyncSession, user: User, queries: list[str]) -> None:
    """Add a guest's queries below the saved ones, so they never push those out."""
    oldest = await session.scalar(
        select(func.min(SearchHistory.searched_at)).where(SearchHistory.user_id == user.id)
    )
    newest = oldest - timedelta(microseconds=1) if oldest else utcnow()
    await session.execute(
        insert(SearchHistory)
        .values(_rows(user, queries, newest, imported=True))
        .on_conflict_do_nothing()
    )
    await _trim(session, user)
    await session.commit()


async def clear(session: AsyncSession, user: User, item_id: int | None = None) -> None:
    """Delete one entry, or the whole history without `item_id`."""
    stmt = delete(SearchHistory).where(SearchHistory.user_id == user.id)
    if item_id is not None:
        stmt = stmt.where(SearchHistory.id == item_id)
    await session.execute(stmt)
    await session.commit()


async def popular_queries(session: AsyncSession, limit: int) -> list[str]:
    """What most signed-in users searched for lately.

    A query of one or two people stays out: it may be private, and nobody else would need it.
    """
    settings = get_settings()
    # A query is stored once per user, so rows are users.
    users = func.count()
    stmt = (
        select(SearchHistory.query)
        .where(
            SearchHistory.searched_at > utcnow() - timedelta(days=settings.popular_days),
            SearchHistory.imported.is_(False),
        )
        .group_by(SearchHistory.query)
        .having(users >= settings.popular_min_users)
        .order_by(users.desc(), SearchHistory.query)
        .limit(limit)
    )
    return list(await session.scalars(stmt))
