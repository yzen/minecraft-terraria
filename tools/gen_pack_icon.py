#!/usr/bin/env python3
"""Generate pack_icon.png for both packs.

Closest 1:1 recreation of the Terraria Blue Slime sprite on a dark background.
Logical 16x11 slime grid (half of the 32x22 sprite) at x16 scale inside a
256x256 PNG. Palette values are sampled from the Terraria sprite.

Symbols: '.' background, '#' outline, 's' shadow, 'b' base, 'l' light, 'h' highlight.
"""

from __future__ import annotations

import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PALETTE = {
    ".": (61, 51, 87, 255),      # #3D3357 background
    "#": (10, 28, 66, 255),      # #0A1C42 sprite outline
    "s": (20, 56, 132, 255),     # #143884 sprite shadow
    "b": (26, 73, 172, 255),     # #1A49AC sprite base
    "l": (32, 90, 212, 255),     # #205AD4 sprite light
    "h": (64, 116, 226, 255),    # #4074E2 sprite highlight
    "_": (44, 37, 69, 255),      # #2C2545 ground shadow
}

# Terraria Blue Slime, logical 16x11 grid.
SLIME = [
    ".....######.....",
    "...##sbllll##...",
    "..#sbblllhhlb#..",
    ".#sbbllllhhhlb#.",
    ".#bbblllllhhll#.",
    "#sbbblllllllllb#",
    "#sbbbbllllllllb#",
    "#sbbbbbblllllbb#",
    "#ssbbbbbbbbbbbs#",
    ".#sssbbbbbbbss#.",
    "..############..",
]

# Slime sits on rows 2-12; row 13 holds a soft ground shadow.
CANVAS_W, CANVAS_H = 16, 16
SLIME_TOP = 2
GROUND_ROW = SLIME_TOP + len(SLIME)  # 13
GROUND = "..____________.."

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


def build_grid() -> list[str]:
    grid = ["." * CANVAS_W for _ in range(CANVAS_H)]
    for offset, line in enumerate(SLIME):
        grid[SLIME_TOP + offset] = line
    grid[GROUND_ROW] = GROUND
    for y, line in enumerate(grid):
        if len(line) != CANVAS_W:
            raise ValueError(f"grid row {y} has {len(line)} chars, expected {CANVAS_W}")
        for ch in line:
            if ch not in PALETTE:
                raise ValueError(f"grid row {y}: unknown palette char {ch!r}")
    return grid


def build_icon() -> list[list[tuple[int, int, int, int]]]:
    rows: list[list[tuple[int, int, int, int]]] = []
    for line in build_grid():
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
