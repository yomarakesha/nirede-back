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
    coat = await make_category(session, "Пальто")
    body = {
        "name": "Elegance",
        "locations": [{"mall_id": mall.id, "floor": 2, "number": "214"}],
        "category_ids": [coat.id],
    }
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


async def test_owner_chooses_main_category(client, session, seller_world):
    w = seller_world
    shoes = await make_category(session, "Обувь")
    boots = await make_category(session, "Сапоги", shoes)
    url = f"/api/v1/seller/shops/{w.shop.id}"
    body = {"category_ids": [w.coat.id, boots.id], "main_category_id": shoes.id}
    r = await client.patch(url, json=body, headers=w.sh)
    assert r.status_code == 200, r.text
    assert r.json()["main_category"]["id"] == shoes.id
    public = (await client.get(f"/api/v1/shops/{w.shop.id}")).json()
    assert public["main_category"]["id"] == shoes.id

    # The shop stops selling shoes: the choice no longer fits and is ignored.
    r = await client.patch(url, json={"category_ids": [w.coat.id]}, headers=w.sh)
    assert r.json()["main_category"]["name_ru"] == "Женщинам"


async def test_main_category_null_is_automatic(client, session, seller_world):
    w = seller_world
    shoes = await make_category(session, "Обувь")
    url = f"/api/v1/admin/shops/{w.shop.id}"
    body = {"category_ids": [w.coat.id, shoes.id], "main_category_id": shoes.id}
    assert (await client.patch(url, json=body, headers=w.ah)).json()["main_category"][
        "id"
    ] == shoes.id
    r = await client.patch(url, json={"main_category_id": None}, headers=w.ah)
    assert r.json()["main_category"]["name_ru"] == "Женщинам"


async def test_main_category_must_be_a_root_the_shop_sells(client, session, seller_world):
    w = seller_world
    shoes = await make_category(session, "Обувь")
    url = f"/api/v1/seller/shops/{w.shop.id}"
    # Another root, the shop's own subcategory (not a root), an unknown id.
    for main_id in (shoes.id, w.coat.id, 999999):
        r = await client.patch(url, json={"main_category_id": main_id}, headers=w.sh)
        assert r.status_code == 422, main_id
        assert r.json()["detail"] == "main_category_not_sold_by_shop"


async def test_automatic_main_category_survives_catalog_reorder(client, session, seller_world):
    w = seller_world
    shoes = await make_category(session, "Обувь", sort_order=5)
    url = f"/api/v1/seller/shops/{w.shop.id}"
    r = await client.patch(url, json={"category_ids": [w.coat.id, shoes.id]}, headers=w.sh)
    assert r.json()["main_category"]["name_ru"] == "Женщинам"
    shoes.sort_order = -1
    await session.flush()
    body = (await client.get(f"/api/v1/shops/{w.shop.id}")).json()
    assert body["main_category"]["name_ru"] == "Женщинам"


async def test_inactive_main_category(client, session, seller_world):
    w = seller_world
    shoes = await make_category(session, "Обувь")
    url = f"/api/v1/seller/shops/{w.shop.id}"
    body = {"category_ids": [w.coat.id, shoes.id], "main_category_id": shoes.id}
    assert (await client.patch(url, json=body, headers=w.sh)).status_code == 200
    shoes.is_active = False
    await session.flush()
    # Hidden later: another active root is shown. Chosen while hidden: refused.
    public = (await client.get(f"/api/v1/shops/{w.shop.id}")).json()
    assert public["main_category"]["name_ru"] == "Женщинам"
    r = await client.patch(url, json={"main_category_id": shoes.id}, headers=w.sh)
    assert (r.status_code, r.json()["detail"]) == (422, "main_category_not_sold_by_shop")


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
