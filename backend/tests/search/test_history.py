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


async def _import(client, h, *queries):
    r = await client.post(f"{URL}/import", json={"queries": list(queries)}, headers=h)
    assert r.status_code == 200, r.text
    return [i["query"] for i in r.json()]


async def test_import_goes_below_saved_queries(client, session):
    h = auth_headers(await make_user(session))
    await _add(client, h, "сумка")
    await _add(client, h, "обувь")
    merged = await _import(client, h, "пальто", "сумка", "платье", "Пальто")
    assert merged == ["обувь", "сумка", "пальто", "платье"]


async def test_import_into_empty_history_keeps_order(client, session):
    h = auth_headers(await make_user(session))
    assert await _import(client, h, "пальто", "обувь") == ["пальто", "обувь"]
    assert await _add(client, h, "сумка") == ["сумка", "пальто", "обувь"]


async def test_import_does_not_push_out_saved_queries(client, session):
    h = auth_headers(await make_user(session))
    saved = await _add(client, h, *(f"saved {i}" for i in range(20)))
    assert await _import(client, h, *(f"guest {i}" for i in range(20))) == saved


async def test_query_that_grows_in_lower_case(client, session):
    h = auth_headers(await make_user(session))
    assert len((await _add(client, h, "İ" * 100))[0]) == 100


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


async def test_short_query_has_the_same_error_as_search(client, session):
    h = auth_headers(await make_user(session))
    for url in (URL, f"{URL}/import"):
        r = await client.post(url, json={"queries": [" a "]}, headers=h)
        assert (r.status_code, r.json()["detail"]) == (422, "query_too_short")
