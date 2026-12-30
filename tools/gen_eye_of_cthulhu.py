#!/usr/bin/env python3
"""Generate geometry and two textures for Eye of Cthulhu (boss).

Geometry + phase 1 texture: cutout slab of the phase 1 Terraria sprite (55x81 logical
pixels, 20 units deep, 256x256 texture). Phase 2 texture: the second-phase sprite
(open fanged mouth) aligned to the same box, selected in-game by `query.variant == 1`.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from gen_slab import generate_slab
from mob_sprites import MOB_SPRITES


def main() -> None:
    phase1 = MOB_SPRITES["eye_of_cthulhu"]
    phase2 = MOB_SPRITES["eye_of_cthulhu_phase2"]

    # Phase 2 frames have leading empty rows from the GIF canvas: trim them so the
    # top tendrils line up with phase 1.
    lead = 0
    while lead < len(phase2["rows"]) and set(phase2["rows"][lead]) == {"."}:
        lead += 1

    w, h = generate_slab("eye_of_cthulhu", phase1, depth=20, tex_w=256, tex_h=256, texture_name="eye_of_cthulhu")
    generate_slab(
        "eye_of_cthulhu",
        phase2,
        depth=20,
        tex_w=256,
        tex_h=256,
        texture_name="eye_of_cthulhu_phase2",
        top_trim=lead,
        height_override=h,
    )
    print(f"eye_of_cthulhu: logical sprite {w}x{h}, wrote geometry + 256x256 phase 1 and phase 2 textures (phase 2 trim {lead})")


if __name__ == "__main__":
    main()
