"""Push delivery through Firebase Cloud Messaging, HTTP v1 API."""

import asyncio
import json
import logging
import time
from pathlib import Path
from typing import Any

import httpx
import jwt

logger = logging.getLogger(__name__)
# It logs every request at INFO: a line per device.
logging.getLogger("httpx").setLevel(logging.WARNING)

_SCOPE = "https://www.googleapis.com/auth/firebase.messaging"
_TIMEOUT = 10  # seconds
_CONCURRENCY = 50  # v1 takes one device per request
_ATTEMPTS = 3
_MAX_DELAY = 60  # seconds
_REFRESH_BEFORE = 300  # seconds before the access token expires


class FcmPushSender:
    def __init__(
        self, account: dict[str, str], transport: httpx.AsyncBaseTransport | None = None
    ) -> None:
        self._email = account["client_email"]
        self._key = account["private_key"]
        self._token_uri = account["token_uri"]
        self._url = f"https://fcm.googleapis.com/v1/projects/{account['project_id']}/messages:send"
        self._transport = transport
        self._access_token = ""
        self._refresh_at = 0.0

    @classmethod
    def from_file(cls, path: Path) -> "FcmPushSender":
        """`path`: the service account key (JSON) from the Firebase console."""
        return cls(json.loads(path.read_text()))

    async def send(
        self, tokens: list[str], title: str, body: str, data: dict[str, Any]
    ) -> list[str]:
        message = {
            "notification": {"title": title, "body": body},
            # FCM accepts only strings here.
            "data": {key: str(value) for key, value in data.items()},
            "android": {"priority": "high", "notification": {"channel_id": "default"}},
            "apns": {"payload": {"aps": {"sound": "default"}}},
        }
        dead: list[str] = []
        failed = 0
        queue = iter(tokens)

        async def worker(client: httpx.AsyncClient) -> None:
            nonlocal failed
            for token in queue:
                try:
                    response = await self._post(client, {"message": {**message, "token": token}})
                except (httpx.HTTPError, KeyError, ValueError) as exc:
                    failed += 1
                    logger.warning("FCM request failed: %r", exc)
                    continue
                if response.is_success:
                    continue
                if _is_dead(response):
                    dead.append(token)
                else:
                    failed += 1
                    logger.warning("FCM error %d: %s", response.status_code, response.text[:500])

        async with httpx.AsyncClient(timeout=_TIMEOUT, transport=self._transport) as client:
            # Before the fan-out: a bad key fails once here, not once per device.
            await self._authorize(client)
            await asyncio.gather(*(worker(client) for _ in range(min(_CONCURRENCY, len(tokens)))))
        logger.info(
            "FCM: %d sent, %d dead, %d failed",
            len(tokens) - len(dead) - failed,
            len(dead),
            failed,
        )
        return dead

    async def _post(self, client: httpx.AsyncClient, payload: dict[str, Any]) -> httpx.Response:
        """Retries what FCM asks to retry. A read timeout is not retried: the push may have
        been delivered already."""
        for attempt in range(1, _ATTEMPTS + 1):
            delay = float(2**attempt)
            try:
                response = await client.post(
                    self._url, json=payload, headers=await self._authorize(client)
                )
            except (httpx.ConnectError, httpx.ConnectTimeout):
                if attempt == _ATTEMPTS:
                    raise
            else:
                if response.status_code not in (429, 500, 503) or attempt == _ATTEMPTS:
                    return response
                retry_after = response.headers.get("Retry-After", "")
                if retry_after.isdecimal():
                    delay = float(retry_after)
                elif response.status_code == 429:
                    delay = _MAX_DELAY  # the quota is per minute
            await asyncio.sleep(min(delay, _MAX_DELAY))
        raise AssertionError("unreachable")

    async def _authorize(self, client: httpx.AsyncClient) -> dict[str, str]:
        if time.time() >= self._refresh_at:
            now = int(time.time())
            assertion = jwt.encode(
                {
                    "iss": self._email,
                    "scope": _SCOPE,
                    "aud": self._token_uri,
                    "iat": now,
                    "exp": now + 3600,
                },
                self._key,
                algorithm="RS256",
            )
            response = await client.post(
                self._token_uri,
                data={
                    "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
                    "assertion": assertion,
                },
            )
            response.raise_for_status()
            token = response.json()
            self._access_token = token["access_token"]
            self._refresh_at = now + token["expires_in"] - _REFRESH_BEFORE
        return {"Authorization": f"Bearer {self._access_token}"}


def _is_dead(response: httpx.Response) -> bool:
    """The app was removed, or the token is not an FCM token at all.

    Other 400, 403 and 404 answers mean a mistake in the message or in the server's
    credentials; the tokens must survive those.
    """
    try:
        details = response.json()["error"].get("details", [])
    except (ValueError, KeyError, TypeError, AttributeError):
        return False
    return any(
        detail.get("errorCode") == "UNREGISTERED"
        or any(v.get("field") == "message.token" for v in detail.get("fieldViolations", []))
        for detail in details
    )
