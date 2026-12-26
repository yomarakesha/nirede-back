from fastapi import APIRouter, UploadFile
from fastapi import status as http

from app.deps import AdminUser, SessionDep
from app.enums import ModerationStatus
from app.modules.shops.schemas import ReviewIn
from app.modules.shops.service import get_shop_or_404
from app.modules.videos import service
from app.modules.videos.schemas import AdminVideoOut, ReviewedVideoOut
from app.pagination import Page, PageDep
from app.storage import StorageDep

router = APIRouter(prefix="/admin/videos", tags=["admin: videos"])
shops_router = APIRouter(prefix="/admin/shops", tags=["admin: videos"])


@router.get("")
async def list_videos(
    _: AdminUser,
    session: SessionDep,
    page: PageDep,
    status: ModerationStatus | None = None,
    shop_id: int | None = None,
) -> Page[AdminVideoOut]:
    """All videos with their shops, hidden ones included, newest first.

    `status=pending` is the review queue.
    """
    items, total = await service.all_videos(session, page, shop_id, status)
    return Page(items=items, total=total)


@shops_router.post("/{shop_id}/videos", status_code=http.HTTP_201_CREATED)
async def admin_publish_video(
    shop_id: int, file: UploadFile, _: AdminUser, session: SessionDep, storage: StorageDep
) -> ReviewedVideoOut:
    """Publish a video for any shop without review, with the same checks as the owner's upload.

    It shows in the feed once the shop is approved and visible.
    """
    shop = await get_shop_or_404(session, shop_id, public=False)
    video = await service.add_video(session, shop, file, storage, approved=True)
    return ReviewedVideoOut.model_validate(video)


@router.post("/{video_id}/approve")
async def approve(video_id: int, _: AdminUser, session: SessionDep) -> AdminVideoOut:
    """Publish a pending video; `409 already_reviewed` if it is not pending."""
    video = await service.get_video_or_404(session, video_id, lock=True)
    await service.set_status(session, video, ModerationStatus.approved)
    return (await service.to_admin(session, [video]))[0]


@router.post("/{video_id}/reject")
async def reject(video_id: int, body: ReviewIn, _: AdminUser, session: SessionDep) -> AdminVideoOut:
    """Turn down a pending video; the owner sees it with the comment.

    `409 already_reviewed` if it is not pending: a published video is removed with `DELETE`.
    """
    video = await service.get_video_or_404(session, video_id, lock=True)
    await service.set_status(session, video, ModerationStatus.rejected, body.comment)
    return (await service.to_admin(session, [video]))[0]


@router.delete("/{video_id}", status_code=http.HTTP_204_NO_CONTENT)
async def delete_video(
    video_id: int, _: AdminUser, session: SessionDep, storage: StorageDep
) -> None:
    """Remove a video with its files, whatever its status."""
    await service.delete_video(session, await service.get_video_or_404(session, video_id), storage)
