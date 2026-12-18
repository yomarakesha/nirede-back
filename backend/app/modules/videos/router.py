from fastapi import APIRouter, HTTPException, UploadFile, status
from sqlalchemy import select

from app.crud import paginate
from app.deps import AdminUser, SellerUser, SessionDep
from app.modules.sellers.service import owned_approved_shop
from app.modules.shops.models import Shop
from app.modules.shops.service import get_shop_or_404
from app.modules.videos import service
from app.modules.videos.models import ShopVideo
from app.modules.videos.schemas import ShopVideoOut, VideoFeedItem
from app.pagination import Page, PageDep
from app.storage import StorageDep

router = APIRouter(prefix="/videos", tags=["videos"])
seller_router = APIRouter(prefix="/seller", tags=["seller"])
admin_router = APIRouter(prefix="/admin/videos", tags=["admin: videos"])
admin_shops_router = APIRouter(prefix="/admin/shops", tags=["admin: videos"])


@router.get("")
async def video_feed(session: SessionDep, page: PageDep) -> Page[VideoFeedItem]:
    """The "Видео" tab: one video per item with its shop, newest first."""
    items, total = await service.feed(session, page)
    return Page(items=items, total=total)


@seller_router.get("/shops/{shop_id}/videos")
async def my_videos(
    shop_id: int, user: SellerUser, session: SessionDep, page: PageDep
) -> Page[ShopVideoOut]:
    """ "Мои видео", newest first."""
    shop = await owned_approved_shop(session, user, shop_id)
    stmt = service.newest_first(select(ShopVideo).where(ShopVideo.shop_id == shop.id))
    videos, total = await paginate(session, stmt, page)
    return Page(items=[ShopVideoOut.model_validate(v) for v in videos], total=total)


@seller_router.post("/shops/{shop_id}/videos", status_code=status.HTTP_201_CREATED)
async def publish_video(
    shop_id: int, file: UploadFile, user: SellerUser, session: SessionDep, storage: StorageDep
) -> ShopVideoOut:
    """Publish a vertical MP4, WebM or MOV: up to 60 seconds and 50 MB, 30 per shop.

    It is shown in the feed at once. Needs an approved shop, not a subscription.
    """
    shop = await owned_approved_shop(session, user, shop_id)
    return ShopVideoOut.model_validate(await service.add_video(session, shop, file, storage))


@seller_router.delete("/videos/{video_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_my_video(
    video_id: int, user: SellerUser, session: SessionDep, storage: StorageDep
) -> None:
    video = await service.get_video_or_404(session, video_id)
    shop = await session.get(Shop, video.shop_id)
    if shop is None or shop.owner_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "video_not_found")
    await service.delete_video(session, video, storage)


@admin_router.get("")
async def list_videos(
    _: AdminUser, session: SessionDep, page: PageDep, shop_id: int | None = None
) -> Page[VideoFeedItem]:
    """All videos with their shops, hidden ones included, newest first."""
    stmt = service.newest_first(select(ShopVideo))
    if shop_id is not None:
        stmt = stmt.where(ShopVideo.shop_id == shop_id)
    videos, total = await paginate(session, stmt, page)
    return Page(items=await service.with_shops(session, videos, public=False), total=total)


@admin_shops_router.post("/{shop_id}/videos", status_code=status.HTTP_201_CREATED)
async def admin_publish_video(
    shop_id: int, file: UploadFile, _: AdminUser, session: SessionDep, storage: StorageDep
) -> ShopVideoOut:
    """Publish a video for any shop, with the same checks as the owner's upload.

    It shows in the feed once the shop is approved and visible.
    """
    shop = await get_shop_or_404(session, shop_id, public=False)
    return ShopVideoOut.model_validate(await service.add_video(session, shop, file, storage))


@admin_router.delete("/{video_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_video(
    video_id: int, _: AdminUser, session: SessionDep, storage: StorageDep
) -> None:
    """Videos are published without review, so this is how an unwanted one is removed."""
    await service.delete_video(session, await service.get_video_or_404(session, video_id), storage)
