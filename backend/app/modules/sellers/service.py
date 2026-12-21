from datetime import timedelta

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.enums import ModerationStatus
from app.modules.promotions import service as promotions
from app.modules.promotions.models import Promotion
from app.modules.sellers.schemas import MyShopOut
from app.modules.shops.models import Shop, Subscription, subscription_running
from app.modules.shops.schemas import SubscriptionIn
from app.modules.shops.service import load_briefs
from app.modules.users.models import User
from app.timeutil import utcnow


async def create_subscription(
    session: AsyncSession, shop: Shop, data: SubscriptionIn, admin: User, *, commit: bool = True
) -> Subscription:
    now = utcnow()
    latest_end = await session.scalar(
        select(func.max(Subscription.ends_at)).where(Subscription.shop_id == shop.id)
    )
    starts = max(now, latest_end) if latest_end else now
    subscription = Subscription(
        shop_id=shop.id,
        starts_at=starts,
        ends_at=starts + timedelta(days=data.days),
        amount=data.amount,
        activated_by=admin.id,
        note=data.note,
    )
    session.add(subscription)
    if commit:
        await session.commit()
    return subscription


async def has_active_subscription(session: AsyncSession, shop_id: int) -> bool:
    found = await session.scalar(
        select(Subscription.id).where(
            Subscription.shop_id == shop_id, subscription_running(utcnow())
        )
    )
    return found is not None


async def owned_approved_shop(session: AsyncSession, user: User, shop_id: int) -> Shop:
    """The owner edits an approved shop from the app; no subscription needed."""
    shop = await session.get(Shop, shop_id)
    if shop is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "shop_not_found")
    if shop.owner_id != user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "not_owner")
    if shop.status != ModerationStatus.approved:
        raise HTTPException(status.HTTP_409_CONFLICT, "shop_not_approved")
    return shop


async def shop_for_paid_promotion(session: AsyncSession, user: User, shop_id: int) -> Shop:
    """Adding and changing promotions is a paid feature: it needs a running subscription."""
    shop = await owned_approved_shop(session, user, shop_id)
    if not await has_active_subscription(session, shop_id):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "subscription_required")
    return shop


async def owned_promotion(
    session: AsyncSession, user: User, promo_id: int, *, lock: bool = False
) -> Promotion:
    promo = await promotions.get_promotion_or_404(session, promo_id, lock=lock)
    shop = await session.get(Shop, promo.shop_id)
    if shop is None or shop.owner_id != user.id:
        raise promotions.not_found()
    return promo


async def owner_promotions(
    session: AsyncSession, user: User, shop_id: int | None
) -> list[Promotion]:
    """Promotions of the user's shops, or of one of them, newest first, in any status."""
    stmt = (
        select(Promotion)
        .join(Shop, Shop.id == Promotion.shop_id)
        .where(Shop.owner_id == user.id)
        .order_by(Promotion.id.desc())
    )
    if shop_id is not None:
        stmt = stmt.where(Promotion.shop_id == shop_id)
    return list(await session.scalars(stmt))


async def my_shops(session: AsyncSession, user: User) -> list[MyShopOut]:
    shops = list(
        await session.scalars(select(Shop).where(Shop.owner_id == user.id).order_by(Shop.id.desc()))
    )
    by_id = {s.id: s for s in shops}
    ends = dict(
        (
            await session.execute(
                select(Subscription.shop_id, func.max(Subscription.ends_at))
                .where(Subscription.shop_id.in_(by_id))
                .group_by(Subscription.shop_id)
            )
        ).all()
    )
    active = set(
        await session.scalars(
            select(Subscription.shop_id).where(
                Subscription.shop_id.in_(by_id), subscription_running(utcnow())
            )
        )
    )
    return [
        MyShopOut(
            **brief.model_dump(exclude={"logo_url"}),
            status=by_id[brief.id].status,
            admin_comment=by_id[brief.id].admin_comment,
            subscription_ends_at=ends.get(brief.id),
            subscription_active=brief.id in active,
        )
        for brief in await load_briefs(session, shops, public=False)
    ]
