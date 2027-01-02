# Changelog

## [1.4.0] - 2027-01-01

Third device test fix pass (see `PLAN-v1.4.md`).

### Fixed
- Custom projectiles (`stinger_projectile`, `sand_ball_projectile`, `stinger_arrow_projectile`, `poison_dart_projectile`) now have `is_summonable: true`, so script `spawnEntity` + `projectile.shoot` works. This restores Hornet stinger shots, Antlion sand ball shots, and Stinger Bow projectiles.
- Stinger Bow fires on tap / right-click through the `terraria:stinger_bow` custom component (plus `itemUse` fallback). The failed hold/release event path and `use_animation` / `use_modifiers` are removed. Speeds: Stinger Arrow 2.5, Poison Dart 2.0; 8-tick cooldown.
- Friendly Slime deals damage: `minecraft:area_attack` (3 damage, family `monster`) added, plus script contact damage (3 damage, 1.6-block range, 1 s cooldown per target).
- Antlion walks again (`movement` 0.25, `navigation.walk`, `random_stroll`, look behaviors) and keeps script sand ball shots and contact damage.
- Eye of Cthulhu flies through blocks (`ignoreBlocks: true`; other flyers keep block collision).
- Eye of Cthulhu and Servants of Cthulhu despawn at dawn (`world.getTimeOfDay()` in 0–1000).

### Added
- Script intervals `friendly_slimes` (10 ticks) and `morning` (20 ticks), both guarded. Script load message now reads `script loaded v1.4.0`.

## [1.3.0] - 2026-12-31

Second device test fix pass (see `PLAN-v1.3.md`).

### Changed
- Flyers (Demon Eye, Cave Bat, Eater of Souls, Crimera, Hornet, Servant of Cthulhu, Eye of Cthulhu) are fully script-driven: they attack on sight, fly toward the nearest player with block collision checks (no wall phasing), and deal contact damage with a 1 s cooldown. Entity JSON keeps stats, loot, physics (`has_gravity: false`, `has_collision: true`), and boss data only.
- Antlion is stationary: movement, navigation, and stroll behaviors are removed. The script turns it toward the player, fires sand balls, and applies contact damage within 1.4 blocks.
- Stinger Bow is script-driven: `minecraft:shooter` removed from the item. On release the script fires Stinger Arrows first, then Poison Darts, along the view direction with charge-based speed, and consumes one ammo item.
- Friendly Slime targets family `monster` only (single filter); faster jump delay [0.2, 0.5].
- King Slime is always hostile; Royal Gel filter removed from King Slime (kept on Blue Slime and Green Slime).
- Biome generation weight raised to 2 for `terraria:corruption` (medium) and `terraria:crimson` (warm).
- Client entities: lunge condition removed from script-flown mobs.

### Added
- Script hardening: each subsystem runs in its own guarded interval (players, boss minions, shooters, flyers, dashes), every subscription is guarded, errors log once to the Content Log, and the script logs `[terraria_mobs] script loaded v1.3.0` on load.

### Fixed
- Hornet stinger shots and Antlion sand ball shots no longer depend on JSON target acquisition or JSON ranged attack.
- Stinger Bow projectiles no longer drop straight down.
- Flyers no longer pass through walls.

## [1.2.0] - 2026-12-30

World and model pass from the v1.1 plan (WP4 and WP5).

### Changed
- Eater of Souls, Crimera, Antlion, and Eye of Cthulhu are now 3D box models instead of flat cutout slabs.
  - Eater of Souls: torso with painted face, pointed head, lower body, three horns, two legs, two arm tendrils (64x64 texture, entity material).
  - Crimera: segmented body, two pointed tails, side spikes, two front pincers (64x64 texture, entity material).
  - Antlion: striped abdomen, thorax, head with red eyes, six legs, antennae, two large cream mandibles (128x128 texture, entity material, scale 0.8).
  - Eye of Cthulhu: stepped-sphere eyeball (core 40x40x36 plus four cap cubes) and six tendrils; phase 1 (iris) and phase 2 (fanged mouth) 256x256 textures; material `entity`; scale 0.55, collision 1.7 x 2.1.
- New animations: `arm_sway` (Eater of Souls), `snap` (Crimera pincers, Antlion mandibles), `tendrils` (Eye of Cthulhu).
- Eater of Souls spawns only in the new Corruption biome (surface light 0-7 weight 20, underground light 0-7 weight 15).
- Crimera spawns only in the new Crimson biome (surface light 0-7 weight 20 on crimson nylium, underground light 0-7 weight 10). It no longer spawns in the Nether.

### Added
- Custom Overworld biome `terraria:corruption`: mycelium surface, lowlands, medium climate weight 1, tags overworld / monster / corruption.
- Custom Overworld biome `terraria:crimson`: crimson nylium surface, lowlands, warm climate weight 1, tags overworld / monster / crimson.
- `docs/biomes.md` (generation notes and test commands).
- Validation for custom biomes (file name = identifier, generation rules, tags).

### Removed
- Unused cutout-slab generator `tools/gen_slab.py` and `tools/mob_sprites.py`.

## [1.1.0] - 2026-12-30

Combat, item mechanics, and gear pass from the first iOS device test of v1.0.0.

### Changed
- Script API moved to stable `@minecraft/server` 2.0.0. Packs now require Bedrock 1.26+ (`min_engine_version` [1, 26, 0], entities format 1.26.0).
- Flyers (Demon Eye, Cave Bat, Eater of Souls, Crimera, Hornet, Servant of Cthulhu, Eye of Cthulhu) use Vex-style flight: no gravity, no collision, `behavior.charge_attack`.
- Boss minions moved from `behavior.summon_entity` to the script: King Slime spawns 2 Blue Slimes every 10 s (cap 6); Eye of Cthulhu spawns 2 Servants every 11 s (cap 6).
- Hornet and Antlion ranged attacks are fired by the script (stinger every 1.5-2.5 s, sand ball every 2-3.5 s).
- Eye of Cthulhu phase 2: damage 7, movement 0.55.
- Blue Slime, Green Slime, and King Slime ignore players who carry Royal Gel (tag filter).

### Added
- Slime Staff: summons a Friendly Slime (`terraria:friendly_slime`, invulnerable, attacks monsters, max 4).
- Depth Meter: action bar depth readout relative to sea level 63.
- Royal Gel: pacifies Terraria slimes while carried.
- Binoculars: hold-to-zoom (`/camera @s fov_set 30`) with Night Vision; needs cheats.
- Shield of Cthulhu: guard (Resistance III while sneaking and held) and double-tap Jump dash (4 damage + knockback, 1.5 s cooldown).
- Stinger Bow (3 Sticks + 3 Stingers) fires Stinger Arrows; new `terraria:stinger_arrow_projectile`.
- Poison Dart (1 Stinger to 4): thrown projectile, 2 damage + Poison 3 s; new `terraria:poison_dart_projectile`.
- Goggles (2 Lens) and Sunglasses (2 Black Lenses): vanity helmets with attachables.
- Asphalt block (1 Stone + 1 Gel): Speed II while standing on it.
- Demonite armor set (helmet, chestplate, leggings, boots) and Demonite Sword, with attachables and recipes.
- New icons from Terraria sprites: Goggles, Sunglasses, Poison Dart, Wooden Bow, Shadow Helmet/Scalemail/Greaves, Light's Bane (32x32 icon), custom boots icon.
- `tools/gen_armor.py`, `tools/gen_block.py`; `tools/gen_projectiles.py` now builds 4 projectiles; `tools/gen_items.py` supports 32x32 icons.
- Validation: block checks, attachable checks, custom component registration, shooter ammo and projectile references.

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
