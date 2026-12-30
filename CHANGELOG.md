# Changelog

## [Unreleased]

### Added
- M0: Pack manifests with fresh UUIDs, pack icons, and lang files.
- M0: `dev-build.yml` (artifact on every push) and `release.yml` (GitHub Release on `v*` tags).
- Visual fidelity: `docs/art-style.md` with the 1:1 art direction and sampled Terraria sprite palettes.
- Visual fidelity: pack icon recreated from the Terraria Blue Slime sprite.
- M1: Blue Slime and Green Slime mobs (behavior, spawn rules, loot tables, models, textures, animation, sounds).
- M1: Gel item with a Terraria sprite icon, Torch recipe (Gel + Stick), Slimeball recipe (4 Gel).
- M1: `tools/mcassets.py` shared generator helpers, `tools/gen_slime.py`, `tools/gen_items.py`.
- M1: per-mob docs for [Blue Slime](docs/blue-slime.md) and [Green Slime](docs/green-slime.md).
- M2: Demon Eye and Cave Bat flyers (hover flight, chase AI, spawn rules, loot, models, textures, animations, sounds).
- M2: Eater of Souls and Crimera cutout-slab flyers (swamp, dark forest, and Nether crimson forest spawns).
- M2: Servant of Cthulhu flyer entity (summon-only, used by Eye of Cthulhu in M4).
- M2: Items Lens, Black Lens, Depth Meter, Rotten Chunk, Vertebra, Suspicious Looking Eye (Terraria sprite icons).
- M2: Recipes: Rotten Chunk to Leather, 2 Vertebra to Bone, 6 Lens to Suspicious Looking Eye.
- M2: `tools/gen_demon_eye.py`, `gen_cave_bat.py`, `gen_slab.py`, `gen_eater_of_souls.py`, `gen_crimera.py`, `gen_antlion.py`.
- M2: `tools/item_sprites.py`, `tools/mob_sprites.py` (Terraria sprite grids + sampled palettes), `tools/gen_all.py`.
- M2: per-mob docs for [Demon Eye](docs/demon-eye.md), [Cave Bat](docs/cave-bat.md), [Eater of Souls](docs/eater-of-souls.md), [Crimera](docs/crimera.md).
- M3: Hornet flyer with `terraria:stinger_projectile` and Antlion walker with `terraria:sand_ball_projectile`.
- M3: Items Stinger, Stinger Arrow (custom arrow), Antlion Mandible (Terraria sprite icons).
- M3: Recipes: 1 Stinger + 1 Stick to 4 Stinger Arrows; 2 Antlion Mandibles + 2 Sand to 2 Sandstone.
- M3: `tools/gen_hornet.py`, `tools/gen_projectiles.py`, shared `ShelfPacker` and box painters in `tools/mcassets.py`.
- M3: per-mob docs for [Hornet](docs/hornet.md) and [Antlion](docs/antlion.md).
- M4: King Slime boss (150 HP, boss bar, teleport, summons Blue Slimes, 4x dome with ninja silhouette and gem crown).
- M4: Eye of Cthulhu boss (200 HP, boss bar, summons Servants of Cthulhu, phase 2 at 50% HP with fanged mouth texture).
- M4: Boss drops: Royal Gel, Slime Staff, Demonite Ore, Binoculars, Shield of Cthulhu (Terraria sprite icons).
- M4: Items and recipes: Slime Crown (5 Gel + 1 Gold Ingot), Demonite Bar (3 Demonite Ore).
- M4: Boss script `behavior_pack/scripts/main.js` (@minecraft/server 1.11.0): summon items via custom item component + itemUse fallback, Eye of Cthulhu phase 2 via `entityHealthChanged`.
- M4: `tools/gen_king_slime.py`, `tools/gen_eye_of_cthulhu.py`; `gen_slab.py` supports shared geometry with alternate textures.
- M4: per-mob docs for [King Slime](docs/king-slime.md) and [Eye of Cthulhu](docs/eye-of-cthulhu.md).

### Changed
- Validation: `scripts/validate.py` now runs the full verification pass (geometry UV bounds and overlaps,
  bone links, animation bones and scale arrays, materials, texture sizes, opaque alpha, icons, spawn rules,
  loot entries, recipes, sounds, lang, and script syntax).
- CI: both workflows regenerate all assets and fail if committed files differ, then run full validation.
