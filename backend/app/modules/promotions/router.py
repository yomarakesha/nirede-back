from fastapi import APIRouter

from app.deps import SessionDep
from app.modules.promotions import service
from app.modules.promotions.schemas import PromotionOut, PromotionsFeed

router = APIRouter(prefix="/promotions", tags=["promotions"])


@router.get("")
async def list_promotions(
    session: SessionDep, mall_id: int | None = None, category_id: int | None = None
) -> PromotionsFeed:
    """ "Скидки и акции"; `category_id` covers its subcategories.

    Promotions on a parent category are included when the shop sells in `category_id`.
    """
    return await service.feed(session, mall_id, category_id)


@router.get("/{promo_id}")
async def get_promotion(promo_id: int, session: SessionDep) -> PromotionOut:
    return await service.get_public(session, promo_id)
