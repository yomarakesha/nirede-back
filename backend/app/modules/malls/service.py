from fastapi import HTTPException, status
from sqlalchemy import Select, distinct, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud import apply_update
from app.modules.categories.schemas import CategoryBrief
from app.modules.categories.service import ancestors_map
from app.modules.malls.models import PLACE_FIELD, Mall
from app.modules.malls.schemas import MallDetail, MallListItem, MallUpdate
from app.modules.shops.models import Shop, ShopLocation, shop_categories
from app.modules.shops.service import visible_shop_clause


def public_malls() -> Select:
    return select(Mall).where(Mall.is_active)


async def get_mall_or_404(session: AsyncSession, mall_id: int, *, public: bool = False) -> Mall:
    stmt = (public_malls() if public else select(Mall)).where(Mall.id == mall_id)
    mall = await session.scalar(stmt)
    if mall is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "mall_not_found")
    return mall


def _public_shop_ids() -> Select:
    return select(Shop.id).where(visible_shop_clause())


async def check_shops_fit_kind(session: AsyncSession, mall: Mall) -> None:
    """Refuse a kind change that would leave shop places in the mall invalid."""
    # Same rules as shops.service._to_location.
    needed = PLACE_FIELD[mall.kind]
    column = getattr(ShopLocation, needed)
    broken = column.is_(None)
    if needed != "floor":
        broken = broken | (column == "")
    for other in PLACE_FIELD.values():
        if other != needed:
            broken = broken | getattr(ShopLocation, other).is_not(None)
    found = await session.scalar(
        select(ShopLocation.id).where(ShopLocation.mall_id == mall.id, broken).limit(1)
    )
    if found is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "mall_has_shops_of_other_kind")


async def update_mall(session: AsyncSession, mall: Mall, data: MallUpdate) -> Mall:
    apply_update(mall, data)
    await check_shops_fit_kind(session, mall)
    await session.commit()
    return mall


async def shop_counts(session: AsyncSession, mall_ids: list[int]) -> dict[int, int]:
    """Visible shops per mall."""
    if not mall_ids:
        return {}
    rows = await session.execute(
        select(ShopLocation.mall_id, func.count(distinct(ShopLocation.shop_id)))
        .where(ShopLocation.mall_id.in_(mall_ids), ShopLocation.shop_id.in_(_public_shop_ids()))
        .group_by(ShopLocation.mall_id)
    )
    return dict(rows.all())


async def to_list_items(session: AsyncSession, malls: list[Mall]) -> list[MallListItem]:
    counts = await shop_counts(session, [m.id for m in malls])
    return [
        MallListItem.model_validate(m).model_copy(update={"shop_count": counts.get(m.id, 0)})
        for m in malls
    ]


async def _root_categories(session: AsyncSession, mall_id: int) -> list[CategoryBrief]:
    in_mall = select(ShopLocation.shop_id).where(
        ShopLocation.mall_id == mall_id, ShopLocation.shop_id.in_(_public_shop_ids())
    )
    category_ids = list(
        await session.scalars(
            select(shop_categories.c.category_id)
            .where(shop_categories.c.shop_id.in_(in_mall))
            .distinct()
        )
    )
    roots = {}
    for path in (await ancestors_map(session, category_ids)).values():
        if path and all(c.is_active for c in path):
            roots[path[0].id] = path[0]
    ordered = sorted(roots.values(), key=lambda c: (c.sort_order, c.id))
    return [CategoryBrief.model_validate(c) for c in ordered]


async def to_detail(session: AsyncSession, mall_id: int, *, public: bool = True) -> MallDetail:
    mall = await get_mall_or_404(session, mall_id, public=public)
    item = (await to_list_items(session, [mall]))[0]
    return MallDetail(
        **item.model_dump(exclude={"photo_url"}),
        root_categories=await _root_categories(session, mall_id),
    )
