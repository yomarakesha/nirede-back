"""Search history of a signed-in user: the last HISTORY_LIMIT different queries."""

from datetime import timedelta

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.search.models import SearchHistory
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


async def add_queries(session: AsyncSession, user: User, queries: list[str]) -> None:
    """`queries` are newest first; a repeated query moves to the top. Older ones are dropped."""
    now = utcnow()
    # ON CONFLICT cannot touch one row twice, so repeats are removed first.
    rows = [
        # A microsecond apart keeps the order of an imported list.
        {"user_id": user.id, "query": q, "searched_at": now - timedelta(microseconds=i)}
        for i, q in enumerate(dict.fromkeys(queries))
    ]
    stmt = insert(SearchHistory).values(rows)
    await session.execute(
        stmt.on_conflict_do_update(
            index_elements=["user_id", "query"], set_={"searched_at": stmt.excluded.searched_at}
        )
    )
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
    await session.commit()


async def clear(session: AsyncSession, user: User, item_id: int | None = None) -> None:
    """Delete one entry, or the whole history without `item_id`."""
    stmt = delete(SearchHistory).where(SearchHistory.user_id == user.id)
    if item_id is not None:
        stmt = stmt.where(SearchHistory.id == item_id)
    await session.execute(stmt)
    await session.commit()
