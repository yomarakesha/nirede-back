import pytest

from tests.factories import auth_headers, make_user

URL = "/api/v1/me/search-history"


async def _add(client, h, *queries):
    r = await client.post(URL, json={"queries": list(queries)}, headers=h)
    assert r.status_code == 200, r.text
    return [i["query"] for i in r.json()]


async def test_repeated_query_moves_to_top(client, session):
    h = auth_headers(await make_user(session))
    await _add(client, h, "пальто")
    await _add(client, h, "обувь")
    assert await _add(client, h, "  ПАЛЬТО ") == ["пальто", "обувь"]
    assert [i["query"] for i in (await client.get(URL, headers=h)).json()] == ["пальто", "обувь"]


async def test_import_after_sign_in_keeps_order_and_merges(client, session):
    h = auth_headers(await make_user(session))
    await _add(client, h, "сумка")
    await _add(client, h, "обувь")
    merged = await _add(client, h, "пальто", "сумка", "платье", "Пальто")
    assert merged == ["пальто", "сумка", "платье", "обувь"]


async def test_keeps_last_20(client, session):
    h = auth_headers(await make_user(session))
    await _add(client, h, *(f"old {i}" for i in range(20)))
    result = await _add(client, h, "new")
    assert len(result) == 20
    assert result[0] == "new"
    assert result[-1] == "old 18"


async def test_delete_one_and_all(client, session):
    h = auth_headers(await make_user(session))
    await _add(client, h, "пальто", "обувь", "сумка")
    first = (await client.get(URL, headers=h)).json()[0]
    assert (await client.delete(f"{URL}/{first['id']}", headers=h)).status_code == 204
    assert [i["query"] for i in (await client.get(URL, headers=h)).json()] == ["обувь", "сумка"]
    assert (await client.delete(URL, headers=h)).status_code == 204
    assert (await client.get(URL, headers=h)).json() == []


async def test_history_is_private(client, session):
    mine = auth_headers(await make_user(session))
    other = auth_headers(await make_user(session, phone="+99365000099"))
    await _add(client, mine, "пальто")
    [item] = (await client.get(URL, headers=mine)).json()
    assert (await client.get(URL, headers=other)).json() == []
    await client.delete(f"{URL}/{item['id']}", headers=other)
    await client.delete(URL, headers=other)
    assert len((await client.get(URL, headers=mine)).json()) == 1


async def test_guest_401(client):
    assert (await client.get(URL)).status_code == 401
    assert (await client.post(URL, json={"queries": ["пальто"]})).status_code == 401


@pytest.mark.parametrize("queries", [[], ["a"], ["  "], ["x" * 101], ["ok"] * 21])
async def test_bad_queries_422(client, session, queries):
    h = auth_headers(await make_user(session))
    assert (await client.post(URL, json={"queries": queries}, headers=h)).status_code == 422
