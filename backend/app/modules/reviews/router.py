from typing import Annotated

from fastapi import APIRouter, Query, status
from pydantic import Field
from sqlalchemy import select

from app.crud import paginate
from app.deps import CurrentUser, OptionalUser, SessionDep
from app.enums import ModerationStatus
from app.modules.reviews import service
from app.modules.reviews.models import ShopReview
from app.modules.reviews.schemas import MyReviewOut, ShopReviewIn, ShopReviewsOut
from app.modules.shops.service import get_shop_or_404
from app.pagination import Page, PageDep

router = APIRouter(prefix="/shops", tags=["shops"])
me_router = APIRouter(prefix="/me/reviews", tags=["me"])


@router.get("/{shop_id}/reviews")
async def shop_reviews(
    shop_id: int,
    session: SessionDep,
    page: PageDep,
    user: OptionalUser,
    rating: Annotated[list[Annotated[int, Field(ge=1, le=5)]] | None, Query()] = None,
) -> ShopReviewsOut:
    """Approved reviews, newest first. The average and the count are in the shop itself.

    `rating` keeps the reviews with that many stars and may be repeated.
    """
    await get_shop_or_404(session, shop_id, public=True)
    stmt = (
        select(ShopReview)
        .where(ShopReview.shop_id == shop_id, ShopReview.status == ModerationStatus.approved)
        .order_by(ShopReview.written_at.desc(), ShopReview.id.desc())
    )
    if rating:
        stmt = stmt.where(ShopReview.rating.in_(rating))
    reviews, total = await paginate(session, stmt, page)
    return ShopReviewsOut(
        items=await service.to_public(session, reviews, user),
        total=total,
        rating_counts=await service.rating_counts(session, shop_id),
    )


@me_router.get("")
async def my_reviews(user: CurrentUser, session: SessionDep, page: PageDep) -> Page[MyReviewOut]:
    stmt = (
        select(ShopReview)
        .where(ShopReview.user_id == user.id)
        .order_by(ShopReview.written_at.desc(), ShopReview.id.desc())
    )
    reviews, total = await paginate(session, stmt, page)
    return Page(items=await service.to_full(session, reviews), total=total)


@me_router.put("/{shop_id}")
async def save_review(
    shop_id: int, body: ShopReviewIn, user: CurrentUser, session: SessionDep
) -> MyReviewOut:
    """Write or change the review of a shop; it is shown at once.

    One hidden by an admin stays `rejected` until its text changes."""
    review = await service.save_review(session, user, shop_id, body)
    return (await service.to_full(session, [review]))[0]


@me_router.delete("/{shop_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_review(shop_id: int, user: CurrentUser, session: SessionDep) -> None:
    await service.delete_own_review(session, user, shop_id)
