#!/usr/bin/env python3
"""Generate geometry and textures for the Hornet stinger and Antlion sand ball projectiles.

Colors come from the Hornet and Antlion palettes (docs/art-style.md).
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from mcassets import Canvas, RP, cube_faces, fill, grid_fn, hex_rgba, paint_box, write_json

TEX = 16

STINGER_PALETTE = {
    "#": "#38111D",  # outline (Hornet)
    "a": "#4E220A",  # dark maroon
    "A": "#964316",  # brown-orange
    "O": "#DF9B25",  # amber
    "y": "#CFCD43",  # yellow stripe
}
STINGER = {
    "size": (2, 2, 6),
    "origin": (-1, -1, -3),
    "painters": {
        "north": fill("#"),
        "south": fill("a"),
        "west": grid_fn(["#OyOA#", "#aAaa#"]),
        "east": grid_fn(["#OyOA#", "#aAaa#"]),
        "up": grid_fn(["#O", "#O", "#y", "#O", "#A", "#a"]),
        "down": grid_fn(["#O", "#O", "#y", "#O", "#A", "#a"]),
    },
    "default": "O",
}

SAND_PALETTE = {
    "#": "#8B833B",  # outline (Antlion dark olive)
    "S": "#F8EEC9",  # cream
    "s": "#DFDB93",  # pale sand
    "t": "#D3C66F",  # sand
}
SAND_GRID = ["#s#", "StS", "#t#"]
SAND = {
    "size": (3, 3, 3),
    "origin": (-1.5, -1.5, -1.5),
    "painters": {face: grid_fn(SAND_GRID) for face in ("north", "south", "west", "east", "up", "down")},
    "default": "t",
}


def generate(name: str, spec: dict, palette_hex: dict[str, str]) -> None:
    sx, sy, sz = spec["size"]
    canvas = Canvas(TEX, TEX, fill=hex_rgba(palette_hex[spec["default"]]))
    faces = {face: (fx, fy, fw, fh) for face, fx, fy, fw, fh in cube_faces(0, 0, sx, sy, sz)}
    for face, (fx, fy, fw, fh) in faces.items():
        if fx + fw > TEX or fy + fh > TEX:
            raise ValueError(f"{name}: face {face} exceeds the {TEX}x{TEX} texture")
    paint_box(canvas, faces, palette_hex, spec["painters"], spec["default"])
    canvas.save(RP / "textures" / "entity" / f"{name}.png")

    geo = {
        "format_version": "1.12.0",
        "minecraft:geometry": [
            {
                "description": {
                    "identifier": f"geometry.{name}",
                    "texture_width": TEX,
                    "texture_height": TEX,
                    "visible_bounds_width": 0.75,
                    "visible_bounds_height": 0.75,
                    "visible_bounds_offset": [0, 0, 0],
                },
                "bones": [
                    {
                        "name": "body",
                        "pivot": [0, 0, 0],
                        "cubes": [
                            {
                                "origin": list(spec["origin"]),
                                "size": [sx, sy, sz],
                                "uv": [0, 0],
                            }
                        ],
                    }
                ],
            }
        ],
    }
    write_json(RP / "models" / "entity" / f"{name}.geo.json", geo)


def main() -> None:
    generate("stinger_projectile", STINGER, STINGER_PALETTE)
    generate("sand_ball_projectile", SAND, SAND_PALETTE)
    print(f"stinger_projectile + sand_ball_projectile: wrote geometry + {TEX}x{TEX} textures")


if __name__ == "__main__":
    main()
