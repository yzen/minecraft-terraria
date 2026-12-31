#!/usr/bin/env python3
"""Generate geometry and texture for Eater of Souls (3D box model, v1.2.0).

Mauve body (torso, pointed head, lower body), olive horns, two arm tendrils, brown legs,
green eyes and cream fanged mouth, painted from the sampled Eater of Souls palette.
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
    "#": "#291B1D",  # outline
    "d": "#432F31",  # dark plum
    "B": "#5E4C4E",  # body base
    "L": "#745E61",  # body light
    "H": "#927679",  # body highlight
    "g": "#586842",  # olive dark
    "G": "#759149",  # olive
    "e": "#93A62A",  # eye bright green
    "M": "#141414",  # mouth dark
    "T": "#B9A57F",  # teeth cream
    "b": "#86724A",  # brown
    "k": "#5A4C32",  # dark brown
}

FACE = [
    "########",
    "#BLLLLB#",
    "#BLBBLB#",
    "#egBBge#",
    "#BBBBBB#",
    "#BMMMMB#",
    "#BTMMTB#",
    "#BBMMBB#",
    "#BBBBBB#",
    "########",
]

BODY_ROWS = ["L", "B", "B", "H", "B", "B", "L", "B"]
OLIVE_ROWS = ["G", "G", "g", "G", "g", "G"]

TEX = 64


def framed(w: int, h: int, rows_cycle: list[str]) -> list[str]:
    grid = []
    for y in range(h):
        if y in (0, h - 1):
            grid.append("#" * w)
        else:
            grid.append("#" + rows_cycle[(y - 1) % len(rows_cycle)] * (w - 2) + "#")
    return grid


def generate() -> None:
    canvas = Canvas(TEX, TEX, fill=hex_rgba(PALETTE["B"]))
    packer = ShelfPacker(TEX, TEX)
    bones: dict[str, dict] = {
        "body": {"name": "body", "pivot": [0, 12, 0], "cubes": []},
        "arm_left": {"name": "arm_left", "parent": "body", "pivot": [-4, 15, 0], "cubes": []},
        "arm_right": {"name": "arm_right", "parent": "body", "pivot": [4, 15, 0], "cubes": []},
    }

    def add(bone: str, origin, size, painters: dict, default: str) -> None:
        sx, sy, sz = size
        u, v = packer.alloc(*cube_uv_size(sx, sy, sz))
        faces = {face: (fx, fy, fw, fh) for face, fx, fy, fw, fh in cube_faces(u, v, sx, sy, sz)}
        for face, (fx, fy, fw, fh) in faces.items():
            if fx + fw > TEX or fy + fh > TEX:
                raise ValueError(f"{bone} cube face {face} exceeds the {TEX}x{TEX} texture")
        paint_box(canvas, faces, PALETTE, painters, default)
        bones[bone]["cubes"].append({"origin": list(origin), "size": list(size), "uv": [u, v]})

    def body_painters(w: int, h: int, d: int) -> dict:
        return {
            "north": grid_fn(framed(w, h, BODY_ROWS)),
            "south": grid_fn(framed(w, h, BODY_ROWS)),
            "west": grid_fn(framed(d, h, BODY_ROWS)),
            "east": grid_fn(framed(d, h, BODY_ROWS)),
            "up": grid_fn(framed(w, d, BODY_ROWS)),
            "down": fill("d"),
        }

    # Torso with the face on the front.
    torso = body_painters(8, 10, 6)
    torso["north"] = grid_fn(FACE)
    add("body", (-4, 7, -4), (8, 10, 6), torso, "B")
    # Pointed head block and lower body block.
    add("body", (-3, 17, -3), (6, 4, 5), body_painters(6, 4, 5), "B")
    add("body", (-3, 3, -3), (6, 4, 5), body_painters(6, 4, 5), "d")
    # Olive horns.
    add("body", (-1, 21, -2), (2, 5, 2), {f: grid_fn(framed(2, 5 if f in ("north", "south", "west", "east") else 2, ["G", "G", "g"])) for f in ("north", "south", "west", "east", "up", "down")}, "G")
    add("body", (-3, 20, -2), (1, 4, 1), {"up": fill("G")}, "g")
    add("body", (2, 20, -2), (1, 4, 1), {"up": fill("G")}, "g")
    # Legs.
    add("body", (-3, 0, -1), (2, 3, 2), {"up": fill("b")}, "k")
    add("body", (1, 0, -1), (2, 3, 2), {"up": fill("b")}, "k")

    # Arm tendrils.
    arm_grids = lambda w, h, d: {
        "north": grid_fn(framed(w, h, OLIVE_ROWS)),
        "south": grid_fn(framed(w, h, OLIVE_ROWS)),
        "west": grid_fn(framed(d, h, OLIVE_ROWS)),
        "east": grid_fn(framed(d, h, OLIVE_ROWS)),
        "up": grid_fn(framed(w, d, ["G"])),
        "down": grid_fn(framed(w, d, ["g"])),
    }
    add("arm_left", (-7, 10, -2), (3, 9, 3), arm_grids(3, 9, 3), "G")
    add("arm_left", (-8, 6, -2), (3, 4, 3), arm_grids(3, 4, 3), "g")
    add("arm_right", (4, 10, -2), (3, 9, 3), arm_grids(3, 9, 3), "G")
    add("arm_right", (5, 6, -2), (3, 4, 3), arm_grids(3, 4, 3), "g")

    canvas.save(RP / "textures" / "entity" / "eater_of_souls.png")

    geo = {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": "geometry.eater_of_souls",
                "texture_width": TEX,
                "texture_height": TEX,
                "visible_bounds_width": 2,
                "visible_bounds_height": 2.5,
                "visible_bounds_offset": [0, 0.8, 0],
            },
            "bones": list(bones.values()),
        }],
    }
    write_json(RP / "models" / "entity" / "eater_of_souls.geo.json", geo)


def main() -> None:
    generate()
    print(f"eater_of_souls: wrote 3D geometry + {TEX}x{TEX} texture")


if __name__ == "__main__":
    main()
