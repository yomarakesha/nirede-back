"""Shop profile fields from the 2.0 redesign: tagline, description, socials, main category."""

from tests.factories import (
    auth_headers,
    make_admin,
    make_category,
    make_city,
    make_mall,
    make_shop,
    make_women_tree,
)


async def _create(client, session, **fields):
    h = auth_headers(await make_admin(session))
    mall = await make_mall(session, await make_city(session))
    body = {"name": "Elegance", "locations": [{"mall_id": mall.id, "floor": 2, "number": "214"}]}
    return await client.post("/api/v1/admin/shops", json={**body, **fields}, headers=h)


async def test_profile_fields_round_trip(client, session):
    r = await _create(
        client,
        session,
        tagline_ru="Женская одежда",
        tagline_tk="Aýal eşikleri",
        description_ru="Пальто, платья и деловые костюмы.",
        instagram="@elegance.ashgabat",
        tiktok=" elegance.tm ",
        photos=["a.webp", "clip.mp4"],
    )
    assert r.status_code == 201, r.text
    shop_id = r.json()["id"]

    data = (await client.get(f"/api/v1/shops/{shop_id}")).json()
    assert data["tagline_ru"] == "Женская одежда"
    assert data["description_ru"] == "Пальто, платья и деловые костюмы."
    assert data["description_tk"] is None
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
    mall = await make_mall(session, await make_city(session))
    shop = await make_shop(session, "Elegance", mall=mall, floor=1, number="1", categories=[coat])

    data = (await client.get(f"/api/v1/shops/{shop.id}")).json()
    assert data["main_category"]["id"] == root.id


async def test_main_category_root_itself_and_none(client, session):
    root = await make_category(session, "Обувь", subtitle_ru="Кроссовки, туфли")
    mall = await make_mall(session, await make_city(session))
    rooted = await make_shop(session, "Step", mall=mall, floor=1, number="1", categories=[root])
    bare = await make_shop(session, "Bare", mall=mall, floor=1, number="2")

    data = (await client.get(f"/api/v1/shops/{rooted.id}")).json()
    assert data["main_category"]["slug"] == root.slug
    assert data["main_category"]["subtitle_ru"] == "Кроссовки, туфли"
    assert (await client.get(f"/api/v1/shops/{bare.id}")).json()["main_category"] is None


async def test_main_category_hidden_when_root_inactive(client, session):
    root, _, coat = await make_women_tree(session)
    root.is_active = False
    mall = await make_mall(session, await make_city(session))
    shop = await make_shop(session, "Elegance", mall=mall, floor=1, number="1", categories=[coat])

    assert (await client.get(f"/api/v1/shops/{shop.id}")).json()["main_category"] is None


async def test_profile_fields_go_through_change_request(client, session):
    from app.modules.users.models import User

    mall = await make_mall(session, await make_city(session))
    shop = await make_shop(session, "Elegance", mall=mall, floor=1, number="1", premium=True)
    seller = User(phone="+99365999999", role="seller")
    session.add(seller)
    await session.flush()
    shop.owner_id = seller.id
    await session.flush()

    r = await client.post(
        f"/api/v1/seller/shops/{shop.id}/change-requests",
        json={"description_ru": "Новое описание", "instagram": "@new.handle"},
        headers=auth_headers(seller),
    )
    assert r.status_code == 201, r.text
    assert r.json()["payload"] == {"description_ru": "Новое описание", "instagram": "new.handle"}
