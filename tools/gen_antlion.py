#!/usr/bin/env python3
"""Generate geometry and texture for Antlion (cutout slab of the Terraria sprite)."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from gen_slab import generate_slab
from mob_sprites import MOB_SPRITES


def main() -> None:
    w, h = generate_slab("antlion", MOB_SPRITES["antlion"], depth=8, tex_w=64, tex_h=64)
    print(f"antlion: logical sprite {w}x{h}, wrote geometry + 64x64 texture")


if __name__ == "__main__":
    main()
