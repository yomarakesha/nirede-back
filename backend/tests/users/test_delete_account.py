from sqlalchemy import func, insert, select

from app.modules.notifications.models import DeviceToken, Notification
from app.modules.reviews.models import ShopReview
from app.modules.shops.models import Shop
from app.modules.users.models import OtpCode, RefreshToken, User, favorite_shops
from app.timeutil import utcnow
from tests.factories import auth_headers, make_mall, make_promotion, make_shop, make_user

PHONE = "+99365123456"


async def _count(session, table) -> int:
    return await session.scalar(select(func.count()).select_from(table))


async def test_delete_account_removes_personal_data(client, session, sms):
    await client.post("/api/v1/auth/otp/request", json={"phone": PHONE})
    r = await client.post("/api/v1/auth/otp/verify", json={"phone": PHONE, "code": "12345"})
    tokens = r.json()
    user_id = tokens["user"]["id"]
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    shop = await make_shop(session, "Elegance", mall=await make_mall(session))
    promo = await make_promotion(session, shop)
    await session.execute(insert(favorite_shops).values(user_id=user_id, shop_id=shop.id))
    session.add_all(
        [
            ShopReview(shop_id=shop.id, user_id=user_id, rating=5, written_at=utcnow()),
            Notification(user_id=user_id, promotion_id=promo.id),
            DeviceToken(user_id=user_id, token="t", platform="android"),
        ]
    )
    await session.flush()

    assert (await client.delete("/api/v1/me", headers=headers)).status_code == 204

    for table in (
        User,
        OtpCode,
        RefreshToken,
        ShopReview,
        Notification,
        DeviceToken,
        favorite_shops,
    ):
        assert await _count(session, table) == 0, table
    assert (await client.get("/api/v1/me", headers=headers)).status_code == 401
    r = await client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert r.status_code == 401
    # Someone else's shop is not touched.
    assert (await client.get(f"/api/v1/shops/{shop.id}")).status_code == 200


async def test_delete_account_hides_shops_and_drops_applications(client, session, seller_world):
    w = seller_world
    shop_id = w.shop.id
    for status in ("pending", "rejected"):
        await make_shop(session, status, mall=w.mall, owner_id=w.seller.id, status=status)
    assert (await client.delete("/api/v1/me", headers=w.sh)).status_code == 204

    assert (await client.get(f"/api/v1/shops/{shop_id}")).status_code == 404
    session.expire_all()
    left = list(await session.scalars(select(Shop)))
    assert [(s.id, s.is_active, s.owner_id) for s in left] == [(shop_id, False, None)]


async def test_admin_cannot_delete_own_account(client, session, seller_world):
    r = await client.delete("/api/v1/me", headers=seller_world.ah)
    assert (r.status_code, r.json()["detail"]) == (409, "admin_account")


async def test_delete_account_requires_login(client):
    assert (await client.delete("/api/v1/me")).status_code == 401


async def test_phone_can_register_again(client, session, sms):
    user = await make_user(session, phone=PHONE, name="Аман")
    old_id = user.id
    assert (await client.delete("/api/v1/me", headers=auth_headers(user))).status_code == 204
    await client.post("/api/v1/auth/otp/request", json={"phone": PHONE})
    r = await client.post("/api/v1/auth/otp/verify", json={"phone": PHONE, "code": "12345"})
    assert r.status_code == 200, r.text
    assert r.json()["user"]["id"] != old_id
    assert r.json()["user"]["name"] is None
