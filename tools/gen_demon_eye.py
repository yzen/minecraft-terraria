#!/usr/bin/env python3
"""Generate geometry and textures for the Demon Eye and Servant of Cthulhu.

Procedural 3D eyeballs built from the sampled Demon Eye palette (docs/art-style.md):
white veined sclera, red iris ring, purple-blue iris, dark navy pupil, and a red
nerve tail made of smaller cubes. The Servant of Cthulhu is the same rig at
6-unit size (32x32 texture).
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from mcassets import Canvas, RP, cube_faces, hex_rgba, write_json

PALETTE = {
    "#": "#141414",  # outline
    "W": "#F5F5F5",  # sclera highlight
    "w": "#E6E6E6",  # sclera
    "g": "#BEBEBE",  # sclera shadow
    "v": "#DC1C1C",  # vein red
    "V": "#EB5F5F",  # vein highlight
    "r": "#651D1D",  # dark flesh
    "R": "#B52525",  # red (iris ring / flesh)
    "i": "#3D44C7",  # iris blue
    "p": "#080A2D",  # pupil
}

FRONT_10 = [
    "..######..",
    ".#WWWWWW#.",
    "#WWvWWWvW#",
    "#WRRiiRRW#",
    "#WRippiRW#",
    "#WRippiRW#",
    "#WRRiiRRW#",
    "#WwvRRvwg#",
    ".#wwgggg#.",
    "..######..",
]
SIDE_10 = [
    "..######..",
    ".#WWWWWW#.",
    "#WWWvWWWW#",
    "#WWWWWvWW#",
    "#WWvWWWWW#",
    "#WWWWWWvW#",
    "#WvWWWWWW#",
    "#WWWWvWWg#",
    ".#Wggggg#.",
    "..######..",
]
BACK_10 = [
    "..######..",
    ".#RVVVVR#.",
    "#RVvvvvVR#",
    "#RVvrrvVR#",
    "#RVrRRrVR#",
    "#RVrRRrVR#",
    "#RVvrrvVR#",
    "#RVvvvvVr#",
    ".#RVVVVr#.",
    "..######..",
]
TOP_10 = [
    "..######..",
    ".#WWWWWW#.",
    "#WWWWWWWW#",
    "#WWWWWWWv#",
    "#WWWWWWWW#",
    "#WWWWWWWW#",
    "#WvWWWWWW#",
    "#WWWWWWWW#",
    ".#WWWWWW#.",
    "..######..",
]
BOTTOM_10 = [
    "..######..",
    ".#gggggg#.",
    "#gggggggg#",
    "#gggggggg#",
    "#gggggggg#",
    "#gggggggg#",
    "#gggggggg#",
    "#gggggggg#",
    ".#gggggg#.",
    "..######..",
]

FRONT_6 = [
    ".####.",
    "#WWWW#",
    "#RiiR#",
    "#RppR#",
    "#WWWW#",
    ".####.",
]
SIDE_6 = [
    ".####.",
    "#WWWW#",
    "#WWvW#",
    "#WWWW#",
    "#WggW#",
    ".####.",
]
BACK_6 = [
    ".####.",
    "#RVVr#",
    "#RVvr#",
    "#RVvr#",
    "#RVVr#",
    ".####.",
]
TOP_6 = [
    ".####.",
    "#WWWW#",
    "#WWWW#",
    "#WWWW#",
    "#WWWW#",
    ".####.",
]
BOTTOM_6 = [
    ".####.",
    "#gggg#",
    "#gggg#",
    "#gggg#",
    "#gggg#",
    ".####.",
]

def with_corners(grid: list[str], corner: str) -> list[str]:
    """Fill the '.' corners of an eye face with an opaque corner color."""
    return ["".join(corner if ch == "." else ch for ch in row) for row in grid]


CONFIGS = {
    "demon_eye": {
        "eye": 10,
        "tex": (64, 64),
        "grids": {
            "north": with_corners(FRONT_10, "W"),
            "south": with_corners(BACK_10, "R"),
            "west": with_corners(SIDE_10, "W"),
            "east": with_corners(SIDE_10, "W"),
            "up": with_corners(TOP_10, "W"),
            "down": with_corners(BOTTOM_10, "g"),
        },
        "eye_origin": (-5, 4, -5),
        "body_pivot": (0, 9, 0),
        "tail_bone_pivot": (0, 9, 5),
        "tails": [
            {"origin": (-2, 7, 5), "size": (4, 4, 5), "uv": (0, 21)},
            {"origin": (-1, 8, 10), "size": (2, 2, 4), "uv": (0, 31)},
        ],
        "visible": (2, 2, [0, 0.5, 0.2]),
    },
    "servant_of_cthulhu": {
        "eye": 6,
        "tex": (32, 32),
        "grids": {
            "north": with_corners(FRONT_6, "W"),
            "south": with_corners(BACK_6, "R"),
            "west": with_corners(SIDE_6, "W"),
            "east": with_corners(SIDE_6, "W"),
            "up": with_corners(TOP_6, "W"),
            "down": with_corners(BOTTOM_6, "g"),
        },
        "eye_origin": (-3, 2, -3),
        "body_pivot": (0, 5, 0),
        "tail_bone_pivot": (0, 5, 3),
        "tails": [
            {"origin": (-1, 4, 3), "size": (2, 2, 3), "uv": (0, 13)},
            {"origin": (-1, 4, 6), "size": (2, 2, 2), "uv": (0, 19)},
        ],
        "visible": (1.5, 1.5, [0, 0.4, 0.1]),
    },
}


def paint_grid(canvas: Canvas, rect: tuple[int, int, int, int], grid: list[str]) -> None:
    x0, y0, w, h = rect
    if len(grid) != h or any(len(row) != w for row in grid):
        raise ValueError(f"grid {len(grid[0])}x{len(grid)} does not match face {w}x{h}")
    for y, line in enumerate(grid):
        for x, ch in enumerate(line):
            if ch not in PALETTE:
                raise ValueError(f"unknown palette symbol {ch!r}")
            canvas.set(x0 + x, y0 + y, hex_rgba(PALETTE[ch]))


def paint_tail(canvas: Canvas, rect: tuple[int, int, int, int], seed: int) -> None:
    x0, y0, w, h = rect
    cycle = ["R", "V", "v", "V", "R", "r"]
    for y in range(h):
        for x in range(w):
            border = x in (0, w - 1) or y in (0, h - 1)
            sym = "r" if border else cycle[(x + y * 2 + seed) % len(cycle)]
            canvas.set(x0 + x, y0 + y, hex_rgba(PALETTE[sym]))


def generate(name: str, cfg: dict) -> None:
    tex_w, tex_h = cfg["tex"]
    s = cfg["eye"]
    # Opaque material: fill the canvas with sclera so no UV gap can be transparent.
    canvas = Canvas(tex_w, tex_h, fill=hex_rgba(PALETTE["w"]))

    # Eye cube at UV (0, 0).
    eye_faces = {face: (fx, fy, fw, fh) for face, fx, fy, fw, fh in cube_faces(0, 0, s, s, s)}
    for face, rect in eye_faces.items():
        fx, fy, fw, fh = rect
        if fx + fw > tex_w or fy + fh > tex_h:
            raise ValueError(f"{name}: eye face {face} exceeds the {tex_w}x{tex_h} texture")
        paint_grid(canvas, rect, cfg["grids"][face])

    tail_cubes = []
    for index, tail in enumerate(cfg["tails"]):
        sx, sy, sz = tail["size"]
        u, v = tail["uv"]
        faces = cube_faces(u, v, sx, sy, sz)
        for face, fx, fy, fw, fh in faces:
            if fx + fw > tex_w or fy + fh > tex_h:
                raise ValueError(f"{name}: tail {index} face {face} exceeds the {tex_w}x{tex_h} texture")
            paint_tail(canvas, (fx, fy, fw, fh), index * 3)
        tail_cubes.append({"origin": list(tail["origin"]), "size": list(tail["size"]), "uv": [u, v]})

    canvas.save(RP / "textures" / "entity" / f"{name}.png")

    vis_w, vis_h, vis_off = cfg["visible"]
    geo = {
        "format_version": "1.12.0",
        "minecraft:geometry": [
            {
                "description": {
                    "identifier": f"geometry.{name}",
                    "texture_width": tex_w,
                    "texture_height": tex_h,
                    "visible_bounds_width": vis_w,
                    "visible_bounds_height": vis_h,
                    "visible_bounds_offset": vis_off,
                },
                "bones": [
                    {
                        "name": "body",
                        "pivot": list(cfg["body_pivot"]),
                        "cubes": [
                            {
                                "origin": list(cfg["eye_origin"]),
                                "size": [s, s, s],
                                "uv": [0, 0],
                            }
                        ],
                    },
                    {
                        "name": "tail",
                        "parent": "body",
                        "pivot": list(cfg["tail_bone_pivot"]),
                        "cubes": tail_cubes,
                    },
                ],
            }
        ],
    }
    write_json(RP / "models" / "entity" / f"{name}.geo.json", geo)


def main() -> None:
    for name, cfg in CONFIGS.items():
        generate(name, cfg)
        print(f"{name}: wrote geometry + {cfg['tex'][0]}x{cfg['tex'][1]} texture")


if __name__ == "__main__":
    main()
