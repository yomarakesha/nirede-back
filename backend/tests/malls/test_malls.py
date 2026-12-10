from tests.factories import auth_headers, make_admin, make_mall, make_shop


def _mall_body(**kw):
    body = {
        "kind": "mall",
        "name_ru": "Беркарар",
        "name_tk": "Berkarar",
        "address_ru": "ул. Ататюрка, 80",
        "address_tk": "Atatürk köçesi, 80",
        "hours_ru": "ежедневно 9:00–23:00",
        "hours_tk": "her gün 9:00–23:00",
        "photo": "berkarar.webp",
        "lat": "37.9137",
        "lng": "58.3797",
    }
    return {**body, **kw}


async def test_admin_crud_mall(client, session):
    h = auth_headers(await make_admin(session))
    r = await client.post("/api/v1/admin/malls", json=_mall_body(), headers=h)
    assert r.status_code == 201, r.text
    mall_id = r.json()["id"]
    assert r.json()["photo_url"] == "/media/berkarar.webp"

    r = await client.patch(
        f"/api/v1/admin/malls/{mall_id}", json={"hours_ru": "вс, ср, чт"}, headers=h
    )
    assert r.status_code == 200
    assert r.json()["hours_ru"] == "вс, ср, чт"

    r = await client.get("/api/v1/admin/malls", headers=h)
    assert r.json()["total"] == 1

    assert (await client.delete(f"/api/v1/admin/malls/{mall_id}", headers=h)).status_code == 204
    assert (await client.get(f"/api/v1/malls/{mall_id}")).status_code == 404


async def test_bazaar(client, session):
    h = auth_headers(await make_admin(session))
    r = await client.post(
        "/api/v1/admin/malls",
        json=_mall_body(name_ru="Толкучка", kind="bazaar", subtitle_ru="Рынок «Алтын Асыр»"),
        headers=h,
    )
    assert r.status_code == 201, r.text
    assert r.json()["kind"] == "bazaar"
    assert r.json()["subtitle_ru"] == "Рынок «Алтын Асыр»"


async def test_bad_pin_422(client, session):
    h = auth_headers(await make_admin(session))
    r = await client.post("/api/v1/admin/malls", json=_mall_body(lat="91"), headers=h)
    assert r.status_code == 422


async def test_public_list_filters_kind_and_counts_shops(client, session):
    berkarar = await make_mall(session, "Беркарар")
    await make_mall(session, "Толкучка", kind="bazaar")
    await make_mall(session, "Закрытый", is_active=False)
    await make_shop(session, "A", mall=berkarar)
    await make_shop(session, "B", mall=berkarar)
    await make_shop(session, "Hidden", mall=berkarar, is_active=False)
    await make_shop(session, "Pending", mall=berkarar, status="pending")

    body = (await client.get("/api/v1/malls")).json()
    assert [(m["name_ru"], m["shop_count"]) for m in body] == [("Беркарар", 2), ("Толкучка", 0)]
    r = await client.get("/api/v1/malls", params={"kind": "bazaar"})
    assert [m["name_ru"] for m in r.json()] == ["Толкучка"]


async def test_mall_kind_change_blocked_by_shops(client, session):
    h = auth_headers(await make_admin(session))
    mall = await make_mall(session)
    await make_shop(session, "X", mall=mall, floor=4)
    r = await client.patch(f"/api/v1/admin/malls/{mall.id}", json={"kind": "bazaar"}, headers=h)
    assert r.status_code == 409
    assert r.json()["detail"] == "mall_has_shops_of_other_kind"


async def test_kind_check_matches_shop_validation(client, session):
    h = auth_headers(await make_admin(session))
    bazaar = await make_mall(session, "Rows", kind="bazaar")
    await make_shop(session, "Y", mall=bazaar, row="")
    r = await client.patch(f"/api/v1/admin/malls/{bazaar.id}", json={"sort_order": 1}, headers=h)
    assert r.status_code == 409


async def test_jygyldyk_kind_filter(client, session):
    await make_mall(session)
    await make_mall(session, "Jygyldyk", kind="jygyldyk")
    r = await client.get("/api/v1/malls", params={"kind": "jygyldyk"})
    assert [(m["name_ru"], m["kind"]) for m in r.json()] == [("Jygyldyk", "jygyldyk")]


async def test_kind_change_to_jygyldyk_blocked_by_bazaar_shops(client, session):
    h = auth_headers(await make_admin(session))
    bazaar = await make_mall(session, "Rows", kind="bazaar")
    await make_shop(session, "Y", mall=bazaar, row="3")
    r = await client.patch(f"/api/v1/admin/malls/{bazaar.id}", json={"kind": "jygyldyk"}, headers=h)
    assert r.status_code == 409
    assert r.json()["detail"] == "mall_has_shops_of_other_kind"
