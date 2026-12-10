from tests.factories import add_location, make_category, make_mall, make_shop, make_women_tree

URL = "/api/v1/shops/standalone"


async def test_standalone_lists_only_shops_outside_malls(client, session):
    mall = await make_mall(session)
    await make_shop(session, "Street Shop")
    await make_shop(session, "Mall Shop", mall=mall)
    r = await client.get(URL)
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 1
    assert [s["name"] for s in body["items"]] == ["Street Shop"]
    loc = body["items"][0]["locations"][0]
    assert loc["mall"] is None
    assert loc["address"] == "ул. Гёроглы, 1"
    assert loc["lat"] is not None and loc["lng"] is not None


async def test_standalone_keeps_only_standalone_locations(client, session):
    """A shop in a mall and on the street is listed with its street address only."""
    mall = await make_mall(session)
    shop = await make_shop(session, "Both", mall=mall)
    await add_location(session, shop, address="ул. Махтумкули, 5")
    body = (await client.get(URL)).json()
    assert [s["name"] for s in body["items"]] == ["Both"]
    assert [loc["address"] for loc in body["items"][0]["locations"]] == ["ул. Махтумкули, 5"]


async def test_standalone_premium_first_then_name(client, session):
    await make_shop(session, "Beta")
    await make_shop(session, "Alpha")
    await make_shop(session, "Zeta", premium=True)
    body = (await client.get(URL)).json()
    assert [s["name"] for s in body["items"]] == ["Zeta", "Alpha", "Beta"]


async def test_standalone_hides_inactive_and_pending(client, session):
    await make_shop(session, "Visible")
    await make_shop(session, "Hidden", is_active=False)
    await make_shop(session, "Pending", status="pending")
    body = (await client.get(URL)).json()
    assert [s["name"] for s in body["items"]] == ["Visible"]


async def test_standalone_category_subtree(client, session):
    root, _, coat = await make_women_tree(session)
    men = await make_category(session, "Мужчинам")
    await make_shop(session, "Coats", categories=[coat])
    await make_shop(session, "Men", categories=[men])
    body = (await client.get(URL, params={"category_id": root.id})).json()
    assert [s["name"] for s in body["items"]] == ["Coats"]


async def test_standalone_paginates(client, session):
    for name in ("A", "B", "C"):
        await make_shop(session, name)
    body = (await client.get(URL, params={"limit": 2, "offset": 1})).json()
    assert body["total"] == 3
    assert [s["name"] for s in body["items"]] == ["B", "C"]


async def test_shop_detail_still_works(client, session):
    shop = await make_shop(session, "Street Shop")
    r = await client.get(f"/api/v1/shops/{shop.id}")
    assert r.status_code == 200
    assert r.json()["name"] == "Street Shop"
