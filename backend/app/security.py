import hashlib
import hmac
import secrets
from datetime import timedelta

import jwt
from fastapi import HTTPException, status

from app.config import get_settings
from app.timeutil import utcnow

_ALGORITHM = "HS256"
_SOCIAL_LINK = "social_link"


def create_access_token(user_id: int, role: str) -> str:
    settings = get_settings()
    payload = {
        "sub": str(user_id),
        "role": role,
        "exp": utcnow() + timedelta(minutes=settings.access_ttl_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=_ALGORITHM)


def decode_access_token(token: str) -> int:
    try:
        payload = jwt.decode(token, get_settings().jwt_secret, algorithms=[_ALGORITHM])
        return int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError) as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid_token") from exc


def create_social_link_token(provider: str, subject: str, name: str | None) -> str:
    """Proof that a Google/Apple sign-in was checked, to be sent back with the SMS code.

    The audience keeps it apart from access tokens: neither is accepted as the other.
    """
    payload = {
        "aud": _SOCIAL_LINK,
        "provider": provider,
        "subject": subject,
        "name": name,
        "exp": utcnow() + timedelta(minutes=get_settings().social_link_ttl_minutes),
    }
    return jwt.encode(payload, get_settings().jwt_secret, algorithm=_ALGORITHM)


def decode_social_link_token(token: str) -> dict:
    try:
        return jwt.decode(
            token, get_settings().jwt_secret, algorithms=[_ALGORITHM], audience=_SOCIAL_LINK
        )
    except jwt.PyJWTError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid_link_token") from exc


def hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


def hash_otp(phone: str, code: str) -> str:
    key = get_settings().jwt_secret.encode()
    return hmac.new(key, f"{phone}:{code}".encode(), hashlib.sha256).hexdigest()


def generate_otp() -> str:
    return f"{secrets.randbelow(100_000):05d}"


def generate_refresh_token() -> str:
    return secrets.token_urlsafe(32)
