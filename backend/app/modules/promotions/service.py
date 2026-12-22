from fastapi import HTTPException, status
from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from app import promo_text
from app.crud import get_or_404, rows_by_id
from app.enums import Language, ModerationStatus, PromotionKind
from app.modules.categories.schemas import CategoryBrief
from app.modules.categories.service import ancestors_map, subtree_ids
from app.modules.promotions.models import Promotion, active_clause, discount_error
from app.modules.promotions.schemas import (
    PromotionFields,
    PromotionOut,
    PromotionsFeed,
    PromotionUpdate,
)
from app.modules.shops.models import Shop, premium_clause, shop_categories
from app.modules.shops.service import (
    get_shop_or_404,
    load_briefs,
    located,
    promotion_categories,
    public_shops,
    shown_main_category_id,
)
from app.modules.users.models import User
from app.timeutil import utcnow

NOT_FOUND = "promotion_not_found"


def not_found() -> HTTPException:
    return HTTPException(status.HTTP_404_NOT_FOUND, NOT_FOUND)


async def get_promotion_or_404(
    session: AsyncSession, promo_id: int, *, lock: bool = False
) -> Promotion:
    return await get_or_404(session, Promotion, promo_id, NOT_FOUND, lock=lock)


def is_active(promo: Promotion) -> bool:
    now = utcnow()
    return promo.status == ModerationStatus.approved and promo.starts_at <= now < promo.ends_at


async def _check_category(session: AsyncSession, shop_id: int, category_id: int) -> None:
    """The category must be one of the shop's own categories or a parent of one."""
    if category_id not in await promotion_categories(session, shop_id):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "category_not_sold_by_shop")


async def create_promotion(
    session: AsyncSession,
    shop: Shop,
    data: PromotionFields,
    author: User,
    *,
    approved: bool,
) -> Promotion:
    category_id = data.category_id or await shown_main_category_id(session, shop)
    if category_id is None:
        # The shop has no categories, or the catalog hides all of them.
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "category_required")
    await _check_category(session, shop.id, category_id)
    promo = Promotion(
        **data.model_dump(exclude={"shop_id", "category_id"}),
        shop_id=shop.id,
        category_id=category_id,
        created_by=author.id,
        status=ModerationStatus.approved if approved else ModerationStatus.pending,
    )
    session.add(promo)
    await session.commit()
    return promo


async def update_promotion(
    session: AsyncSession, promo: Promotion, data: PromotionUpdate, *, commit: bool = True
) -> Promotion:
    values = data.model_dump(exclude_unset=True)
    if values.get("kind") == PromotionKind.promo:
        values.setdefault("discount_percent", None)
    # Check the merged result before touching the row.
    merged = {
        f: values.get(f, getattr(promo, f))
        for f in ("kind", "discount_percent", "starts_at", "ends_at")
    }
    if merged["ends_at"] <= merged["starts_at"]:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "ends_before_starts")
    if error := discount_error(merged["kind"], merged["discount_percent"]):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, error)
    if "category_id" in values:
        await _check_category(session, promo.shop_id, values["category_id"])
    for field, value in values.items():
        setattr(promo, field, value)
    if commit:
        await session.commit()
    return promo


async def resubmit_promotion(
    session: AsyncSession, promo: Promotion, data: PromotionUpdate
) -> Promotion:
    """The owner's edit: a changed promotion waits for review again, as a new one does.

    `announced_at` stays, so followers are not notified a second time.
    """
    await update_promotion(session, promo, data, commit=False)
    if session.is_modified(promo):
        promo.status = ModerationStatus.pending
        promo.admin_comment = None
    await session.commit()
    return promo


async def set_status(
    session: AsyncSession,
    promo: Promotion,
    new_status: ModerationStatus,
    comment: str | None = None,
) -> bool:
    """Review a pending promotion. Returns True when it became publicly active by this call."""
    if promo.status != ModerationStatus.pending:
        raise HTTPException(status.HTTP_409_CONFLICT, "already_reviewed")
    promo.status = new_status
    promo.admin_comment = comment
    await session.commit()
    return is_active(promo)


def texts(promo: Promotion, category_name: dict[Language, str]) -> dict[str, str]:
    """`badge_ru`, `badge_tk`, `title_ru`, `title_tk` for PromotionOut."""
    result = {}
    for lang in Language:
        result[f"badge_{lang}"] = promo_text.badge(promo, lang)
        result[f"title_{lang}"] = promo_text.label(promo, category_name[lang], lang)
    return result


async def to_out(session: AsyncSession, promos: list[Promotion]) -> list[PromotionOut]:
    shops = await rows_by_id(session, Shop, {p.shop_id for p in promos})
    briefs = {b.id: b for b in await load_briefs(session, list(shops.values()))}
    paths = await ancestors_map(session, list({p.category_id for p in promos}))
    out = []
    for p in promos:
        path = paths[p.category_id]
        cat = path[-1]
        out.append(
            PromotionOut(
                id=p.id,
                kind=p.kind,
                discount_percent=p.discount_percent,
                category=CategoryBrief.model_validate(cat),
                root_category=CategoryBrief.model_validate(path[0]),
                title=p.title,
                description=p.description,
                starts_at=p.starts_at,
                ends_at=p.ends_at,
                status=p.status,
                admin_comment=p.admin_comment,
                shop=briefs[p.shop_id],
                **texts(p, {Language.ru: cat.name_ru, Language.tk: cat.name_tk}),
            )
        )
    return out


async def _public(session: AsyncSession, mall_id: int | None, category_id: int | None) -> Select:
    visible = public_shops().with_only_columns(Shop.id)
    if mall_id is not None:
        visible = visible.where(located(mall_id=mall_id))
    stmt = select(Promotion).where(active_clause(utcnow()), Promotion.shop_id.in_(visible))
    if category_id is not None:
        subtree = await subtree_ids(session, category_id)
        path = (await ancestors_map(session, [category_id]))[category_id]
        # "−30% on Одежда" also shows under "Пальто", but only for shops that sell coats.
        sells_here = Promotion.shop_id.in_(
            select(shop_categories.c.shop_id).where(shop_categories.c.category_id.in_(subtree))
        )
        stmt = stmt.where(
            Promotion.category_id.in_(subtree)
            | (Promotion.category_id.in_([c.id for c in path[:-1]]) & sells_here)
        )
    return stmt


async def feed(
    session: AsyncSession, mall_id: int | None, category_id: int | None
) -> PromotionsFeed:
    stmt = await _public(session, mall_id, category_id)
    featured = await session.scalar(
        stmt.join(Shop, Shop.id == Promotion.shop_id)
        .where(premium_clause(utcnow()))
        .order_by(Promotion.starts_at.desc(), Promotion.id.desc())
        .limit(1)
    )
    if featured is not None:
        stmt = stmt.where(Promotion.id != featured.id)
    items = list(await session.scalars(stmt.order_by(Promotion.ends_at, Promotion.id)))
    out = await to_out(session, ([featured] if featured else []) + items)
    return PromotionsFeed(featured=out[0] if featured else None, items=out[1:] if featured else out)


async def get_public(session: AsyncSession, promo_id: int) -> PromotionOut:
    """The promotion card ("Подробнее об акции")."""
    stmt = await _public(session, None, None)
    promo = await session.scalar(stmt.where(Promotion.id == promo_id))
    if promo is None:
        raise not_found()
    return (await to_out(session, [promo]))[0]


async def shop_for_promotion(session: AsyncSession, shop_id: int) -> Shop:
    return await get_shop_or_404(session, shop_id, public=False)
