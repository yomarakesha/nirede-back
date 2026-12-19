import time
from datetime import timedelta

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from sqlalchemy import select, update

from app.config import Settings
from app.enums import SocialProvider
from app.modules.users import social
from app.modules.users.models import OtpCode, User, UserIdentity
from app.security import create_access_token, create_social_link_token
from tests.factories import make_user

PHONE = "+99365123456"
CLIENT_ID = "web.apps.googleusercontent.com"
KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


class FakeKeys:
    def get_signing_key_from_jwt(self, token):
        jwt.get_unverified_header(token)  # garbage fails here, as in the real client
        return KEY.public_key()


@pytest.fixture(autouse=True)
def google(monkeypatch):
    monkeypatch.setattr(social, "_keys", lambda provider: FakeKeys())
    monkeypatch.setattr(
        social, "get_settings", lambda: Settings(google_client_ids=[CLIENT_ID, "other"])
    )


def _id_token(key=KEY, **claims) -> str:
    now = int(time.time())
    payload = {
        "iss": "https://accounts.google.com",
        "aud": CLIENT_ID,
        "sub": "g-1",
        "name": "Мерген",
        "iat": now,
        "exp": now + 3600,
        **claims,
    }
    return jwt.encode(payload, key, algorithm="RS256", headers={"kid": "k"})


async def _social(client, token=None, **kw):
    body = {"provider": "google", "id_token": token or _id_token(), **kw}
    return await client.post("/api/v1/auth/social", json=body)


async def _confirm(client, link_token, phone=PHONE):
    r = await client.post("/api/v1/auth/otp/request", json={"phone": phone})
    assert r.status_code == 204, r.text
    return await client.post(
        "/api/v1/auth/otp/verify",
        json={"phone": phone, "code": "12345", "link_token": link_token},
    )


async def test_first_sign_in_asks_for_the_phone_then_remembers(client, sms):
    first = (await _social(client)).json()
    assert first["auth"] is None and first["link_token"]
    r = await _confirm(client, first["link_token"])
    assert r.status_code == 200, r.text
    user = r.json()["user"]
    assert (user["phone"], user["name"]) == (PHONE, "Мерген")

    again = (await _social(client)).json()
    assert again["link_token"] is None
    assert again["auth"]["user"]["id"] == user["id"]
    headers = {"Authorization": f"Bearer {again['auth']['access_token']}"}
    assert (await client.get("/api/v1/me", headers=headers)).status_code == 200


async def test_connects_to_the_existing_user_of_the_phone(client, session, sms):
    user = await make_user(session, phone=PHONE, name="Аман")
    link = (await _social(client, name="Из приложения")).json()["link_token"]
    body = (await _confirm(client, link)).json()["user"]
    assert (body["id"], body["name"]) == (user.id, "Аман")


async def test_another_google_account_replaces_the_first(client, session, sms):
    for sub in ("g-1", "g-2"):
        link = (await _social(client, _id_token(sub=sub))).json()["link_token"]
        assert (await _confirm(client, link)).status_code == 200
        await session.execute(
            update(OtpCode).values(created_at=OtpCode.created_at - timedelta(minutes=2))
        )
    assert list(await session.scalars(select(UserIdentity.subject))) == ["g-2"]
    assert (await _social(client)).json()["auth"] is None


async def test_wrong_code_connects_nothing(client, session, sms):
    link = (await _social(client)).json()["link_token"]
    await client.post("/api/v1/auth/otp/request", json={"phone": PHONE})
    r = await client.post(
        "/api/v1/auth/otp/verify", json={"phone": PHONE, "code": "00000", "link_token": link}
    )
    assert r.status_code == 401
    assert list(await session.scalars(select(UserIdentity))) == []


async def test_bad_link_token_keeps_the_code_usable(client, session, sms):
    access = create_access_token((await make_user(session)).id, "user")
    r = await _confirm(client, access)
    assert (r.status_code, r.json()["detail"]) == (401, "invalid_link_token")
    r = await client.post("/api/v1/auth/otp/verify", json={"phone": PHONE, "code": "12345"})
    assert r.status_code == 200


async def test_link_token_is_not_an_access_token(client, session):
    user = await make_user(session)
    token = create_social_link_token(SocialProvider.google, str(user.id), None)
    r = await client.get("/api/v1/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401


OTHER_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.mark.parametrize(
    "token",
    [
        "garbage",
        _id_token(aud="someone-else"),
        _id_token(iss="https://evil.example"),
        _id_token(exp=int(time.time()) - 3600),
        _id_token(key=OTHER_KEY),
    ],
)
async def test_bad_id_token(client, token):
    r = await _social(client, token)
    assert (r.status_code, r.json()["detail"]) == (401, "invalid_id_token")


async def test_provider_without_client_ids_is_off(client):
    r = await client.post("/api/v1/auth/social", json={"provider": "apple", "id_token": "x"})
    assert (r.status_code, r.json()["detail"]) == (503, "social_login_off")


async def test_provider_keys_unreachable(client, monkeypatch):
    class Down:
        def get_signing_key_from_jwt(self, token):
            raise jwt.PyJWKClientConnectionError("timeout")

    monkeypatch.setattr(social, "_keys", lambda provider: Down())
    r = await _social(client)
    assert (r.status_code, r.json()["detail"]) == (503, "social_login_unavailable")


async def test_delete_account_forgets_the_google_account(client, session, sms):
    link = (await _social(client)).json()["link_token"]
    tokens = (await _confirm(client, link)).json()
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    assert (await client.delete("/api/v1/me", headers=headers)).status_code == 204
    assert list(await session.scalars(select(User))) == []
    assert (await _social(client)).json()["auth"] is None
