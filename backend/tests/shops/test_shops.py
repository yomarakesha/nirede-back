from datetime import timedelta
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from app.modules.shops.models import ShopLocation, Subscription
from app.timeutil import utcnow
from tests.factories import (
    add_location,
    auth_headers,
    make_admin,
    make_category,
    make_mall,
    make_shop,
    make_women_tree,
)


async def _setup(session):
    admin = await make_admin(session)
    mall = await make_mall(session)
    rows = await make_mall(session, "Толкучка")
    _, _, coat = await make_women_tree(session)
    return auth_headers(admin), mall, rows, coat


STANDALONE = {"address": "пр. Махтумкули, 72", "lat": "37.93", "lng": "58.38"}


def _in_mall(mall, **kw) -> dict:
    return {"mall_id": mall.id, "floor": 1, "number": "1", **kw}


async def test_create_in_mall_shop(client, session):
    h, mall, _, coat = await _setup(session)
    body = {
        "name": "Moda Line",
        "locations": [_in_mall(mall, floor=2, number="214", address="ignored")],
        "category_ids": [coat.id],
        "photos": ["a.webp", "b.webp"],
        "phones": ["+993 65 55 55 55", "862112233"],
        "telegram": "@modaline",
        "imo": "+99365555555",
    }
    r = await client.post("/api/v1/admin/shops", json=body, headers=h)
    assert r.status_code == 201, r.text
    data = r.json()
    [loc] = data["locations"]
    assert loc["mall"]["id"] == mall.id
    assert loc["address"] is None
    # A place in a mall shows the mall's pin.
    assert (loc["lat"], loc["lng"]) == (37.9137, 58.3797)
    assert data["phones"] == ["+99365555555", "+99362112233"]
    assert (data["telegram"], data["imo"]) == ("modaline", "+99365555555")
    assert data["status"] == "approved"
    assert (loc["floor"], loc["number"]) == (2, "214")
    assert [c["name_ru"] for c in data["categories"]] == ["Пальто"]
    assert [p["path"] for p in data["photos"]] == ["a.webp", "b.webp"]


async def test_create_with_several_locations(client, session):
    h, mall, rows, coat = await _setup(session)
    body = {
        "name": "Moda Line",
        "locations": [
            _in_mall(mall, floor=2, number="214"),
            {"mall_id": rows.id, "floor": 1, "number": "14-32"},
            STANDALONE,
        ],
        "category_ids": [coat.id],
    }
    r = await client.post("/api/v1/admin/shops", json=body, headers=h)
    assert r.status_code == 201, r.text
    locs = r.json()["locations"]
    assert [loc["mall"]["id"] if loc["mall"] else None for loc in locs] == [mall.id, rows.id, None]
    assert locs[2]["address"] == "пр. Махтумкули, 72"
    assert (locs[2]["lat"], locs[2]["lng"]) == (37.93, 58.38)


@pytest.mark.parametrize("locations", [None, []])
async def test_create_requires_location(client, session, locations):
    h, *_ = await _setup(session)
    body = {"name": "X"} if locations is None else {"name": "X", "locations": locations}
    r = await client.post("/api/v1/admin/shops", json=body, headers=h)
    assert r.status_code == 422


@pytest.mark.parametrize(
    ("extra", "detail"),
    [
        ({"number": "1"}, "floor_required"),
        ({"floor": 1}, "number_required"),
        ({"floor": 1, "number": ""}, "number_required"),
    ],
)
async def test_location_rules(client, session, extra, detail):
    h, mall, _, _ = await _setup(session)
    r = await client.post(
        "/api/v1/admin/shops",
        json={"name": "X", "locations": [{"mall_id": mall.id, **extra}]},
        headers=h,
    )
    assert r.status_code == 422
    assert r.json()["detail"] == detail


@pytest.mark.parametrize("field", ["row", "sector"])
async def test_row_and_sector_are_gone(client, session, field):
    h, mall, _, _ = await _setup(session)
    body = {"name": "X", "locations": [_in_mall(mall, **{field: "B"})]}
    r = await client.post("/api/v1/admin/shops", json=body, headers=h)
    assert r.status_code == 422


async def test_any_bad_location_rejects_shop(client, session):
    h, mall, _, _ = await _setup(session)
    body = {"name": "X", "locations": [_in_mall(mall), {"mall_id": mall.id, "number": "2"}]}
    r = await client.post("/api/v1/admin/shops", json=body, headers=h)
    assert r.status_code == 422
    assert r.json()["detail"] == "floor_required"


async def test_standalone_requires_address(client, session):
    h, _, _, coat = await _setup(session)
    r = await client.post(
        "/api/v1/admin/shops", json={"name": "X", "locations": [{"lat": "37.9"}]}, headers=h
    )
    assert r.status_code == 422
    assert r.json()["detail"] == "address_required"
    r = await client.post(
        "/api/v1/admin/shops", json={"name": "X", "locations": [{"address": "ул. 1"}]}, headers=h
    )
    assert r.status_code == 422
    assert r.json()["detail"] == "pin_required"
    loc = {"address": "ул. 1", "lat": "37.9", "lng": "58.38"}
    body = {"name": "X", "locations": [loc], "category_ids": [coat.id]}
    r = await client.post("/api/v1/admin/shops", json=body, headers=h)
    assert r.status_code == 201, r.text
    assert r.json()["locations"][0]["mall"] is None


async def test_half_a_pin_422(client, session):
    h, *_ = await _setup(session)
    r = await client.post(
        "/api/v1/admin/shops",
        json={"name": "X", "locations": [{"address": "ул. 1", "lat": "37.9"}]},
        headers=h,
    )
    assert r.status_code == 422
    assert r.json()["detail"] == "pin_required"


async def test_unknown_category(client, session):
    h, mall, _, _ = await _setup(session)
    r = await client.post(
        "/api/v1/admin/shops",
        json={"name": "X", "locations": [_in_mall(mall)], "category_ids": [999999]},
        headers=h,
    )
    assert r.status_code == 422
    assert r.json()["detail"] == "unknown_category"


async def test_update_replaces_locations(client, session):
    h, mall, _, _ = await _setup(session)
    shop = await make_shop(session, "X", mall=mall, floor=1, number="5")
    r = await client.patch(
        f"/api/v1/admin/shops/{shop.id}", json={"locations": [STANDALONE]}, headers=h
    )
    assert r.status_code == 200, r.text
    [loc] = r.json()["locations"]
    assert loc["mall"] is None and loc["address"] == "пр. Махтумкули, 72"


@pytest.mark.parametrize("locations", [None, []])
async def test_update_cannot_remove_all_locations(client, session, locations):
    h, mall, _, _ = await _setup(session)
    shop = await make_shop(session, "X", mall=mall, floor=1)
    r = await client.patch(
        f"/api/v1/admin/shops/{shop.id}", json={"locations": locations}, headers=h
    )
    assert r.status_code == 422


async def test_update_without_locations_keeps_them(client, session):
    h, mall, _, _ = await _setup(session)
    shop = await make_shop(session, "X", mall=mall, floor=1, number="5")
    r = await client.patch(f"/api/v1/admin/shops/{shop.id}", json={"name": "Y"}, headers=h)
    assert r.status_code == 200
    assert [loc["number"] for loc in r.json()["locations"]] == ["5"]


async def test_update_replaces_categories(client, session):
    h, mall, _, coat = await _setup(session)
    boots = await make_category(session, "Сапоги")
    shop = await make_shop(session, "X", mall=mall, floor=1, categories=[coat])
    url = f"/api/v1/admin/shops/{shop.id}"
    r = await client.patch(url, json={"category_ids": [boots.id]}, headers=h)
    assert r.status_code == 200
    assert [c["id"] for c in r.json()["categories"]] == [boots.id]


async def test_approved_shop_keeps_a_category(client, session, seller_world):
    w = seller_world
    for url, h in (
        (f"/api/v1/admin/shops/{w.shop.id}", w.ah),
        (f"/api/v1/seller/shops/{w.shop.id}", w.sh),
    ):
        r = await client.patch(url, json={"category_ids": []}, headers=h)
        assert (r.status_code, r.json()["detail"]) == (409, "shop_has_no_categories")
    pending = await make_shop(session, "P", status="pending", categories=[w.coat])
    r = await client.patch(
        f"/api/v1/admin/shops/{pending.id}", json={"category_ids": []}, headers=w.ah
    )
    assert r.status_code == 200, r.text


@pytest.mark.parametrize("category_ids", [None, []])
async def test_admin_create_needs_a_category(client, session, category_ids):
    h, mall, _, _ = await _setup(session)
    body = {"name": "X", "locations": [_in_mall(mall)]}
    if category_ids is not None:
        body["category_ids"] = category_ids
    r = await client.post("/api/v1/admin/shops", json=body, headers=h)
    assert (r.status_code, r.json()["detail"]) == (409, "shop_has_no_categories")


async def test_approved_shop_keeps_a_shown_category(client, session, seller_world):
    """Only categories under a hidden root leave the shop without a main category."""
    w = seller_world
    hidden_root = await make_category(session, "Скрытая", is_active=False)
    hidden = await make_category(session, "Шарфы", hidden_root)
    url = f"/api/v1/seller/shops/{w.shop.id}"
    r = await client.patch(url, json={"category_ids": [hidden.id]}, headers=w.sh)
    assert (r.status_code, r.json()["detail"]) == (409, "shop_has_no_categories")
    r = await client.get(f"/api/v1/admin/shops/{w.shop.id}", headers=w.ah)
    assert [c["id"] for c in r.json()["categories"]] == [w.coat.id]


async def test_check_constraint_blocks_mixed_location(session):
    mall = await make_mall(session)
    shop = await make_shop(session, "X")
    session.add(
        ShopLocation(shop_id=shop.id, position=1, mall_id=mall.id, number="1", address="ул. 1")
    )
    with pytest.raises(IntegrityError):
        await session.flush()


async def test_shop_detail_premium(client, session):
    mall = await make_mall(session)
    shop = await make_shop(session, "Moda Line", mall=mall, floor=2, number="214")
    r = await client.get(f"/api/v1/shops/{shop.id}")
    assert r.status_code == 200
    assert r.json()["is_premium"] is False
    now = utcnow()
    session.add(
        Subscription(
            shop_id=shop.id,
            starts_at=now - timedelta(days=40),
            ends_at=now - timedelta(days=10),
            amount=Decimal("30"),
        )
    )
    await session.flush()
    assert (await client.get(f"/api/v1/shops/{shop.id}")).json()["is_premium"] is False
    session.add(
        Subscription(
            shop_id=shop.id,
            starts_at=now - timedelta(days=1),
            ends_at=now + timedelta(days=29),
            amount=Decimal("30"),
        )
    )
    await session.flush()
    body = (await client.get(f"/api/v1/shops/{shop.id}")).json()
    assert body["is_premium"] is True
    [loc] = body["locations"]
    assert loc["mall"]["name_ru"] == "Беркарар"
    assert loc["floor"] == 2 and loc["number"] == "214"


async def test_inactive_shop_404(client, session):
    shop = await make_shop(session, "X", is_active=False)
    assert (await client.get(f"/api/v1/shops/{shop.id}")).status_code == 404


async def test_shop_in_inactive_mall_404(client, session):
    mall = await make_mall(session, is_active=False)
    shop = await make_shop(session, "X", mall=mall, floor=1)
    assert (await client.get(f"/api/v1/shops/{shop.id}")).status_code == 404


async def test_public_detail_hides_location_in_inactive_mall(client, session):
    h, mall, _, _ = await _setup(session)
    closed = await make_mall(session, "Закрытый", is_active=False)
    shop = await make_shop(session, "X", mall=mall, floor=1)
    await add_location(session, shop, mall=closed, floor=1)
    public = (await client.get(f"/api/v1/shops/{shop.id}")).json()
    assert [loc["mall"]["id"] for loc in public["locations"]] == [mall.id]
    admin = (await client.get(f"/api/v1/admin/shops/{shop.id}", headers=h)).json()
    assert [loc["mall"]["id"] for loc in admin["locations"]] == [mall.id, closed.id]


async def test_admin_list_filters(client, session):
    h, mall, _, _ = await _setup(session)
    await make_shop(session, "Moda Line", mall=mall, floor=1)
    await make_shop(session, "Elegant", status="pending")
    r = await client.get("/api/v1/admin/shops", params={"mall_id": mall.id}, headers=h)
    assert [s["name"] for s in r.json()["items"]] == ["Moda Line"]
    r = await client.get("/api/v1/admin/shops", params={"status": "pending"}, headers=h)
    assert [s["name"] for s in r.json()["items"]] == ["Elegant"]
    r = await client.get("/api/v1/admin/shops", params={"q": "eleg"}, headers=h)
    assert [s["name"] for s in r.json()["items"]] == ["Elegant"]


async def test_admin_delete_shop(client, session):
    h, *_ = await _setup(session)
    shop = await make_shop(session, "X")
    assert (await client.delete(f"/api/v1/admin/shops/{shop.id}", headers=h)).status_code == 204


async def test_admin_patch_shop_null_name_422(client, seller_world):
    w = seller_world
    r = await client.patch(f"/api/v1/admin/shops/{w.shop.id}", json={"name": None}, headers=w.ah)
    assert r.status_code == 422


async def test_nullable_fields_can_be_cleared(client, seller_world):
    w = seller_world
    r = await client.patch(
        f"/api/v1/admin/shops/{w.shop.id}", json={"description": None}, headers=w.ah
    )
    assert r.status_code == 200
    assert r.json()["description"] is None


async def test_pending_shop_hidden(client, session):
    shop = await make_shop(session, "X", status="pending")
    assert (await client.get(f"/api/v1/shops/{shop.id}")).status_code == 404


async def test_phones_cannot_be_null(client, seller_world):
    w = seller_world
    r = await client.patch(f"/api/v1/admin/shops/{w.shop.id}", json={"phones": None}, headers=w.ah)
    assert r.status_code == 422


async def test_approved_shop_needs_an_active_category(client, session, seller_world):
    """A hidden category does not count, even under an active root."""
    w = seller_world
    root = await make_category(session, "Аксессуары")
    hidden = await make_category(session, "Шарфы", root, is_active=False)
    refused = (409, "shop_has_no_categories")
    for url, h in (
        (f"/api/v1/admin/shops/{w.shop.id}", w.ah),
        (f"/api/v1/seller/shops/{w.shop.id}", w.sh),
    ):
        r = await client.patch(url, json={"category_ids": [hidden.id]}, headers=h)
        assert (r.status_code, r.json()["detail"]) == refused
    body = {"name": "X", "locations": [_in_mall(w.mall)], "category_ids": [hidden.id]}
    r = await client.post("/api/v1/admin/shops", json=body, headers=w.ah)
    assert (r.status_code, r.json()["detail"]) == refused
    # One shown category is enough.
    r = await client.patch(
        f"/api/v1/admin/shops/{w.shop.id}",
        json={"category_ids": [hidden.id, root.id]},
        headers=w.ah,
    )
    assert r.status_code == 200, r.text
    assert r.json()["main_category"]["id"] == root.id
