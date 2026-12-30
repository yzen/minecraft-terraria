#!/usr/bin/env python3
"""Generate geometry and textures for Blue Slime and Green Slime.

The model is a stepped dome of three stacked cubes that matches the Terraria
slime sprite (16x11 logical pixels; 1 logical pixel = 1 model unit = 1/16 block).
The front face shows the sprite front view. Sides wrap the sprite row colors from
front to back, so the highlight and shadow stay on the same sides as the sprite.

Palettes are sampled from the Terraria sprites (docs/art-style.md).
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from mcassets import Canvas, RP, cube_faces, cube_uv_size, hex_rgba, write_json

# Terraria slime sprite, logical 16x11 grid.
# Symbols: '.' outside the sprite, '#' outline, 's' shadow, 'b' base, 'l' light, 'h' highlight.
SPRITE = [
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

PALETTES = {
    "blue_slime": {"#": "#0A1C42", "s": "#143884", "b": "#1A49AC", "l": "#205AD4", "h": "#4074E2"},
    "green_slime": {"#": "#123A19", "s": "#247433", "b": "#2F9842", "l": "#3ABB52", "h": "#57CB6C"},
}

# Tier: (name, x0, y0, z0, sx, sy, sz) in model units. Base is centered on x/z.
# bottom = sprite rows 7-10, middle = rows 3-6, top = rows 0-2. Total height = 11 units.
TIERS = [
    ("bottom", -8, 0, -7, 16, 4, 14),
    ("middle", -7, 4, -6, 14, 4, 12),
    ("top", -5, 8, -4, 10, 3, 8),
]

TEX_W, TEX_H = 64, 64
# The Terraria slime sprite is fully opaque, so the model uses opaque pixels and the
# "entity" material. Set this to 217 and use "entity_alphablend" for a translucent variant.
BODY_ALPHA = 255


def check_sprite() -> None:
    if len(SPRITE) != 11 or any(len(line) != 16 for line in SPRITE):
        raise ValueError("SPRITE must be an 11x16 grid")
    allowed = set("".join(PALETTES["blue_slime"].keys())) | {"."}
    for y, line in enumerate(SPRITE):
        bad = set(line) - allowed
        if bad:
            raise ValueError(f"SPRITE row {y}: unknown symbols {sorted(bad)}")


def nearest_symbol(row: int, col: int) -> str:
    """Return the sprite symbol at (row, col), or the nearest filled symbol in that row."""
    col = max(0, min(15, col))
    line = SPRITE[row]
    if line[col] != ".":
        return line[col]
    for dist in range(1, 16):
        left = col - dist
        right = col + dist
        if left >= 0 and line[left] != ".":
            return line[left]
        if right < 16 and line[right] != ".":
            return line[right]
    raise ValueError(f"row {row} has no filled pixels")


def pack_uvs() -> list[tuple[int, int]]:
    """Place the three cube UV regions on the 64x64 texture (shelf packing)."""
    positions: list[tuple[int, int]] = []
    cursor_y = 0
    for _, _, _, _, sx, sy, sz in TIERS:
        w, h = cube_uv_size(sx, sy, sz)
        if w > TEX_W or cursor_y + h > TEX_H:
            raise ValueError(f"UV region {w}x{h} does not fit on the {TEX_W}x{TEX_H} texture")
        positions.append((0, cursor_y))
        cursor_y += h + 1
    return positions


def paint_texture(palette_hex: dict[str, str]) -> Canvas:
    solid = {sym: hex_rgba(value) for sym, value in palette_hex.items()}
    body = {sym: hex_rgba(value, BODY_ALPHA) for sym, value in palette_hex.items() if sym != "#"}
    colors = {**body, "#": solid["#"]}

    def put(canvas: Canvas, fx: int, fy: int, sy: int, px: int, py: int, sym: str) -> None:
        # py is counted from the bottom of the face; texture rows run top to bottom.
        canvas.set(fx + px, fy + (sy - 1 - py), colors[sym])

    # Fill the whole canvas with the base color so no UV gap can be transparent.
    canvas = Canvas(TEX_W, TEX_H, fill=solid["b"])

    for tier, (u, v) in zip(TIERS, pack_uvs()):
        name, x0, y0, z0, sx, sy, sz = tier
        faces = {face: (fx, fy, fw, fh) for face, fx, fy, fw, fh in cube_faces(u, v, sx, sy, sz)}

        # North (front, -z): exact sprite front view.
        fx, fy, _, _ = faces["north"]
        for py in range(sy):
            row = 10 - (y0 + py)
            for px in range(sx):
                put(canvas, fx, fy, sy, px, py, nearest_symbol(row, x0 + 8 + px))

        # South (back, +z): front view mirrored horizontally.
        fx, fy, _, _ = faces["south"]
        for py in range(sy):
            row = 10 - (y0 + py)
            for px in range(sx):
                put(canvas, fx, fy, sy, px, py, nearest_symbol(row, 15 - (x0 + 8 + px)))

        # West (-x) and east (+x): wrap the sprite row from the front edge to the back edge.
        for face, from_left in (("west", True), ("east", False)):
            fx, fy, _, _ = faces[face]
            for py in range(sy):
                row = 10 - (y0 + py)
                for pz in range(sz):
                    if pz == 0 or pz == sz - 1:
                        sym = "#"
                    else:
                        t = (pz - 1) / max(1, sz - 3)
                        offset = round((sx - 3) * t)
                        col = (x0 + 8 + 1 + offset) if from_left else (x0 + 8 + sx - 2 - offset)
                        sym = nearest_symbol(row, col)
                    canvas.set(fx + pz, fy + (sy - 1 - py), colors[sym])

        # Up (+y): sample the top row of the tier. The top tier uses row 1 for its lit surface
        # and gets an outline along its front edge.
        fx, fy, _, _ = faces["up"]
        top_row = 10 - (y0 + sy - 1)
        if top_row == 0:
            top_row = 1
        for px in range(sx):
            sym = nearest_symbol(top_row, x0 + 8 + px)
            for pz in range(sz):
                # The bottom row of the up region is the front edge.
                edge = "#" if (name == "top" and pz == sz - 1) else sym
                canvas.set(fx + px, fy + pz, colors[edge])

        # Down (-y): sample the bottom row of the tier.
        fx, fy, _, _ = faces["down"]
        bottom_row = 10 - y0
        for px in range(sx):
            sym = nearest_symbol(bottom_row, x0 + 8 + px)
            for pz in range(sz):
                canvas.set(fx + px, fy + pz, colors[sym])

    return canvas


def write_geometry(name: str) -> None:
    cubes = []
    for tier, (u, v) in zip(TIERS, pack_uvs()):
        _, x0, y0, z0, sx, sy, sz = tier
        cubes.append({
            "origin": [x0, y0, z0],
            "size": [sx, sy, sz],
            "uv": [u, v],
        })
    geo = {
        "format_version": "1.12.0",
        "minecraft:geometry": [
            {
                "description": {
                    "identifier": f"geometry.{name}",
                    "texture_width": TEX_W,
                    "texture_height": TEX_H,
                    "visible_bounds_width": 2,
                    "visible_bounds_height": 2,
                    "visible_bounds_offset": [0, 0.5, 0],
                },
                "bones": [
                    {
                        "name": "body",
                        "pivot": [0, 0, 0],
                        "cubes": cubes,
                    }
                ],
            }
        ],
    }
    write_json(RP / "models" / "entity" / f"{name}.geo.json", geo)


def main() -> None:
    check_sprite()
    for name, palette in PALETTES.items():
        write_geometry(name)
        canvas = paint_texture(palette)
        canvas.save(RP / "textures" / "entity" / f"{name}.png")
        print(f"{name}: wrote geometry + texture ({TEX_W}x{TEX_H}, transparent pixels: {canvas.count_transparent()})")


if __name__ == "__main__":
    main()
