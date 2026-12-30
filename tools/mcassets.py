"""Shared helpers for Terraria Mobs asset generators (stdlib only)."""

from __future__ import annotations

import json
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BP = ROOT / "behavior_pack"
RP = ROOT / "resource_pack"


def hex_rgba(value: str, alpha: int = 255) -> tuple[int, int, int, int]:
    value = value.lstrip("#")
    return (int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16), alpha)


def write_png(path: Path, pixels: list[tuple[int, int, int, int]], width: int, height: int) -> None:
    """Write row-major RGBA pixels as an 8-bit PNG."""
    if len(pixels) != width * height:
        raise ValueError(f"expected {width * height} pixels, got {len(pixels)}")
    raw = bytearray()
    for y in range(height):
        raw.append(0)  # filter type 0 (None)
        for r, g, b, a in pixels[y * width:(y + 1) * width]:
            raw.extend((r, g, b, a))

    def chunk(tag: bytes, data: bytes) -> bytes:
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


class Canvas:
    """Simple RGBA pixel canvas."""

    def __init__(self, width: int, height: int, fill=(0, 0, 0, 0)):
        self.width = width
        self.height = height
        self.pixels = [fill] * (width * height)

    def set(self, x: int, y: int, color: tuple[int, int, int, int]) -> None:
        if 0 <= x < self.width and 0 <= y < self.height:
            self.pixels[y * self.width + x] = color
        else:
            raise ValueError(f"pixel ({x}, {y}) is outside the {self.width}x{self.height} canvas")

    def count_transparent(self) -> int:
        return sum(1 for p in self.pixels if p[3] == 0)

    def save(self, path: Path) -> None:
        write_png(path, self.pixels, self.width, self.height)


def cube_faces(u: int, v: int, sx: int, sy: int, sz: int) -> list[tuple[str, int, int, int, int]]:
    """Bedrock box-unwrap rectangles for a cube with size (sx, sy, sz) at UV (u, v).

    Layout (sz = depth, sx = width, sy = height)::

             +----+----+
             | up | dn |   height sz
        +----+----+----+----+
        | we | no | ea | so |   height sy
        +----+----+----+----+
          sz   sx   sz   sx

    Returns (face, x, y, width, height) in texture pixels.
    """
    u1 = u + sz
    u2 = u + sz + sx
    u3 = u + 2 * sz + sx
    v1 = v + sz
    return [
        ("up", u1, v, sx, sz),
        ("down", u2, v, sx, sz),
        ("west", u, v1, sz, sy),
        ("north", u1, v1, sx, sy),
        ("east", u2, v1, sz, sy),
        ("south", u3, v1, sx, sy),
    ]


def cube_uv_size(sx: int, sy: int, sz: int) -> tuple[int, int]:
    """Total UV region (width, height) needed by one cube."""
    return 2 * sz + 2 * sx, sy + sz


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2)
        handle.write("\n")
