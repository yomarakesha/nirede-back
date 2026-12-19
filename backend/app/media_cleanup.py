"""Finds uploaded files that no row uses any more.

A file loses its row when a shop is deleted, a photo is replaced, or a form is never sent.
One sweep covers every case, so the services do not have to track old paths.
"""

import asyncio
import re
import time
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.categories.models import Category
from app.modules.malls.models import Mall
from app.modules.shops.models import Shop, ShopPhoto
from app.modules.videos.models import ShopVideo

# Every column that holds a stored path. A column missing here means deleted files in use.
MEDIA_COLUMNS = (
    Category.icon,
    Category.marker_icon,
    Mall.photo,
    Shop.logo,
    ShopPhoto.path,
    ShopVideo.path,
    ShopVideo.cover,
)
# Younger files may belong to a form that is still open in the app.
MIN_AGE = timedelta(days=7)
# The names LocalStorage.save gives. Anything else in the folder is not ours to delete.
_STORED = re.compile(r"\d{4}/\d{2}/[0-9a-f]{32}\.[a-z0-9]+")


@dataclass
class Unused:
    files: int = 0
    size: int = 0  # bytes


def _old_files(root: Path) -> list[Path]:
    before = time.time() - MIN_AGE.total_seconds()
    return [
        f
        for f in root.glob("*/*/*")
        if _STORED.fullmatch(f.relative_to(root).as_posix())
        and f.is_file()
        and f.stat().st_mtime < before
    ]


def _sweep(files: list[Path], used: set[str], delete: bool) -> Unused:
    result = Unused()
    for f in files:
        if f.name in used:
            continue
        result.files += 1
        result.size += f.stat().st_size
        if delete:
            f.unlink()
    return result


async def clean_media(session: AsyncSession, root: Path, *, delete: bool) -> Unused:
    """Count the unused files; with `delete`, remove them too."""
    files = await asyncio.to_thread(_old_files, root)
    # Read after the listing. Names are unique, so they match however the path was written.
    used: set[str] = set()
    for column in MEDIA_COLUMNS:
        paths = await session.scalars(select(column).where(column.is_not(None)))
        used.update(Path(p).name for p in paths)
    return await asyncio.to_thread(_sweep, files, used, delete)
