import io
from datetime import timedelta

import av
import pytest
from PIL import Image

from app.enums import ModerationStatus
from app.modules.videos import service
from app.modules.videos.models import ShopVideo
from app.storage import LocalStorage, get_storage
from app.timeutil import utcnow
from tests.factories import auth_headers, make_promotion, make_shop, make_user


@pytest.fixture
def storage(app, tmp_path):
    st = LocalStorage(tmp_path, "/media")
    app.dependency_overrides[get_storage] = lambda: st
    return st


def clip(width: int = 72, height: int = 128, seconds: int = 3, fmt: str = "mp4") -> bytes:
    """A real video, one frame per second: the left half is red, the right half is blue."""
    out = io.BytesIO()
    image = Image.new("RGB", (width, height), "blue")
    image.paste("red", (0, 0, width // 2, height))
    with av.open(out, "w", format=fmt) as container:
        stream = container.add_stream("libvpx" if fmt == "webm" else "mpeg4", rate=1)
        stream.width, stream.height, stream.pix_fmt = width, height, "yuv420p"
        for _ in range(seconds):
            container.mux(stream.encode(av.VideoFrame.from_image(image)))
        container.mux(stream.encode())
    return out.getvalue()


def rotated(data: bytes) -> bytes:
    """The same MP4 with a 90° display matrix in the track header, as phones write it."""
    one, w = 0x00010000, 0x40000000
    plain = b"".join(v.to_bytes(4, "big") for v in (one, 0, 0, 0, one, 0, 0, 0, w))
    turned = b"".join((v & 0xFFFFFFFF).to_bytes(4, "big") for v in (0, one, 0, -one, 0, 0, 0, 0, w))
    at = data.index(plain, data.index(b"tkhd"))
    return data[:at] + turned + data[at + len(plain) :]


async def publish(client, world, data: bytes, content_type: str = "video/mp4", shop=None):
    return await client.post(
        f"/api/v1/seller/shops/{(shop or world.shop).id}/videos",
        files={"file": ("clip", data, content_type)},
        headers=world.sh,
    )


async def add(session, shop, name: str = "a", status: str = "approved") -> ShopVideo:
    video = ShopVideo(
        shop_id=shop.id,
        path=f"{name}.mp4",
        cover=f"{name}.webp",
        duration_seconds=9,
        status=ModerationStatus(status),
    )
    session.add(video)
    await session.flush()
    return video


async def test_publish_list_delete(client, seller_world, storage, tmp_path):
    w = seller_world
    data = clip()
    r = await publish(client, w, data)
    assert r.status_code == 201, r.text
    video = r.json()
    assert video["shop_id"] == w.shop.id
    assert video["duration_seconds"] == 3
    assert video["url"] == f"/media/{video['path']}"
    assert video["cover_url"] == f"/media/{video['cover']}"
    assert (tmp_path / video["path"]).read_bytes() == data
    with Image.open(tmp_path / video["cover"]) as cover:
        assert cover.size == (72, 128)

    # Waits for an admin; the owner sees the status.
    assert (video["status"], video["admin_comment"]) == ("pending", None)
    assert (await client.get("/api/v1/videos")).json()["total"] == 0
    r = await client.post(f"/api/v1/admin/videos/{video['id']}/approve", headers=w.ah)
    assert r.status_code == 200, r.text
    assert (r.json()["status"], r.json()["shop"]["name"]) == ("approved", "Moda Line")
    video["status"] = "approved"

    feed = (await client.get("/api/v1/videos")).json()
    assert feed["total"] == 1
    item = feed["items"][0]
    assert item.pop("shop")["name"] == "Moda Line"
    assert item == {k: v for k, v in video.items() if k not in ("status", "admin_comment")}

    url = f"/api/v1/seller/shops/{w.shop.id}/videos"
    assert (await client.get(url, headers=w.sh)).json() == {"items": [video], "total": 1}

    r = await client.delete(f"/api/v1/seller/videos/{video['id']}", headers=w.sh)
    assert r.status_code == 204
    assert (await client.get("/api/v1/videos")).json() == {"items": [], "total": 0}
    assert not (tmp_path / video["path"]).exists()
    assert not (tmp_path / video["cover"]).exists()


async def test_webm(client, seller_world, storage):
    r = await publish(client, seller_world, clip(fmt="webm"), "video/webm")
    assert r.status_code == 201, r.text
    assert r.json()["path"].endswith(".webm")


async def test_phone_rotation_is_applied(client, seller_world, storage, tmp_path):
    """Stored as 128x72 with a rotation, shown as 72x128."""
    r = await publish(client, seller_world, rotated(clip(128, 72)))
    assert r.status_code == 201, r.text
    with Image.open(tmp_path / r.json()["cover"]) as cover:
        assert cover.size == (72, 128)
        # Turned 90° clockwise, the red left half is on top.
        red, _, blue = cover.convert("RGB").getpixel((36, 16))
        assert red > 150 > blue


@pytest.mark.parametrize(
    ("data", "detail"),
    [
        (clip(128, 72), "video_not_vertical"),
        (clip(72, 72), "video_not_vertical"),
        (rotated(clip(72, 128)), "video_not_vertical"),
        (clip(seconds=62), "video_too_long"),
        (b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 64, "invalid_video"),
        (b"not a video", "invalid_video"),
    ],
)
async def test_reject_file(client, seller_world, storage, tmp_path, data, detail):
    r = await publish(client, seller_world, data)
    assert (r.status_code, r.json()["detail"]) == (422, detail)
    assert not any(tmp_path.iterdir())


async def test_exactly_a_minute_is_fine(client, seller_world, storage):
    r = await publish(client, seller_world, clip(seconds=60))
    assert r.status_code == 201, r.text
    assert r.json()["duration_seconds"] == 60


async def test_limit_per_shop(client, session, seller_world, storage, monkeypatch):
    monkeypatch.setattr(service, "MAX_PER_SHOP", 1)
    await add(session, seller_world.shop)
    r = await publish(client, seller_world, clip())
    assert (r.status_code, r.json()["detail"]) == (409, "too_many_videos")


async def test_who_can_publish(client, session, seller_world, storage):
    w = seller_world
    # No subscription needed.
    free = await make_shop(session, "Free", owner_id=w.seller.id)
    assert (await publish(client, w, clip(), shop=free)).status_code == 201
    pending = await make_shop(session, "Pending", owner_id=w.seller.id, status="pending")
    r = await publish(client, w, clip(), shop=pending)
    assert (r.status_code, r.json()["detail"]) == (409, "shop_not_approved")
    other = await make_shop(session, "Other")
    r = await publish(client, w, clip(), shop=other)
    assert (r.status_code, r.json()["detail"]) == (403, "not_owner")
    url = f"/api/v1/seller/shops/{free.id}/videos"
    files = {"file": ("clip.mp4", b"x", "video/mp4")}
    assert (await client.post(url, files=files)).status_code == 401
    buyer = auth_headers(await make_user(session))
    assert (await client.post(url, files=files, headers=buyer)).status_code == 403


async def test_feed_order_and_contents(client, session, seller_world):
    w = seller_world  # premium shop: no longer comes first
    older = await make_shop(session, "Older")
    newer = await make_shop(session, "Newer", mall=w.mall)
    hidden = await make_shop(session, "Hidden", is_active=False)
    await make_shop(session, "No videos")
    first = await add(session, w.shop, "first")
    await add(session, older, "older")
    await add(session, newer, "newer")
    await add(session, hidden, "hidden")
    second = await add(session, older, "second")
    await make_promotion(session, w.shop, w.coat, percent=30)

    body = (await client.get("/api/v1/videos")).json()
    assert body["total"] == 4
    assert [i["path"] for i in body["items"]] == [
        "second.mp4",
        "newer.mp4",
        "older.mp4",
        "first.mp4",
    ]
    assert body["items"][0]["id"] == second.id
    assert body["items"][0]["shop"]["name"] == "Older"
    assert body["items"][0]["shop"]["promotion"] is None
    assert body["items"][-1]["id"] == first.id
    assert body["items"][-1]["shop"]["promotion"]["discount_percent"] == 30

    page = (await client.get("/api/v1/videos?limit=2&offset=1")).json()
    assert [i["path"] for i in page["items"]] == ["newer.mp4", "older.mp4"]
    assert page["total"] == 4


@pytest.mark.parametrize("who", ["public", "seller", "admin"])
async def test_lists_newest_by_date(client, session, seller_world, who):
    """Sorted by created_at, not by id: the feed, "Мои видео" and the admin list."""
    w = seller_world
    later = await add(session, w.shop, "later")
    earlier = await add(session, w.shop, "earlier")
    earlier.created_at = later.created_at - timedelta(hours=1)
    await session.flush()
    url, headers = {
        "public": ("/api/v1/videos", {}),
        "seller": (f"/api/v1/seller/shops/{w.shop.id}/videos", w.sh),
        "admin": ("/api/v1/admin/videos", w.ah),
    }[who]
    body = (await client.get(url, headers=headers)).json()
    assert [i["id"] for i in body["items"]] == [later.id, earlier.id]


async def test_only_owner_deletes(client, session, seller_world, storage):
    video = await add(session, await make_shop(session, "Other"))
    r = await client.delete(f"/api/v1/seller/videos/{video.id}", headers=seller_world.sh)
    assert (r.status_code, r.json()["detail"]) == (404, "video_not_found")


async def test_admin_lists_and_deletes(client, session, seller_world, storage):
    w = seller_world
    mine = await add(session, w.shop)
    other = await add(session, await make_shop(session, "Other"))
    assert (await client.get("/api/v1/admin/videos", headers=w.sh)).status_code == 403
    body = (await client.get("/api/v1/admin/videos", headers=w.ah)).json()
    assert [v["id"] for v in body["items"]] == [other.id, mine.id]
    assert [v["shop"]["name"] for v in body["items"]] == ["Other", "Moda Line"]
    body = (await client.get(f"/api/v1/admin/videos?shop_id={w.shop.id}", headers=w.ah)).json()
    assert [v["id"] for v in body["items"]] == [mine.id]
    url = f"/api/v1/admin/videos/{mine.id}"
    assert (await client.delete(url, headers=w.ah)).status_code == 204
    assert (await client.delete(url, headers=w.ah)).status_code == 404


async def test_admin_publishes(client, session, seller_world, storage):
    w = seller_world
    pending = await make_shop(session, "Pending", status="pending")
    files = {"file": ("clip", clip(), "video/mp4")}
    url = f"/api/v1/admin/shops/{pending.id}/videos"
    assert (await client.post(url, files=files, headers=w.sh)).status_code == 403
    r = await client.post(url, files=files, headers=w.ah)
    assert r.status_code == 201, r.text
    assert r.json()["shop_id"] == pending.id
    assert r.json()["status"] == "approved"
    # Not in the public feed until the shop is approved; the admin sees it.
    assert (await client.get("/api/v1/videos")).json()["total"] == 0
    body = (await client.get(f"/api/v1/admin/videos?shop_id={pending.id}", headers=w.ah)).json()
    assert [v["id"] for v in body["items"]] == [r.json()["id"]]

    r = await client.post(
        f"/api/v1/admin/shops/{pending.id}/videos",
        files={"file": ("c", clip(128, 72), "video/mp4")},
        headers=w.ah,
    )
    assert (r.status_code, r.json()["detail"]) == (422, "video_not_vertical")
    r = await client.post("/api/v1/admin/shops/999999/videos", files=files, headers=w.ah)
    assert (r.status_code, r.json()["detail"]) == (404, "shop_not_found")


async def test_shop_videos_are_public_newest_first(client, session, seller_world):
    w = seller_world
    first = await add(session, w.shop, "first")
    second = await add(session, w.shop, "second")
    first.created_at = second.created_at - timedelta(days=1)
    other = await make_shop(session, "Other", mall=w.mall, categories=[w.coat])
    await add(session, other, "other")
    await session.flush()

    url = f"/api/v1/shops/{w.shop.id}/videos"
    page = (await client.get(url)).json()
    assert page["total"] == 2
    assert [v["id"] for v in page["items"]] == [second.id, first.id]
    assert page["items"][0]["url"] == "/media/second.mp4"

    page = (await client.get(url, params={"limit": 1, "offset": 1})).json()
    assert [v["id"] for v in page["items"]] == [first.id]
    assert page["total"] == 2


@pytest.mark.parametrize("hidden", [{"is_active": False}, {"status": "pending"}])
async def test_shop_videos_of_hidden_shop_404(client, session, seller_world, hidden):
    w = seller_world
    shop = await make_shop(session, "Hidden", mall=w.mall, categories=[w.coat], **hidden)
    await add(session, shop)
    r = await client.get(f"/api/v1/shops/{shop.id}/videos")
    assert r.status_code == 404
    assert r.json()["detail"] == "shop_not_found"


async def test_feed_by_shop(client, session, seller_world):
    w = seller_world
    other = await make_shop(session, "Other", mall=w.mall)
    hidden = await make_shop(session, "Hidden", is_active=False)
    await make_shop(session, "No videos")
    now = utcnow()
    for shop, name, minutes_ago in (
        (w.shop, "moda-old", 30),
        (other, "other", 20),
        (w.shop, "moda-new", 10),
        (hidden, "hidden", 1),
    ):
        video = await add(session, shop, name)
        video.created_at = now - timedelta(minutes=minutes_ago)
    await session.flush()

    body = (await client.get("/api/v1/videos/shops")).json()
    assert body["total"] == 2
    assert [(i["shop"]["name"], [v["path"] for v in i["videos"]]) for i in body["items"]] == [
        ("Moda Line", ["moda-new.mp4", "moda-old.mp4"]),
        ("Other", ["other.mp4"]),
    ]
    page = (await client.get("/api/v1/videos/shops", params={"limit": 1, "offset": 1})).json()
    assert ([i["shop"]["name"] for i in page["items"]], page["total"]) == (["Other"], 2)


@pytest.mark.parametrize("status", ["pending", "rejected"])
async def test_unapproved_is_not_public(client, session, seller_world, status):
    w = seller_world
    await add(session, w.shop, "shown")
    await add(session, w.shop, "waiting", status)
    await add(session, await make_shop(session, "Other"), "only", status)

    for url in ("/api/v1/videos", f"/api/v1/shops/{w.shop.id}/videos"):
        body = (await client.get(url)).json()
        assert ([v["path"] for v in body["items"]], body["total"]) == (["shown.mp4"], 1)
    body = (await client.get("/api/v1/videos/shops")).json()
    assert body["total"] == 1
    assert [v["path"] for v in body["items"][0]["videos"]] == ["shown.mp4"]

    mine = (await client.get(f"/api/v1/seller/shops/{w.shop.id}/videos", headers=w.sh)).json()
    assert [v["status"] for v in mine["items"]] == [status, "approved"]


async def test_admin_rejects(client, session, seller_world):
    w = seller_world
    video = await add(session, w.shop, status="pending")
    await add(session, w.shop, "shown")
    queue = (await client.get("/api/v1/admin/videos?status=pending", headers=w.ah)).json()
    assert ([v["id"] for v in queue["items"]], queue["total"]) == ([video.id], 1)

    url = f"/api/v1/admin/videos/{video.id}"
    body = {"comment": "чужой логотип"}
    assert (await client.post(f"{url}/reject", json=body, headers=w.sh)).status_code == 403
    assert (await client.post(f"{url}/approve", headers=w.sh)).status_code == 403
    assert (await client.post(f"{url}/reject", json={}, headers=w.ah)).status_code == 422
    r = await client.post(f"{url}/reject", json=body, headers=w.ah)
    assert r.status_code == 200, r.text
    assert (r.json()["status"], r.json()["admin_comment"]) == ("rejected", "чужой логотип")

    mine = (await client.get(f"/api/v1/seller/shops/{w.shop.id}/videos", headers=w.sh)).json()
    assert mine["items"][1]["admin_comment"] == "чужой логотип"

    r = await client.post(f"{url}/approve", headers=w.ah)
    assert (r.status_code, r.json()["detail"]) == (409, "already_reviewed")
    r = await client.post("/api/v1/admin/videos/999999/approve", headers=w.ah)
    assert (r.status_code, r.json()["detail"]) == (404, "video_not_found")
