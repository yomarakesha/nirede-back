"""Placeholder pictures for the demo seed, drawn with Pillow so seeding needs no network.

Every function returns WEBP bytes, the format uploads are stored in.
"""

import colorsys
import hashlib
import io
from functools import cache

from PIL import Image, ImageDraw, ImageFont

FONT_PATHS = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
    "/Library/Fonts/Arial Unicode.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
)


@cache
def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in FONT_PATHS:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def _palette(key: str) -> tuple[tuple[int, int, int], tuple[int, int, int]]:
    """Two related colors picked from the key, so the same shop always gets the same look."""
    hue = int(hashlib.md5(key.encode()).hexdigest()[:4], 16) / 0xFFFF

    def rgb(h, lightness, saturation):
        return tuple(round(c * 255) for c in colorsys.hls_to_rgb(h % 1, lightness, saturation))

    return rgb(hue, 0.55, 0.6), rgb(hue + 0.08, 0.35, 0.65)


def _gradient(size: tuple[int, int], key: str) -> Image.Image:
    top, bottom = _palette(key)
    width, height = size
    column = Image.new("RGB", (1, height))
    for y in range(height):
        t = y / max(height - 1, 1)
        color = tuple(round(a + (b - a) * t) for a, b in zip(top, bottom, strict=True))
        column.putpixel((0, y), color)
    return column.resize(size)


def _fit_font(draw: ImageDraw.ImageDraw, text: str, max_width: int, size: int):
    while size > 12:
        font = _font(size)
        if draw.textlength(text, font=font) <= max_width:
            return font
        size -= 4
    return _font(size)


def _center_text(draw, text, y, width, size, fill="white"):
    font = _fit_font(draw, text, int(width * 0.86), size)
    draw.text((width / 2, y), text, font=font, fill=fill, anchor="mm")


def _webp(img: Image.Image) -> bytes:
    out = io.BytesIO()
    img.save(out, "WEBP", quality=85)
    return out.getvalue()


def initials(name: str) -> str:
    words = name.replace("-", " ").split()
    return "".join(w[0] for w in words[:2]).upper() if len(words) > 1 else name[:2].upper()


def logo(name: str) -> bytes:
    """Square logo: initials on a colored circle."""
    size = 512
    img = Image.new("RGB", (size, size), "white")
    circle = _gradient((size, size), name)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((16, 16, size - 16, size - 16), fill=255)
    img.paste(circle, mask=mask)
    _center_text(ImageDraw.Draw(img), initials(name), size / 2, size, 200)
    return _webp(img)


def cover(key: str, title: str, subtitle: str | None = None, variant: int = 0) -> bytes:
    """Landscape picture for galleries: title and caption over a gradient with soft shapes."""
    width, height = 1200, 800
    img = _gradient((width, height), f"{key}:{variant}")
    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    shapes = ImageDraw.Draw(overlay)
    seed = int(hashlib.md5(f"{key}:{variant}".encode()).hexdigest()[:8], 16)
    for i in range(5):
        r = 120 + (seed >> (i * 3)) % 220
        x = (seed >> (i * 5)) % width
        y = (seed >> (i * 4 + 2)) % height
        shapes.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, 28))
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    draw = ImageDraw.Draw(img)
    _center_text(draw, title, height / 2 - (40 if subtitle else 0), width, 110)
    if subtitle:
        _center_text(draw, subtitle, height / 2 + 70, width, 48, fill=(255, 255, 255))
    return _webp(img)


def banner(key: str, badge: str, title: str) -> bytes:
    """Promotion banner: big badge ("−30%") and the promotion title."""
    width, height = 1200, 600
    img = _gradient((width, height), key)
    draw = ImageDraw.Draw(img)
    _center_text(draw, badge, height / 2 - 60, width, 180)
    _center_text(draw, title, height / 2 + 110, width, 56)
    return _webp(img)


def icon(key: str, label: str) -> bytes:
    """Category tile icon: first letter on a rounded square."""
    size = 256
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size - 1, size - 1), radius=56, fill=255)
    img.paste(_gradient((size, size), key), mask=mask)
    _center_text(ImageDraw.Draw(img), label[:1].upper(), size / 2, size, 140)
    return _webp(img)
