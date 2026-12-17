from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy import func, select

from app.crud import paginate
from app.deps import OptionalUser, SessionDep
from app.modules.categories.service import subtree_ids
from app.modules.malls.service import get_mall_or_404
from app.modules.shops import service
from app.modules.shops.models import Shop, shop_categories
from app.modules.shops.schemas import MallShopsOut, ShopBrief, ShopDetail
from app.modules.users.favorites import is_favorite
from app.pagination import Page, PageDep

router = APIRouter(tags=["shops"])


def _in_category_subtree(ids: list[int]):
    return Shop.id.in_(
        select(shop_categories.c.shop_id).where(shop_categories.c.category_id.in_(ids))
    )


@router.get("/shops")
async def list_shops(
    session: SessionDep,
    page: PageDep,
    category_id: int | None = None,
    mall_id: int | None = None,
    q: Annotated[str | None, Query(max_length=100)] = None,
) -> Page[ShopBrief]:
    """All shops, in malls and standalone; premium shops come first, then by name.

    `category_id` covers its subcategories, `q` is a part of the name. With `mall_id`, only the
    shop's places in that mall are listed.
    """
    stmt = service.public_shops()
    if mall_id is not None:
        stmt = stmt.where(service.located(mall_id=mall_id))
    if category_id is not None:
        stmt = stmt.where(_in_category_subtree(await subtree_ids(session, category_id)))
    if q and (name := q.strip().lower()):
        stmt = stmt.where(func.lower(Shop.name).contains(name, autoescape=True))
    shops, total = await paginate(session, service.order_premium_first(stmt), page)
    briefs = await service.load_briefs(session, shops)
    if mall_id is not None:
        briefs = [service.only_mall(b, mall_id) for b in briefs]
    return Page(items=briefs, total=total)


# Declared before /shops/{shop_id}, which would otherwise catch "standalone" and answer 422.
@router.get("/shops/standalone")
async def standalone_shops(
    session: SessionDep, page: PageDep, category_id: int | None = None
) -> Page[ShopBrief]:
    """Shops outside malls: in a house or their own building.

    Each shop is listed with its standalone addresses only; premium shops come first.
    """
    stmt = service.public_shops().where(service.located(standalone=True))
    if category_id is not None:
        stmt = stmt.where(_in_category_subtree(await subtree_ids(session, category_id)))
    shops, total = await paginate(session, service.order_premium_first(stmt), page)
    briefs = await service.load_briefs(session, shops)
    return Page(items=[service.only_mall(b, None) for b in briefs], total=total)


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
    category_id: int | None = None,
) -> MallShopsOut:
    await get_mall_or_404(session, mall_id, public=True)
    stmt = service.public_shops().where(service.located(mall_id=mall_id, floor=floor))
    if category_id is not None:
        stmt = stmt.where(_in_category_subtree(await subtree_ids(session, category_id)))
    total = await session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    shops = list(await session.scalars(service.order_premium_first(stmt)))
    briefs = await service.load_briefs(session, shops)
    return MallShopsOut(total=total, items=[service.only_mall(b, mall_id) for b in briefs])
