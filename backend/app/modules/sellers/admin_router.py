from fastapi import APIRouter, status
from sqlalchemy import select

from app.deps import AdminUser, SessionDep
from app.modules.sellers import service
from app.modules.sellers.schemas import SubscriptionIn, SubscriptionOut
from app.modules.shops.models import Subscription
from app.modules.shops.service import get_shop_or_404

router = APIRouter(prefix="/admin", tags=["admin: sellers"])


@router.post("/shops/{shop_id}/subscriptions", status_code=status.HTTP_201_CREATED)
async def create_subscription(
    shop_id: int, body: SubscriptionIn, admin: AdminUser, session: SessionDep
) -> SubscriptionOut:
    shop = await get_shop_or_404(session, shop_id, public=False)
    return SubscriptionOut.model_validate(
        await service.create_subscription(session, shop, body, admin)
    )


@router.get("/shops/{shop_id}/subscriptions")
async def list_subscriptions(
    shop_id: int, _: AdminUser, session: SessionDep
) -> list[SubscriptionOut]:
    await get_shop_or_404(session, shop_id, public=False)
    rows = await session.scalars(
        select(Subscription).where(Subscription.shop_id == shop_id).order_by(Subscription.starts_at)
    )
    return [SubscriptionOut.model_validate(s) for s in rows]
