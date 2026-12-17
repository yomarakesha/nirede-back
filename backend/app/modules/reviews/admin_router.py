from fastapi import APIRouter
from fastapi import status as http
from sqlalchemy import select

from app.crud import paginate
from app.deps import AdminUser, SessionDep
from app.enums import ModerationStatus
from app.modules.reviews import service
from app.modules.reviews.models import ShopReview
from app.modules.reviews.schemas import MyReviewOut, ReviewApproveIn
from app.modules.shops.schemas import ReviewIn
from app.pagination import Page, PageDep

router = APIRouter(prefix="/admin/reviews", tags=["admin: reviews"])


@router.get("")
async def list_reviews(
    _: AdminUser,
    session: SessionDep,
    page: PageDep,
    status: ModerationStatus | None = None,
    shop_id: int | None = None,
) -> Page[MyReviewOut]:
    stmt = select(ShopReview).order_by(ShopReview.written_at.desc(), ShopReview.id.desc())
    if status is not None:
        stmt = stmt.where(ShopReview.status == status)
    if shop_id is not None:
        stmt = stmt.where(ShopReview.shop_id == shop_id)
    reviews, total = await paginate(session, stmt, page)
    return Page(items=await service.to_full(session, reviews), total=total)


@router.post("/{review_id}/approve")
async def approve(
    review_id: int, body: ReviewApproveIn, _: AdminUser, session: SessionDep
) -> MyReviewOut:
    """Publish the review the admin read; `409 review_changed` if it was rewritten since."""
    review = await service.get_review_or_404(session, review_id, lock=True)
    service.check_unchanged(review, body.written_at)
    await service.set_status(session, review, ModerationStatus.approved)
    return (await service.to_full(session, [review]))[0]


@router.post("/{review_id}/reject")
async def reject(review_id: int, body: ReviewIn, _: AdminUser, session: SessionDep) -> MyReviewOut:
    review = await service.get_review_or_404(session, review_id, lock=True)
    await service.set_status(session, review, ModerationStatus.rejected, body.comment)
    return (await service.to_full(session, [review]))[0]


@router.delete("/{review_id}", status_code=http.HTTP_204_NO_CONTENT)
async def delete_review(review_id: int, _: AdminUser, session: SessionDep) -> None:
    """Also removes an already published review."""
    await session.delete(await service.get_review_or_404(session, review_id))
    await session.commit()
