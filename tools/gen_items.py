#!/usr/bin/env python3
"""Generate item icons and resource_pack/textures/item_texture.json.

Sprite grids and sampled palettes: tools/item_sprites.py (Terraria item sprites).
Gel and Demonite Boots use inline grids (Gel: Terraria Gel sprite; boots: Shadow palette).
Icons are 16x16 unless the sprite sets "canvas": 32 (for example the 25x25 Light's Bane).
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

# Demonite Boots (no standalone Shadow boots sprite in Terraria; drawn in the Shadow palette).
BOOTS_PALETTE = {
    "0": "#09091A",  # outline
    "1": "#2E2C62",  # body
    "2": "#5B51A7",  # highlight
    "3": "#1D0C20",  # sole
}
BOOTS = [
    "................",
    "................",
    "................",
    "..0110....0110..",
    ".011110..011110.",
    ".012210..012210.",
    ".012210..012210.",
    ".011110..011110.",
    ".011110..011110.",
    ".011110..011110.",
    ".011110..011110.",
    ".033330..033330.",
    ".000000..000000.",
    "................",
    "................",
    "................",
]

ICON_SIZE = 16


def paint_grid(rows: list[str], palette: dict[str, str], canvas_size: int = ICON_SIZE, crop_top: bool = False) -> Canvas:
    """Paint a logical sprite grid centered on a transparent icon canvas."""
    if len(rows) > canvas_size:
        if not crop_top:
            raise ValueError(f"sprite has {len(rows)} rows; does not fit {canvas_size}x{canvas_size}")
        rows = rows[len(rows) - canvas_size:]
    width = len(rows[0])
    if width > canvas_size:
        raise ValueError(f"sprite is {width} wide; does not fit {canvas_size}x{canvas_size}")
    colors = {sym: hex_rgba(value) for sym, value in palette.items()}
    canvas = Canvas(canvas_size, canvas_size)
    off_x = (canvas_size - width) // 2
    off_y = (canvas_size - len(rows)) // 2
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
    icons = {
        "gel": paint_grid(GEL, GEL_PALETTE),
        "demonite_boots": paint_grid(BOOTS, BOOTS_PALETTE),
    }
    for key, sprite in SPRITES.items():
        size = sprite.get("canvas", ICON_SIZE)
        icons[key] = paint_grid(sprite["rows"], sprite["palette"], canvas_size=size, crop_top=(size == ICON_SIZE))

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
