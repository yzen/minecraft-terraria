#!/usr/bin/env python3
"""Generate 16x16 item icons (Terraria sprite recreations).

Palettes are sampled from the Terraria item sprites (docs/art-style.md).
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from mcassets import Canvas, RP, hex_rgba

# Terraria Gel item sprite, 16x14 px.
# A outline, B base, C shadow, D dark shade, E highlight.
GEL = [
    "....AAAAAAAA....",
    "....AAAAAAAA....",
    "..AADDDDBBBBAA..",
    "..AADDDDBBBBAA..",
    "..AADDBBEEEEBBAA",
    "..AADDBBEEEEBBAA",
    "AACCBBBBBBEEBBAA",
    "AADDBBBBBBEEBBAA",
    "AADDCCBBBBBBAA..",
    "AACCCCBBBBBBAA..",
    "..AACCCCCCCCAA..",
    "..AACCCCCCCCAA..",
    "....AAAAAAAA....",
    "....AAAAAAAA....",
]

GEL_PALETTE = {
    "A": "#253A84",  # outline
    "B": "#3462E3",  # base
    "C": "#2F54BF",  # shadow
    "D": "#2E53BF",  # dark shade
    "E": "#3A72FF",  # highlight
}


def paint_icon(rows: list[str], palette: dict[str, str], offset_y: int = 0) -> Canvas:
    canvas = Canvas(16, 16)
    colors = {sym: hex_rgba(value) for sym, value in palette.items()}
    for y, line in enumerate(rows):
        if len(line) != 16:
            raise ValueError(f"icon row {y} has {len(line)} chars, expected 16")
        for x, sym in enumerate(line):
            if sym == ".":
                continue
            if sym not in colors:
                raise ValueError(f"icon row {y}: unknown symbol {sym!r}")
            canvas.set(x, y + offset_y, colors[sym])
    return canvas


def main() -> None:
    gel = paint_icon(GEL, GEL_PALETTE, offset_y=1)
    gel.save(RP / "textures" / "items" / "gel.png")
    print("gel: wrote textures/items/gel.png (16x16)")


if __name__ == "__main__":
    main()
