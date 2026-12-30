#!/usr/bin/env python3
"""Generate geometry and texture for the Cave Bat.

Dark navy bat built from the sampled Cave Bat palette (docs/art-style.md):
body, head with white eyes and fangs, two ears, and two-part wings.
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
    mirror_grid,
    paint_box,
    write_json,
)

PALETTE = {
    "#": "#001D2E",  # outline / darkest
    "d": "#002438",
    "D": "#002E4A",  # body dark
    "m": "#003758",  # body mid
    "M": "#004166",  # mid light
    "b": "#006299",  # wing highlight
    "B": "#177FBA",  # wing bright
    "w": "#FFFFFF",  # eyes and fangs
}

DARKEN = {"B": "b", "b": "M", "M": "m", "m": "D", "D": "d", "d": "d", "#": "#", "w": "D"}

HEAD_FRONT = [
    "######",
    "#wDDw#",
    "#DDDD#",
    "#DwwD#",
]

WING_INNER_TOP = ["Bbbbb", "bMMMM", "mMMMD", "DDDDD"]  # 5 wide x 4 deep, rows front -> back
WING_OUTER_TOP = ["Bbbbb", "bMMMD", "DDDDD"]  # 5 wide x 3 deep

TEX_W, TEX_H = 64, 64


def darken_grid(grid: list[str]) -> list[str]:
    return ["".join(DARKEN[ch] for ch in row) for row in grid]


def wing_painters(inner_top: list[str], outer_top: list[str], mirror: bool) -> dict:
    if mirror:
        inner_top = mirror_grid(inner_top)
        outer_top = mirror_grid(outer_top)
    lead = "bbbbB" if mirror else "Bbbbb"
    return {
        "inner": {
            "up": grid_fn(inner_top),
            "down": grid_fn(darken_grid(inner_top)),
            "north": grid_fn([lead]),
            "south": grid_fn(["DDDDD"]),
            "west": grid_fn(["bMMD"]),
            "east": grid_fn(["mDDd"]),
        },
        "outer": {
            "up": grid_fn(outer_top),
            "down": grid_fn(darken_grid(outer_top)),
            "north": grid_fn([lead]),
            "south": grid_fn(["DDDDD"]),
            "west": grid_fn(["bMD"]),
            "east": grid_fn(["mDd"]),
        },
    }


def generate() -> None:
    canvas = Canvas(TEX_W, TEX_H, fill=hex_rgba(PALETTE["D"]))
    packer = ShelfPacker(TEX_W, TEX_H)

    bones: dict[str, dict] = {
        "body": {"name": "body", "pivot": [0, 6, 0], "cubes": []},
        "head": {"name": "head", "parent": "body", "pivot": [0, 6, -2], "cubes": []},
        "wing_left": {"name": "wing_left", "parent": "body", "pivot": [-2, 6, 0], "cubes": []},
        "wing_right": {"name": "wing_right", "parent": "body", "pivot": [2, 6, 0], "cubes": []},
    }

    def add(bone: str, origin, size, painters: dict, default: str = "D") -> None:
        sx, sy, sz = size
        u, v = packer.alloc(*cube_uv_size(sx, sy, sz))
        faces = {face: (fx, fy, fw, fh) for face, fx, fy, fw, fh in cube_faces(u, v, sx, sy, sz)}
        for face, (fx, fy, fw, fh) in faces.items():
            if fx + fw > TEX_W or fy + fh > TEX_H:
                raise ValueError(f"{bone} cube face {face} exceeds the texture")
        paint_box(canvas, faces, PALETTE, painters, default)
        bones[bone]["cubes"].append({"origin": list(origin), "size": list(size), "uv": [u, v]})

    # Body
    add("body", (-2, 3, -2), (4, 4, 5), {"up": fill("m"), "north": fill("m"), "south": fill("D"), "west": fill("D"), "east": fill("D")}, "D")
    # Head with white eyes and fangs
    add(
        "head",
        (-3, 4, -5),
        (6, 4, 3),
        {"north": grid_fn(HEAD_FRONT), "up": fill("#"), "down": fill("#"), "west": fill("D"), "east": fill("D"), "south": fill("D")},
        "D",
    )
    # Ears
    add("head", (-3, 8, -4), (1, 2, 1), {"up": fill("#"), "north": fill("D"), "south": fill("#")}, "D")
    add("head", (2, 8, -4), (1, 2, 1), {"up": fill("#"), "north": fill("D"), "south": fill("#")}, "D")

    left = wing_painters(WING_INNER_TOP, WING_OUTER_TOP, mirror=False)
    right = wing_painters(WING_INNER_TOP, WING_OUTER_TOP, mirror=True)
    add("wing_left", (-7, 5, -1), (5, 1, 4), left["inner"], "M")
    add("wing_left", (-12, 5, 0), (5, 1, 3), left["outer"], "M")
    add("wing_right", (2, 5, -1), (5, 1, 4), right["inner"], "M")
    add("wing_right", (7, 5, 0), (5, 1, 3), right["outer"], "M")

    canvas.save(RP / "textures" / "entity" / "cave_bat.png")

    geo = {
        "format_version": "1.12.0",
        "minecraft:geometry": [
            {
                "description": {
                    "identifier": "geometry.cave_bat",
                    "texture_width": TEX_W,
                    "texture_height": TEX_H,
                    "visible_bounds_width": 2,
                    "visible_bounds_height": 1.5,
                    "visible_bounds_offset": [0, 0.4, 0],
                },
                "bones": list(bones.values()),
            }
        ],
    }
    write_json(RP / "models" / "entity" / "cave_bat.geo.json", geo)


def main() -> None:
    generate()
    print(f"cave_bat: wrote geometry + {TEX_W}x{TEX_H} texture")


if __name__ == "__main__":
    main()
