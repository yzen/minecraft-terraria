#!/usr/bin/env python3
"""Generate geometry and texture for Antlion (3D box model, v1.2.0).

Orange head and thorax, striped abdomen, six legs, antennae, red eyes, and two large
cream mandibles that rise from the head. Painted from the sampled Antlion palette.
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
    "#": "#363317",  # dark olive outline
    "d": "#4B320C",  # dark brown
    "b": "#52240A",  # dark brown
    "o": "#A43B0C",  # body orange dark
    "O": "#D15D1A",  # orange mid
    "p": "#E3651C",  # orange bright
    "q": "#E88536",  # orange light
    "t": "#C39318",  # gold
    "T": "#DFDB93",  # pale tan
    "c": "#BAA854",  # tan mid
    "C": "#F8EEC9",  # mandible cream
    "y": "#EAAD53",  # light gold
    "r": "#FD1C20",  # eye red
    "R": "#5C0002",  # eye dark ring
}

FACE = [
    "########",
    "#pOOOOq#",
    "#RrOOrR#",
    "#pOOOOq#",
    "#pOOOOq#",
    "########",
]

STRIPES = ["O", "t", "O", "y", "O", "t", "O", "o"]
CREAM_ROWS = ["C", "C", "y", "T", "C"]

TEX = 128


def framed(w: int, h: int, rows_cycle: list[str], border: str = "#") -> list[str]:
    grid = []
    for y in range(h):
        if y in (0, h - 1):
            grid.append(border * w)
        else:
            grid.append(border + rows_cycle[(y - 1) % len(rows_cycle)] * (w - 2) + border)
    return grid


def generate() -> None:
    canvas = Canvas(TEX, TEX, fill=hex_rgba(PALETTE["O"]))
    packer = ShelfPacker(TEX, TEX)
    bones: dict[str, dict] = {
        "body": {"name": "body", "pivot": [0, 10, 0], "cubes": []},
        "mandible_left": {"name": "mandible_left", "parent": "body", "pivot": [-3, 12, -6], "cubes": []},
        "mandible_right": {"name": "mandible_right", "parent": "body", "pivot": [3, 12, -6], "cubes": []},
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

    # Abdomen (striped), second segment, tail tip.
    add("body", (-4, 6, 2), (8, 8, 7), box_painters(8, 8, 7, STRIPES), "O")
    add("body", (-3, 7, 9), (6, 6, 4), box_painters(6, 6, 4, ["O", "o", "t", "o"]), "o")
    add("body", (-2, 8, 13), (4, 4, 2), box_painters(4, 4, 2, ["o", "b"]), "o")
    # Thorax and head.
    add("body", (-3, 7, -3), (6, 6, 5), box_painters(6, 6, 5, ["p", "O", "t", "O"]), "O")
    head = box_painters(8, 6, 4, ["p", "O", "O", "p"])
    head["north"] = grid_fn(FACE)
    add("body", (-4, 8, -7), (8, 6, 4), head, "p")
    # Antennae.
    for x in (-4, 3):
        add("body", (x, 14, -9), (1, 1, 3), {"north": fill("b"), "south": fill("d")}, "b")
    # Six legs.
    for z in (-2, 2, 6):
        add("body", (-6, 0, z), (3, 8, 2), {"north": fill("b"), "south": fill("d"), "up": fill("d")}, "b")
        add("body", (3, 0, z), (3, 8, 2), {"north": fill("b"), "south": fill("d"), "up": fill("d")}, "b")

    # Mandibles (large cream pincers that rise from the head).
    for bone, x_base, x_tip in (("mandible_left", -5, -6), ("mandible_right", 3, 4)):
        add(bone, (x_base, 12, -7), (2, 5, 3), box_painters(2, 5, 3, CREAM_ROWS), "C")
        add(bone, (x_tip, 17, -7), (2, 3, 3), box_painters(2, 3, 3, ["C", "y"]), "C")

    canvas.save(RP / "textures" / "entity" / "antlion.png")

    geo = {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": "geometry.antlion",
                "texture_width": TEX,
                "texture_height": TEX,
                "visible_bounds_width": 2,
                "visible_bounds_height": 2,
                "visible_bounds_offset": [0, 0.7, 0.2],
            },
            "bones": list(bones.values()),
        }],
    }
    write_json(RP / "models" / "entity" / "antlion.geo.json", geo)


def main() -> None:
    generate()
    print(f"antlion: wrote 3D geometry + {TEX}x{TEX} texture")


if __name__ == "__main__":
    main()
