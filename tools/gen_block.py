#!/usr/bin/env python3
"""Generate block textures. Asphalt: 16x16 tiling dark tarmac with light aggregate speckles."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from mcassets import Canvas, RP, hex_rgba

ASPHALT_COLORS = [
    ("#26262B", 12),
    ("#2D2D33", 9),
    ("#1E1E22", 7),
    ("#3B3B42", 3),
    ("#4E4E56", 1),
]


def asphalt() -> Canvas:
    canvas = Canvas(16, 16)
    palette = [(hex_rgba(value), weight) for value, weight in ASPHALT_COLORS]
    total = sum(weight for _, weight in palette)
    for y in range(16):
        for x in range(16):
            # Deterministic hash so the tile repeats cleanly and the output is reproducible.
            h = (x * 73856093) ^ (y * 19349663) ^ ((x * 7 + y * 13) * 83492791)
            pick = abs(h) % total
            for color, weight in palette:
                if pick < weight:
                    canvas.set(x, y, color)
                    break
                pick -= weight
    return canvas


def main() -> None:
    asphalt().save(RP / "textures" / "blocks" / "asphalt.png")
    print("Wrote textures/blocks/asphalt.png (16x16)")


if __name__ == "__main__":
    main()
