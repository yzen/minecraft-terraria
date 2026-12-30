#!/usr/bin/env python3
"""Generate 16x16 item icons and resource_pack/textures/item_texture.json.

Sprite grids and sampled palettes: tools/item_sprites.py (Terraria item sprites).
Gel keeps its inline grid (same source: the Terraria Gel sprite).
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from item_sprites import SPRITES
from mcassets import Canvas, RP, hex_rgba, write_json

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

ICON_SIZE = 16


def paint_grid(rows: list[str], palette: dict[str, str], crop_top: bool = False) -> Canvas:
    """Paint a logical sprite grid centered on a transparent 16x16 icon canvas."""
    if len(rows) > ICON_SIZE:
        if not crop_top:
            raise ValueError(f"sprite has {len(rows)} rows; does not fit {ICON_SIZE}x{ICON_SIZE}")
        rows = rows[len(rows) - ICON_SIZE:]
    width = len(rows[0])
    if width > ICON_SIZE:
        raise ValueError(f"sprite is {width} wide; does not fit {ICON_SIZE}x{ICON_SIZE}")
    colors = {sym: hex_rgba(value) for sym, value in palette.items()}
    canvas = Canvas(ICON_SIZE, ICON_SIZE)
    off_x = (ICON_SIZE - width) // 2
    off_y = (ICON_SIZE - len(rows)) // 2
    for y, line in enumerate(rows):
        if len(line) != width:
            raise ValueError(f"sprite row {y} has {len(line)} chars, expected {width}")
        for x, sym in enumerate(line):
            if sym == ".":
                continue
            if sym not in colors:
                raise ValueError(f"sprite row {y}: unknown symbol {sym!r}")
            canvas.set(off_x + x, off_y + y, colors[sym])
    return canvas


def main() -> None:
    icons = {"gel": paint_grid(GEL, GEL_PALETTE)}
    for key, sprite in SPRITES.items():
        icons[key] = paint_grid(sprite["rows"], sprite["palette"], crop_top=True)

    for key, canvas in icons.items():
        canvas.save(RP / "textures" / "items" / f"{key}.png")

    write_json(
        RP / "textures" / "item_texture.json",
        {
            "resource_pack_name": "terraria_mobs",
            "texture_name": "atlas.items",
            "texture_data": {key: {"textures": f"textures/items/{key}"} for key in icons},
        },
    )
    print(f"Wrote {len(icons)} item icons and item_texture.json")


if __name__ == "__main__":
    main()
