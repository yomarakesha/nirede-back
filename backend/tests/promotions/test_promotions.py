from datetime import timedelta

from app.timeutil import utcnow
from tests.factories import (
    auth_headers,
    make_admin,
    make_category,
    make_mall,
    make_promotion,
    make_shop,
    make_women_tree,
)


async def _world(session):
    berkarar = await make_mall(session, "Беркарар")
    arkach = await make_mall(session, "Аркач")
    root, outer, coat = await make_women_tree(session)
    moda = await make_shop(
        session, "Moda Line", mall=berkarar, floor=2, number="214", premium=True, categories=[coat]
    )
    zamana = await make_shop(
        session, "Zamana", mall=arkach, floor=1, number="24", categories=[outer, coat]
    )
    return berkarar, arkach, moda, zamana, root, coat


def _body(shop_id, category_id, **kw):
    now = utcnow()
    return {
        "shop_id": shop_id,
        "kind": "discount",
        "discount_percent": 25,
        "category_id": category_id,
        "title": "Зимняя коллекция",
        "description": "Шубы и пальто со скидкой",
        "starts_at": (now - timedelta(hours=1)).isoformat(),
        "ends_at": (now + timedelta(days=7)).isoformat(),
        **kw,
    }


def _desc(body):
    return [p["description"] for p in body["items"]]


async def test_admin_created_is_public_with_built_texts(client, session):
    h = auth_headers(await make_admin(session))
    *_, zamana, root, coat = await _world(session)
    r = await client.post("/api/v1/admin/promotions", json=_body(zamana.id, coat.id), headers=h)
    assert r.status_code == 201, r.text
    assert r.json()["status"] == "approved"
    [item] = (await client.get("/api/v1/promotions")).json()["items"]
    assert item["shop"]["name"] == "Zamana"
    assert (item["badge_ru"], item["badge_tk"]) == ("−25%", "−25%")
    assert item["title"] == "Зимняя коллекция"
    assert item["title_ru"] == "Скидка −25% · Пальто"
    assert item["title_tk"] == "Arzanladyş −25% · Palto"
    assert item["category"]["id"] == coat.id
    assert item["root_category"]["id"] == root.id
    assert item["shop"]["promotion"] == {
        "id": item["id"],
        "kind": "discount",
        "discount_percent": 25,
    }


async def test_promo_kind_has_no_percent(client, session):
    h = auth_headers(await make_admin(session))
    *_, zamana, _, coat = await _world(session)
    body = _body(zamana.id, coat.id, kind="promo", discount_percent=None)
    r = await client.post("/api/v1/admin/promotions", json=body, headers=h)
    assert r.status_code == 201, r.text
    assert (r.json()["badge_ru"], r.json()["title_ru"]) == ("Акция", "Акция · Пальто")
    body = _body(zamana.id, coat.id, kind="promo", discount_percent=10)
    assert (await client.post("/api/v1/admin/promotions", json=body, headers=h)).status_code == 422
    body = _body(zamana.id, coat.id, discount_percent=None)
    assert (await client.post("/api/v1/admin/promotions", json=body, headers=h)).status_code == 422


async def test_category_must_be_sold_by_shop(client, session):
    h = auth_headers(await make_admin(session))
    *_, zamana, root, coat = await _world(session)
    shoes = await make_category(session, "Обувь")
    # Zamana sells "Верхняя одежда" and "Пальто"; the root above them fits too.
    for cat, code in ((coat, 201), (root, 201), (shoes, 422)):
        r = await client.post("/api/v1/admin/promotions", json=_body(zamana.id, cat.id), headers=h)
        assert r.status_code == code, (cat.name_ru, r.text)
    assert r.json()["detail"] == "category_not_sold_by_shop"


async def test_pending_not_public(client, session):
    *_, zamana, _, _ = await _world(session)
    await make_promotion(session, zamana, status="pending")
    body = (await client.get("/api/v1/promotions")).json()
    assert body == {"featured": None, "items": []}


async def test_expired_and_future_hidden(client, session):
    *_, zamana, _, _ = await _world(session)
    now = utcnow()
    await make_promotion(
        session,
        zamana,
        description="old",
        starts_at=now - timedelta(days=9),
        ends_at=now - timedelta(days=1),
    )
    await make_promotion(
        session,
        zamana,
        description="soon",
        starts_at=now + timedelta(days=1),
        ends_at=now + timedelta(days=9),
    )
    await make_promotion(session, zamana, description="now")
    assert _desc((await client.get("/api/v1/promotions")).json()) == ["now"]


async def test_featured_is_premium_shop_promo(client, session):
    _, _, moda, zamana, _, _ = await _world(session)
    await make_promotion(session, zamana, description="Трикотаж")
    await make_promotion(session, moda, description="Пальто и пуховики")
    body = (await client.get("/api/v1/promotions")).json()
    assert body["featured"]["description"] == "Пальто и пуховики"
    assert body["featured"]["shop"]["is_premium"] is True
    assert _desc(body) == ["Трикотаж"]


async def test_items_ordered_by_end(client, session):
    *_, zamana, _, _ = await _world(session)
    now = utcnow()
    await make_promotion(session, zamana, description="late", ends_at=now + timedelta(days=20))
    await make_promotion(session, zamana, description="early", ends_at=now + timedelta(days=2))
    assert _desc((await client.get("/api/v1/promotions")).json()) == ["early", "late"]


async def test_filter_by_mall_and_category(client, session):
    berkarar, arkach, moda, zamana, root, coat = await _world(session)
    await make_promotion(session, moda, coat, description="A")
    await make_promotion(session, zamana, description="B")
    body = (await client.get("/api/v1/promotions", params={"mall_id": arkach.id})).json()
    assert body["featured"] is None
    assert _desc(body) == ["B"]
    shoes = await make_category(session, "Обувь")
    r = await client.get("/api/v1/promotions", params={"category_id": shoes.id})
    assert r.json() == {"featured": None, "items": []}
    # A chip covers its subcategories.
    body = (await client.get("/api/v1/promotions", params={"category_id": root.id})).json()
    assert sorted([body["featured"]["description"], *_desc(body)]) == ["A", "B"]


async def test_parent_category_discount_shows_only_where_shop_sells(client, session):
    *_, zamana, root, coat = await _world(session)
    skirts = await make_category(session, "Юбки", root)
    await make_promotion(session, zamana, root, description="Вся одежда")
    for cat, expected in ((root, ["Вся одежда"]), (coat, ["Вся одежда"]), (skirts, [])):
        body = (await client.get("/api/v1/promotions", params={"category_id": cat.id})).json()
        assert _desc(body) == expected, cat.name_ru


async def test_seller_discounts_whole_main_category(client, session, seller_world):
    w = seller_world
    root = (await client.get(f"/api/v1/shops/{w.shop.id}")).json()["main_category"]
    body = _body(None, root["id"])
    del body["shop_id"]
    r = await client.post(f"/api/v1/seller/shops/{w.shop.id}/promotions", json=body, headers=w.sh)
    assert r.status_code == 201, r.text
    assert r.json()["title_ru"] == "Скидка −25% · Женщинам"


async def test_public_card(client, session):
    *_, zamana, _, _ = await _world(session)
    promo = await make_promotion(session, zamana)
    hidden = await make_promotion(session, zamana, status="pending")
    r = await client.get(f"/api/v1/promotions/{promo.id}")
    assert r.status_code == 200
    assert r.json()["shop"]["name"] == "Zamana"
    assert (await client.get(f"/api/v1/promotions/{hidden.id}")).status_code == 404


async def test_inactive_shop_promo_hidden(client, session):
    *_, zamana, _, _ = await _world(session)
    await make_promotion(session, zamana)
    zamana.is_active = False
    await session.flush()
    assert (await client.get("/api/v1/promotions")).json()["items"] == []


async def test_ends_before_starts_422(client, session):
    h = auth_headers(await make_admin(session))
    *_, zamana, _, coat = await _world(session)
    now = utcnow()
    body = _body(
        zamana.id,
        coat.id,
        starts_at=now.isoformat(),
        ends_at=(now - timedelta(days=1)).isoformat(),
    )
    r = await client.post("/api/v1/admin/promotions", json=body, headers=h)
    assert r.status_code == 422


async def test_approve_then_public(client, session):
    h = auth_headers(await make_admin(session))
    *_, zamana, _, _ = await _world(session)
    promo = await make_promotion(session, zamana, status="pending")
    r = await client.get("/api/v1/admin/promotions", params={"status": "pending"}, headers=h)
    assert [p["id"] for p in r.json()["items"]] == [promo.id]
    r = await client.post(f"/api/v1/admin/promotions/{promo.id}/approve", headers=h)
    assert r.status_code == 200
    assert r.json()["status"] == "approved"
    assert len((await client.get("/api/v1/promotions")).json()["items"]) == 1
    r = await client.post(f"/api/v1/admin/promotions/{promo.id}/approve", headers=h)
    assert r.status_code == 409


async def test_reject_with_comment(client, session):
    h = auth_headers(await make_admin(session))
    *_, zamana, _, _ = await _world(session)
    promo = await make_promotion(session, zamana, status="pending")
    r = await client.post(
        f"/api/v1/admin/promotions/{promo.id}/reject", json={"comment": "нет фото"}, headers=h
    )
    assert r.status_code == 200
    assert r.json()["status"] == "rejected"
    assert r.json()["admin_comment"] == "нет фото"


async def test_admin_update_and_delete(client, session):
    h = auth_headers(await make_admin(session))
    *_, zamana, _, _ = await _world(session)
    promo = await make_promotion(session, zamana)
    url = f"/api/v1/admin/promotions/{promo.id}"
    r = await client.patch(url, json={"kind": "promo"}, headers=h)
    assert r.status_code == 200, r.text
    assert (r.json()["kind"], r.json()["discount_percent"]) == ("promo", None)
    r = await client.patch(url, json={"discount_percent": 10}, headers=h)
    assert r.status_code == 422
    assert r.json()["detail"] == "discount_percent_not_allowed"
    r = await client.patch(url, json={"shop_id": 1}, headers=h)
    assert r.status_code == 422
    assert (await client.delete(url, headers=h)).status_code == 204


async def test_admin_patch_promotion_null_start_422(client, session, seller_world):
    w = seller_world
    promo = await make_promotion(session, w.shop)
    r = await client.patch(
        f"/api/v1/admin/promotions/{promo.id}", json={"starts_at": None}, headers=w.ah
    )
    assert r.status_code == 422


async def test_title_and_description_limits(client, session):
    h = auth_headers(await make_admin(session))
    *_, zamana, _, coat = await _world(session)
    url = "/api/v1/admin/promotions"
    for kw, code in (
        ({"title": " 1+1 = 3 на свитера "}, 201),
        ({"title": "a" * 40, "description": "b" * 500}, 201),
        ({"title": "a" * 41}, 422),
        ({"title": "  "}, 422),
        ({"description": "b" * 501}, 422),
        ({"title": None}, 422),
    ):
        r = await client.post(url, json=_body(zamana.id, coat.id, **kw), headers=h)
        assert r.status_code == code, (kw, r.text)
    body = _body(zamana.id, coat.id)
    del body["title"]
    assert (await client.post(url, json=body, headers=h)).status_code == 422
    titles = [p["title"] for p in (await client.get("/api/v1/promotions")).json()["items"]]
    assert "1+1 = 3 на свитера" in titles


async def test_category_defaults_to_main_category(client, session, seller_world):
    w = seller_world
    root = (await client.get(f"/api/v1/shops/{w.shop.id}")).json()["main_category"]
    body = _body(None, None)
    del body["shop_id"], body["category_id"]
    r = await client.post(f"/api/v1/seller/shops/{w.shop.id}/promotions", json=body, headers=w.sh)
    assert r.status_code == 201, r.text
    assert r.json()["category"]["id"] == root["id"]


async def test_category_change_moves_promotions_to_main_category(client, session, seller_world):
    w = seller_world
    shoes_root = await make_category(session, "Обувь")
    boots = await make_category(session, "Сапоги", parent=shoes_root)
    on_coat = await make_promotion(session, w.shop, w.coat)
    r = await client.patch(
        f"/api/v1/seller/shops/{w.shop.id}",
        json={"category_ids": [boots.id]},
        headers=w.sh,
    )
    assert r.status_code == 200, r.text
    await session.refresh(on_coat)
    assert on_coat.category_id == shoes_root.id


async def test_admin_category_defaults_to_main_category(client, session):
    h = auth_headers(await make_admin(session))
    *_, zamana, root, _ = await _world(session)
    body = _body(zamana.id, None)
    del body["category_id"]
    r = await client.post("/api/v1/admin/promotions", json=body, headers=h)
    assert r.status_code == 201, r.text
    assert r.json()["category"]["id"] == root.id


async def test_category_required_for_shop_without_categories(client, session):
    h = auth_headers(await make_admin(session))
    bare = await make_shop(session, "Bare", mall=await make_mall(session), floor=1)
    body = _body(bare.id, None)
    del body["category_id"]
    r = await client.post("/api/v1/admin/promotions", json=body, headers=h)
    assert (r.status_code, r.json()["detail"]) == (422, "category_required")


async def test_admin_patch_title(client, session):
    h = auth_headers(await make_admin(session))
    *_, zamana, _, _ = await _world(session)
    promo = await make_promotion(session, zamana)
    url = f"/api/v1/admin/promotions/{promo.id}"
    r = await client.patch(url, json={"title": " Новогодняя распродажа "}, headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["title"] == "Новогодняя распродажа"
    for title in ("a" * 41, "  ", None):
        r = await client.patch(url, json={"title": title}, headers=h)
        assert r.status_code == 422, (title, r.text)
