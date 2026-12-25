import logging
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any, Protocol

from app.config import get_settings
from app.modules.notifications.fcm import FcmPushSender

logger = logging.getLogger(__name__)


class PushSender(Protocol):
    async def send(
        self, tokens: list[str], title: str, body: str, data: dict[str, Any]
    ) -> list[str]:
        """Send to every token; returns the dead ones, which should be forgotten."""
        ...


class LoggingPushSender:
    """Used while FCM_CREDENTIALS_FILE is not set: nothing leaves the server."""

    async def send(
        self, tokens: list[str], title: str, body: str, data: dict[str, Any]
    ) -> list[str]:
        logger.info("push to %d device(s): %s", len(tokens), title)
        return []


@lru_cache
def _fcm(credentials: Path) -> FcmPushSender:
    """One sender per process, so its access token is reused."""
    return FcmPushSender.from_file(credentials)


def get_push_sender() -> PushSender:
    credentials = get_settings().fcm_credentials_file
    return _fcm(credentials) if credentials else LoggingPushSender()


@dataclass
class PushMessage:
    tokens: list[str]
    title: str
    body: str
    data: dict[str, Any] = field(default_factory=dict)
