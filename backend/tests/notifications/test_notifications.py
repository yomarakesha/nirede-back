from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import insert, select, update
from sqlalchemy.orm.attributes import set_committed_value

from app.modules.notifications.models import DeviceToken, Notification
from app.modules.notifications.push import get_push_sender
from app.modules.notifications.service import announce_due, notify_promotion_published, to_out
from app.modules.promotions.models import Promotion
from app.modules.users.models import favorite_shops, user_malls
from app.timeutil import utcnow
from tests.factories import (
    auth_headers,
    make_admin,
    make_category,
    make_mall,
    make_promotion,
    make_shop,
    make_user,
)


class FakePush:
    def __init__(self):
        self.calls = []
        self.dead = []

    async def send(self, tokens, title, body, data):
        self.calls.append((tokens, title, body, data))
        return [t for t in tokens if t in self.dead]


@pytest.fixture
def push(app):
    fake = FakePush()
    app.dependency_overrides[get_push_sender] = lambda: fake
    return fake


async def _world(session):
    mall = await make_mall(session, "Беркарар", name_tk="Berkarar")
    coat = await make_category(session, "Пальто", name_tk="Palto")
    shop = await make_shop(
        session, "Moda Line", mall=mall, floor=2, number="214", categories=[coat]
    )
    return mall, shop


async def _fav(session, user, shop):
    await session.execute(insert(favorite_shops).values(user_id=user.id, shop_id=shop.id))


async def _my_mall(session, user, mall):
    await session.execute(insert(user_malls).values(user_id=user.id, mall_id=mall.id))


async def _recipients(session, promo):
    return sorted(n.user_id for n in await notify_promotion_published(session, promo))


async def test_fanout_favorites_and_malls(session):
    mall, shop = await _world(session)
    u1 = await make_user(session, phone="+99365000001")
    u2 = await make_user(session, phone="+99365000002")
    await make_user(session, phone="+99365000003")
    await _fav(session, u1, shop)
    await _my_mall(session, u2, mall)
    promo = await make_promotion(session, shop, ends_at=datetime(2026, 12, 31, 12, tzinfo=UTC))
    assert await _recipients(session, promo) == sorted([u1.id, u2.id])
    n = await session.scalar(select(Notification).where(Notification.user_id == u1.id))
    assert n.promotion_id == promo.id
    [out] = await to_out(session, [n])
    assert (out.place_ru, out.place_tk) == ("Беркарар", "Berkarar")
    assert out.text_ru == "Moda Line: Скидка −30% · Зимняя коллекция, до 31 декабря"
    assert out.text_tk == "Moda Line: Arzanladyş −30% · Зимняя коллекция, 31.12 çenli"


async def test_user_with_both_gets_one(session):
    mall, shop = await _world(session)
    u = await make_user(session)
    await _fav(session, u, shop)
    await _my_mall(session, u, mall)
    promo = await make_promotion(session, shop)
    assert await _recipients(session, promo) == [u.id]


async def test_respects_toggle(session):
    mall, shop = await _world(session)
    fav_off = await make_user(session, phone="+99365000001", notify_promotions=False)
    mall_off = await make_user(session, phone="+99365000002", notify_promotions=False)
    await _fav(session, fav_off, shop)
    await _my_mall(session, mall_off, mall)
    promo = await make_promotion(session, shop)
    assert await _recipients(session, promo) == []


async def test_future_promotion_no_notification(session):
    _, shop = await _world(session)
    u = await make_user(session)
    await _fav(session, u, shop)
    now = utcnow()
    promo = await make_promotion(
        session, shop, starts_at=now + timedelta(days=1), ends_at=now + timedelta(days=5)
    )
    assert await notify_promotion_published(session, promo) is None


async def test_standalone_shop_has_no_place(session):
    shop = await make_shop(session, "Город Пальто")
    u = await make_user(session)
    await _fav(session, u, shop)
    [n] = await notify_promotion_published(session, await make_promotion(session, shop))
    [out] = await to_out(session, [n])
    assert out.place_ru is None


async def test_admin_approve_triggers_notification(client, session, push):
    h = auth_headers(await make_admin(session))
    _, shop = await _world(session)
    user = await make_user(session, language="tk")
    await _fav(session, user, shop)
    uh = auth_headers(user)
    r = await client.post(
        "/api/v1/me/devices", json={"token": "tok-1", "platform": "android"}, headers=uh
    )
    assert r.status_code == 204
    promo = await make_promotion(
        session, shop, status="pending", ends_at=datetime(2026, 12, 31, 12, tzinfo=UTC)
    )
    r = await client.post(f"/api/v1/admin/promotions/{promo.id}/approve", headers=h)
    assert r.status_code == 200
    assert len(push.calls) == 1
    tokens, title, body, data = push.calls[0]
    assert tokens == ["tok-1"]
    assert title == "Berkarar"
    assert body == "Moda Line: Arzanladyş −30% · Зимняя коллекция, 31.12 çenli"
    assert data["promotion_id"] == promo.id


async def test_admin_create_triggers_notification(client, session, push):
    h = auth_headers(await make_admin(session))
    _, shop = await _world(session)
    user = await make_user(session)
    await _fav(session, user, shop)
    now = utcnow()
    promo_cat_id = (await make_promotion(session, shop, status="rejected")).category_id
    r = await client.post(
        "/api/v1/admin/promotions",
        json={
            "shop_id": shop.id,
            "kind": "promo",
            "category_id": promo_cat_id,
            "title": "Подарок",
            "description": "Подарок",
            "starts_at": (now - timedelta(minutes=1)).isoformat(),
            "ends_at": (now + timedelta(days=1)).isoformat(),
        },
        headers=h,
    )
    assert r.status_code == 201
    r = await client.get("/api/v1/me/notifications", headers=auth_headers(user))
    assert r.json()["total"] == 1


async def test_feed_read_flow(client, session):
    _, shop = await _world(session)
    user = await make_user(session)
    other = await make_user(session, phone="+99365000009")
    await _fav(session, user, shop)
    await _fav(session, other, shop)
    await notify_promotion_published(session, await make_promotion(session, shop, percent=10))
    await notify_promotion_published(session, await make_promotion(session, shop, kind="promo"))
    h = auth_headers(user)
    feed = (await client.get("/api/v1/me/notifications", headers=h)).json()
    assert feed["total"] == 2
    assert feed["items"][0]["text_ru"].startswith("Moda Line: Акция · Зимняя коллекция, до ")
    assert feed["items"][0]["shop_id"] == shop.id
    assert feed["items"][0]["read_at"] is None
    count = lambda: client.get("/api/v1/me/notifications/unread-count", headers=h)  # noqa: E731
    assert (await count()).json() == {"count": 2}
    first = feed["items"][0]["id"]
    assert (
        await client.post(f"/api/v1/me/notifications/{first}/read", headers=h)
    ).status_code == 204
    assert (await count()).json() == {"count": 1}
    assert (await client.post("/api/v1/me/notifications/read-all", headers=h)).status_code == 204
    assert (await count()).json() == {"count": 0}
    theirs = (await client.get("/api/v1/me/notifications", headers=auth_headers(other))).json()
    r = await client.post(f"/api/v1/me/notifications/{theirs['items'][0]['id']}/read", headers=h)
    assert r.status_code == 404


@pytest.mark.parametrize("status", ["pending", "rejected"])
async def test_feed_hides_promotion_waiting_for_review(client, session, status):
    """An owner's edit is not shown before the admin approves it, in the feed too."""
    _, shop = await _world(session)
    user = await make_user(session)
    await _fav(session, user, shop)
    promo = await make_promotion(session, shop, percent=10)
    await notify_promotion_published(session, promo)
    h = auth_headers(user)
    feed = lambda: client.get("/api/v1/me/notifications", headers=h)  # noqa: E731
    count = lambda: client.get("/api/v1/me/notifications/unread-count", headers=h)  # noqa: E731
    assert (await feed()).json()["total"] == 1
    promo.title, promo.status = "Не одобрено", status
    await session.flush()
    assert (await feed()).json() == {"items": [], "total": 0}
    assert (await count()).json() == {"count": 0}
    promo.status = "approved"
    await session.flush()
    [item] = (await feed()).json()["items"]
    assert "Не одобрено" in item["text_ru"]
    assert (await count()).json() == {"count": 1}


async def test_device_token_moves_between_users(client, session):
    a = auth_headers(await make_user(session, phone="+99365000001"))
    b_user = await make_user(session, phone="+99365000002")
    b = auth_headers(b_user)
    body = {"token": "shared", "platform": "ios"}
    assert (await client.post("/api/v1/me/devices", json=body, headers=a)).status_code == 204
    assert (await client.post("/api/v1/me/devices", json=body, headers=b)).status_code == 204
    from app.modules.notifications.models import DeviceToken

    token = await session.scalar(select(DeviceToken).where(DeviceToken.token == "shared"))
    assert token.user_id == b_user.id
    assert (await client.delete("/api/v1/me/devices/shared", headers=a)).status_code == 204
    assert await session.scalar(select(DeviceToken).where(DeviceToken.token == "shared"))
    assert (await client.delete("/api/v1/me/devices/shared", headers=b)).status_code == 204
    assert await session.scalar(select(DeviceToken).where(DeviceToken.token == "shared")) is None


async def test_hidden_shop_promotion_no_notification(session):
    shop = await make_shop(session, "X")
    user = await make_user(session)
    await session.execute(insert(favorite_shops).values(user_id=user.id, shop_id=shop.id))
    shop.is_active = False
    await session.flush()
    assert await notify_promotion_published(session, await make_promotion(session, shop)) is None


async def test_promotion_announced_once_on_approve(session):
    shop = await make_shop(session, "X")
    user = await make_user(session)
    await session.execute(insert(favorite_shops).values(user_id=user.id, shop_id=shop.id))
    promo = await make_promotion(session, shop)
    assert len(await notify_promotion_published(session, promo)) == 1
    assert await notify_promotion_published(session, promo) is None


async def test_concurrent_announce_writes_once(session):
    """A caller holding a stale copy (announced_at still None) must not announce again."""
    shop = await make_shop(session, "X")
    user = await make_user(session)
    await session.execute(insert(favorite_shops).values(user_id=user.id, shop_id=shop.id))
    promo = await make_promotion(session, shop)
    assert len(await notify_promotion_published(session, promo)) == 1
    set_committed_value(promo, "announced_at", None)  # what a concurrent worker saw
    assert await notify_promotion_published(session, promo) is None
    assert len(list(await session.scalars(select(Notification)))) == 1


async def test_announce_due_promotions(session):
    shop = await make_shop(session, "X")
    user = await make_user(session)
    await session.execute(insert(favorite_shops).values(user_id=user.id, shop_id=shop.id))
    now = utcnow()
    promo = await make_promotion(
        session, shop, starts_at=now + timedelta(days=1), ends_at=now + timedelta(days=5)
    )
    assert await notify_promotion_published(session, promo) is None
    await session.execute(update(Promotion).values(starts_at=now - timedelta(minutes=1)))
    await session.refresh(promo)
    push = FakePush()
    assert await announce_due(session, push) == 1
    assert await announce_due(session, push) == 0  # never twice
    count = len(list(await session.scalars(select(Notification))))
    assert count == 1


async def test_announce_due_retries_hidden_shop(session):
    shop = await make_shop(session, "X")
    user = await make_user(session)
    await session.execute(insert(favorite_shops).values(user_id=user.id, shop_id=shop.id))
    shop.is_active = False
    await session.flush()
    promo = await make_promotion(session, shop)
    push = FakePush()
    assert await announce_due(session, push) == 0
    assert promo.announced_at is None
    shop.is_active = True
    await session.flush()
    assert await announce_due(session, push) == 1
    assert len(list(await session.scalars(select(Notification)))) == 1


GUEST = "/api/v1/devices"


async def _announce(session) -> list[tuple]:
    """Publish a promotion and return the pushes as (tokens, text)."""
    _, shop = await _world(session)
    await make_promotion(session, shop, ends_at=utcnow() + timedelta(days=3))
    push = FakePush()
    assert await announce_due(session, push) == 1
    return [(sorted(tokens), body) for tokens, _, body, _ in push.calls]


async def test_guest_gets_new_promotions_in_their_language(client, session):
    for token, extra in (
        ("ru", {}),
        ("tk", {"language": "tk"}),
        ("off", {"notify_promotions": False}),
    ):
        body = {"token": token, "platform": "ios", **extra}
        assert (await client.post(GUEST, json=body)).status_code == 204
    pushes = {tokens[0]: text for tokens, text in await _announce(session)}
    assert pushes.keys() == {"ru", "tk"}
    assert "Скидка" in pushes["ru"] and "Arzanladyş" in pushes["tk"]


async def test_guest_switch_and_removal(client, session):
    for token in ("a", "b", "c"):
        await client.post(GUEST, json={"token": token, "platform": "ios"})
    off = {"token": "a", "platform": "ios", "notify_promotions": False}
    assert (await client.post(GUEST, json=off)).status_code == 204
    assert (await client.delete(f"{GUEST}/b")).status_code == 204
    assert [tokens for tokens, _ in await _announce(session)] == [["c"]]


async def test_device_moves_between_guest_and_user(client, session):
    user = await make_user(session)
    device = {"token": "t", "platform": "ios"}
    h = auth_headers(user)
    await client.post(GUEST, json=device)
    assert (await client.post("/api/v1/me/devices", json=device, headers=h)).status_code == 204
    # Signed in: a guest call does not remove it, and only the user's own promotions come.
    await client.delete(f"{GUEST}/t")
    assert await _announce(session) == []
    assert (await client.post(GUEST, json=device)).status_code == 204
    owner = await session.scalar(select(DeviceToken.user_id).where(DeviceToken.token == "t"))
    assert owner is None


async def test_dead_tokens_are_forgotten(client, session, push):
    h = auth_headers(await make_admin(session))
    _, shop = await _world(session)
    for token in ("gone", "alive"):
        await client.post(GUEST, json={"token": token, "platform": "android"})
    push.dead = ["gone"]
    promo = await make_promotion(session, shop, status="pending")
    r = await client.post(f"/api/v1/admin/promotions/{promo.id}/approve", headers=h)
    assert r.status_code == 200
    assert list(await session.scalars(select(DeviceToken.token))) == ["alive"]


async def test_failed_delivery_keeps_tokens(client, session):
    class BrokenPush:
        async def send(self, tokens, title, body, data):
            raise RuntimeError("no network")

    _, shop = await _world(session)
    await client.post(GUEST, json={"token": "t", "platform": "ios"})
    await make_promotion(session, shop)
    assert await announce_due(session, BrokenPush()) == 1
    assert list(await session.scalars(select(DeviceToken.token))) == ["t"]
