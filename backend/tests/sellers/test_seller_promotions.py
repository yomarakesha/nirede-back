from datetime import timedelta

from sqlalchemy import insert

from app.modules.users.models import favorite_shops
from app.timeutil import utcnow
from tests.factories import auth_headers, make_promotion, make_shop, make_user


def _promo(category_id, **kw):
    now = utcnow()
    return {
        "kind": "discount",
        "discount_percent": 30,
        "category_id": category_id,
        "title": "Пальто",
        "description": "Скидка на все пальто",
        "starts_at": (now - timedelta(minutes=5)).isoformat(),
        "ends_at": (now + timedelta(days=7)).isoformat(),
        **kw,
    }


async def test_seller_promotion_pending_until_admin_approves(client, session, seller_world):
    w = seller_world
    fan = await make_user(session, phone="+99365000099")
    await session.execute(insert(favorite_shops).values(user_id=fan.id, shop_id=w.shop.id))
    r = await client.post(
        f"/api/v1/seller/shops/{w.shop.id}/promotions", json=_promo(w.coat.id), headers=w.sh
    )
    assert r.status_code == 201, r.text
    promo = r.json()
    assert promo["status"] == "pending"
    assert (await client.get("/api/v1/promotions")).json()["featured"] is None
    mine = (await client.get("/api/v1/seller/promotions", headers=w.sh)).json()
    assert [p["id"] for p in mine] == [promo["id"]]

    r = await client.post(f"/api/v1/admin/promotions/{promo['id']}/approve", headers=w.ah)
    assert r.status_code == 200
    assert (await client.get("/api/v1/promotions")).json()["featured"]["id"] == promo["id"]
    feed = (await client.get("/api/v1/me/notifications", headers=auth_headers(fan))).json()
    assert feed["total"] == 1


async def test_seller_promotion_requires_subscription_and_ownership(client, session, seller_world):
    w = seller_world
    free = await make_shop(
        session, "Free", mall=w.mall, floor=1, owner_id=w.seller.id, categories=[w.coat]
    )
    url = f"/api/v1/seller/shops/{free.id}/promotions"
    r = await client.post(url, json=_promo(w.coat.id), headers=w.sh)
    assert r.status_code == 403
    assert r.json()["detail"] == "subscription_required"
    stranger = await make_shop(session, "Stranger", mall=w.mall, floor=1)
    r = await client.post(
        f"/api/v1/seller/shops/{stranger.id}/promotions", json=_promo(w.coat.id), headers=w.sh
    )
    assert r.status_code == 403
    assert r.json()["detail"] == "not_owner"


async def test_seller_deletes_own_promotion_only(client, session, seller_world):
    w = seller_world
    mine = await make_promotion(session, w.shop)
    other = await make_promotion(session, await make_shop(session, "Other", mall=w.mall))
    url = "/api/v1/seller/promotions/{}"
    assert (await client.delete(url.format(other.id), headers=w.sh)).status_code == 404
    assert (await client.delete(url.format(mine.id), headers=w.sh)).status_code == 204
    assert (await client.get("/api/v1/seller/promotions", headers=w.sh)).json() == []


PROMO_URL = "/api/v1/seller/promotions/{}"


async def test_seller_edit_goes_back_to_review(client, session, seller_world):
    w = seller_world
    promo = await make_promotion(session, w.shop, announced_at=utcnow())
    r = await client.patch(
        PROMO_URL.format(promo.id),
        json={"discount_percent": 50, "description": "Скидка выросла"},
        headers=w.sh,
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert (body["discount_percent"], body["description"]) == (50, "Скидка выросла")
    assert body["badge_ru"] == "−50%"
    assert body["status"] == "pending"
    assert (await client.get(f"/api/v1/promotions/{promo.id}")).status_code == 404

    r = await client.post(f"/api/v1/admin/promotions/{promo.id}/approve", headers=w.ah)
    assert r.status_code == 200
    public = (await client.get(f"/api/v1/promotions/{promo.id}")).json()
    assert public["discount_percent"] == 50


async def test_seller_edits_title(client, session, seller_world):
    w = seller_world
    promo = await make_promotion(session, w.shop)
    r = await client.patch(
        PROMO_URL.format(promo.id), json={"title": "1+1 на пальто"}, headers=w.sh
    )
    assert r.status_code == 200, r.text
    assert (r.json()["title"], r.json()["status"]) == ("1+1 на пальто", "pending")
    r = await client.patch(PROMO_URL.format(promo.id), json={"title": "a" * 41}, headers=w.sh)
    assert r.status_code == 422


async def test_edited_promotion_is_not_announced_again(client, session, seller_world):
    w = seller_world
    fan = await make_user(session, phone="+99365000099")
    await session.execute(insert(favorite_shops).values(user_id=fan.id, shop_id=w.shop.id))
    promo = await make_promotion(session, w.shop, status="pending")
    approve = f"/api/v1/admin/promotions/{promo.id}/approve"
    assert (await client.post(approve, headers=w.ah)).status_code == 200
    r = await client.patch(PROMO_URL.format(promo.id), json={"discount_percent": 50}, headers=w.sh)
    assert r.status_code == 200, r.text
    assert (await client.post(approve, headers=w.ah)).status_code == 200
    feed = (await client.get("/api/v1/me/notifications", headers=auth_headers(fan))).json()
    assert feed["total"] == 1


async def test_edit_resubmits_rejected_promotion(client, session, seller_world):
    w = seller_world
    promo = await make_promotion(
        session, w.shop, status="rejected", admin_comment="Уточните описание"
    )
    r = await client.patch(
        PROMO_URL.format(promo.id), json={"description": "Пальто прошлой зимы"}, headers=w.sh
    )
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "pending"
    assert r.json()["admin_comment"] is None


async def test_saving_without_changes_keeps_promotion_public(client, session, seller_world):
    w = seller_world
    promo = await make_promotion(session, w.shop)
    r = await client.patch(
        PROMO_URL.format(promo.id),
        json={"discount_percent": promo.discount_percent, "description": promo.description},
        headers=w.sh,
    )
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "approved"


async def test_seller_edit_is_validated(client, session, seller_world):
    w = seller_world
    promo = await make_promotion(session, w.shop)
    r = await client.patch(PROMO_URL.format(promo.id), json={"kind": "promo"}, headers=w.sh)
    assert (r.status_code, r.json()["discount_percent"]) == (200, None)
    r = await client.patch(PROMO_URL.format(promo.id), json={"kind": "discount"}, headers=w.sh)
    assert (r.status_code, r.json()["detail"]) == (422, "discount_percent_required")


async def test_seller_edit_requires_ownership(client, session, seller_world):
    w = seller_world
    other = await make_promotion(session, await make_shop(session, "Other", mall=w.mall))
    r = await client.patch(PROMO_URL.format(other.id), json={"description": "x"}, headers=w.sh)
    assert (r.status_code, r.json()["detail"]) == (404, "promotion_not_found")


async def test_seller_edit_requires_subscription(client, session, seller_world):
    """Else an old promotion could be given new dates for free."""
    w = seller_world
    free = await make_shop(session, "Free", mall=w.mall, owner_id=w.seller.id, categories=[w.coat])
    promo = await make_promotion(session, free)
    r = await client.patch(PROMO_URL.format(promo.id), json={"description": "x"}, headers=w.sh)
    assert (r.status_code, r.json()["detail"]) == (403, "subscription_required")


async def test_owner_sees_statuses_and_subscription(client, session, seller_world):
    w = seller_world
    free = await make_shop(
        session, "Free", mall=w.mall, floor=1, owner_id=w.seller.id, categories=[w.coat]
    )
    await make_promotion(session, free, status="rejected", admin_comment="нет фото")
    pending = await make_promotion(session, w.shop, status="pending")
    shops = (await client.get("/api/v1/me/shops", headers=w.sh)).json()
    assert {s["name"]: s["subscription_active"] for s in shops} == {
        "Moda Line": True,
        "Free": False,
    }
    mine = await client.get("/api/v1/seller/promotions", params={"shop_id": free.id}, headers=w.sh)
    assert [(p["status"], p["admin_comment"]) for p in mine.json()] == [("rejected", "нет фото")]
    all_mine = (await client.get("/api/v1/seller/promotions", headers=w.sh)).json()
    assert pending.id in {p["id"] for p in all_mine}
