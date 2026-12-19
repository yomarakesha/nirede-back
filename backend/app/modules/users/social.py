"""Sign-in with Google and Apple: checks the id_token the app got from the provider's SDK."""

import asyncio
from dataclasses import dataclass
from functools import lru_cache
from typing import Protocol

import jwt
from fastapi import HTTPException, status

from app.config import get_settings
from app.enums import SocialProvider

_KEYS_URL = {
    SocialProvider.google: "https://www.googleapis.com/oauth2/v3/certs",
    SocialProvider.apple: "https://appleid.apple.com/auth/keys",
}
_ISSUERS = {
    SocialProvider.google: ["https://accounts.google.com", "accounts.google.com"],
    SocialProvider.apple: ["https://appleid.apple.com"],
}
_TIMEOUT = 5  # seconds


@dataclass
class SocialAccount:
    subject: str
    name: str | None = None


class SocialVerifier(Protocol):
    async def verify(self, provider: SocialProvider, id_token: str) -> SocialAccount: ...


@lru_cache
def _keys(provider: SocialProvider) -> jwt.PyJWKClient:
    """Public keys of the provider; the client caches them."""
    return jwt.PyJWKClient(_KEYS_URL[provider], lifespan=3600, timeout=_TIMEOUT)


class JwksVerifier:
    async def verify(self, provider: SocialProvider, id_token: str) -> SocialAccount:
        settings = get_settings()
        audience = {
            SocialProvider.google: settings.google_client_ids,
            SocialProvider.apple: settings.apple_client_ids,
        }[provider]
        if not audience:
            raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "social_login_off")
        try:
            # The key request is blocking.
            key = await asyncio.to_thread(_keys(provider).get_signing_key_from_jwt, id_token)
            claims = jwt.decode(
                id_token,
                key,
                algorithms=["RS256"],
                audience=audience,
                issuer=_ISSUERS[provider],
                options={"require": ["exp", "iat", "sub"]},
                leeway=30,
            )
        except jwt.PyJWKClientConnectionError as exc:
            raise HTTPException(
                status.HTTP_503_SERVICE_UNAVAILABLE, "social_login_unavailable"
            ) from exc
        except jwt.PyJWTError as exc:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid_id_token") from exc
        return SocialAccount(subject=claims["sub"], name=claims.get("name"))


def get_social_verifier() -> SocialVerifier:
    return JwksVerifier()
