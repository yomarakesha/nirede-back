from collections import defaultdict
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import Select, delete, distinct, exists, func, insert, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.common import PhotoOut
from app.enums import ModerationStatus, UserRole
from app.modules.categories.models import Category
from app.modules.categories.schemas import CategoryBrief
from app.modules.categories.service import ancestors_map, subtree_ids
from app.modules.malls.models import Mall
from app.modules.malls.schemas import MallRef
from app.modules.promotions.models import Promotion
from app.modules.reviews.models import ShopReview
from app.modules.shops.models import (
    Shop,
    ShopLocation,
    ShopPhoto,
    premium_clause,
    shop_categories,
)
from app.modules.shops.schemas import (
    BRIEF_CATEGORIES,
    LocationIn,
    LocationOut,
    MallMarker,
    MarkersOut,
    PromotionBadge,
    ShopAdminOut,
    ShopApplication,
    ShopBrief,
    ShopCreate,
    ShopDetail,
    ShopMarker,
    ShopUpdate,
)
from app.modules.users.models import User
from app.timeutil import utcnow


def _invalid(detail: str) -> HTTPException:
    return HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail)


def _visible(stmt: Select) -> Select:
    """Keep locations that are standalone or in an active mall."""
    return stmt.outerjoin(Mall, Mall.id == ShopLocation.mall_id).where(
        or_(ShopLocation.mall_id.is_(None), Mall.is_active)
    )


def located(
    *,
    mall_id: int | None = None,
    floor: int | None = None,
    standalone: bool = False,
    public: bool = True,
):
    """SQL boolean: the shop has a location matching the filters (a visible one if `public`).

    With `standalone`, only locations outside any mall count.
    """
    stmt = select(ShopLocation.id).where(ShopLocation.shop_id == Shop.id)
    if standalone:
        stmt = stmt.where(ShopLocation.mall_id.is_(None))
    if public:
        stmt = _visible(stmt)
    for column, value in (
        (ShopLocation.mall_id, mall_id),
        (ShopLocation.floor, floor),
    ):
        if value is not None:
            stmt = stmt.where(column == value)
    return exists(stmt)


def visible_shop_clause():
    """SQL boolean: the shop is shown in the app."""
    return Shop.is_active & (Shop.status == ModerationStatus.approved) & located()


def public_shops() -> Select:
    """Approved active shops with at least one visible location."""
    return select(Shop).where(visible_shop_clause())


async def filter_shops(
    session: AsyncSession, stmt: Select, *, category_ids: list[int] | None, q: str | None = None
) -> Select:
    """Shops of any of the categories (with their subcategories) and with `q` in the name."""
    if category_ids:
        ids = await subtree_ids(session, *category_ids)
        in_subtree = select(shop_categories.c.shop_id).where(shop_categories.c.category_id.in_(ids))
        stmt = stmt.where(Shop.id.in_(in_subtree))
    if q and (name := q.strip().lower()):
        stmt = stmt.where(func.lower(Shop.name).contains(name, autoescape=True))
    return stmt


async def get_shop_or_404(session: AsyncSession, shop_id: int, *, public: bool) -> Shop:
    stmt = (public_shops() if public else select(Shop)).where(Shop.id == shop_id)
    shop = await session.scalar(stmt)
    if shop is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "shop_not_found")
    return shop


async def _to_location(session: AsyncSession, data: LocationIn, position: int) -> ShopLocation:
    """Check and normalise a location; fields that do not apply are cleared."""
    loc = ShopLocation(**data.model_dump(), position=position)
    if loc.mall_id is not None:
        mall = await session.get(Mall, loc.mall_id)
        if mall is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "mall_not_found")
        loc.address = loc.lat = loc.lng = None
        if loc.floor is None:
            raise _invalid("floor_required")
        if not loc.number:
            raise _invalid("number_required")
    else:
        loc.floor = loc.number = None
        if not loc.address:
            raise _invalid("address_required")
        if loc.lat is None or loc.lng is None:
            raise _invalid("pin_required")
    return loc


async def _set_locations(session: AsyncSession, shop: Shop, locations: list[ShopLocation]) -> None:
    await session.execute(delete(ShopLocation).where(ShopLocation.shop_id == shop.id))
    for loc in locations:
        loc.shop_id = shop.id
    session.add_all(locations)


async def _set_categories(session: AsyncSession, shop: Shop, ids: list[int]) -> None:
    ids = list(dict.fromkeys(ids))
    if ids:
        found = set(await session.scalars(select(Category.id).where(Category.id.in_(ids))))
        if found != set(ids):
            raise _invalid("unknown_category")
    await session.execute(delete(shop_categories).where(shop_categories.c.shop_id == shop.id))
    if ids:
        await session.execute(
            insert(shop_categories), [{"shop_id": shop.id, "category_id": i} for i in ids]
        )


def _no_categories() -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, "shop_has_no_categories")


async def _set_main_category(session: AsyncSession, shop: Shop, main_id: int | None) -> None:
    """Call after the categories are set. `None` picks the root of the first category.

    The result is stored, so reordering the catalog does not move shops between groups.
    """
    cats = await _categories_by_shop(session, [shop.id])
    roots = [r.id for r in (await _active_roots(session, cats)).get(shop.id, [])]
    if main_id is None:
        main_id = roots[0] if roots else None
    elif main_id not in roots:
        raise _invalid("main_category_not_sold_by_shop")
    shop.main_category_id = main_id


async def promotion_categories(session: AsyncSession, shop_id: int) -> set[int]:
    """Where the shop's promotions may go: its own categories and every parent of them."""
    own = await session.scalars(
        select(shop_categories.c.category_id).where(shop_categories.c.shop_id == shop_id)
    )
    paths = await ancestors_map(session, list(own))
    return {c.id for path in paths.values() for c in path}


async def shown_main_category_id(session: AsyncSession, shop: Shop) -> int | None:
    """The main category the app shows for the shop; None when it has no
    category under an active root that is active itself."""
    cats = await _categories_by_shop(session, [shop.id])
    main = (await _main_categories(session, [shop], cats)).get(shop.id)
    return main.id if main else None


async def _repoint_promotions(session: AsyncSession, shop: Shop) -> None:
    """After a change of categories: promotions on a category the shop no longer sells move to
    its main category, the one the app's form uses."""
    main_id = await shown_main_category_id(session, shop)
    if main_id is None:
        return
    allowed = await promotion_categories(session, shop.id)
    await session.execute(
        update(Promotion)
        .where(Promotion.shop_id == shop.id, Promotion.category_id.not_in(allowed))
        .values(category_id=main_id)
        .execution_options(synchronize_session="fetch")
    )


async def _refresh_main_category(session: AsyncSession, shop: Shop) -> None:
    """After a change of categories: keep the main one while the shop still sells under it."""
    cats = await _categories_by_shop(session, [shop.id])
    roots = {r.id for r in (await _active_roots(session, cats)).get(shop.id, [])}
    if shop.main_category_id not in roots:
        await _set_main_category(session, shop, None)


async def _set_photos(session: AsyncSession, shop: Shop, paths: list[str]) -> None:
    await session.execute(delete(ShopPhoto).where(ShopPhoto.shop_id == shop.id))
    session.add_all(ShopPhoto(shop_id=shop.id, path=p, position=i) for i, p in enumerate(paths))


async def _check_shown_category(session: AsyncSession, shop: Shop, ids: list[int]) -> None:
    """A published shop keeps a category the app shows, an active one under an active root:
    its promotions sit on it. Unknown ids are left to `_set_categories`."""
    if shop.status != ModerationStatus.approved:
        return
    paths = await ancestors_map(session, ids)
    if not all(paths.values()):
        return
    # The same rule as `shown_main_category_id`, before anything is written.
    if not any(path[0].is_active and path[-1].is_active for path in paths.values()):
        raise _no_categories()


async def _apply(session: AsyncSession, shop: Shop, values: dict[str, Any]) -> None:
    category_ids = values.pop("category_ids", None)
    set_main = "main_category_id" in values
    main_category_id = values.pop("main_category_id", None)
    photos = values.pop("photos", None)
    items: list[LocationIn] | None = values.pop("locations", None)
    locations = None
    if items is not None:
        locations = [await _to_location(session, item, i) for i, item in enumerate(items)]
    if category_ids is not None:
        await _check_shown_category(session, shop, category_ids)
    for field, value in values.items():
        setattr(shop, field, value)
    session.add(shop)
    await session.flush()
    if category_ids is not None:
        await _set_categories(session, shop, category_ids)
    if set_main:
        await _set_main_category(session, shop, main_category_id)
    elif category_ids is not None:
        await _refresh_main_category(session, shop)
    if category_ids is not None:
        await _repoint_promotions(session, shop)
    if photos is not None:
        await _set_photos(session, shop, photos)
    if locations is not None:
        await _set_locations(session, shop, locations)


async def create_shop(session: AsyncSession, data: ShopCreate, *, commit: bool = True) -> Shop:
    shop = Shop(status=ModerationStatus.approved)
    await _apply(session, shop, {**data.model_dump(), "locations": data.locations})
    if commit:
        await session.commit()
    return shop


async def update_shop(
    session: AsyncSession, shop: Shop, data: ShopUpdate, *, commit: bool = True
) -> Shop:
    values = data.model_dump(exclude_unset=True)
    if "locations" in values:
        values["locations"] = data.locations
    await _apply(session, shop, values)
    if commit:
        await session.commit()
    return shop


async def submit_application(session: AsyncSession, user: User, data: ShopApplication) -> Shop:
    """A shop added from the app; it stays hidden until an admin approves it."""
    pending = await session.scalar(
        select(Shop.id).where(Shop.owner_id == user.id, Shop.status == ModerationStatus.pending)
    )
    if pending is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "application_pending")
    values = data.model_dump(exclude={"location"})
    values["locations"] = [data.location]
    shop = Shop(owner_id=user.id, status=ModerationStatus.pending, is_active=True)
    await _apply(session, shop, values)
    await session.commit()
    return shop


def _ensure_pending(shop: Shop) -> None:
    if shop.status != ModerationStatus.pending:
        raise HTTPException(status.HTTP_409_CONFLICT, "already_reviewed")


async def approve_shop(session: AsyncSession, shop: Shop, *, commit: bool = True) -> None:
    """Publish an application; its author becomes a seller.

    A shop without a category the app shows cannot be found or post promotions, so it is
    refused.
    """
    _ensure_pending(shop)
    if await shown_main_category_id(session, shop) is None:
        raise _no_categories()
    shop.status = ModerationStatus.approved
    shop.admin_comment = None
    shop.reviewed_at = utcnow()
    owner = await session.get(User, shop.owner_id) if shop.owner_id else None
    if owner is not None and owner.role == UserRole.user:
        owner.role = UserRole.seller
    if commit:
        await session.commit()


async def reject_shop(session: AsyncSession, shop: Shop, comment: str) -> None:
    _ensure_pending(shop)
    shop.status = ModerationStatus.rejected
    shop.admin_comment = comment
    shop.reviewed_at = utcnow()
    await session.commit()


async def _premium_ids(session: AsyncSession, shop_ids: list[int]) -> set[int]:
    if not shop_ids:
        return set()
    rows = await session.scalars(
        select(Shop.id).where(Shop.id.in_(shop_ids), premium_clause(utcnow()))
    )
    return set(rows)


async def _categories_by_shop(
    session: AsyncSession, shop_ids: list[int]
) -> dict[int, list[CategoryBrief]]:
    rows = await session.execute(
        select(shop_categories.c.shop_id, Category)
        .join(Category, Category.id == shop_categories.c.category_id)
        .where(shop_categories.c.shop_id.in_(shop_ids), Category.is_active)
        .order_by(Category.sort_order, Category.id)
    )
    result: dict[int, list[CategoryBrief]] = defaultdict(list)
    for shop_id, cat in rows:
        result[shop_id].append(CategoryBrief.model_validate(cat))
    return result


async def _active_roots(
    session: AsyncSession, cats: dict[int, list[CategoryBrief]]
) -> dict[int, list[Category]]:
    """Per shop: the active roots above its categories, in the order of the categories."""
    ids = {c.id for items in cats.values() for c in items}
    if not ids:
        return {}
    paths = await ancestors_map(session, list(ids))
    return {
        shop_id: [paths[c.id][0] for c in items if paths[c.id][0].is_active]
        for shop_id, items in cats.items()
    }


async def _main_categories(
    session: AsyncSession, shops: list[Shop], cats: dict[int, list[CategoryBrief]]
) -> dict[int, CategoryBrief]:
    """Per shop: its stored main category.

    When that one was hidden or moved in the catalog since, the first active root is shown.
    """
    all_roots = await _active_roots(session, cats)
    result = {}
    for shop in shops:
        roots = all_roots.get(shop.id)
        if roots:
            main = next((r for r in roots if r.id == shop.main_category_id), roots[0])
            result[shop.id] = CategoryBrief.model_validate(main)
    return result


async def _promotions_by_shop(
    session: AsyncSession, shop_ids: list[int]
) -> dict[int, PromotionBadge]:
    """The running promotion that ends first, per shop."""
    # Imported here: promotions depends on shops.
    from app.modules.promotions.models import Promotion, active_clause

    rows = await session.scalars(
        select(Promotion)
        .where(Promotion.shop_id.in_(shop_ids), active_clause(utcnow()))
        .order_by(Promotion.ends_at, Promotion.id)
    )
    result: dict[int, PromotionBadge] = {}
    for p in rows:
        result.setdefault(
            p.shop_id,
            PromotionBadge(id=p.id, kind=p.kind, discount_percent=p.discount_percent),
        )
    return result


async def _ratings_by_shop(
    session: AsyncSession, shop_ids: list[int]
) -> dict[int, tuple[float, int]]:
    """Average and number of approved reviews, per shop that has any."""
    rows = await session.execute(
        select(ShopReview.shop_id, func.avg(ShopReview.rating), func.count())
        .where(ShopReview.shop_id.in_(shop_ids), ShopReview.status == ModerationStatus.approved)
        .group_by(ShopReview.shop_id)
    )
    return {shop_id: (round(float(avg), 1), count) for shop_id, avg, count in rows}


async def _locations_by_shop(
    session: AsyncSession, shop_ids: list[int], *, public: bool
) -> dict[int, list[LocationOut]]:
    stmt = select(ShopLocation).where(ShopLocation.shop_id.in_(shop_ids))
    if public:
        stmt = _visible(stmt)
    locations = list(
        await session.scalars(stmt.order_by(ShopLocation.shop_id, ShopLocation.position))
    )
    mall_ids = {loc.mall_id for loc in locations if loc.mall_id}
    malls = {}
    if mall_ids:
        rows = await session.scalars(select(Mall).where(Mall.id.in_(mall_ids)))
        malls = {m.id: MallRef.model_validate(m) for m in rows}
    result: dict[int, list[LocationOut]] = defaultdict(list)
    for loc in locations:
        mall = malls.get(loc.mall_id) if loc.mall_id else None
        result[loc.shop_id].append(
            LocationOut(
                id=loc.id,
                mall=mall,
                floor=loc.floor,
                number=loc.number,
                address=loc.address,
                lat=mall.lat if mall else loc.lat,
                lng=mall.lng if mall else loc.lng,
            )
        )
    return result


def _brief_fields(shop: Shop, extra: dict, *, all_categories: bool) -> dict:
    categories = extra["cats"].get(shop.id, [])
    rating, reviews_count = extra["ratings"].get(shop.id, (None, 0))
    return {
        "id": shop.id,
        "name": shop.name,
        "logo": shop.logo,
        "locations": extra["locations"].get(shop.id, []),
        "is_premium": shop.id in extra["premium"],
        "categories": categories if all_categories else categories[:BRIEF_CATEGORIES],
        "main_category": extra["main"].get(shop.id),
        "promotion": extra["promotions"].get(shop.id),
        "rating": rating,
        "reviews_count": reviews_count,
    }


async def _extra(session: AsyncSession, shops: list[Shop], *, public: bool) -> dict:
    ids = [s.id for s in shops]
    cats = await _categories_by_shop(session, ids)
    return {
        "premium": await _premium_ids(session, ids),
        "cats": cats,
        "main": await _main_categories(session, shops, cats),
        "promotions": await _promotions_by_shop(session, ids),
        "ratings": await _ratings_by_shop(session, ids),
        "locations": await _locations_by_shop(session, ids, public=public),
    }


async def load_briefs(
    session: AsyncSession, shops: list[Shop], *, public: bool = True
) -> list[ShopBrief]:
    """With `public`, only visible locations are listed."""
    extra = await _extra(session, shops, public=public)
    return [ShopBrief(**_brief_fields(s, extra, all_categories=False)) for s in shops]


async def load_briefs_by_ids(
    session: AsyncSession, shop_ids: set[int], *, public: bool = True
) -> dict[int, ShopBrief]:
    """Briefs keyed by shop id, whatever the shops' status."""
    shops = list(await session.scalars(select(Shop).where(Shop.id.in_(shop_ids))))
    return {b.id: b for b in await load_briefs(session, shops, public=public)}


def only_mall(brief: ShopBrief, mall_id: int | None) -> ShopBrief:
    """The brief with only its locations in the mall (`None`: standalone addresses)."""
    kept = [loc for loc in brief.locations if (loc.mall.id if loc.mall else None) == mall_id]
    return brief.model_copy(update={"locations": kept})


async def load_detail(session: AsyncSession, shop: Shop, *, admin: bool = False) -> ShopDetail:
    extra = await _extra(session, [shop], public=not admin)
    photos = await session.scalars(
        select(ShopPhoto.path).where(ShopPhoto.shop_id == shop.id).order_by(ShopPhoto.position)
    )
    fields = {
        **_brief_fields(shop, extra, all_categories=True),
        "description": shop.description,
        "additional_info": shop.additional_info,
        "phones": list(shop.phones or []),
        "instagram": shop.instagram,
        "tiktok": shop.tiktok,
        "telegram": shop.telegram,
        "imo": shop.imo,
        "photos": [PhotoOut(path=p) for p in photos],
    }
    if admin:
        return ShopAdminOut(
            **fields,
            is_active=shop.is_active,
            owner_id=shop.owner_id,
            status=shop.status,
            admin_comment=shop.admin_comment,
            reviewed_at=shop.reviewed_at,
        )
    return ShopDetail(**fields)


def order_premium_first(stmt: Select) -> Select:
    return stmt.order_by(premium_clause(utcnow()).desc(), Shop.name, Shop.id)


async def load_markers(session: AsyncSession, shops: Select) -> MarkersOut:
    """Pins of all `shops` (a select of Shop): malls once each, standalone addresses one by one."""
    ids = shops.with_only_columns(Shop.id)
    malls = await session.execute(
        select(Mall, func.count(distinct(ShopLocation.shop_id)))
        .join(ShopLocation, ShopLocation.mall_id == Mall.id)
        .where(ShopLocation.shop_id.in_(ids), Mall.is_active)
        .where(Mall.lat.is_not(None), Mall.lng.is_not(None))
        .group_by(Mall.id)
        .order_by(Mall.sort_order, Mall.id)
    )
    rows = (
        await session.execute(
            select(ShopLocation, Shop)
            .join(Shop, Shop.id == ShopLocation.shop_id)
            .where(Shop.id.in_(ids), ShopLocation.mall_id.is_(None))
            .where(ShopLocation.lat.is_not(None), ShopLocation.lng.is_not(None))
            .order_by(ShopLocation.id)
        )
    ).all()
    standalone = list({shop.id: shop for _, shop in rows}.values())
    shop_ids = [s.id for s in standalone]
    premium = await _premium_ids(session, shop_ids)
    main = await _main_categories(session, standalone, await _categories_by_shop(session, shop_ids))
    return MarkersOut(
        malls=[
            MallMarker(
                id=m.id,
                name_ru=m.name_ru,
                name_tk=m.name_tk,
                lat=m.lat,
                lng=m.lng,
                shop_count=count,
            )
            for m, count in malls
        ],
        shops=[
            ShopMarker(
                location_id=loc.id,
                shop_id=shop.id,
                name=shop.name,
                lat=loc.lat,
                lng=loc.lng,
                is_premium=shop.id in premium,
                main_category_id=main[shop.id].id if shop.id in main else None,
            )
            for loc, shop in rows
        ],
    )
