#!/usr/bin/env python3
"""Generate geometry and textures for the mob projectiles.

  stinger_projectile        Hornet stinger (16x16)
  sand_ball_projectile      Antlion sand ball (16x16)
  stinger_arrow_projectile  Stinger Bow arrow (32x32)
  poison_dart_projectile    thrown Poison Dart (16x16)

Colors come from the Hornet, Antlion, and item sprite palettes.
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


def single_box_projectile(name, size, origin, tex, palette, painters, default):
    sx, sy, sz = size
    canvas = Canvas(tex, tex, fill=hex_rgba(palette[default]))
    faces = {face: (fx, fy, fw, fh) for face, fx, fy, fw, fh in cube_faces(0, 0, sx, sy, sz)}
    for face, (fx, fy, fw, fh) in faces.items():
        if fx + fw > tex or fy + fh > tex:
            raise ValueError(f"{name}: face {face} exceeds the {tex}x{tex} texture")
    paint_box(canvas, faces, palette, painters, default)
    canvas.save(RP / "textures" / "entity" / f"{name}.png")
    geo = {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": f"geometry.{name}",
                "texture_width": tex,
                "texture_height": tex,
                "visible_bounds_width": 0.75,
                "visible_bounds_height": 0.75,
                "visible_bounds_offset": [0, 0, 0],
            },
            "bones": [{"name": "body", "pivot": [0, 0, 0], "cubes": [{"origin": list(origin), "size": [sx, sy, sz], "uv": [0, 0]}]}],
        }],
    }
    write_json(RP / "models" / "entity" / f"{name}.geo.json", geo)


def multi_box_projectile(name, boxes, tex, palette):
    canvas = Canvas(tex, tex, fill=hex_rgba(palette["default"]))
    packer = ShelfPacker(tex, tex)
    cubes = []
    for box in boxes:
        sx, sy, sz = box["size"]
        u, v = packer.alloc(*cube_uv_size(sx, sy, sz))
        faces = {face: (fx, fy, fw, fh) for face, fx, fy, fw, fh in cube_faces(u, v, sx, sy, sz)}
        for face, (fx, fy, fw, fh) in faces.items():
            if fx + fw > tex or fy + fh > tex:
                raise ValueError(f"{name}: {box['name']} face {face} exceeds the {tex}x{tex} texture")
        paint_box(canvas, faces, palette, box.get("painters", {}), box.get("default", palette["default"]))
        cubes.append({"origin": list(box["origin"]), "size": [sx, sy, sz], "uv": [u, v]})
    canvas.save(RP / "textures" / "entity" / f"{name}.png")
    geo = {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": f"geometry.{name}",
                "texture_width": tex,
                "texture_height": tex,
                "visible_bounds_width": 0.75,
                "visible_bounds_height": 0.75,
                "visible_bounds_offset": [0, 0, 0],
            },
            "bones": [{"name": "body", "pivot": [0, 0, 0], "cubes": cubes}],
        }],
    }
    write_json(RP / "models" / "entity" / f"{name}.geo.json", geo)


# ----------------------------------------------------------------- stinger
STINGER_PALETTE = {
    "#": "#38111D",  # outline (Hornet)
    "a": "#4E220A",  # dark maroon
    "A": "#964316",  # brown-orange
    "O": "#DF9B25",  # amber
    "y": "#CFCD43",  # yellow stripe
}
STINGER = dict(
    size=(2, 2, 6),
    origin=(-1, -1, -3),
    palette=STINGER_PALETTE,
    painters={
        "north": fill("#"),
        "south": fill("a"),
        "west": grid_fn(["#OyOA#", "#aAaa#"]),
        "east": grid_fn(["#OyOA#", "#aAaa#"]),
        "up": grid_fn(["#O", "#O", "#y", "#O", "#A", "#a"]),
        "down": grid_fn(["#O", "#O", "#y", "#O", "#A", "#a"]),
    },
    default="O",
)

# ----------------------------------------------------------------- sand ball
SAND_PALETTE = {
    "#": "#8B833B",  # outline (Antlion dark olive)
    "S": "#F8EEC9",  # cream
    "s": "#DFDB93",  # pale sand
    "t": "#D3C66F",  # sand
}
SAND = dict(
    size=(3, 3, 3),
    origin=(-1.5, -1.5, -1.5),
    palette=SAND_PALETTE,
    painters={face: grid_fn(["#s#", "StS", "#t#"]) for face in ("north", "south", "west", "east", "up", "down")},
    default="t",
)

# ----------------------------------------------------------------- stinger arrow
ARROW_PALETTE = {
    "default": "#725138",
    "#": "#38111D",
    "O": "#DF9B25",
    "y": "#CFCD43",
    "a": "#4E220A",
    "s": "#976B4B",
    "d": "#725138",
    "w": "#E5D9C5",
    "g": "#C5B9AB",
}
ARROW_BOXES = [
    {
        "name": "shaft",
        "origin": (-0.5, -0.5, -4),
        "size": (1, 1, 8),
        "painters": {
            "west": grid_fn(["aOyyOssd"]),
            "east": grid_fn(["aOyyOssd"]),
            "up": grid_fn(["a", "O", "y", "y", "O", "s", "s", "d"]),
            "down": grid_fn(["a", "O", "y", "y", "O", "s", "s", "d"]),
            "north": fill("O"),
            "south": fill("d"),
        },
        "default": "s",
    },
    {
        "name": "head",
        "origin": (-1, -1, -6),
        "size": (2, 2, 2),
        "painters": {
            "north": grid_fn(["#y", "yO"]),
            "west": grid_fn(["#y", "yO"]),
            "east": grid_fn(["#y", "yO"]),
            "up": grid_fn(["#y", "yO"]),
            "down": grid_fn(["#y", "yO"]),
            "south": fill("a"),
        },
        "default": "O",
    },
    {
        "name": "fletching",
        "origin": (-1, -1, 4),
        "size": (2, 2, 2),
        "painters": {
            "north": grid_fn(["wg", "gw"]),
            "south": grid_fn(["wg", "gw"]),
            "west": grid_fn(["wg", "gw"]),
            "east": grid_fn(["wg", "gw"]),
            "up": grid_fn(["wg", "gw"]),
            "down": grid_fn(["wg", "gw"]),
        },
        "default": "w",
    },
]

# ----------------------------------------------------------------- poison dart
DART_PALETTE = {
    "default": "#1D7650",
    "G": "#3DD955",  # bright poison green
    "g": "#1D7650",  # mid green
    "d": "#124E48",  # dark green
    "W": "#DFDB93",  # pale fletching
    "w": "#B9A57F",  # tan fletching
}
DART_BOXES = [
    {
        "name": "tip",
        "origin": (-0.5, -0.5, -4),
        "size": (1, 1, 1),
        "painters": {"north": fill("G"), "south": fill("G")},
        "default": "G",
    },
    {
        "name": "shaft",
        "origin": (-0.5, -0.5, -3),
        "size": (1, 1, 6),
        "painters": {
            "west": grid_fn(["GgggWw"]),
            "east": grid_fn(["GgggWw"]),
            "up": grid_fn(["G", "g", "g", "g", "W", "w"]),
            "down": grid_fn(["G", "g", "g", "g", "W", "w"]),
            "north": fill("G"),
            "south": fill("w"),
        },
        "default": "g",
    },
]


def main() -> None:
    single_box_projectile("stinger_projectile", STINGER["size"], STINGER["origin"], 16, STINGER["palette"], STINGER["painters"], STINGER["default"])
    single_box_projectile("sand_ball_projectile", SAND["size"], SAND["origin"], 16, SAND["palette"], SAND["painters"], SAND["default"])
    multi_box_projectile("stinger_arrow_projectile", ARROW_BOXES, 32, ARROW_PALETTE)
    multi_box_projectile("poison_dart_projectile", DART_BOXES, 16, DART_PALETTE)
    print("stinger, sand ball, stinger arrow, poison dart projectiles: wrote geometry + textures")


if __name__ == "__main__":
    main()
