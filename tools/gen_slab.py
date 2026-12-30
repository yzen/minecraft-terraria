#!/usr/bin/env python3
"""Shared generator for cutout "sprite relief" mobs.

A slab mob is one box whose front face is a front-view Terraria sprite at logical
pixel resolution (transparent outside the silhouette, material entity_alphatest).
The back face is the mirrored sprite. Side, top, and bottom faces use per-row
shaded colors derived from the sprite palette, so the model is an extrusion of
the sprite silhouette with the exact sprite colors.

Sprite grids: tools/mob_sprites.py.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from mcassets import Canvas, RP, cube_faces, hex_rgba, write_json

TRANSPARENT = (0, 0, 0, 0)


def _rgb(hex_value: str) -> tuple[int, int, int]:
    return hex_rgba(hex_value)[:3]


def _shade(rgb: tuple[int, int, int], factor: float) -> tuple[int, int, int, int]:
    return tuple(max(0, min(255, round(c * factor))) for c in rgb) + (255,)


def generate_slab(
    name: str,
    sprite: dict,
    depth: int,
    tex_w: int,
    tex_h: int,
    *,
    texture_name: str | None = None,
    top_trim: int = 0,
    height_override: int | None = None,
) -> tuple[int, int]:
    """Write geometry + texture for a slab mob. Returns (box width, box height).

    top_trim drops transparent leading rows (for alternate textures that share a
    geometry). height_override pads the sprite with empty rows at the bottom so the
    resulting geometry (box size, pivot) matches another texture of the same entity.
    """
    rows = sprite["rows"][top_trim:]
    width = len(rows[0])
    if any(len(r) != width for r in rows):
        raise ValueError(f"{name}: inconsistent sprite row widths")
    if height_override is not None:
        if height_override < len(rows):
            raise ValueError(f"{name}: height_override {height_override} is smaller than the sprite ({len(rows)} rows)")
        rows = rows + ["." * width] * (height_override - len(rows))
    height = len(rows)
    palette = {sym: _rgb(value) for sym, value in sprite["palette"].items()}

    # Canvas starts fully transparent: the material is entity_alphatest.
    canvas = Canvas(tex_w, tex_h)
    faces = {face: (fx, fy, fw, fh) for face, fx, fy, fw, fh in cube_faces(0, 0, width, height, depth)}
    for face, (fx, fy, fw, fh) in faces.items():
        if fx + fw > tex_w or fy + fh > tex_h:
            raise ValueError(f"{name}: {face} UV region {fw}x{fh} at ({fx},{fy}) exceeds the {tex_w}x{tex_h} texture")

    row_avg: list[tuple[int, int, int]] = []
    row_filled: list[bool] = []
    for line in rows:
        rgb_list = [palette[ch] for ch in line if ch != "."]
        row_filled.append(bool(rgb_list))
        if rgb_list:
            avg = tuple(round(sum(c[i] for c in rgb_list) / len(rgb_list)) for i in range(3))
        else:
            avg = (0, 0, 0)
        row_avg.append(avg)

    # North (front): exact sprite, transparent outside the silhouette.
    fx, fy, _, _ = faces["north"]
    for r, line in enumerate(rows):
        for x, ch in enumerate(line):
            canvas.set(fx + x, fy + r, TRANSPARENT if ch == "." else palette[ch] + (255,))

    # South (back): mirrored sprite, same cutout.
    fx, fy, _, _ = faces["south"]
    for r, line in enumerate(rows):
        for x in range(width):
            ch = line[width - 1 - x]
            canvas.set(fx + x, fy + r, TRANSPARENT if ch == "." else palette[ch] + (255,))

    # West and east sides: extruded rows, shaded from the row average color.
    for side in ("west", "east"):
        fx, fy, _, _ = faces[side]
        for r in range(height):
            for pz in range(depth):
                if not row_filled[r]:
                    canvas.set(fx + pz, fy + r, TRANSPARENT)
                else:
                    factor = 0.5 if pz in (0, depth - 1) else 0.68
                    canvas.set(fx + pz, fy + r, _shade(row_avg[r], factor))

    # Up face: top sprite row color when the row is filled.
    fx, fy, _, _ = faces["up"]
    for x in range(width):
        for pz in range(depth):
            if row_filled[0]:
                canvas.set(fx + x, fy + pz, _shade(row_avg[0], 0.8))
            else:
                canvas.set(fx + x, fy + pz, TRANSPARENT)

    # Down face: bottom sprite row color when the row is filled.
    fx, fy, _, _ = faces["down"]
    for x in range(width):
        for pz in range(depth):
            if row_filled[-1]:
                canvas.set(fx + x, fy + pz, _shade(row_avg[-1], 0.55))
            else:
                canvas.set(fx + x, fy + pz, TRANSPARENT)

    canvas.save(RP / "textures" / "entity" / f"{texture_name or name}.png")

    geo = {
        "format_version": "1.12.0",
        "minecraft:geometry": [
            {
                "description": {
                    "identifier": f"geometry.{name}",
                    "texture_width": tex_w,
                    "texture_height": tex_h,
                    "visible_bounds_width": round(width / 16 + 1.5, 2),
                    "visible_bounds_height": round(height / 16 + 1.5, 2),
                    "visible_bounds_offset": [0, round(height / 32, 3), 0],
                },
                "bones": [
                    {
                        "name": "body",
                        "pivot": [0, height / 2, 0],
                        "cubes": [
                            {
                                "origin": [-width / 2, 0, -depth / 2],
                                "size": [width, height, depth],
                                "uv": [0, 0],
                            }
                        ],
                    }
                ],
            }
        ],
    }
    write_json(RP / "models" / "entity" / f"{name}.geo.json", geo)
    return width, height
