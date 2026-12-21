from fastapi import APIRouter, status
from sqlalchemy import select

from app.deps import SellerUser, SessionDep
from app.modules.promotions import service as promotions
from app.modules.promotions.models import Promotion
from app.modules.promotions.schemas import PromotionFields, PromotionOut, PromotionUpdate
from app.modules.sellers.service import (
    owned_approved_shop,
    owned_promotion,
    shop_for_paid_promotion,
)
from app.modules.shops import service as shops
from app.modules.shops.models import Shop
from app.modules.shops.schemas import SellerShopUpdate, ShopAdminOut, ShopUpdate

router = APIRouter(prefix="/seller", tags=["seller"])


@router.patch("/shops/{shop_id}")
async def edit_shop(
    shop_id: int, body: SellerShopUpdate, user: SellerUser, session: SessionDep
) -> ShopAdminOut:
    """The owner edits the shop directly, places included; the admin can hide it with
    `is_active`. Needs no subscription."""
    shop = await owned_approved_shop(session, user, shop_id)
    await shops.update_shop(session, shop, ShopUpdate(**body.model_dump(exclude_unset=True)))
    return await shops.load_detail(session, shop, admin=True)


@router.post("/shops/{shop_id}/promotions", status_code=status.HTTP_201_CREATED)
async def create_promotion(
    shop_id: int, body: PromotionFields, user: SellerUser, session: SessionDep
) -> PromotionOut:
    shop = await shop_for_paid_promotion(session, user, shop_id)
    promo = await promotions.create_promotion(session, shop, body, user, approved=False)
    return (await promotions.to_out(session, [promo]))[0]


@router.get("/promotions")
async def my_promotions(
    user: SellerUser, session: SessionDep, shop_id: int | None = None
) -> list[PromotionOut]:
    """All promotions of the owner's shops, newest first, whatever their `status`:
    `pending` "На проверке", `rejected` "Отклонено" with `admin_comment`, `approved`."""
    stmt = (
        select(Promotion)
        .join(Shop, Shop.id == Promotion.shop_id)
        .where(Shop.owner_id == user.id)
        .order_by(Promotion.id.desc())
    )
    if shop_id is not None:
        stmt = stmt.where(Promotion.shop_id == shop_id)
    return await promotions.to_out(session, list(await session.scalars(stmt)))


@router.patch("/promotions/{promo_id}")
async def edit_promotion(
    promo_id: int, body: PromotionUpdate, user: SellerUser, session: SessionDep
) -> PromotionOut:
    """A changed promotion is hidden until an admin approves it again; a rejected one is sent
    for review again. Needs an active subscription, like a new promotion."""
    promo = await owned_promotion(session, user, promo_id, lock=True)
    await shop_for_paid_promotion(session, user, promo.shop_id)
    await promotions.resubmit_promotion(session, promo, body)
    return (await promotions.to_out(session, [promo]))[0]


@router.delete("/promotions/{promo_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_promotion(promo_id: int, user: SellerUser, session: SessionDep) -> None:
    await session.delete(await owned_promotion(session, user, promo_id))
    await session.commit()
