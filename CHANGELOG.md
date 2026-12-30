# Changelog

## [1.0.0] - 2026-12-30

First release: 8 regular mobs, 2 bosses, 1 minion, 2 projectiles, 17 items.

### M0 — Scaffold and CI
- Pack manifests with fresh UUIDs, pack icons, and lang files.
- `dev-build.yml` (artifact on every push) and `release.yml` (GitHub Release on `v*` tags).
- `PLAN.md`, `README.md`, project docs.

### Art direction
- `docs/art-style.md`: 1:1 art direction and sampled Terraria sprite palettes for every mob and boss.
- Pack icon recreated from the Terraria Blue Slime sprite.

### M1 — Slime family
- Blue Slime and Green Slime mobs (slime hop AI, spawn rules, loot tables, stepped-dome models, textures, animation, sounds).
- Gel item with a Terraria sprite icon; Torch recipe (Gel + Stick) and Slimeball recipe (4 Gel).
- `tools/mcassets.py`, `tools/gen_slime.py`, `tools/gen_items.py`; docs for Blue Slime and Green Slime.

### M2 — Night and dark-biome flyers
- Demon Eye and Cave Bat hover flyers (chase AI, spawn rules, loot, procedural models, textures, animations, sounds).
- Eater of Souls and Crimera cutout-slab flyers (swamp, dark forest, and Nether crimson forest spawns).
- Servant of Cthulhu flyer entity (summon-only, used by Eye of Cthulhu).
- Items Lens, Black Lens, Depth Meter, Rotten Chunk, Vertebra, Suspicious Looking Eye.
- Recipes: Rotten Chunk to Leather, 2 Vertebra to Bone, 6 Lens to Suspicious Looking Eye.
- `tools/gen_demon_eye.py`, `gen_cave_bat.py`, `gen_slab.py`, `gen_eater_of_souls.py`, `gen_crimera.py`, `gen_antlion.py`.
- `tools/item_sprites.py`, `tools/mob_sprites.py` (Terraria sprite grids and sampled palettes), `tools/gen_all.py`.

### M3 — Desert and jungle enemies
- Hornet flyer with `terraria:stinger_projectile`; Antlion walker with `terraria:sand_ball_projectile`.
- Items Stinger, Stinger Arrow (custom arrow), Antlion Mandible.
- Recipes: 1 Stinger + 1 Stick to 4 Stinger Arrows; 2 Antlion Mandibles + 2 Sand to 2 Sandstone.
- `tools/gen_hornet.py`, `tools/gen_projectiles.py`; shared `ShelfPacker` and box painters in `tools/mcassets.py`.

### M4 — Bosses
- King Slime (150 HP, boss bar, teleport, summons Blue Slimes, 4x dome with ninja silhouette and gem crown).
- Eye of Cthulhu (200 HP, boss bar, summons Servants of Cthulhu, phase 2 at 50% HP with fanged-mouth texture).
- Boss drops: Royal Gel, Slime Staff, Demonite Ore, Binoculars, Shield of Cthulhu.
- Items and recipes: Slime Crown (5 Gel + 1 Gold Ingot), Demonite Bar (3 Demonite Ore).
- Boss script `behavior_pack/scripts/main.js` (`@minecraft/server` 1.11.0): summon items via custom item component plus `itemUse` fallback; Eye of Cthulhu phase 2 via `entityHealthChanged`.
- `tools/gen_king_slime.py`, `tools/gen_eye_of_cthulhu.py`; `gen_slab.py` supports shared geometry with alternate textures.

### M5 — Release and verification
- `scripts/validate.py`: full verification pass (JSON, manifests and UUID links, geometry UV bounds and overlaps, bone links, animation bones and scale arrays, materials, texture sizes, opaque-material alpha, item icons, spawn rules, loot entries, recipes, sounds, lang, script syntax).
- `scripts/check_assets.py`: regenerates all assets and verifies committed outputs are current (JSON byte-for-byte, PNG by decoded pixels so cross-platform zlib differences do not cause false failures).
- CI runs the asset freshness check, then full validation, before packaging.
- Per-mob docs for all 8 mobs and both bosses; updated README, PLAN, and art style guide.
- Tag `v1.0.0` publishes `terraria-mobs-v1.0.0.mcaddon` on GitHub Releases.
