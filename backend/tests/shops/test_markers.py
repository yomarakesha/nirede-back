from tests.factories import (
    add_location,
    make_category,
    make_mall,
    make_shop,
    make_women_tree,
)

URL = "/api/v1/shops/markers"


async def test_mall_once_and_every_standalone_address(client, session):
    _, _, coat = await make_women_tree(session)
    mall = await make_mall(session)
    both = await make_shop(session, "Both", mall=mall, categories=[coat], premium=True)
    await add_location(session, both, mall=mall, number="2")
    await add_location(session, both)
    await add_location(session, both)
    await make_shop(session, "Mall only", mall=mall)
    body = (await client.get(URL)).json()
    assert [(m["id"], m["shop_count"], m["lat"]) for m in body["malls"]] == [(mall.id, 2, 37.9137)]
    assert [(s["shop_id"], s["is_premium"]) for s in body["shops"]] == [(both.id, True)] * 2
    assert len({s["location_id"] for s in body["shops"]}) == 2


async def test_no_page_limit(client, session):
    for i in range(101):
        await make_shop(session, f"Shop {i}")
    assert len((await client.get(URL)).json()["shops"]) == 101


async def test_filters(client, session):
    women, _, coat = await make_women_tree(session)
    men, pets = await make_category(session, "Мужчинам"), await make_category(session, "Питомцам")
    mall = await make_mall(session)
    coats = await make_shop(session, "Coats", categories=[coat])
    suits = await make_shop(session, "Suits", categories=[men])
    await make_shop(session, "Pets", categories=[pets])
    await make_shop(session, "Pets mall", mall=mall, categories=[pets])
    body = (await client.get(URL, params={"category_id": [women.id, men.id]})).json()
    assert body["malls"] == []
    assert [(s["shop_id"], s["main_category_id"]) for s in body["shops"]] == [
        (coats.id, women.id),
        (suits.id, men.id),
    ]
    body = (await client.get(URL, params={"q": "SUI"})).json()
    assert [s["name"] for s in body["shops"]] == ["Suits"]


async def test_hidden_places_have_no_pin(client, session):
    await make_shop(session, "Off", is_active=False)
    await make_shop(session, "Pending", status="pending")
    await make_shop(session, "In hidden mall", mall=await make_mall(session, is_active=False))
    await make_shop(session, "No pin", mall=await make_mall(session, lat=None, lng=None))
    assert (await client.get(URL)).json() == {"malls": [], "shops": []}
