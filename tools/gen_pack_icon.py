#!/usr/bin/env python3
"""Generate pack_icon.png for both packs.

16x16 pixel art scaled x16 to a 256x256 PNG. Stdlib only.
"""

from __future__ import annotations

import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PALETTE = {
    ".": (27, 27, 47, 255),
    "#": (22, 50, 92, 255),
    "B": (61, 139, 255, 255),
    "H": (140, 196, 255, 255),
    "S": (42, 99, 196, 255),
    "K": (16, 16, 24, 255),
    "M": (15, 33, 64, 255),
    "g": (63, 143, 74, 255),
    "G": (44, 106, 56, 255),
}

# Blue slime on a dark background.
ART = [
    "................",
    "................",
    ".....######.....",
    "...##BBBBBB##...",
    "..#BBHHHBBBBB#..",
    ".#BBHHBBBBBBBB#.",
    ".#BHHBBBBBBBBB#.",
    ".#BBBBBBBBBBBB#.",
    ".#BBBKBBBBKBBB#.",
    ".#BBBKBBBBKBBB#.",
    ".#BBBBMMMMBBBB#.",
    ".#BBSSSSSSSSBB#.",
    "..############..",
    "................",
    "gggggggggggggggg",
    "GGGGGGGGGGGGGGGG",
]

SCALE = 16


def write_png(path: Path, rows: list[list[tuple[int, int, int, int]]]) -> None:
    height = len(rows)
    width = len(rows[0])
    raw = bytearray()
    for row in rows:
        raw.append(0)  # filter type 0 (None)
        for r, g, b, a in row:
            raw.extend((r, g, b, a))

    def chunk(tag: bytes, data: bytes) -> bytes:
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    path.write_bytes(png)


def build_icon() -> list[list[tuple[int, int, int, int]]]:
    for y, line in enumerate(ART):
        if len(line) != len(ART[0]):
            raise ValueError(f"ART row {y} has {len(line)} chars, expected {len(ART[0])}")
        for ch in line:
            if ch not in PALETTE:
                raise ValueError(f"ART row {y}: unknown palette char {ch!r}")

    rows: list[list[tuple[int, int, int, int]]] = []
    for line in ART:
        row: list[tuple[int, int, int, int]] = []
        for ch in line:
            row.extend([PALETTE[ch]] * SCALE)
        for _ in range(SCALE):
            rows.append(list(row))
    return rows


def main() -> None:
    rows = build_icon()
    for pack in ("behavior_pack", "resource_pack"):
        target = ROOT / pack / "pack_icon.png"
        write_png(target, rows)
        print(f"Wrote {target.relative_to(ROOT)} ({len(rows[0])}x{len(rows)})")


if __name__ == "__main__":
    main()
