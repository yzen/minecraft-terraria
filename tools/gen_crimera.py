#!/usr/bin/env python3
"""Generate geometry and texture for Crimera (3D box model, v1.2.0).

Red-brown segmented body with pointed tails, two front pincers, and side spikes,
painted from the sampled Crimera palette.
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
    "#": "#2B0004",  # outline
    "d": "#370E0A",  # dark
    "R": "#521C16",  # body dark red
    "r": "#762A23",  # body mid
    "m": "#8A372B",  # body light
    "L": "#A94F4A",  # light
    "H": "#C16053",  # highlight
    "g": "#A31623",  # bright red accent
    "e": "#D4958D",  # pale (eyes)
}

FACE = [
    "########",
    "#rLmmLr#",
    "#rLmmLr#",
    "#rgeegr#",
    "#rLmmLr#",
    "#rLmmLr#",
    "#rRrrRr#",
    "########",
]

BODY_ROWS = ["m", "r", "L", "r"]
PINCER_ROWS = ["g", "L", "m", "R"]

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
    canvas = Canvas(TEX, TEX, fill=hex_rgba(PALETTE["r"]))
    packer = ShelfPacker(TEX, TEX)
    bones: dict[str, dict] = {
        "body": {"name": "body", "pivot": [0, 10, 0], "cubes": []},
        "pincer_left": {"name": "pincer_left", "parent": "body", "pivot": [-4, 8, -3], "cubes": []},
        "pincer_right": {"name": "pincer_right", "parent": "body", "pivot": [4, 8, -3], "cubes": []},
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

    def box_painters(w: int, h: int, d: int, rows_cycle: list[str], bottom: str = "d") -> dict:
        return {
            "north": grid_fn(framed(w, h, rows_cycle)),
            "south": grid_fn(framed(w, h, rows_cycle)),
            "west": grid_fn(framed(d, h, rows_cycle)),
            "east": grid_fn(framed(d, h, rows_cycle)),
            "up": grid_fn(framed(w, d, rows_cycle)),
            "down": fill(bottom),
        }

    # Upper body with the face, pointed top tail, lower body, bottom tail tip.
    upper = box_painters(8, 8, 6, BODY_ROWS)
    upper["north"] = grid_fn(FACE)
    add("body", (-4, 12, -3), (8, 8, 6), upper, "r")
    add("body", (-2, 20, -2), (4, 4, 4), box_painters(4, 4, 4, ["L", "m", "r"]), "r")
    add("body", (-4, 6, -3), (8, 6, 6), box_painters(8, 6, 6, BODY_ROWS), "R")
    add("body", (-2, 2, -2), (4, 4, 4), box_painters(4, 4, 4, ["R", "r", "R"]), "R")

    # Side spikes (3 pairs).
    for y, depth, length in ((15, 3, 3), (9, 3, 3), (4, 2, 2)):
        add("body", (-4 - length, y, -1), (length, 2, depth), {"north": fill("g"), "south": fill("R")}, "R")
        add("body", (4, y, -1), (length, 2, depth), {"north": fill("g"), "south": fill("R")}, "R")

    # Front pincers.
    for side in (-1, 1):
        bone = "pincer_left" if side < 0 else "pincer_right"
        x_base = -6 if side < 0 else 4
        x_tip = -6 if side < 0 else 4
        add(bone, (x_base, 5, -5), (2, 6, 3), box_painters(2, 6, 3, PINCER_ROWS), "g")
        add(bone, (x_tip, 2, -6), (2, 3, 2), box_painters(2, 3, 2, ["L", "m"]), "m")

    canvas.save(RP / "textures" / "entity" / "crimera.png")

    geo = {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": "geometry.crimera",
                "texture_width": TEX,
                "texture_height": TEX,
                "visible_bounds_width": 2,
                "visible_bounds_height": 2.5,
                "visible_bounds_offset": [0, 0.8, 0],
            },
            "bones": list(bones.values()),
        }],
    }
    write_json(RP / "models" / "entity" / "crimera.geo.json", geo)


def main() -> None:
    generate()
    print(f"crimera: wrote 3D geometry + {TEX}x{TEX} texture")


if __name__ == "__main__":
    main()
