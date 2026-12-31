#!/usr/bin/env python3
"""Generate armor layer textures (64x32) for Demonite armor, Goggles, and Sunglasses.

Layout follows the vanilla armor layer textures:
  layer 1 (demonite_1): helmet (0,0 32x16), body+arms (16,16 40x16), boots (0,26 16x6)
  layer 2 (demonite_2): legs (0,16 16x16), lower body (16,27 24x5)
The vanity glasses (goggles, sunglasses) only paint the eye band of the head region.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from mcassets import Canvas, RP, hex_rgba

W, H = 64, 32
TRANSPARENT = (0, 0, 0, 0)
ARMOR_DIR = RP / "textures" / "models" / "armor"

DEMONITE = {
    "outline": "#09091A",
    "dark": "#1D0C20",
    "base": "#2E2C62",
    "mid": "#3A377D",
    "light": "#5B51A7",
    "glow": "#B336C9",
    "trim": "#BD50D0",
}


def paint_region(canvas: Canvas, x0: int, y0: int, w: int, h: int, seed: int) -> None:
    palette = {key: hex_rgba(value) for key, value in DEMONITE.items()}
    for y in range(h):
        for x in range(w):
            if y == 0:
                sym = "trim" if x % 4 < 2 else "glow"
            elif y == h - 1:
                sym = "outline"
            elif y == 1:
                sym = "light"
            elif y == 2:
                sym = "mid"
            elif y >= h - 2:
                sym = "dark"
            elif x % 8 == 0:
                sym = "dark"
            else:
                sym = "base"
                if (x * 7 + y * 13 + seed) % 23 == 0:
                    sym = "light"
                elif (x * 5 + y * 3 + seed) % 17 == 0:
                    sym = "mid"
                elif (x * 3 + y * 11 + seed) % 41 == 0:
                    sym = "glow"
            canvas.set(x0 + x, y0 + y, palette[sym])


def demonite_layer1() -> Canvas:
    canvas = Canvas(W, H)
    paint_region(canvas, 0, 0, 32, 16, seed=1)   # helmet
    paint_region(canvas, 16, 16, 40, 16, seed=2)  # chestplate + arms
    paint_region(canvas, 0, 26, 16, 6, seed=3)    # boots
    return canvas


def demonite_layer2() -> Canvas:
    canvas = Canvas(W, H)
    paint_region(canvas, 0, 16, 16, 16, seed=4)   # leggings
    paint_region(canvas, 16, 27, 24, 5, seed=5)   # lower body
    return canvas


def glasses_texture(frame: str, frame_dark: str, lens: str, lens_dark: str, lens_bright: str) -> Canvas:
    """Paint the eye band of the head UV layout (front face cols 8..15, rows 8..15)."""
    canvas = Canvas(W, H)
    colors = {
        "f": hex_rgba(frame),
        "d": hex_rgba(frame_dark),
        "l": hex_rgba(lens),
        "m": hex_rgba(lens_dark),
        "b": hex_rgba(lens_bright),
    }
    # Strap around right (0..7), left (16..23), and back (24..31) faces: rows 11-12.
    for x in list(range(0, 8)) + list(range(16, 32)):
        canvas.set(x, 11, colors["f"])
        canvas.set(x, 12, colors["d"])
    # Front face (8..15): frame rows 10 and 13, lenses rows 11-12.
    front_rows = {
        10: "ffffffff",
        11: "bllffllb",
        12: "mlmffmlm",
        13: "dddddddd",
    }
    for y, row in front_rows.items():
        for i, ch in enumerate(row):
            canvas.set(8 + i, y, colors[ch])
    return canvas


def main() -> None:
    ARMOR_DIR.mkdir(parents=True, exist_ok=True)
    demonite_layer1().save(ARMOR_DIR / "demonite_1.png")
    demonite_layer2().save(ARMOR_DIR / "demonite_2.png")
    # Goggles: brass frame with bright cyan lenses (Terraria Goggles palette).
    glasses_texture("#7A5A3C", "#4A2E1F", "#9FE3F0", "#5FB4CF", "#E8FBFF").save(ARMOR_DIR / "goggles.png")
    # Sunglasses: black frame with dark tinted lenses.
    glasses_texture("#2A2A30", "#141418", "#3A4A6A", "#1E2233", "#7F93B8").save(ARMOR_DIR / "sunglasses.png")
    print("Wrote demonite_1.png, demonite_2.png, goggles.png, sunglasses.png (64x32 armor layers)")


if __name__ == "__main__":
    main()
