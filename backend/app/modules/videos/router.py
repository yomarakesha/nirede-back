from fastapi import APIRouter, HTTPException, UploadFile, status

from app.deps import SellerUser, SessionDep
from app.modules.sellers.service import owned_approved_shop
from app.modules.shops.models import Shop
from app.modules.shops.service import get_shop_or_404
from app.modules.videos import service
from app.modules.videos.schemas import (
    ReviewedVideoOut,
    ShopVideoOut,
    ShopVideosItem,
    VideoFeedItem,
)
from app.pagination import Page, PageDep
from app.storage import StorageDep

router = APIRouter(prefix="/videos", tags=["videos"])
shop_router = APIRouter(prefix="/shops", tags=["videos"])
seller_router = APIRouter(prefix="/seller", tags=["seller"])


@router.get("")
async def video_feed(session: SessionDep, page: PageDep) -> Page[VideoFeedItem]:
    """Every video with its shop, newest first. The design's feed is `GET /videos/shops`."""
    items, total = await service.feed(session, page)
    return Page(items=items, total=total)


@router.get("/shops")
async def video_feed_by_shop(session: SessionDep, page: PageDep) -> Page[ShopVideosItem]:
    """The "Видео" tab as in the design: one item per shop with all its videos.

    Shops go newest video first; `total` is the number of shops. One page is one request:
    the sideways swipe needs no `/shops/{id}/videos`.
    """
    items, total = await service.feed_by_shop(session, page)
    return Page(items=items, total=total)


@shop_router.get("/{shop_id}/videos")
async def shop_videos(shop_id: int, session: SessionDep, page: PageDep) -> Page[ShopVideoOut]:
    """Videos of one shop, newest first: the sideways swipe in the feed and its "1 / 3"."""
    shop = await get_shop_or_404(session, shop_id, public=True)
    items, total = await service.shop_videos(session, shop, page)
    return Page(items=items, total=total)


@seller_router.get("/shops/{shop_id}/videos")
async def my_videos(
    shop_id: int, user: SellerUser, session: SessionDep, page: PageDep
) -> Page[ReviewedVideoOut]:
    """ "Мои видео", newest first: also `pending` ones and `rejected` ones with `admin_comment`."""
    shop = await owned_approved_shop(session, user, shop_id)
    items, total = await service.own_videos(session, shop, page)
    return Page(items=items, total=total)


@seller_router.post("/shops/{shop_id}/videos", status_code=status.HTTP_201_CREATED)
async def publish_video(
    shop_id: int, file: UploadFile, user: SellerUser, session: SessionDep, storage: StorageDep
) -> ReviewedVideoOut:
    """Send a vertical MP4, WebM or MOV for review: up to 60 seconds and 50 MB, 30 per shop.

    It is `pending` and shows in the feed once an admin approves it.
    Needs an approved shop, not a subscription.
    """
    shop = await owned_approved_shop(session, user, shop_id)
    video = await service.add_video(session, shop, file, storage, approved=False)
    return ReviewedVideoOut.model_validate(video)


@seller_router.delete("/videos/{video_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_my_video(
    video_id: int, user: SellerUser, session: SessionDep, storage: StorageDep
) -> None:
    video = await service.get_video_or_404(session, video_id)
    shop = await session.get(Shop, video.shop_id)
    if shop is None or shop.owner_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "video_not_found")
    await service.delete_video(session, video, storage)
