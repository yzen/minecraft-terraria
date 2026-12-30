#!/usr/bin/env python3
"""Generate geometry and texture for the Hornet.

Built from the sampled Hornet palette (docs/art-style.md): pink head and thorax with
large dark-blue eyes, pink antennae, amber striped abdomen with a yellow stripe and a
stinger, and pale-blue wings.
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

PALETTE = {
    "#": "#38111D",  # outline
    "p": "#591C35",  # dark pink
    "P": "#7E2B4F",  # mid dark pink
    "m": "#A0517A",  # pink
    "M": "#D17F93",  # light pink
    "s": "#EEB19C",  # pale pink highlight
    "a": "#4E220A",  # dark maroon
    "A": "#964316",  # brown-orange
    "o": "#B96B17",  # amber dark
    "O": "#DF9B25",  # amber
    "y": "#CFCD43",  # yellow stripe
    "w": "#6D90AB",  # wing mid
    "W": "#95AFC1",  # wing light
    "V": "#BEDAD8",  # wing pale
    "e": "#20394C",  # eye dark blue
    "E": "#332159",  # eye purple
}

PINK_ROWS = ["P", "m", "M", "M", "m", "P"]
AMBER_ROWS = ["A", "O", "y", "O", "A"]

HEAD_FRONT = [
    "######",
    "#mMMm#",
    "#eEeE#",
    "#eEeE#",
    "#mMMm#",
    "######",
]

WING_TOP = [
    "VVVVVVVVV",
    "WWWWWWWWW",
    "wwwwwwwww",
    "wwwwwwwww",
    "wwwwwwwww",
    "#########",
]
WING_DARKEN = {"V": "W", "W": "w", "w": "w", "#": "#"}

TEX_W, TEX_H = 64, 64


def framed(w: int, h: int, rows_cycle: list[str]) -> list[str]:
    """Outlined face grid: '#' border, interior rows cycle through rows_cycle."""
    grid = []
    for y in range(h):
        if y in (0, h - 1):
            grid.append("#" * w)
        else:
            sym = rows_cycle[(y - 1) % len(rows_cycle)]
            grid.append("#" + sym * (w - 2) + "#")
    return grid


def darken_grid(grid: list[str]) -> list[str]:
    return ["".join(WING_DARKEN[ch] for ch in row) for row in grid]


def generate() -> None:
    # Opaque material: fill with pink so no UV gap can be transparent.
    canvas = Canvas(TEX_W, TEX_H, fill=hex_rgba(PALETTE["m"]))
    packer = ShelfPacker(TEX_W, TEX_H)

    bones: dict[str, dict] = {
        "body": {"name": "body", "pivot": [0, 10, 0], "cubes": []},
        "abdomen": {"name": "abdomen", "parent": "body", "pivot": [0, 11, 4], "cubes": []},
        "wing_left": {"name": "wing_left", "parent": "body", "pivot": [-3, 14, -1], "cubes": []},
        "wing_right": {"name": "wing_right", "parent": "body", "pivot": [3, 14, -1], "cubes": []},
    }

    def add(bone: str, origin, size, painters: dict, default: str) -> None:
        sx, sy, sz = size
        u, v = packer.alloc(*cube_uv_size(sx, sy, sz))
        faces = {face: (fx, fy, fw, fh) for face, fx, fy, fw, fh in cube_faces(u, v, sx, sy, sz)}
        for face, (fx, fy, fw, fh) in faces.items():
            if fx + fw > TEX_W or fy + fh > TEX_H:
                raise ValueError(f"{bone} cube face {face} exceeds the texture")
        paint_box(canvas, faces, PALETTE, painters, default)
        bones[bone]["cubes"].append({"origin": list(origin), "size": list(size), "uv": [u, v]})

    # Thorax: pink, 8x8x8.
    thorax = {
        "north": grid_fn(framed(8, 8, PINK_ROWS)),
        "south": grid_fn(framed(8, 8, PINK_ROWS)),
        "west": grid_fn(framed(8, 8, PINK_ROWS)),
        "east": grid_fn(framed(8, 8, PINK_ROWS)),
        "up": grid_fn(framed(8, 8, PINK_ROWS)),
        "down": fill("p"),
    }
    add("body", (-4, 6, -4), (8, 8, 8), thorax, "m")

    # Head: pink with big dark-blue eyes on the front.
    head = {
        "north": grid_fn(HEAD_FRONT),
        "south": grid_fn(framed(6, 6, PINK_ROWS)),
        "west": grid_fn(framed(4, 6, PINK_ROWS)),
        "east": grid_fn(framed(4, 6, PINK_ROWS)),
        "up": grid_fn(framed(6, 4, PINK_ROWS)),
        "down": fill("#"),
    }
    add("body", (-3, 8, -8), (6, 6, 4), head, "m")

    # Antennae.
    antenna = {"north": fill("#"), "south": fill("p"), "up": fill("p"), "down": fill("p"), "west": fill("p"), "east": fill("p")}
    add("body", (-3, 14, -9), (1, 1, 4), antenna, "p")
    add("body", (2, 14, -9), (1, 1, 4), antenna, "p")

    # Abdomen: amber stripes, then a darker segment, then the stinger.
    abd1 = {
        "north": grid_fn(framed(6, 6, AMBER_ROWS)),
        "south": grid_fn(framed(6, 6, AMBER_ROWS)),
        "west": grid_fn(framed(5, 6, AMBER_ROWS)),
        "east": grid_fn(framed(5, 6, AMBER_ROWS)),
        "up": grid_fn(framed(6, 5, AMBER_ROWS)),
        "down": grid_fn(framed(6, 5, AMBER_ROWS)),
    }
    add("abdomen", (-3, 8, 4), (6, 6, 5), abd1, "O")
    abd2 = {face: grid_fn(framed(4, 4, ["o", "O"])) for face in ("north", "south", "west", "east", "up", "down")}
    add("abdomen", (-2, 9, 9), (4, 4, 4), abd2, "A")
    add("abdomen", (-0.5, 10.5, 13), (1, 1, 4), {"north": fill("#")}, "a")

    # Wings: pale blue membrane.
    wing = {
        "up": grid_fn(WING_TOP),
        "down": grid_fn(darken_grid(WING_TOP)),
        "north": grid_fn(["VVVVVVVVV"]),
        "south": grid_fn(["#########"]),
        "west": grid_fn(["VWwwww"]),
        "east": grid_fn(["VWwwww"]),
    }
    add("wing_left", (-12, 13, -3), (9, 1, 6), wing, "w")
    add("wing_right", (3, 13, -3), (9, 1, 6), wing, "w")

    canvas.save(RP / "textures" / "entity" / "hornet.png")

    geo = {
        "format_version": "1.12.0",
        "minecraft:geometry": [
            {
                "description": {
                    "identifier": "geometry.hornet",
                    "texture_width": TEX_W,
                    "texture_height": TEX_H,
                    "visible_bounds_width": 2.5,
                    "visible_bounds_height": 2,
                    "visible_bounds_offset": [0, 0.6, 0.2],
                },
                "bones": list(bones.values()),
            }
        ],
    }
    write_json(RP / "models" / "entity" / "hornet.geo.json", geo)


def main() -> None:
    generate()
    print(f"hornet: wrote geometry + {TEX_W}x{TEX_H} texture")


if __name__ == "__main__":
    main()
