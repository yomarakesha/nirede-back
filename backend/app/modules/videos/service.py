import asyncio
from collections import defaultdict

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud import get_or_404, paginate
from app.modules.shops.models import Shop, premium_clause
from app.modules.shops.service import load_briefs, public_shops
from app.modules.videos.models import ShopVideo
from app.modules.videos.probe import UnreadableVideo, probe, whole_seconds
from app.modules.videos.schemas import ShopVideoOut, ShopVideosOut
from app.pagination import PageParams
from app.storage import Storage, read_video, to_webp
from app.timeutil import utcnow

MAX_SECONDS = 60
# Recorders overshoot: a "60 second" clip is often 60.1 s long.
_SECONDS_TOLERANCE = 1
# The feed returns all videos of a shop at once, and files are kept as uploaded.
MAX_PER_SHOP = 30


def _invalid(detail: str) -> HTTPException:
    return HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail)


async def add_video(
    session: AsyncSession, shop: Shop, file: UploadFile, storage: Storage
) -> ShopVideo:
    count = await session.scalar(
        select(func.count()).select_from(ShopVideo).where(ShopVideo.shop_id == shop.id)
    )
    if (count or 0) >= MAX_PER_SHOP:
        raise HTTPException(status.HTTP_409_CONFLICT, "too_many_videos")
    data, ext = await read_video(file)
    try:
        info = await asyncio.to_thread(probe, data, ext)
    except UnreadableVideo as exc:
        raise _invalid("invalid_video") from exc
    if info.duration > MAX_SECONDS + _SECONDS_TOLERANCE:
        raise _invalid("video_too_long")
    if info.width >= info.height:
        raise _invalid("video_not_vertical")
    cover = await asyncio.to_thread(to_webp, info.cover)
    video = ShopVideo(
        shop_id=shop.id,
        path=await storage.save(data, ext),
        cover=await storage.save(cover, "webp"),
        duration_seconds=min(whole_seconds(info.duration), MAX_SECONDS),
    )
    session.add(video)
    await session.commit()
    return video


async def get_video_or_404(session: AsyncSession, video_id: int) -> ShopVideo:
    return await get_or_404(session, ShopVideo, video_id, "video_not_found")


async def delete_video(session: AsyncSession, video: ShopVideo, storage: Storage) -> None:
    paths = (video.path, video.cover)
    await session.delete(video)
    await session.commit()
    for path in paths:
        await storage.delete(path)


async def feed(session: AsyncSession, page: PageParams) -> tuple[list[ShopVideosOut], int]:
    """Public shops that have videos: premium first, then by the newest video."""
    latest = (
        select(ShopVideo.shop_id, func.max(ShopVideo.id).label("video_id"))
        .group_by(ShopVideo.shop_id)
        .subquery()
    )
    stmt = (
        public_shops()
        .join(latest, latest.c.shop_id == Shop.id)
        .order_by(premium_clause(utcnow()).desc(), latest.c.video_id.desc())
    )
    shops, total = await paginate(session, stmt, page)
    videos: dict[int, list[ShopVideoOut]] = defaultdict(list)
    for video in await session.scalars(
        select(ShopVideo)
        .where(ShopVideo.shop_id.in_([s.id for s in shops]))
        .order_by(ShopVideo.id.desc())
    ):
        videos[video.shop_id].append(ShopVideoOut.model_validate(video))
    briefs = await load_briefs(session, shops)
    # A shop whose last video was deleted between the two queries has nothing to play.
    return [ShopVideosOut(shop=b, videos=videos[b.id]) for b in briefs if videos[b.id]], total
