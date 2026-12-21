from datetime import timedelta

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import update

from app.config import Settings
from app.modules.users import service as users_service
from app.modules.users.models import OtpCode
from app.timeutil import utcnow


async def _login(client, phone="+99365123456", code="12345"):
    r = await client.post("/api/v1/auth/otp/request", json={"phone": phone})
    assert r.status_code == 204, r.text
    return await client.post("/api/v1/auth/otp/verify", json={"phone": phone, "code": code})


async def _allow_new_request(session):
    # Push previous OTPs out of the 1/min rate-limit window.
    await session.execute(update(OtpCode).values(created_at=utcnow() - timedelta(minutes=2)))


async def test_otp_login_creates_user(client, sms):
    r = await _login(client)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["user"]["phone"] == "+99365123456"
    assert body["user"]["role"] == "user"
    assert body["access_token"] and body["refresh_token"]
    assert len(sms.sent) == 1 and "12345" in sms.sent[0][1]


async def test_same_user_for_phone_variants(client, session, sms):
    first = (await _login(client, "+993 65 12 34 56")).json()["user"]["id"]
    await _allow_new_request(session)
    second = (await _login(client, "865123456")).json()["user"]["id"]
    assert first == second


async def test_wrong_code_then_lockout(client, sms):
    await client.post("/api/v1/auth/otp/request", json={"phone": "+99365123456"})
    for _ in range(5):
        r = await client.post(
            "/api/v1/auth/otp/verify", json={"phone": "+99365123456", "code": "00000"}
        )
        assert r.status_code == 401
        assert r.json()["detail"] == "otp_invalid"
    r = await client.post(
        "/api/v1/auth/otp/verify", json={"phone": "+99365123456", "code": "12345"}
    )
    assert r.status_code == 401
    assert r.json()["detail"] == "otp_expired"


async def test_expired_code(client, session, sms):
    await client.post("/api/v1/auth/otp/request", json={"phone": "+99365123456"})
    await session.execute(update(OtpCode).values(expires_at=utcnow() - timedelta(seconds=1)))
    r = await client.post(
        "/api/v1/auth/otp/verify", json={"phone": "+99365123456", "code": "12345"}
    )
    assert r.status_code == 401
    assert r.json()["detail"] == "otp_expired"


async def test_rate_limit(client, sms):
    r1 = await client.post("/api/v1/auth/otp/request", json={"phone": "+99365123456"})
    r2 = await client.post("/api/v1/auth/otp/request", json={"phone": "+99365123456"})
    assert r1.status_code == 204
    assert r2.status_code == 409
    assert r2.json()["detail"] == "otp_rate_limited"


async def test_hourly_rate_limit(client, session, sms):
    for _ in range(5):
        r = await client.post("/api/v1/auth/otp/request", json={"phone": "+99365123456"})
        assert r.status_code == 204
        await session.execute(
            update(OtpCode).values(created_at=OtpCode.created_at - timedelta(minutes=2))
        )
    r = await client.post("/api/v1/auth/otp/request", json={"phone": "+99365123456"})
    assert r.status_code == 409


async def test_invalid_phone_422(client, sms):
    r = await client.post("/api/v1/auth/otp/request", json={"phone": "123"})
    assert r.status_code == 422


async def test_refresh_rotates(client, sms):
    tokens = (await _login(client)).json()
    r = await client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert r.status_code == 200
    assert r.json()["refresh_token"] != tokens["refresh_token"]
    reuse = await client.post(
        "/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
    )
    assert reuse.status_code == 401


async def test_logout_revokes(client, sms):
    tokens = (await _login(client)).json()
    r = await client.post("/api/v1/auth/logout", json={"refresh_token": tokens["refresh_token"]})
    assert r.status_code == 204
    r = await client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert r.status_code == 401


async def test_attempts_counted_in_db(client, session, sms):
    await client.post("/api/v1/auth/otp/request", json={"phone": "+99365123456"})
    await client.post("/api/v1/auth/otp/verify", json={"phone": "+99365123456", "code": "00000"})
    await client.post("/api/v1/auth/otp/verify", json={"phone": "+99365123456", "code": "00000"})
    from sqlalchemy import select

    attempts = await session.scalar(select(OtpCode.attempts))
    assert attempts == 2


async def test_daily_otp_cap(client, session, sms):
    for _ in range(10):
        r = await client.post("/api/v1/auth/otp/request", json={"phone": "+99365123456"})
        assert r.status_code == 204
        await session.execute(
            update(OtpCode).values(created_at=OtpCode.created_at - timedelta(hours=2))
        )
    r = await client.post("/api/v1/auth/otp/request", json={"phone": "+99365123456"})
    assert r.status_code == 409
    assert r.json()["detail"] == "otp_rate_limited"


async def test_login_does_not_reset_daily_otp_cap(client, session, sms):
    phone = "+99365123456"
    for _ in range(10):
        r = await client.post("/api/v1/auth/otp/request", json={"phone": phone})
        assert r.status_code == 204
        r = await client.post("/api/v1/auth/otp/verify", json={"phone": phone, "code": "12345"})
        assert r.status_code == 200
        await session.execute(
            update(OtpCode).values(created_at=OtpCode.created_at - timedelta(hours=2))
        )
    r = await client.post("/api/v1/auth/otp/request", json={"phone": phone})
    assert r.status_code == 409


async def test_used_code_cannot_log_in_again(client, sms):
    phone = "+99365123456"
    await client.post("/api/v1/auth/otp/request", json={"phone": phone})
    r = await client.post("/api/v1/auth/otp/verify", json={"phone": phone, "code": "12345"})
    assert r.status_code == 200
    r = await client.post("/api/v1/auth/otp/verify", json={"phone": phone, "code": "12345"})
    assert r.status_code == 401


@pytest.fixture
def test_login(monkeypatch):
    settings = Settings(test_login_phone="99361111111", test_login_code="11111")
    monkeypatch.setattr(users_service, "get_settings", lambda: settings)


async def test_test_phone_logs_in_with_fixed_code(client, sms, test_login):
    for _ in range(2):  # no rate limit, no SMS, same user each time
        r = await _login(client, phone="+99361111111", code="11111")
        assert r.status_code == 200, r.text
        assert r.json()["user"]["phone"] == "+99361111111"
    assert sms.sent == []


async def test_test_phone_rejects_wrong_code(client, sms, test_login):
    r = await _login(client, phone="+99361111111", code="12345")
    assert r.status_code == 401
    assert r.json()["detail"] == "otp_invalid"


async def test_other_phones_unaffected_by_test_login(client, sms, test_login):
    r = await _login(client, code="11111")
    assert r.status_code == 401


def _client_from(app, ip: str) -> AsyncClient:
    return AsyncClient(transport=ASGITransport(app=app, client=(ip, 1)), base_url="http://test")


async def _request_codes(app, ip: str, phones: range) -> list[int]:
    async with _client_from(app, ip) as c:
        return [
            (
                await c.post("/api/v1/auth/otp/request", json={"phone": f"+993650000{n:02}"})
            ).status_code
            for n in phones
        ]


@pytest.fixture
def ip_limits(monkeypatch):
    settings = Settings(otp_per_ip_hour=3, otp_per_ip_day=5)
    monkeypatch.setattr(users_service, "get_settings", lambda: settings)


async def test_otp_hourly_cap_per_ip(app, session, sms, ip_limits):
    assert await _request_codes(app, "95.85.96.1", range(4)) == [204, 204, 204, 409]
    assert len(sms.sent) == 3
    assert await _request_codes(app, "95.85.96.2", range(10, 11)) == [204]  # another address
    await session.execute(
        update(OtpCode).values(created_at=OtpCode.created_at - timedelta(hours=2))
    )
    # The hour is over; the daily cap of 5 stops the third one.
    assert await _request_codes(app, "95.85.96.1", range(20, 23)) == [204, 204, 409]


async def test_otp_cap_counts_an_ipv6_network_as_one(app, sms, ip_limits):
    for n in range(3):
        assert await _request_codes(app, f"2a00:1450:4001::{n + 1}", range(n, n + 1)) == [204]
    assert await _request_codes(app, "2a00:1450:4001::99", range(50, 51)) == [409]
    assert await _request_codes(app, "2a00:1450:4001:1::1", range(51, 52)) == [204]


@pytest.mark.parametrize("ip", ["127.0.0.1", "172.18.0.1", "::1", "testclient"])
async def test_otp_cap_ignores_a_proxy_address(app, sms, ip_limits, ip):
    """A proxy that does not pass X-Forwarded-For must not lock everyone out."""
    assert await _request_codes(app, ip, range(5)) == [204] * 5


@pytest.mark.parametrize("code", ["1234", "123456", "12a45"])
async def test_code_must_be_five_digits(client, code):
    r = await client.post("/api/v1/auth/otp/verify", json={"phone": "+99365123456", "code": code})
    assert r.status_code == 422
