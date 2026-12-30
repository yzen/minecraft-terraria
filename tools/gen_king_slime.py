#!/usr/bin/env python3
"""Generate geometry and texture for King Slime (boss).

The dome reuses the 16x11 slime sprite grid at 4x scale (1 logical slime pixel = 4x4
texture pixels) with the sampled King Slime gel palette. A ninja silhouette is painted
into the front (and mirrored back) from the King Slime sprite. A gold crown with five
points and red, green, and blue gems sits on top as a child bone.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from mcassets import (
    Canvas,
    RP,
    ShelfPacker,
    cube_faces,
    cube_uv_size,
    fill,
    grid_fn,
    hex_rgba,
    paint_box,
    write_json,
)

# Same logical 16x11 slime grid as Blue Slime (Terraria sprite).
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

GEL_PALETTE = {
    "#": "#202C44",  # gel outline
    "s": "#4878DF",  # shadow
    "b": "#4E88FF",  # base
    "l": "#5396FF",  # light
    "h": "#59A4FE",  # highlight
    "n": "#79A5FA",  # ninja silhouette (light)
    "N": "#3D93D9",  # ninja silhouette (dark)
}

# Ninja overlay on the 16x11 logical grid (rows top to bottom).
NINJA = [
    "................",
    "................",
    "................",
    ".......nn.......",
    ".......nN.......",
    "......nnnn......",
    "......NnnN......",
    ".......nn.......",
    ".......NN.......",
    "......n..n......",
    "................",
]

# Logical tiers: (name, x0, y0, width, height, depth) in slime logical pixels.
TIERS = [
    ("bottom", -8, 0, 16, 4, 14),
    ("middle", -7, 4, 14, 4, 12),
    ("top", -5, 8, 10, 3, 8),
]
SCALE = 4

CROWN_PALETTE = {
    "#": "#3D3000",  # outline
    "k": "#6B5500",  # dark gold
    "g": "#A58205",  # shadow gold
    "d": "#CAA121",  # mid gold
    "G": "#E4C44A",  # gold
    "Y": "#FFE275",  # highlight gold
    "q": "#761C37",  # red gem dark
    "R": "#A62A32",  # red gem
    "r": "#F16D64",  # red gem highlight
    "f": "#124E48",  # green gem dark
    "E": "#1D7650",  # green gem
    "e": "#3DD955",  # green gem highlight
    "c": "#12164E",  # blue gem dark
    "B": "#3D93D9",  # blue gem
    "b": "#79A5FA",  # blue gem highlight
}

RED_GEM = [
    ".qrrq.",
    "qrRRrq",
    "rRRRRr",
    "qRRRRq",
    "qrRRrq",
    ".qqqq.",
]
GREEN_GEM = [
    ".fe.",
    "fEef",
    "fEEf",
    ".ff.",
]
BLUE_GEM = [
    "cbc",
    "bBb",
    "cbc",
]
SMALL_RED_GEM = [
    "qrq",
    "rRr",
    "qrq",
]

TEX_W, TEX_H = 256, 256


def nearest_symbol(row: int, col: int) -> str:
    col = max(0, min(15, col))
    line = SPRITE[row]
    if line[col] != ".":
        return line[col]
    for dist in range(1, 16):
        left, right = col - dist, col + dist
        if left >= 0 and line[left] != ".":
            return line[left]
        if right < 16 and line[right] != ".":
            return line[right]
    raise ValueError(f"row {row} has no filled pixels")


def stamp(grid: list[list[str]], x: int, y: int, pattern: list[str]) -> None:
    for dy, line in enumerate(pattern):
        for dx, ch in enumerate(line):
            if ch != "." and 0 <= y + dy < len(grid) and 0 <= x + dx < len(grid[0]):
                grid[y + dy][x + dx] = ch


def gold_face(w: int, h: int, rows_cycle: list[str]) -> list[str]:
    grid = []
    for y in range(h):
        if y in (0, h - 1):
            grid.append("#" * w)
        else:
            grid.append("#" + rows_cycle[(y - 1) % len(rows_cycle)] * (w - 2) + "#")
    return grid


def band_front() -> list[str]:
    w, h = 32, 8
    grid = [list(row) for row in gold_face(w, h, ["Y", "G", "G", "d", "d", "g"])]
    stamp(grid, 13, 1, RED_GEM)
    stamp(grid, 7, 2, GREEN_GEM)
    stamp(grid, 21, 2, GREEN_GEM)
    stamp(grid, 3, 3, BLUE_GEM)
    stamp(grid, 26, 3, BLUE_GEM)
    stamp(grid, 0, 2, SMALL_RED_GEM)
    stamp(grid, 29, 2, SMALL_RED_GEM)
    return ["".join(row) for row in grid]


def point_front(w: int, h: int) -> list[str]:
    grid = []
    for y in range(h):
        if y in (0, h - 1):
            grid.append("#" * w)
            continue
        row = "#"
        for x in range(1, w - 1):
            if x in ((w - 1) // 2, w // 2):
                sym = "Y"
            elif y <= 1:
                sym = "G"
            elif y >= h - 3:
                sym = "g"
            elif x == w - 2:
                sym = "d"
            else:
                sym = "G"
            row += sym
        row += "#"
        grid.append(row)
    return grid


def paint_tier(canvas: Canvas, tier: tuple, faces: dict) -> None:
    name, lx0, ly0, lw, lh, ld = tier
    for face, (fx, fy, fw, fh) in faces.items():
        for ty in range(fh):
            for tx in range(fw):
                if face in ("north", "south"):
                    row = 10 - (ly0 + lh - 1 - (ty // SCALE))
                    lx = lx0 + 8 + (tx // SCALE)
                    col = lx if face == "north" else 15 - lx
                    sym = nearest_symbol(row, col)
                    if sym != "#" and NINJA[row][col] != ".":
                        sym = NINJA[row][col]
                elif face in ("west", "east"):
                    row = 10 - (ly0 + lh - 1 - (ty // SCALE))
                    pz = tx // SCALE
                    if pz in (0, ld - 1):
                        sym = "#"
                    else:
                        t = (pz - 1) / max(1, ld - 3)
                        offset = round((lw - 3) * t)
                        col = (lx0 + 8 + 1 + offset) if face == "west" else (lx0 + 8 + lw - 2 - offset)
                        sym = nearest_symbol(row, col)
                        if sym != "#" and NINJA[row][col] != ".":
                            sym = NINJA[row][col]
                elif face == "up":
                    col = lx0 + 8 + (tx // SCALE)
                    top_row = 10 - (ly0 + lh - 1)
                    if top_row == 0:
                        sym = "#" if (ty // SCALE) == ld - 1 else nearest_symbol(1, col)
                    else:
                        sym = nearest_symbol(top_row, col)
                else:  # down
                    col = lx0 + 8 + (tx // SCALE)
                    sym = nearest_symbol(10 - ly0, col)
                canvas.set(fx + tx, fy + ty, hex_rgba(GEL_PALETTE[sym]))


def generate() -> None:
    canvas = Canvas(TEX_W, TEX_H, fill=hex_rgba(GEL_PALETTE["b"]))
    packer = ShelfPacker(TEX_W, TEX_H)

    dome_cubes = []
    for tier in TIERS:
        name, lx0, ly0, lw, lh, ld = tier
        sx, sy, sz = lw * SCALE, lh * SCALE, ld * SCALE
        u, v = packer.alloc(*cube_uv_size(sx, sy, sz))
        faces = {face: (fx, fy, fw, fh) for face, fx, fy, fw, fh in cube_faces(u, v, sx, sy, sz)}
        for face, (fx, fy, fw, fh) in faces.items():
            if fx + fw > TEX_W or fy + fh > TEX_H:
                raise ValueError(f"tier {name} face {face} exceeds the {TEX_W}x{TEX_H} texture")
        paint_tier(canvas, tier, faces)
        dome_cubes.append({
            "origin": [lx0 * SCALE, ly0 * SCALE, -(ld * SCALE) // 2],
            "size": [sx, sy, sz],
            "uv": [u, v],
        })

    crown_cubes = []
    bone = {"name": "crown", "parent": "body", "pivot": [0, 42, 0], "cubes": crown_cubes}

    def add_crown(origin, size, painters: dict, default: str = "G") -> None:
        sx, sy, sz = size
        u, v = packer.alloc(*cube_uv_size(sx, sy, sz))
        faces = {face: (fx, fy, fw, fh) for face, fx, fy, fw, fh in cube_faces(u, v, sx, sy, sz)}
        for face, (fx, fy, fw, fh) in faces.items():
            if fx + fw > TEX_W or fy + fh > TEX_H:
                raise ValueError(f"crown face {face} exceeds the {TEX_W}x{TEX_H} texture")
        paint_box(canvas, faces, CROWN_PALETTE, painters, default)
        crown_cubes.append({"origin": list(origin), "size": list(size), "uv": [u, v]})

    # Crown band 32x8x24 with gems on the front face.
    gold_rows = ["Y", "G", "G", "d", "d", "g"]
    add_crown(
        (-16, 42, -12),
        (32, 8, 24),
        {
            "north": grid_fn(band_front()),
            "south": grid_fn(gold_face(32, 8, ["G", "G", "d", "d", "g", "k"])),
            "west": grid_fn(gold_face(24, 8, ["Y", "G", "d", "d", "g", "k"])),
            "east": grid_fn(gold_face(24, 8, ["Y", "G", "d", "d", "g", "k"])),
            "up": grid_fn(gold_face(32, 24, ["Y", "G", "G", "d", "d", "g", "g", "d", "d", "g", "g", "d", "d", "g", "g", "d", "d", "g", "g", "d", "d", "g", "g"])),
            "down": grid_fn(gold_face(32, 24, ["k"] * 22)),
        },
    )

    # Five points: center, inner pair, outer pair.
    for origin, size in (
        ((-3, 50, -5), (6, 10, 10)),
        ((-10, 50, -5), (4, 7, 10)),
        ((6, 50, -5), (4, 7, 10)),
        ((-16, 50, -5), (4, 8, 10)),
        ((12, 50, -5), (4, 8, 10)),
    ):
        sx, sy, sz = size
        side = gold_face(sz, sy, ["Y", "G", "d", "d", "g", "k"])
        add_crown(
            origin,
            size,
            {
                "north": grid_fn(point_front(sx, sy)),
                "south": grid_fn(point_front(sx, sy)),
                "west": grid_fn(side),
                "east": grid_fn(side),
                "up": grid_fn(gold_face(sx, sz, ["Y"])),
                "down": grid_fn(gold_face(sx, sz, ["k"])),
            },
        )

    canvas.save(RP / "textures" / "entity" / "king_slime.png")

    geo = {
        "format_version": "1.12.0",
        "minecraft:geometry": [
            {
                "description": {
                    "identifier": "geometry.king_slime",
                    "texture_width": TEX_W,
                    "texture_height": TEX_H,
                    "visible_bounds_width": 6,
                    "visible_bounds_height": 6,
                    "visible_bounds_offset": [0, 2.2, 0],
                },
                "bones": [
                    {"name": "body", "pivot": [0, 0, 0], "cubes": dome_cubes},
                    bone,
                ],
            }
        ],
    }
    write_json(RP / "models" / "entity" / "king_slime.geo.json", geo)


def main() -> None:
    generate()
    print(f"king_slime: wrote geometry + {TEX_W}x{TEX_H} texture")


if __name__ == "__main__":
    main()
