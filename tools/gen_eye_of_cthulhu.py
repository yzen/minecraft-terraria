#!/usr/bin/env python3
"""Generate geometry and two textures for Eye of Cthulhu (3D box model, v1.2.0).

Stepped-sphere eyeball: core cube (40x40x36) plus four cap cubes, and six red tendrils on
top. Phase 1 texture: veined sclera with a blue iris and dark pupil on the front face.
Phase 2 texture: the same eye with an open fanged mouth instead of the iris.
"""

from __future__ import annotations

import math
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
    "W": "#F5F5F5",  # sclera highlight
    "w": "#E6E6E6",  # sclera
    "g": "#D7D7D7",  # sclera shade
    "G": "#A0A0A0",  # sclera shadow
    "K": "#767676",  # deep shadow
    "v": "#DC1C1C",  # vein bright
    "r": "#B52525",  # flesh mid / iris ring
    "R": "#E52F2F",  # flesh bright
    "d": "#651D1D",  # flesh dark
    "D": "#360909",  # flesh deepest
    "i": "#545AD8",  # iris light
    "I": "#4346CB",  # iris mid
    "p": "#080A2D",  # pupil
    "M": "#141414",  # mouth interior
    "T": "#B9A57F",  # teeth cream
}

TEX = 256

CORE = ((-20, 8, -18), (40, 40, 36))
CAPS = [
    ((-10, 48, -14), (20, 4, 28), "flesh"),
    ((-10, 4, -14), (20, 4, 28), "gray"),
    ((-24, 14, -14), (4, 28, 28), "sclera"),
    ((20, 14, -14), (4, 28, 28), "sclera"),
]
TENDRILS = [
    ((-15, 52, -2), (2, 8, 2)),
    ((-10, 52, 4), (2, 12, 2)),
    ((-4, 52, -6), (3, 15, 3)),
    ((3, 52, 0), (2, 11, 2)),
    ((9, 52, -4), (2, 8, 2)),
    ((13, 52, 3), (2, 6, 2)),
]


def grid_flesh(w: int, h: int, seed: int = 0, bright: bool = True) -> list[str]:
    grid = []
    for y in range(h):
        row = ""
        for x in range(w):
            v = (x * 7 + y * 5 + seed) % 11
            if bright:
                row += "R" if v < 3 else ("r" if v < 8 else "d")
            else:
                row += "r" if v < 2 else ("d" if v < 8 else "D")
        grid.append(row)
    return grid


def grid_gray(w: int, h: int, seed: int = 0) -> list[str]:
    grid = []
    for y in range(h):
        row = ""
        for x in range(w):
            v = (x * 5 + y * 7 + seed) % 13
            row += "G" if v < 3 else ("g" if v < 10 else "K")
        grid.append(row)
    return grid


def grid_sclera(w: int, h: int, seed: int = 0, flesh_top: int = 0) -> list[str]:
    grid = []
    for y in range(h):
        row = ""
        for x in range(w):
            if y < flesh_top:
                row += "R" if (x * 3 + y * 5 + seed) % 9 == 0 else ("d" if (x + y * 2 + seed) % 4 == 0 else "r")
            elif (y >= h - 6 and x < max(1, w // 4)) or (y >= h - 3 and x < max(1, w // 2)):
                row += "g"
            else:
                row += "w"
        grid.append(row)
    # Red veins: deterministic squiggles from the top downward.
    for k in range(max(3, w // 6)):
        x0 = (k * 5 + seed * 3 + 2) % w
        for step in range(max(2, h // 2)):
            yy = flesh_top + step
            if yy >= h:
                break
            xx = (x0 + (step // 2) * (1 if k % 2 == 0 else -1) + (step * step) % 3) % w
            if grid[yy][xx] in ("w", "g"):
                ch = "v" if step % 3 else "r"
                grid[yy] = grid[yy][:xx] + ch + grid[yy][xx + 1:]
    return grid


def grid_tendril(w: int, h: int, seed: int = 0) -> list[str]:
    grid = []
    for y in range(h):
        t = y / max(1, h - 1)
        if t < 0.25:
            sym = "R"
        elif t < 0.5:
            sym = "v"
        elif t < 0.8:
            sym = "r"
        else:
            sym = "d"
        row = ""
        for x in range(w):
            if x == 0 or x == w - 1:
                row += "d" if t < 0.5 else "D"
            else:
                row += sym
        grid.append(row)
    return grid


def front_grid(w: int, h: int, phase: int) -> list[str]:
    cx, cy = (w - 1) / 2, (h - 1) / 2
    grid = [["w"] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            r = math.hypot((x - cx) / (w / 2), (y - cy) / (h / 2))
            if r > 0.97:
                grid[y][x] = "G"
            elif r > 0.86:
                grid[y][x] = "g"
            elif r < 0.62 and y < cy + 4:
                grid[y][x] = "W"
    # Veins from the top.
    for k in range(9):
        x0 = int((k + 0.5) * w / 9)
        for step in range(int(h * 0.36)):
            y = 1 + step
            x = x0 + int(round(math.sin(step * 0.7 + k) * 2.2))
            if 0 <= x < w and 0 <= y < h:
                grid[y][x] = "v" if (step + k) % 3 else "r"
    # Extra lower veins.
    for k in range(6):
        y0 = int(h * 0.55) + k * 2
        for step in range(8):
            x = step + (k * 4) % (w - 8)
            y = y0 + int(round(math.sin(step * 0.9 + k) * 1.5))
            if 0 <= y < h and 0 <= x < w and grid[y][x] in ("w", "W"):
                grid[y][x] = "v" if (step + k) % 2 else "r"
    if phase == 1:
        for y in range(h):
            for x in range(w):
                dx = (x - cx) / (w * 0.24)
                dy = (y - (cy + 1)) / (h * 0.24)
                d2 = dx * dx + dy * dy
                if d2 <= 1.0:
                    if d2 > 0.86:
                        grid[y][x] = "r"
                    elif d2 > 0.62:
                        grid[y][x] = "I"
                    else:
                        grid[y][x] = "i"
                pdx = (x - cx) / (w * 0.085)
                pdy = (y - (cy + 1)) / (h * 0.085)
                if pdx * pdx + pdy * pdy <= 1.0:
                    grid[y][x] = "p"
    else:
        mcx, mcy, mrx, mry = cx, h * 0.70, w * 0.36, h * 0.26
        for y in range(h):
            for x in range(w):
                dx = (x - mcx) / mrx
                dy = (y - mcy) / mry
                if dx * dx + dy * dy > 1.0:
                    continue
                grid[y][x] = "M"
                root = math.sqrt(max(0.0, 1.0 - dx * dx))
                top_edge = mcy - mry * root
                bottom_edge = mcy + mry * root
                tooth_index = x // 3
                if dy < -0.15 and tooth_index % 2 == 0 and y <= top_edge + 6:
                    grid[y][x] = "T"
                elif dy > 0.15 and tooth_index % 2 == 1 and y >= bottom_edge - 6:
                    grid[y][x] = "T"
    return ["".join(row) for row in grid]


def paint_phase(phase: int) -> Canvas:
    canvas = Canvas(TEX, TEX, fill=hex_rgba(PALETTE["w"]))
    packer = ShelfPacker(TEX, TEX)

    def faces_for(origin, size):
        sx, sy, sz = size
        u, v = packer.alloc(*cube_uv_size(sx, sy, sz))
        faces = {face: (fx, fy, fw, fh) for face, fx, fy, fw, fh in cube_faces(u, v, sx, sy, sz)}
        for face, (fx, fy, fw, fh) in faces.items():
            if fx + fw > TEX or fy + fh > TEX:
                raise ValueError(f"face {face} exceeds the {TEX}x{TEX} texture")
        return [u, v], faces

    # Core cube: front shows the eye (phase 1) or mouth (phase 2).
    origin, size = CORE
    uv, faces = faces_for(origin, size)
    sx, sy, sz = size
    core_painters = {
        "north": grid_fn(front_grid(sx, sy, phase)),
        "south": grid_fn(grid_flesh(sx, sy, seed=1, bright=False)),
        "west": grid_fn(grid_sclera(sz, sy, seed=2, flesh_top=4)),
        "east": grid_fn(grid_sclera(sz, sy, seed=3, flesh_top=4)),
        "up": grid_fn(grid_flesh(sx, sz, seed=4)),
        "down": grid_fn(grid_gray(sx, sz, seed=5)),
    }
    paint_box(canvas, faces, PALETTE, core_painters, "w")
    core_cube = {"origin": list(origin), "size": list(size), "uv": uv}

    cap_cubes = []
    for origin, size, kind in CAPS:
        uv, faces = faces_for(origin, size)
        sx, sy, sz = size
        dims = {
            "north": (sx, sy), "south": (sx, sy), "west": (sz, sy), "east": (sz, sy),
            "up": (sx, sz), "down": (sx, sz),
        }
        painters = {}
        for index, (face, dims_wh) in enumerate(dims.items()):
            w, h = dims_wh
            if kind == "flesh":
                grid = grid_flesh(w, h, seed=6 + index)
            elif kind == "gray":
                grid = grid_gray(w, h, seed=6 + index)
            else:
                grid = grid_sclera(w, h, seed=6 + index, flesh_top=0)
            painters[face] = grid_fn(grid)
        paint_box(canvas, faces, PALETTE, painters, "w")
        cap_cubes.append({"origin": list(origin), "size": list(size), "uv": uv})

    tendril_cubes = []
    for origin, size in TENDRILS:
        uv, faces = faces_for(origin, size)
        sx, sy, sz = size
        dims = {
            "north": (sx, sy), "south": (sx, sy), "west": (sz, sy), "east": (sz, sy),
            "up": (sx, sz), "down": (sx, sz),
        }
        painters = {}
        for face, (w, h) in dims.items():
            if face == "up":
                painters[face] = fill("R")
            elif face == "down":
                painters[face] = fill("d")
            else:
                painters[face] = grid_fn(grid_tendril(w, h))
        paint_box(canvas, faces, PALETTE, painters, "r")
        tendril_cubes.append({"origin": list(origin), "size": list(size), "uv": uv})

    return canvas, core_cube, cap_cubes, tendril_cubes


def main() -> None:
    canvas1, core_cube, cap_cubes, tendril_cubes = paint_phase(1)
    canvas2, _, _, _ = paint_phase(2)
    canvas1.save(RP / "textures" / "entity" / "eye_of_cthulhu.png")
    canvas2.save(RP / "textures" / "entity" / "eye_of_cthulhu_phase2.png")

    geo = {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {
                "identifier": "geometry.eye_of_cthulhu",
                "texture_width": TEX,
                "texture_height": TEX,
                "visible_bounds_width": 4,
                "visible_bounds_height": 5,
                "visible_bounds_offset": [0, 2.2, 0],
            },
            "bones": [
                {"name": "body", "pivot": [0, 30, 0], "cubes": [core_cube, *cap_cubes]},
                {"name": "tendrils", "parent": "body", "pivot": [0, 52, 0], "cubes": tendril_cubes},
            ],
        }],
    }
    write_json(RP / "models" / "entity" / "eye_of_cthulhu.geo.json", geo)
    print(f"eye_of_cthulhu: wrote 3D geometry + {TEX}x{TEX} phase 1 and phase 2 textures")


if __name__ == "__main__":
    main()
