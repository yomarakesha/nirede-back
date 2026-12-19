import pytest

from tests.factories import auth_headers, make_user

EMPTY = {"items": [], "total": 0, "rating_counts": {str(star): 0 for star in range(1, 6)}}
GOOD = {"rating": 5, "text": "Хороший магазин"}


def _mine(shop) -> str:
    return f"/api/v1/me/reviews/{shop.id}"


async def _write(client, shop, user, rating=5, text="Хороший магазин"):
    r = await client.put(
        _mine(shop), json={"rating": rating, "text": text}, headers=auth_headers(user)
    )
    assert r.status_code == 200, r.text
    return r.json()


async def _send_approve(client, w, review):
    return await client.post(
        f"/api/v1/admin/reviews/{review['id']}/approve",
        json={"written_at": review["written_at"]},
        headers=w.ah,
    )


async def _approve(client, w, review):
    r = await _send_approve(client, w, review)
    assert r.status_code == 200, r.text


async def _public(client, shop):
    body = (await client.get(f"/api/v1/shops/{shop.id}/reviews")).json()
    detail = (await client.get(f"/api/v1/shops/{shop.id}")).json()
    return body, (detail["rating"], detail["reviews_count"])


async def test_review_is_public_after_approval(client, session, seller_world):
    w = seller_world
    user = await make_user(session, name="Мерген")
    review = await _write(client, w.shop, user, 4, " Хорошие пальто ")
    assert (review["status"], review["text"]) == ("pending", "Хорошие пальто")
    assert await _public(client, w.shop) == (EMPTY, (None, 0))

    pending = await client.get("/api/v1/admin/reviews", params={"status": "pending"}, headers=w.ah)
    assert [(r["id"], r["shop_name"]) for r in pending.json()["items"]] == [
        (review["id"], "Moda Line")
    ]
    await _approve(client, w, review)
    body, rating = await _public(client, w.shop)
    assert [(r["author_name"], r["rating"], r["text"]) for r in body["items"]] == [
        ("Мерген", 4, "Хорошие пальто")
    ]
    assert rating == (4.0, 1)
    r = await _send_approve(client, w, review)
    assert (r.status_code, r.json()["detail"]) == (409, "already_reviewed")


async def test_average_counts_only_approved(client, session, seller_world):
    w = seller_world
    for i, rating in enumerate((5, 4, 4)):
        user = await make_user(session, phone=f"+9936510000{i}")
        await _approve(client, w, await _write(client, w.shop, user, rating))
    await _write(client, w.shop, await make_user(session, phone="+99365100009"), 1)
    _, rating = await _public(client, w.shop)
    assert rating == (4.3, 3)
    [item] = (await client.get("/api/v1/shops")).json()["items"]
    assert (item["rating"], item["reviews_count"]) == (4.3, 3)


async def test_change_replaces_and_returns_to_moderation(client, session, seller_world):
    w = seller_world
    user = await make_user(session)
    first = await _write(client, w.shop, user, 5)
    await _approve(client, w, first)
    second = await _write(client, w.shop, user, 2, "Передумал, не советую")
    assert (second["id"], second["status"], second["rating"]) == (first["id"], "pending", 2)
    assert (await _public(client, w.shop))[1] == (None, 0)


async def test_text_changed_while_admin_reads_is_not_published(client, session, seller_world):
    w = seller_world
    user = await make_user(session)
    seen = await _write(client, w.shop, user, 5, "Хороший магазин")
    changed = await _write(client, w.shop, user, 1, "Брань и ругань")
    r = await _send_approve(client, w, seen)
    assert (r.status_code, r.json()["detail"]) == (409, "review_changed")
    assert (await _public(client, w.shop))[0]["total"] == 0
    await _approve(client, w, changed)


async def test_phone_is_never_shown(client, session, seller_world):
    w = seller_world
    user = await make_user(session)
    await _approve(client, w, await _write(client, w.shop, user))
    r = await client.get(f"/api/v1/shops/{w.shop.id}/reviews")
    assert r.json()["items"][0]["author_name"] is None
    assert user.phone not in r.text


async def test_rejected_review_keeps_comment_for_author(client, session, seller_world):
    w = seller_world
    user = await make_user(session)
    review = await _write(client, w.shop, user, 1, "спам и реклама")
    r = await client.post(
        f"/api/v1/admin/reviews/{review['id']}/reject", json={"comment": "реклама"}, headers=w.ah
    )
    assert r.status_code == 200
    body = (await client.get("/api/v1/me/reviews", headers=auth_headers(user))).json()
    assert body["total"] == 1
    [mine] = body["items"]
    assert (mine["status"], mine["admin_comment"]) == ("rejected", "реклама")
    assert (await _public(client, w.shop))[0]["total"] == 0


async def test_delete_by_author_and_admin(client, session, seller_world):
    w = seller_world
    user = await make_user(session)
    await _write(client, w.shop, user)
    assert (await client.delete(_mine(w.shop), headers=auth_headers(user))).status_code == 204
    assert (await client.get("/api/v1/me/reviews", headers=auth_headers(user))).json()["total"] == 0
    review = await _write(client, w.shop, user)
    await _approve(client, w, review)
    url = f"/api/v1/admin/reviews/{review['id']}"
    assert (await client.delete(url, headers=w.ah)).status_code == 204
    assert (await _public(client, w.shop))[1] == (None, 0)


async def test_who_cannot_review(client, seller_world):
    w = seller_world
    body = {"rating": 5, "text": "Хороший магазин"}
    assert (await client.put(_mine(w.shop), json=body)).status_code == 401
    r = await client.put(_mine(w.shop), json=body, headers=w.sh)
    assert (r.status_code, r.json()["detail"]) == (403, "own_shop")
    r = await client.get("/api/v1/admin/reviews", headers=w.sh)
    assert r.status_code == 403


async def test_hidden_shop_404(client, session, seller_world):
    w = seller_world
    w.shop.is_active = False
    await session.flush()
    h = auth_headers(await make_user(session))
    assert (await client.put(_mine(w.shop), json=GOOD, headers=h)).status_code == 404
    assert (await client.get(f"/api/v1/shops/{w.shop.id}/reviews")).status_code == 404


@pytest.mark.parametrize(
    "body",
    [
        {**GOOD, "rating": 0},
        {**GOOD, "rating": 6},
        {"text": "Без оценки совсем"},
        {"rating": 5},
        {"rating": 5, "text": None},
        {"rating": 5, "text": "  Коротко   "},
        {"rating": 5, "text": "a" * 1001},
    ],
)
async def test_bad_review_422(client, session, seller_world, body):
    h = auth_headers(await make_user(session))
    assert (await client.put(_mine(seller_world.shop), json=body, headers=h)).status_code == 422


@pytest.mark.parametrize("length", [10, 1000])
async def test_text_length_limits(client, session, seller_world, length):
    user = await make_user(session)
    assert len((await _write(client, seller_world.shop, user, text="a" * length))["text"]) == length


async def test_counts_per_star_and_filter(client, session, seller_world):
    w = seller_world
    for i, rating in enumerate((5, 5, 4, 1)):
        user = await make_user(session, phone=f"+9936510000{i}")
        await _approve(client, w, await _write(client, w.shop, user, rating))
    await _write(client, w.shop, await make_user(session, phone="+99365100009"), 3)  # pending
    url = f"/api/v1/shops/{w.shop.id}/reviews"
    counts = {"1": 1, "2": 0, "3": 0, "4": 1, "5": 2}
    for params, ratings in (
        ({}, [1, 4, 5, 5]),
        ({"rating": 5}, [5, 5]),
        ({"rating": [4, 1]}, [1, 4]),
        ({"rating": 2}, []),
    ):
        body = (await client.get(url, params=params)).json()
        assert sorted(r["rating"] for r in body["items"]) == ratings
        assert (body["total"], body["rating_counts"]) == (len(ratings), counts)
    assert (await client.get(url, params={"rating": 6})).status_code == 422


async def test_own_review_is_marked(client, session, seller_world):
    w = seller_world
    me = await make_user(session)
    other = await make_user(session, phone="+99365100001")
    mine = await _write(client, w.shop, me)
    await _approve(client, w, mine)
    await _approve(client, w, await _write(client, w.shop, other))
    url = f"/api/v1/shops/{w.shop.id}/reviews"
    items = (await client.get(url, headers=auth_headers(me))).json()["items"]
    assert {r["id"] for r in items if r["is_mine"]} == {mine["id"]}
    assert len(items) == 2
    assert not any(r["is_mine"] for r in (await client.get(url)).json()["items"])
