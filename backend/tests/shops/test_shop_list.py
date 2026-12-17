from tests.factories import add_location, make_category, make_mall, make_shop, make_women_tree

URL = "/api/v1/shops"


async def _names(client, **params):
    r = await client.get(URL, params=params)
    assert r.status_code == 200, r.text
    return [s["name"] for s in r.json()["items"]]


async def test_lists_all_public_shops_premium_first(client, session):
    mall = await make_mall(session)
    closed = await make_mall(session, "Закрытый", is_active=False)
    await make_shop(session, "Beta", mall=mall)
    await make_shop(session, "Alpha")
    await make_shop(session, "Zeta", premium=True)
    await make_shop(session, "Hidden", is_active=False)
    await make_shop(session, "Pending", status="pending")
    await make_shop(session, "In closed mall", mall=closed)
    assert await _names(client) == ["Zeta", "Alpha", "Beta"]


async def test_filters(client, session):
    mall = await make_mall(session)
    root, _, coat = await make_women_tree(session)
    men = await make_category(session, "Мужчинам")
    await make_shop(session, "Coats", mall=mall, categories=[coat])
    await make_shop(session, "Men 100%", categories=[men])
    assert await _names(client, category_id=root.id) == ["Coats"]
    assert await _names(client, mall_id=mall.id) == ["Coats"]
    assert await _names(client, q=" COA ") == ["Coats"]
    assert await _names(client, q="%") == ["Men 100%"]
    assert await _names(client, q="coa", category_id=men.id) == []


async def test_mall_filter_keeps_only_its_places(client, session):
    mall, other = await make_mall(session), await make_mall(session, "Аркач")
    shop = await make_shop(session, "Both", mall=mall)
    await add_location(session, shop, mall=other)
    [item] = (await client.get(URL)).json()["items"]
    assert len(item["locations"]) == 2
    [item] = (await client.get(URL, params={"mall_id": other.id})).json()["items"]
    assert [loc["mall"]["id"] for loc in item["locations"]] == [other.id]


async def test_paginates(client, session):
    for name in ("A", "B", "C"):
        await make_shop(session, name)
    body = (await client.get(URL, params={"limit": 2, "offset": 1})).json()
    assert body["total"] == 3
    assert [s["name"] for s in body["items"]] == ["B", "C"]
