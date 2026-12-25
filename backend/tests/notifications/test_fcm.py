import json
from urllib.parse import parse_qs

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from app.config import Settings
from app.modules.notifications import fcm
from app.modules.notifications.fcm import FcmPushSender

TOKEN_URI = "https://oauth2.googleapis.com/token"


def _error(status, *details, **kwargs):
    return httpx.Response(status, json={"error": {"code": status, "details": details}}, **kwargs)


UNREGISTERED = {"errorCode": "UNREGISTERED"}
BAD_TOKEN = {"fieldViolations": [{"field": "message.token"}]}
BAD_DATA = {"fieldViolations": [{"field": "message.data[0].value"}]}


@pytest.fixture(scope="module")
def key():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


class FakeGoogle:
    """Answers per device: a list of responses or exceptions, then success."""

    def __init__(self, key):
        self.key = key
        self.answers = {}
        self.messages = []
        self.sign_ins = 0
        self.sleeps = []

    def __call__(self, request):
        if str(request.url) == TOKEN_URI:
            self.sign_ins += 1
            [assertion] = parse_qs(request.content.decode())["assertion"]
            claims = jwt.decode(
                assertion, self.key.public_key(), algorithms=["RS256"], audience=TOKEN_URI
            )
            assert claims["iss"] == "push@nirede.test"
            return httpx.Response(200, json={"access_token": "secret", "expires_in": 3600})
        assert str(request.url) == "https://fcm.googleapis.com/v1/projects/nirede/messages:send"
        assert request.headers["Authorization"] == "Bearer secret"
        message = json.loads(request.content)["message"]
        self.messages.append(message)
        answers = self.answers.get(message["token"])
        answer = answers.pop(0) if answers else httpx.Response(200, json={"name": "x"})
        if isinstance(answer, Exception):
            raise answer
        return answer


@pytest.fixture
def google(key, monkeypatch):
    google = FakeGoogle(key)

    async def sleep(seconds):
        google.sleeps.append(seconds)

    monkeypatch.setattr(fcm.asyncio, "sleep", sleep)
    return google


@pytest.fixture
def sender(key, google):
    pem = key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    ).decode()
    account = {
        "project_id": "nirede",
        "client_email": "push@nirede.test",
        "private_key": pem,
        "token_uri": TOKEN_URI,
    }
    return FcmPushSender(account, httpx.MockTransport(google))


async def _send(sender, *tokens):
    return await sender.send(list(tokens), "Беркарар", "Скидка", {"promotion_id": 7})


async def test_message(sender, google):
    assert await _send(sender, "a") == []
    [message] = google.messages
    assert message["token"] == "a"
    assert message["notification"] == {"title": "Беркарар", "body": "Скидка"}
    assert message["data"] == {"promotion_id": "7"}
    assert message["android"]["notification"]["channel_id"] == "default"


async def test_every_device_once_with_one_sign_in(sender, google):
    tokens = [f"t{i}" for i in range(120)]
    await _send(sender, *tokens)
    await _send(sender, "last")
    assert sorted(m["token"] for m in google.messages) == sorted([*tokens, "last"])
    assert google.sign_ins == 1


async def test_only_dead_tokens_are_returned(sender, google):
    google.answers = {
        "gone": [_error(404, UNREGISTERED)],
        "not-fcm": [_error(400, BAD_TOKEN)],
        "bad-data": [_error(400, BAD_DATA)],
        "other-project": [_error(403, {"errorCode": "SENDER_ID_MISMATCH"})],
        "no-project": [_error(404)],
        "html": [httpx.Response(404, text="<html>")],
    }
    assert sorted(await _send(sender, *google.answers, "ok")) == ["gone", "not-fcm"]


async def test_retries(sender, google):
    google.answers = {"a": [_error(503, headers={"Retry-After": "7"}), httpx.ConnectError("x")]}
    assert await _send(sender, "a") == []
    assert len(google.messages) == 3
    assert google.sleeps == [7, 4]


async def test_gives_up(sender, google):
    google.answers = {"a": [_error(429) for _ in range(5)]}
    assert await _send(sender, "a", "b") == []
    assert [m["token"] for m in google.messages].count("a") == 3


async def test_read_timeout_is_not_retried(sender, google):
    google.answers = {"a": [httpx.ReadTimeout("x")]}
    assert await _send(sender, "a", "b") == []
    assert sorted(m["token"] for m in google.messages) == ["a", "b"]


def test_credentials_setting(tmp_path):
    assert Settings(_env_file=None, fcm_credentials_file="").fcm_credentials_file is None
    with pytest.raises(ValueError, match="FCM_CREDENTIALS_FILE"):
        Settings(_env_file=None, fcm_credentials_file=tmp_path / "missing.json")
