from fastapi import APIRouter, status
from sqlalchemy import select

from app.deps import SellerUser, SessionDep
from app.modules.promotions import service as promotions
from app.modules.promotions.models import Promotion
from app.modules.promotions.schemas import PromotionFields, PromotionOut
from app.modules.sellers.service import owned_approved_shop, shop_for_new_promotion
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
    shop = await shop_for_new_promotion(session, user, shop_id)
    promo = await promotions.create_promotion(session, shop, body, user, approved=False)
    return (await promotions.to_out(session, [promo]))[0]


@router.get("/promotions")
async def my_promotions(user: SellerUser, session: SessionDep) -> list[PromotionOut]:
    rows = await session.scalars(
        select(Promotion)
        .join(Shop, Shop.id == Promotion.shop_id)
        .where(Shop.owner_id == user.id)
        .order_by(Promotion.id.desc())
    )
    return await promotions.to_out(session, list(rows))


@router.delete("/promotions/{promo_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_promotion(promo_id: int, user: SellerUser, session: SessionDep) -> None:
    """To change a promotion, delete it and add a new one."""
    promo = await promotions.get_promotion_or_404(session, promo_id)
    shop = await session.get(Shop, promo.shop_id)
    if shop is None or shop.owner_id != user.id:
        raise promotions.not_found()
    await session.delete(promo)
    await session.commit()
