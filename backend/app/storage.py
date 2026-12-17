import asyncio
import io
import uuid
import warnings
from pathlib import Path
from typing import Annotated, Protocol

from fastapi import Depends, HTTPException, UploadFile, status
from PIL import Image, UnidentifiedImageError

from app.config import get_settings
from app.timeutil import utcnow

ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_BYTES = 5 * 1024 * 1024
MAX_SIDE = 1600
MAX_PIXELS = 40_000_000  # checked from the header, before decoding


class Storage(Protocol):
    async def save(self, data: bytes, ext: str) -> str: ...

    async def delete(self, path: str) -> None: ...

    def url(self, path: str) -> str: ...


class LocalStorage:
    def __init__(self, root: Path, base_url: str) -> None:
        self.root = root
        self.base_url = base_url.rstrip("/")

    async def save(self, data: bytes, ext: str) -> str:
        now = utcnow()
        rel = f"{now:%Y}/{now:%m}/{uuid.uuid4().hex}.{ext}"
        target = self.root / rel
        await asyncio.to_thread(_write, target, data)
        return rel

    async def delete(self, path: str) -> None:
        """A file that is already gone is fine."""
        await asyncio.to_thread((self.root / path).unlink, missing_ok=True)

    def url(self, path: str) -> str:
        return f"{self.base_url}/{path}"


def _write(target: Path, data: bytes) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)


def get_storage() -> Storage:
    settings = get_settings()
    return LocalStorage(settings.media_dir, settings.media_url)


StorageDep = Annotated[Storage, Depends(get_storage)]


def media_url(path: str | None) -> str | None:
    """URL for a stored path; used by Out schemas."""
    return get_storage().url(path) if path else None


def to_webp(data: bytes) -> bytes:
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            img = Image.open(io.BytesIO(data))
    except (Image.DecompressionBombWarning, Image.DecompressionBombError) as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "image_too_large") from exc
    except (UnidentifiedImageError, OSError) as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "invalid_image") from exc
    try:
        with img:
            width, height = img.size
            if width * height > MAX_PIXELS:
                raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "image_too_large")
            img.draft("RGB", (MAX_SIDE, MAX_SIDE))  # JPEG: decode at reduced size
            img.load()
            img = img.convert("RGBA" if img.mode in ("RGBA", "LA", "P") else "RGB")
            img.thumbnail((MAX_SIDE, MAX_SIDE))
            out = io.BytesIO()
            img.save(out, "WEBP", quality=85)
            return out.getvalue()
    except (UnidentifiedImageError, OSError) as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "invalid_image") from exc


async def save_image(file: UploadFile, storage: Storage) -> str:
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "invalid_image")
    data = await file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "image_too_large")
    webp = await asyncio.to_thread(to_webp, data)
    return await storage.save(webp, "webp")


# Videos are stored as uploaded: no transcoding, only a type and size check.
VIDEO_TYPES = {"video/mp4": "mp4", "video/webm": "webm", "video/quicktime": "mov"}
VIDEO_MAX_BYTES = 50 * 1024 * 1024
_CHUNK = 1024 * 1024


def _looks_like_video(data: bytes, ext: str) -> bool:
    if ext == "webm":
        return data[:4] == b"\x1a\x45\xdf\xa3"  # EBML header
    return data[4:8] == b"ftyp"  # ISO base media (mp4, mov)


async def read_video(file: UploadFile) -> tuple[bytes, str]:
    """The bytes and the extension, after the type and size checks."""
    ext = VIDEO_TYPES.get(file.content_type or "")
    if ext is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "invalid_video")
    chunks, size = [], 0
    while chunk := await file.read(_CHUNK):
        size += len(chunk)
        if size > VIDEO_MAX_BYTES:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "video_too_large")
        chunks.append(chunk)
    data = b"".join(chunks)
    if not _looks_like_video(data, ext):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "invalid_video")
    return data, ext


async def save_video(file: UploadFile, storage: Storage) -> str:
    return await storage.save(*await read_video(file))
