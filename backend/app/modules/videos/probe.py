"""Reads what the feed needs from an uploaded video: length, orientation, first frame."""

import io
import math
from dataclasses import dataclass

import av
from av.error import FFmpegError
from PIL import Image

from app.storage import MAX_PIXELS

# The container format is fixed by the file type. Guessing it from the bytes would let an
# upload pass as a playlist that makes FFmpeg open other files or URLs.
_FORMATS = {"mp4": "mp4", "mov": "mov", "webm": "matroska"}


class UnreadableVideo(Exception):
    pass


@dataclass(frozen=True)
class VideoInfo:
    duration: float  # seconds
    width: int  # as displayed, after rotation
    height: int
    cover: bytes  # PNG


def probe(data: bytes, ext: str) -> VideoInfo:
    """Blocking: call it in a thread."""
    try:
        with av.open(io.BytesIO(data), format=_FORMATS[ext]) as container:
            if not container.streams.video or container.duration is None:
                raise UnreadableVideo
            stream = container.streams.video[0]
            if stream.codec_context.width * stream.codec_context.height > MAX_PIXELS:
                raise UnreadableVideo
            frame = next(container.decode(stream), None)
            if frame is None:
                raise UnreadableVideo
            image: Image.Image = frame.to_image()
            # Phones store a portrait video as a landscape one plus a rotation
            # (degrees counter-clockwise, as in PIL).
            if frame.rotation:
                image = image.rotate(frame.rotation, expand=True)
            out = io.BytesIO()
            image.save(out, "PNG")
            return VideoInfo(
                duration=container.duration / av.time_base,
                width=image.width,
                height=image.height,
                cover=out.getvalue(),
            )
    except (FFmpegError, ValueError) as exc:
        raise UnreadableVideo from exc


def whole_seconds(duration: float) -> int:
    """What "0:24" shows; never 0."""
    return max(1, math.floor(duration))
