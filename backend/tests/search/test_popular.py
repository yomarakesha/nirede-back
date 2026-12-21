from datetime import timedelta

from app.modules.search.models import SearchHistory
from app.timeutil import utcnow
from tests.factories import auth_headers, make_user

URL = "/api/v1/search/popular"


async def _search(session, query: str, users, days_ago: int = 0) -> None:
    when = utcnow() - timedelta(days=days_ago)
    session.add_all(SearchHistory(user_id=u.id, query=query, searched_at=when) for u in users)
    await session.flush()


async def test_most_searched_first(client, session):
    users = [await make_user(session, phone=f"+9936510000{i}") for i in range(5)]
    await _search(session, "пальто", users)
    await _search(session, "обувь", users[:3])
    await _search(session, "духи", users[:4])
    await _search(session, "мой личный запрос", users[:2])  # too few people
    await _search(session, "ёлка", users, days_ago=31)  # too old
    r = await client.get(URL)
    assert r.status_code == 200, r.text
    assert [p["query"] for p in r.json()] == ["пальто", "духи", "обувь"]
    assert len((await client.get(URL, params={"limit": 1})).json()) == 1


async def test_empty_at_the_start(client):
    assert (await client.get(URL)).json() == []


async def test_imported_guest_queries_do_not_count(client, session):
    users = [await make_user(session, phone=f"+9936510000{i}") for i in range(3)]
    for user in users:
        r = await client.post(
            "/api/v1/me/search-history/import",
            json={"queries": ["пальто"]},
            headers=auth_headers(user),
        )
        assert r.status_code in (200, 204), r.text
    assert (await client.get(URL)).json() == []
    for user in users:
        r = await client.post(
            "/api/v1/me/search-history", json={"queries": ["пальто"]}, headers=auth_headers(user)
        )
        assert r.status_code in (200, 204), r.text
    assert [p["query"] for p in (await client.get(URL)).json()] == ["пальто"]
