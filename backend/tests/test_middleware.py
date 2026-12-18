import pytest


@pytest.mark.parametrize("value", ["", "null", "undefined", " "])
async def test_empty_query_params_are_dropped(client, seller_world, value):
    """`?mall_id=` means "no mall_id", not a 422."""
    w = seller_world
    url = f"/api/v1/admin/shops?mall_id={value}&q={value}&limit={value}&offset=0"
    r = await client.get(url, headers=w.ah)
    assert r.status_code == 200, r.text
    assert r.json()["total"] >= 1


async def test_other_params_are_kept(client, seller_world):
    w = seller_world
    r = await client.get("/api/v1/admin/videos?shop_id=&limit=1&offset=0", headers=w.ah)
    assert r.status_code == 200, r.text
    r = await client.get("/api/v1/admin/shops?limit=0", headers=w.ah)
    assert r.status_code == 422


async def test_non_ascii_value_survives(client, seller_world):
    w = seller_world
    r = await client.get("/api/v1/admin/shops", params={"q": "Moda", "mall_id": ""}, headers=w.ah)
    assert r.status_code == 200, r.text
    assert [s["name"] for s in r.json()["items"]] == ["Moda Line"]
    r = await client.get("/api/v1/search/suggest", params={"q": "Мода", "x": ""})
    assert r.status_code == 200, r.text


async def test_suggest_without_q(client):
    r = await client.get("/api/v1/search/suggest")
    assert r.status_code == 200
    assert r.json() == {"categories": [], "malls_for_top_category": [], "shops": []}
    assert (await client.get("/api/v1/search/suggest?q=")).status_code == 200
