from datetime import datetime

from fastapi import HTTPException, status
from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud import get_or_404, rows_by_id
from app.enums import ModerationStatus
from app.modules.reviews.models import ShopReview
from app.modules.reviews.schemas import MyReviewOut, ShopReviewIn, ShopReviewOut
from app.modules.shops.models import Shop
from app.modules.shops.service import get_shop_or_404
from app.modules.users.models import User
from app.timeutil import utcnow


async def get_review_or_404(
    session: AsyncSession, review_id: int, *, lock: bool = False
) -> ShopReview:
    return await get_or_404(session, ShopReview, review_id, "review_not_found", lock=lock)


async def save_review(
    session: AsyncSession, user: User, shop_id: int, data: ShopReviewIn
) -> ShopReview:
    """Create or replace the user's review; either way it goes to moderation."""
    shop = await get_shop_or_404(session, shop_id, public=True)
    if shop.owner_id == user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "own_shop")
    values = {
        "rating": data.rating,
        "text": data.text,
        "written_at": utcnow(),
        "status": ModerationStatus.pending,
        "admin_comment": None,
    }
    review = await session.scalar(
        insert(ShopReview)
        .values(shop_id=shop_id, user_id=user.id, **values)
        .on_conflict_do_update(
            index_elements=["shop_id", "user_id"],
            # An upsert bypasses the ORM's onupdate.
            set_={**values, "updated_at": func.now()},
        )
        .returning(ShopReview)
        .execution_options(populate_existing=True)
    )
    await session.commit()
    return review


async def delete_own_review(session: AsyncSession, user: User, shop_id: int) -> None:
    await session.execute(
        delete(ShopReview).where(ShopReview.shop_id == shop_id, ShopReview.user_id == user.id)
    )
    await session.commit()


def check_unchanged(review: ShopReview, written_at: datetime) -> None:
    """The author may rewrite a pending review while the admin is reading it."""
    if review.written_at != written_at:
        raise HTTPException(status.HTTP_409_CONFLICT, "review_changed")


async def set_status(
    session: AsyncSession,
    review: ShopReview,
    new_status: ModerationStatus,
    comment: str | None = None,
) -> None:
    if review.status != ModerationStatus.pending:
        raise HTTPException(status.HTTP_409_CONFLICT, "already_reviewed")
    review.status = new_status
    review.admin_comment = comment
    await session.commit()


def _public_fields(review: ShopReview, author: User) -> dict:
    return {
        "id": review.id,
        "shop_id": review.shop_id,
        "author_name": author.name or None,
        "rating": review.rating,
        "text": review.text,
        "written_at": review.written_at,
    }


async def rating_counts(session: AsyncSession, shop_id: int) -> dict[int, int]:
    """Approved reviews per star; stars without reviews are there with 0."""
    rows = await session.execute(
        select(ShopReview.rating, func.count())
        .where(ShopReview.shop_id == shop_id, ShopReview.status == ModerationStatus.approved)
        .group_by(ShopReview.rating)
    )
    return {star: 0 for star in range(1, 6)} | {rating: count for rating, count in rows}


async def to_public(
    session: AsyncSession, reviews: list[ShopReview], viewer: User | None
) -> list[ShopReviewOut]:
    users = await rows_by_id(session, User, {r.user_id for r in reviews})
    return [
        ShopReviewOut(
            **_public_fields(r, users[r.user_id]),
            is_mine=viewer is not None and r.user_id == viewer.id,
        )
        for r in reviews
    ]


async def to_full(session: AsyncSession, reviews: list[ShopReview]) -> list[MyReviewOut]:
    users = await rows_by_id(session, User, {r.user_id for r in reviews})
    shops = await rows_by_id(session, Shop, {r.shop_id for r in reviews})
    return [
        MyReviewOut(
            **_public_fields(r, users[r.user_id]),
            shop_name=shops[r.shop_id].name,
            status=r.status,
            admin_comment=r.admin_comment,
        )
        for r in reviews
    ]
