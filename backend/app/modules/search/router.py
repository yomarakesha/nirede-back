from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.deps import CurrentUser, SessionDep
from app.modules.search import history, service
from app.modules.search.schemas import (
    PopularQuery,
    SearchHistoryIn,
    SearchHistoryOut,
    SearchOut,
    SuggestOut,
)

router = APIRouter(prefix="/search", tags=["search"])
me_router = APIRouter(prefix="/me/search-history", tags=["me"])


def _query(q: str) -> str:
    q = service.normalize_query(q)
    if len(q) < 2:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "query_too_short")
    return q


@router.get("/suggest")
async def suggest(
    session: SessionDep, q: Annotated[str | None, Query(max_length=100)] = None
) -> SuggestOut:
    """Without `q` (the search field is still empty) the lists are empty."""
    return await service.suggest(session, _query(q) if q is not None else None)


@router.get("/popular")
async def popular(
    session: SessionDep, limit: Annotated[int, Query(ge=1, le=20)] = 10
) -> list[PopularQuery]:
    """ "Часто ищут": most searched first. Empty until enough users have searched."""
    return [PopularQuery(query=q) for q in await history.popular_queries(session, limit)]


@router.get("")
async def search(
    session: SessionDep,
    category_id: int | None = None,
    q: Annotated[str | None, Query(max_length=100)] = None,
    mall_id: int | None = None,
) -> SearchOut:
    if (category_id is None) == (q is None):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "category_id_or_q_required")
    return await service.search(
        session,
        category_id=category_id,
        q=_query(q) if q is not None else None,
        mall_id=mall_id,
    )


async def _history(session: SessionDep, user: CurrentUser) -> list[SearchHistoryOut]:
    rows = await history.list_history(session, user)
    return [SearchHistoryOut.model_validate(r) for r in rows]


@me_router.get("")
async def get_history(user: CurrentUser, session: SessionDep) -> list[SearchHistoryOut]:
    """The last 20 queries, newest first. A guest's history is kept by the app itself."""
    return await _history(session, user)


@me_router.post("")
async def add_to_history(
    body: SearchHistoryIn, user: CurrentUser, session: SessionDep
) -> list[SearchHistoryOut]:
    """Add a query after a search; a repeated one moves to the top."""
    await history.add_queries(session, user, [_query(q) for q in body.queries])
    return await _history(session, user)


@me_router.post("/import")
async def import_history(
    body: SearchHistoryIn, user: CurrentUser, session: SessionDep
) -> list[SearchHistoryOut]:
    """Once after sign-in: the guest's list from the phone goes below the saved queries."""
    await history.import_queries(session, user, [_query(q) for q in body.queries])
    return await _history(session, user)


@me_router.delete("", status_code=status.HTTP_204_NO_CONTENT)
async def clear_history(user: CurrentUser, session: SessionDep) -> None:
    await history.clear(session, user)


@me_router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_from_history(item_id: int, user: CurrentUser, session: SessionDep) -> None:
    await history.clear(session, user, item_id)
