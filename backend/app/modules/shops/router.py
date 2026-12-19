from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy import func, select

from app.crud import paginate
from app.deps import OptionalUser, SessionDep
from app.modules.malls.service import get_mall_or_404
from app.modules.shops import service
from app.modules.shops.schemas import MallShopsOut, MarkersOut, ShopBrief, ShopDetail
from app.modules.users.favorites import is_favorite
from app.pagination import Page, PageDep

router = APIRouter(tags=["shops"])


# Repeatable: `?category_id=1&category_id=2` finds the shops of either category.
CategoryIds = Annotated[list[int] | None, Query()]
NameQuery = Annotated[str | None, Query(max_length=100)]


@router.get("/shops")
async def list_shops(
    session: SessionDep,
    page: PageDep,
    category_id: CategoryIds = None,
    mall_id: int | None = None,
    q: NameQuery = None,
) -> Page[ShopBrief]:
    """All shops, in malls and standalone; premium shops come first, then by name.

    `category_id` covers its subcategories and may be repeated; `q` is a part of the
    name. With `mall_id`, only the shop's places in that mall are listed.
    """
    stmt = service.public_shops()
    if mall_id is not None:
        stmt = stmt.where(service.located(mall_id=mall_id))
    stmt = await service.filter_shops(session, stmt, category_ids=category_id, q=q)
    shops, total = await paginate(session, service.order_premium_first(stmt), page)
    briefs = await service.load_briefs(session, shops)
    if mall_id is not None:
        briefs = [service.only_mall(b, mall_id) for b in briefs]
    return Page(items=briefs, total=total)


# Declared before /shops/{shop_id}, which would otherwise catch "standalone" and
# "markers" and answer 422.
@router.get("/shops/standalone")
async def standalone_shops(
    session: SessionDep,
    page: PageDep,
    category_id: CategoryIds = None,
    q: NameQuery = None,
) -> Page[ShopBrief]:
    """Shops outside malls: in a house or their own building.

    Each shop is listed with its standalone addresses only; premium shops come first.
    """
    stmt = service.public_shops().where(service.located(standalone=True))
    stmt = await service.filter_shops(session, stmt, category_ids=category_id, q=q)
    shops, total = await paginate(session, service.order_premium_first(stmt), page)
    briefs = await service.load_briefs(session, shops)
    return Page(items=[service.only_mall(b, None) for b in briefs], total=total)


@router.get("/shops/markers")
async def shop_markers(
    session: SessionDep, category_id: CategoryIds = None, q: NameQuery = None
) -> MarkersOut:
    """All pins of the map in one answer, with the filters of `GET /shops`.

    Shops in a mall stand under the mall's pin; `shops` are the standalone addresses.
    """
    stmt = await service.filter_shops(
        session, service.public_shops(), category_ids=category_id, q=q
    )
    return await service.load_markers(session, stmt)


@router.get("/shops/{shop_id}")
async def get_shop(shop_id: int, session: SessionDep, user: OptionalUser) -> ShopDetail:
    shop = await service.get_shop_or_404(session, shop_id, public=True)
    detail = await service.load_detail(session, shop)
    return detail.model_copy(update={"is_saved": await is_favorite(session, user, shop_id)})


@router.get("/malls/{mall_id}/shops")
async def mall_shops(
    mall_id: int,
    session: SessionDep,
    floor: int | None = None,
    category_id: CategoryIds = None,
) -> MallShopsOut:
    await get_mall_or_404(session, mall_id, public=True)
    stmt = service.public_shops().where(service.located(mall_id=mall_id, floor=floor))
    stmt = await service.filter_shops(session, stmt, category_ids=category_id)
    total = await session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    shops = list(await session.scalars(service.order_premium_first(stmt)))
    briefs = await service.load_briefs(session, shops)
    return MallShopsOut(total=total, items=[service.only_mall(b, mall_id) for b in briefs])
