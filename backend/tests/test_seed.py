import pytest
from sqlalchemy import func, select

from app.modules.categories.models import Category
from app.modules.malls.models import Mall
from app.modules.promotions.models import Promotion
from app.modules.reviews.models import ShopReview
from app.modules.shops.models import Shop, ShopLocation, ShopPhoto
from app.modules.users.models import User
from app.modules.videos.models import ShopVideo
from app.modules.videos.probe import probe, whole_seconds
from app.seed import (
    MALLS,
    PROMOTIONS,
    REVIEWERS,
    REVIEWS,
    SHOP_GALLERY_SIZE,
    SHOPS,
    VIDEOS,
    seed,
)
from app.storage import LocalStorage


@pytest.fixture
def storage(tmp_path):
    return LocalStorage(tmp_path, "/media")


async def count(session, model):
    return await session.scalar(select(func.count()).select_from(model))


async def test_seed_fills_data_and_is_idempotent(session, storage):
    await seed(session, storage)
    await seed(session, storage)

    assert await count(session, Mall) == len(MALLS)
    assert await count(session, Shop) == len(SHOPS)
    assert await count(session, Promotion) == len(PROMOTIONS)
    locations = sum(len(s["locations"]) for s in SHOPS)
    assert await count(session, ShopLocation) == locations
    assert await count(session, ShopPhoto) == len(SHOPS) * SHOP_GALLERY_SIZE
    assert await count(session, ShopVideo) == sum(map(len, VIDEOS.values()))
    assert await count(session, ShopReview) == len(REVIEWS)
    assert await count(session, User) == len(REVIEWERS) + 2  # the seller and the demo user


async def test_seed_adds_pictures_and_redesign_fields(session, storage, tmp_path):
    await seed(session, storage)

    shops = (await session.scalars(select(Shop))).all()
    assert all(s.logo and s.description and s.phones for s in shops)
    assert all((tmp_path / s.logo).is_file() for s in shops)
    malls = (await session.scalars(select(Mall))).all()
    assert all(m.photo and m.lat and m.hours_ru for m in malls)
    roots = (await session.scalars(select(Category).where(Category.parent_id.is_(None)))).all()
    assert all(c.icon and c.color for c in roots)


async def test_seed_fills_empty_fields_but_keeps_edits(session, storage):
    await seed(session, storage)
    shop = await session.scalar(select(Shop).where(Shop.name == "Gentleman"))
    shop.instagram = "edited.by.admin"
    shop.description = None
    shop.logo = None
    await session.commit()

    await seed(session, storage)

    await session.refresh(shop)
    assert shop.instagram == "edited.by.admin"
    assert shop.description and shop.logo


async def test_seeded_shops_are_public(session, client, storage):
    await seed(session, storage)

    resp = await client.get("/api/v1/search", params={"q": "Телефоны"})
    assert resp.status_code == 200, resp.text
    names = {s["name"] for g in resp.json()["groups"] for s in g["shops"]}
    assert "Mobile World" in names
    feed = (await client.get("/api/v1/promotions")).json()
    assert feed["items"] or feed["featured"]


async def test_seeded_videos_and_reviews_are_public(session, client, storage, tmp_path):
    await seed(session, storage)

    feed = (await client.get("/api/v1/videos/shops")).json()
    assert [(i["shop"]["name"], len(i["videos"])) for i in feed["items"]] == [
        (name, len(captions)) for name, captions in VIDEOS.items()
    ]
    for video in (await session.scalars(select(ShopVideo))).all():
        info = probe((tmp_path / video.path).read_bytes(), "mp4")
        assert info.width < info.height
        assert whole_seconds(info.duration) == video.duration_seconds
        assert (tmp_path / video.cover).is_file()
    shop_id = feed["items"][0]["shop"]["id"]
    reviews = (await client.get(f"/api/v1/shops/{shop_id}/reviews")).json()
    assert reviews["total"] == sum(r[0] == feed["items"][0]["shop"]["name"] for r in REVIEWS)
