"""'Добавить магазин': a shop sent from the app is an application until an admin approves it."""

from tests.factories import auth_headers, make_mall, make_user, make_women_tree


async def _setup(session):
    user = await make_user(session, phone="+99365000077")
    mall = await make_mall(session)
    bazaar = await make_mall(session, "Толкучка", kind="bazaar")
    _, _, coat = await make_women_tree(session)
    return user, auth_headers(user), mall, bazaar, coat


def _body(location, category_id, **kw):
    return {
        "name": "Moda Line TM",
        "location": location,
        "category_ids": [category_id],
        "logo": "logo.webp",
        "photos": ["front.webp"],
        "phones": ["+99365555555", "+99362112233"],
        "instagram": "@modaline.tm",
        **kw,
    }


async def test_application_flow(client, session, seller_world):
    w = seller_world
    user, h, mall, _, coat = await _setup(session)
    r = await client.post(
        "/api/v1/me/shops",
        json=_body({"mall_id": mall.id, "floor": 2, "number": "187"}, coat.id),
        headers=h,
    )
    assert r.status_code == 201, r.text
    shop = r.json()
    assert shop["status"] == "pending"
    assert shop["owner_id"] == user.id
    assert (await client.get(f"/api/v1/shops/{shop['id']}")).status_code == 404

    mine = (await client.get("/api/v1/me/shops", headers=h)).json()
    assert [(s["id"], s["status"]) for s in mine] == [(shop["id"], "pending")]
    r = await client.post("/api/v1/me/shops", json=_body({"address": "x"}, coat.id), headers=h)
    assert r.status_code == 409
    assert r.json()["detail"] == "application_pending"

    pending = await client.get("/api/v1/admin/shops", params={"status": "pending"}, headers=w.ah)
    assert [s["id"] for s in pending.json()["items"]] == [shop["id"]]
    r = await client.post(f"/api/v1/admin/shops/{shop['id']}/approve", headers=w.ah)
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "approved"
    assert (await client.get(f"/api/v1/shops/{shop['id']}")).status_code == 200
    await session.refresh(user)
    assert user.role == "seller"
    r = await client.post(f"/api/v1/admin/shops/{shop['id']}/approve", headers=w.ah)
    assert r.status_code == 409


async def test_reject_with_comment(client, session, seller_world):
    w = seller_world
    _, h, _, bazaar, coat = await _setup(session)
    r = await client.post(
        "/api/v1/me/shops",
        json=_body({"mall_id": bazaar.id, "row": "12", "number": "48"}, coat.id),
        headers=h,
    )
    shop_id = r.json()["id"]
    r = await client.post(
        f"/api/v1/admin/shops/{shop_id}/reject", json={"comment": "нет фото"}, headers=w.ah
    )
    assert r.json()["status"] == "rejected"
    [mine] = (await client.get("/api/v1/me/shops", headers=h)).json()
    assert (mine["status"], mine["admin_comment"]) == ("rejected", "нет фото")


async def test_standalone_needs_pin(client, session):
    _, h, _, _, coat = await _setup(session)
    r = await client.post(
        "/api/v1/me/shops", json=_body({"address": "пр. Махтумкули, 72"}, coat.id), headers=h
    )
    assert r.status_code == 422
    assert r.json()["detail"] == "pin_required"
    r = await client.post(
        "/api/v1/me/shops",
        json=_body({"address": "пр. Махтумкули, 72", "lat": 37.93, "lng": 58.38}, coat.id),
        headers=h,
    )
    assert r.status_code == 201, r.text


async def test_application_needs_category_and_phone(client, session):
    _, h, mall, _, coat = await _setup(session)
    loc = {"mall_id": mall.id, "floor": 1, "number": "1"}
    for extra in ({"category_ids": []}, {"phones": []}):
        r = await client.post("/api/v1/me/shops", json=_body(loc, coat.id, **extra), headers=h)
        assert r.status_code == 422, extra


async def test_guest_cannot_apply(client, session):
    _, _, mall, _, coat = await _setup(session)
    r = await client.post(
        "/api/v1/me/shops", json=_body({"mall_id": mall.id, "floor": 1, "number": "1"}, coat.id)
    )
    assert r.status_code == 401


async def test_owner_edits_shop_directly(client, seller_world):
    w = seller_world
    r = await client.patch(
        f"/api/v1/seller/shops/{w.shop.id}",
        json={"description": "Новое описание", "phones": ["+99365111111"], "imo": "+99365111111"},
        headers=w.sh,
    )
    assert r.status_code == 200, r.text
    public = (await client.get(f"/api/v1/shops/{w.shop.id}")).json()
    assert public["description"] == "Новое описание"
    assert public["phones"] == ["+99365111111"]


async def test_owner_cannot_touch_locations_or_visibility(client, seller_world):
    w = seller_world
    for body in ({"is_active": False}, {"locations": []}):
        r = await client.patch(f"/api/v1/seller/shops/{w.shop.id}", json=body, headers=w.sh)
        assert r.status_code == 422, body
