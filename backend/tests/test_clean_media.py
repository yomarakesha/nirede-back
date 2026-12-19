import os
import time
import uuid

import pytest
from sqlalchemy import String

from app.db import Base
from app.media_cleanup import MEDIA_COLUMNS, MIN_AGE, clean_media
from app.modules.shops.models import ShopPhoto
from app.modules.videos.models import ShopVideo
from tests.factories import make_mall, make_shop, make_women_tree

OLD = MIN_AGE.total_seconds() + 60


@pytest.fixture
def put(tmp_path):
    def _put(ext: str = "webp", age: float = OLD, name: str | None = None) -> str:
        rel = name or f"2026/11/{uuid.uuid4().hex}.{ext}"
        target = tmp_path / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"12345")
        stamp = time.time() - age
        os.utime(target, (stamp, stamp))
        return rel

    return _put


async def test_deletes_only_old_unused_files(session, tmp_path, put):
    mall = await make_mall(session)
    women, _, _ = await make_women_tree(session)
    shop = await make_shop(session, "Moda", mall=mall)
    used = [put(), put(), put(), put("mp4"), put("mp4"), put()]
    mall.photo, women.icon, shop.logo = used[0], used[1], used[2]
    session.add(ShopPhoto(shop_id=shop.id, path=used[3], position=0))
    session.add(ShopVideo(shop_id=shop.id, path=used[4], cover=used[5], duration_seconds=5))
    await session.flush()
    fresh = put(age=0)  # uploaded, the form is not sent yet
    foreign = put(name="tiles/tm.pmtiles")  # not an upload of ours
    unused = put()

    found = await clean_media(session, tmp_path, delete=False)
    assert (found.files, found.size) == (1, 5)
    assert (tmp_path / unused).exists()

    found = await clean_media(session, tmp_path, delete=True)
    assert (found.files, found.size) == (1, 5)
    assert not (tmp_path / unused).exists()
    for path in [*used, fresh, foreign]:
        assert (tmp_path / path).exists(), path


async def test_files_of_a_deleted_shop_go(session, tmp_path, put):
    shop = await make_shop(session, "Moda", mall=await make_mall(session))
    shop.logo = put()
    await session.flush()
    assert (await clean_media(session, tmp_path, delete=True)).files == 0
    await session.delete(shop)
    await session.flush()
    assert (await clean_media(session, tmp_path, delete=True)).files == 1


async def test_missing_media_dir(session, tmp_path):
    assert (await clean_media(session, tmp_path / "none", delete=True)).files == 0


def test_every_media_column_is_listed():
    """A forgotten column means deleted files that are still in use."""
    names = {
        "marker_icon",
        "path",
        "cover",
        "photo",
        "logo",
        "icon",
        "image",
        "video",
        "avatar",
        "banner",
    }
    in_models = {
        f"{table.name}.{column.name}"
        for table in Base.metadata.tables.values()
        for column in table.columns
        if isinstance(column.type, String) and column.name in names
    }
    assert in_models == {f"{c.class_.__tablename__}.{c.key}" for c in MEDIA_COLUMNS}
