from fastapi import APIRouter, UploadFile, status

from app.deps import AdminUser, SessionDep
from app.modules.shops.service import get_shop_or_404
from app.modules.videos import service
from app.modules.videos.schemas import ShopVideoOut, VideoFeedItem
from app.pagination import Page, PageDep
from app.storage import StorageDep

router = APIRouter(prefix="/admin/videos", tags=["admin: videos"])
shops_router = APIRouter(prefix="/admin/shops", tags=["admin: videos"])


@router.get("")
async def list_videos(
    _: AdminUser, session: SessionDep, page: PageDep, shop_id: int | None = None
) -> Page[VideoFeedItem]:
    """All videos with their shops, hidden ones included, newest first."""
    items, total = await service.all_videos(session, page, shop_id)
    return Page(items=items, total=total)


@shops_router.post("/{shop_id}/videos", status_code=status.HTTP_201_CREATED)
async def admin_publish_video(
    shop_id: int, file: UploadFile, _: AdminUser, session: SessionDep, storage: StorageDep
) -> ShopVideoOut:
    """Publish a video for any shop, with the same checks as the owner's upload.

    It shows in the feed once the shop is approved and visible.
    """
    shop = await get_shop_or_404(session, shop_id, public=False)
    return ShopVideoOut.model_validate(await service.add_video(session, shop, file, storage))


@router.delete("/{video_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_video(
    video_id: int, _: AdminUser, session: SessionDep, storage: StorageDep
) -> None:
    """Videos are published without review, so this is how an unwanted one is removed."""
    await service.delete_video(session, await service.get_video_or_404(session, video_id), storage)
