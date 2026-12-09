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
