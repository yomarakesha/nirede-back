import io

import pytest
from PIL import Image

from app.storage import LocalStorage, get_storage
from tests.factories import auth_headers, make_admin, make_user


@pytest.fixture
def storage(app, tmp_path):
    st = LocalStorage(tmp_path, "/media")
    app.dependency_overrides[get_storage] = lambda: st
    return st


def _png(w: int, h: int) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (w, h), "green").save(buf, "PNG")
    return buf.getvalue()


async def test_upload_png_returns_webp_path(client, session, storage, tmp_path):
    h = auth_headers(await make_admin(session))
    files = {"file": ("big.png", _png(2000, 1000), "image/png")}
    r = await client.post("/api/v1/admin/uploads", files=files, headers=h)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["path"].endswith(".webp")
    assert body["url"] == f"/media/{body['path']}"
    with Image.open(tmp_path / body["path"]) as img:
        assert img.size == (1600, 800)


async def test_reject_non_image(client, session, storage):
    h = auth_headers(await make_admin(session))
    files = {"file": ("a.txt", b"hello", "text/plain")}
    r = await client.post("/api/v1/admin/uploads", files=files, headers=h)
    assert r.status_code == 422
    assert r.json()["detail"] == "invalid_image"


async def test_reject_fake_image_bytes(client, session, storage):
    h = auth_headers(await make_admin(session))
    files = {"file": ("a.png", b"not really a png", "image/png")}
    r = await client.post("/api/v1/admin/uploads", files=files, headers=h)
    assert r.status_code == 422
    assert r.json()["detail"] == "invalid_image"


async def test_reject_too_large(client, session, storage):
    h = auth_headers(await make_admin(session))
    files = {"file": ("big.png", b"\0" * (5 * 1024 * 1024 + 1), "image/png")}
    r = await client.post("/api/v1/admin/uploads", files=files, headers=h)
    assert r.status_code == 422
    assert r.json()["detail"] == "image_too_large"


async def test_user_uploads_only_through_seller_endpoint(client, session, storage):
    """A user uploads the logo and photos of "Добавить магазин" before becoming a seller."""
    h = auth_headers(await make_user(session))
    files = {"file": ("a.png", _png(10, 10), "image/png")}
    r = await client.post("/api/v1/admin/uploads", files=files, headers=h)
    assert r.status_code == 403
    r = await client.post("/api/v1/seller/uploads", files=files, headers=h)
    assert r.status_code == 201
    assert (await client.post("/api/v1/seller/uploads", files=files)).status_code == 401


async def test_seller_can_upload(client, session, storage):
    h = auth_headers(await make_user(session, role="seller"))
    files = {"file": ("a.png", _png(10, 10), "image/png")}
    r = await client.post("/api/v1/seller/uploads", files=files, headers=h)
    assert r.status_code == 201


async def test_reject_huge_pixel_count(client, session, storage):
    # 12000x12000 single-colour PNG compresses to a few hundred KB but decodes to ~430 MB.
    h = auth_headers(await make_admin(session))
    buf = io.BytesIO()
    Image.new("1", (12000, 12000)).save(buf, "PNG")
    assert len(buf.getvalue()) < 5 * 1024 * 1024
    files = {"file": ("bomb.png", buf.getvalue(), "image/png")}
    r = await client.post("/api/v1/admin/uploads", files=files, headers=h)
    assert r.status_code == 422
    assert r.json()["detail"] == "image_too_large"


MP4 = b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 64
WEBM = b"\x1a\x45\xdf\xa3" + b"\x00" * 64


@pytest.mark.parametrize(
    ("name", "data", "content_type", "ext"),
    [("clip.mp4", MP4, "video/mp4", "mp4"), ("clip.webm", WEBM, "video/webm", "webm")],
)
async def test_upload_video(client, session, storage, tmp_path, name, data, content_type, ext):
    h = auth_headers(await make_admin(session))
    files = {"file": (name, data, content_type)}
    r = await client.post("/api/v1/admin/uploads/video", files=files, headers=h)
    assert r.status_code == 201, r.text
    path = r.json()["path"]
    assert path.endswith(f".{ext}")
    assert (tmp_path / path).read_bytes() == data


async def test_seller_can_upload_video(client, session, storage):
    h = auth_headers(await make_user(session, role="seller"))
    files = {"file": ("clip.mp4", MP4, "video/mp4")}
    r = await client.post("/api/v1/seller/uploads/video", files=files, headers=h)
    assert r.status_code == 201, r.text


async def test_only_seller_uploads_video(client, session, storage):
    files = {"file": ("clip.mp4", MP4, "video/mp4")}
    r = await client.post("/api/v1/seller/uploads/video", files=files)
    assert r.status_code == 401
    h = auth_headers(await make_user(session))
    r = await client.post("/api/v1/seller/uploads/video", files=files, headers=h)
    assert r.status_code == 403


@pytest.mark.parametrize(
    ("data", "content_type"),
    [(b"hello", "text/plain"), (b"not a video at all", "video/mp4"), (MP4, "video/webm")],
)
async def test_reject_invalid_video(client, session, storage, data, content_type):
    h = auth_headers(await make_admin(session))
    files = {"file": ("clip", data, content_type)}
    r = await client.post("/api/v1/admin/uploads/video", files=files, headers=h)
    assert r.status_code == 422
    assert r.json()["detail"] == "invalid_video"


async def test_reject_too_large_video(client, session, storage, monkeypatch):
    from app import storage as storage_module

    monkeypatch.setattr(storage_module, "VIDEO_MAX_BYTES", len(MP4) - 1)
    h = auth_headers(await make_admin(session))
    files = {"file": ("clip.mp4", MP4, "video/mp4")}
    r = await client.post("/api/v1/admin/uploads/video", files=files, headers=h)
    assert r.status_code == 422
    assert r.json()["detail"] == "video_too_large"
