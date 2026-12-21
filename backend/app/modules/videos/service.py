import asyncio
from collections import defaultdict

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud import get_or_404, paginate
from app.modules.shops.models import Shop
from app.modules.shops.service import load_briefs_by_ids, visible_shop_clause
from app.modules.videos.models import ShopVideo
from app.modules.videos.probe import UnreadableVideo, probe, whole_seconds
from app.modules.videos.schemas import ShopVideoOut, ShopVideosItem, VideoFeedItem
from app.pagination import PageParams
from app.storage import Storage, read_video, to_webp

MAX_SECONDS = 60
# Recorders overshoot: a "60 second" clip is often 60.1 s long.
_SECONDS_TOLERANCE = 1
# Files are kept as uploaded, so the count bounds the storage one shop takes.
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


def _newest_first(stmt: Select) -> Select:
    return stmt.order_by(ShopVideo.created_at.desc(), ShopVideo.id.desc())


async def _with_shops(
    session: AsyncSession, videos: list[ShopVideo], *, public: bool
) -> list[VideoFeedItem]:
    briefs = await load_briefs_by_ids(session, {v.shop_id for v in videos}, public=public)
    return [
        VideoFeedItem(**ShopVideoOut.model_validate(v).model_dump(), shop=briefs[v.shop_id])
        for v in videos
    ]


async def shop_videos(
    session: AsyncSession, shop: Shop, page: PageParams
) -> tuple[list[ShopVideoOut], int]:
    """Videos of one shop, newest first."""
    stmt = _newest_first(select(ShopVideo).where(ShopVideo.shop_id == shop.id))
    videos, total = await paginate(session, stmt, page)
    return [ShopVideoOut.model_validate(v) for v in videos], total


async def all_videos(
    session: AsyncSession, page: PageParams, shop_id: int | None
) -> tuple[list[VideoFeedItem], int]:
    """Every video with its shop, hidden shops included, newest first."""
    stmt = _newest_first(select(ShopVideo))
    if shop_id is not None:
        stmt = stmt.where(ShopVideo.shop_id == shop_id)
    videos, total = await paginate(session, stmt, page)
    return await _with_shops(session, videos, public=False), total


async def feed(session: AsyncSession, page: PageParams) -> tuple[list[VideoFeedItem], int]:
    """Videos of public shops, newest first."""
    stmt = _newest_first(
        select(ShopVideo).join(Shop, Shop.id == ShopVideo.shop_id).where(visible_shop_clause())
    )
    videos, total = await paginate(session, stmt, page)
    return await _with_shops(session, videos, public=True), total


async def feed_by_shop(session: AsyncSession, page: PageParams) -> tuple[list[ShopVideosItem], int]:
    """Public shops with videos, the shop with the newest video first."""
    latest = func.max(ShopVideo.created_at)
    stmt = (
        select(ShopVideo.shop_id)
        .join(Shop, Shop.id == ShopVideo.shop_id)
        .where(visible_shop_clause())
        .group_by(ShopVideo.shop_id)
        .order_by(latest.desc(), ShopVideo.shop_id.desc())
    )
    shop_ids, total = await paginate(session, stmt, page)
    videos: dict[int, list[ShopVideoOut]] = defaultdict(list)
    for v in await session.scalars(
        _newest_first(select(ShopVideo).where(ShopVideo.shop_id.in_(shop_ids)))
    ):
        videos[v.shop_id].append(ShopVideoOut.model_validate(v))
    briefs = await load_briefs_by_ids(session, set(shop_ids), public=True)
    return [ShopVideosItem(shop=briefs[i], videos=videos[i]) for i in shop_ids], total
