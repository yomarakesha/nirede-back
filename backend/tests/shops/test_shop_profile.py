"""Shop profile fields from the 2.0 redesign: description, phones, socials, main category."""

from tests.factories import (
    auth_headers,
    make_admin,
    make_category,
    make_mall,
    make_shop,
    make_women_tree,
)


async def _create(client, session, **fields):
    h = auth_headers(await make_admin(session))
    mall = await make_mall(session)
    body = {"name": "Elegance", "locations": [{"mall_id": mall.id, "floor": 2, "number": "214"}]}
    return await client.post("/api/v1/admin/shops", json={**body, **fields}, headers=h)


async def test_profile_fields_round_trip(client, session):
    r = await _create(
        client,
        session,
        description="Пальто, платья и деловые костюмы.",
        instagram="@elegance.ashgabat",
        tiktok=" elegance.tm ",
        photos=["a.webp", "clip.mp4"],
    )
    assert r.status_code == 201, r.text
    shop_id = r.json()["id"]

    data = (await client.get(f"/api/v1/shops/{shop_id}")).json()
    assert data["description"] == "Пальто, платья и деловые костюмы."
    assert data["instagram"] == "elegance.ashgabat"
    assert data["tiktok"] == "elegance.tm"
    assert [(p["path"], p["kind"]) for p in data["photos"]] == [
        ("a.webp", "photo"),
        ("clip.mp4", "video"),
    ]


async def test_blank_handle_is_none(client, session):
    r = await _create(client, session, instagram="@", tiktok="")
    assert r.status_code == 201, r.text
    assert (r.json()["instagram"], r.json()["tiktok"]) == (None, None)


async def test_bad_handle_422(client, session):
    r = await _create(client, session, instagram="not a handle")
    assert r.status_code == 422


async def test_main_category_is_root_of_first_category(client, session):
    root, _, coat = await make_women_tree(session)
    mall = await make_mall(session)
    shop = await make_shop(session, "Elegance", mall=mall, floor=1, number="1", categories=[coat])

    data = (await client.get(f"/api/v1/shops/{shop.id}")).json()
    assert data["main_category"]["id"] == root.id


async def test_main_category_root_itself_and_none(client, session):
    root = await make_category(session, "Обувь")
    mall = await make_mall(session)
    rooted = await make_shop(session, "Step", mall=mall, floor=1, number="1", categories=[root])
    bare = await make_shop(session, "Bare", mall=mall, floor=1, number="2")

    data = (await client.get(f"/api/v1/shops/{rooted.id}")).json()
    assert data["main_category"]["slug"] == root.slug
    assert (await client.get(f"/api/v1/shops/{bare.id}")).json()["main_category"] is None


async def test_main_category_hidden_when_root_inactive(client, session):
    root, _, coat = await make_women_tree(session)
    root.is_active = False
    mall = await make_mall(session)
    shop = await make_shop(session, "Elegance", mall=mall, floor=1, number="1", categories=[coat])

    assert (await client.get(f"/api/v1/shops/{shop.id}")).json()["main_category"] is None


async def test_telegram_handle_or_phone(client, session):
    r = await _create(client, session, telegram="@moda_line")
    assert r.json()["telegram"] == "moda_line"
    shop_id = r.json()["id"]
    h = auth_headers(await make_admin(session, phone="+99361000001"))
    r = await client.patch(
        f"/api/v1/admin/shops/{shop_id}", json={"telegram": "+993 65 11 22 33"}, headers=h
    )
    assert r.json()["telegram"] == "+99365112233"


async def test_bad_imo_422(client, session):
    r = await _create(client, session, imo="abc")
    assert r.status_code == 422
