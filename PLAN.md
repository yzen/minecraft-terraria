# Terraria Mobs for Minecraft Bedrock — Development Plan

Status: v1.0.0 released (M0–M5 complete, 2026-12-30). Stat, spawn, and drop values below match the shipped packs.

---

## 1. Concept

A Minecraft Bedrock add-on that adds enemies from Terraria as custom mobs.
The first release covers Terraria pre-Hardmode enemies: slimes, night flyers,
and desert and jungle monsters. Each mob gets a custom model, texture, animation,
sound set, AI, spawn rules, loot table, and docs. Drops feed a small crafting loop
that mirrors Terraria (Gel to Torches, Rotten Chunk to Leather).

| Item | Decision |
|---|---|
| Target platform | iOS (Bedrock Edition), plus all other Bedrock platforms |
| Repo | `yzen/minecraft-terraria` (private) |
| Artifact | `terraria-mobs-dev.mcaddon` on every push; `terraria-mobs-vX.Y.Z.mcaddon` on tags |
| Namespace | `terraria` |
| Reference repos | `~/dev/minecraft-wildlife` (mob workflow, CI), `~/dev/minecraft` (plan format) |
| Art direction | Closest possible 1:1 match to Terraria sprites (`docs/art-style.md`) |

### IP note
Terraria is Re-Logic IP. Keep the repo private and do not publish to the Marketplace.
Use Terraria sprites (Terraria Wiki) as visual reference only. Do not add Terraria sprite
files or audio files to the repo. Models, textures, and icons must be original files that
recreate the Terraria look as closely as possible (section 3.1 and `docs/art-style.md`).
Vanilla Minecraft sound events are approved for reuse.

---

## 2. Scope

### In scope for v1.0
- 8 hostile mobs from Terraria pre-Hardmode (section 5).
- 2 custom projectiles: `terraria:stinger_projectile` (Hornet) and `terraria:sand_ball_projectile` (Antlion).
- Custom drop items, item textures, and crafting recipes (section 7).
- Natural spawn rules mapped to vanilla biomes. No custom biomes, blocks, or world generation.
- Pure JSON packs. No experimental toggles. No Script API in v1.0.
- Per-mob docs, README overview, CHANGELOG.

### Out of scope for v1.0
- Bosses. Planned for M4 after the core mobs are stable (King Slime, Eye of Cthulhu).
- Armor sets, tools, weapons, custom blocks.
- Hardmode enemies, events (Blood Moon, Goblin Army), town NPCs, critters.
- Marketplace publishing.

### Backlog (after v1.0)
- More slimes: Purple, Red, Yellow, Ice, Sand, Jungle.
- Zombie, Skeleton, Harpy, Vulture, Demon, Fire Imp, Lava Slime, Hellbat.
- Bosses: Queen Bee, Skeletron, Eater of Worlds, Brain of Cthulhu, Wall of Flesh.
- Optional Script API features: boss summon items, boss phase logic (section 11, risk 3).

---

## 3. Conventions

Follow the `bedrock-mob-create` skill and the `minecraft-wildlife` repo for format versions and file
layout.

| Item | Value |
|---|---|
| BP manifest | format 2, `min_engine_version` [1.21.0], data module, depends on RP header UUID |
| RP manifest | format 2, `min_engine_version` [1.21.0], resources module, depends on BP header UUID |
| UUIDs | 4 fresh UUIDs from `uuidgen` (BP header, BP module, RP header, RP module). Never reuse UUIDs from other projects. |
| Entity behavior | format `1.21.0` |
| Client entity | format `1.10.0`, `scripts.animate` only, no `animation_controllers` key |
| Geometry | format `1.12.0` |
| Spawn rules | format `1.20.0` |
| Items | format `1.21.0` |
| Recipes | format `1.16.100` |
| Animations | format `1.8.0`; scale values must be arrays |

Repo rules:
- One source of truth per mob: `tools/gen_<mob>.py` defines bones, cubes, UVs, and palette, then writes
  both `models/entity/<mob>.geo.json` and `textures/entity/<mob>.png`.
- Texture scripts use Python stdlib only (`zlib`, `struct`). No Pillow dependency.
- Textures start with a solid base color. Every cube face must be filled. Target: 0 transparent pixels
  (the one approved exception is the slime outer shell, see section 8).
- New mob IDs use snake_case: `terraria:<mob>`, `terraria:<item>`, `terraria:<name>_projectile`.
- Every mob adds a lang entry for the mob name and the spawn egg:
  `entity.terraria:<mob>.name` and `item.spawn_egg.entity.terraria:<mob>.name`.

### 3.1 Visual fidelity (art direction)
Goal: each mob, boss, item icon, and pack icon must be the closest possible 1:1 match to its
Terraria sprite. Full specs and sampled palettes are in [`docs/art-style.md`](docs/art-style.md).

- **Reference:** the current Desktop 1.4.x sprite from the Terraria Wiki. Do not add sprite files to the repo.
- **Palette:** sample exact RGB values from the sprite (tables in `docs/art-style.md`). Use the same
  highlight, midtone, shadow, and outline colors in the generator script.
- **Silhouette:** the front view of the model must match the sprite outline. Use several cubes for
  stepped shapes (domes, spheres, tendrils, wings, mandibles, crown points) instead of one box.
- **Pixel scale:** Terraria sprites use 2x2 pixel blocks. The logical grid is half the PNG size.
  Map 1 logical sprite pixel to texture pixels on the front face, then extend the palette around all faces.
- **No additions:** do not add eyes, mouths, or faces that the sprite does not have.
- **Item icons:** 16x16 recreations of the Terraria item sprites.
- **Pack icons:** 256x256 recreation of the Blue Slime sprite on a dark background.
- **Bosses:** 1:1 silhouette and signature details (section 8.4). Do not simplify boss shapes.

---

## 4. Milestones

Each milestone ends with a green Actions run, an updated `CHANGELOG.md`, and a manual iOS check.

### M0 — Scaffold and CI
Files: repo init, `behavior_pack/manifest.json`, `resource_pack/manifest.json`, pack icons,
`texts/languages.json`, `texts/en_US.lang`, `.gitignore`, `scripts/validate.py`,
`.github/workflows/dev-build.yml`, `.github/workflows/release.yml`, `README.md`, `PLAN.md`.

- `dev-build.yml` runs on every push (all branches) and on `workflow_dispatch`.
- Steps: checkout with `fetch-depth: 0` → validate JSON → set manifest versions to `[1, 0, commit_count]`
  → zip BP to `terraria-mobs-bp.mcpack` → zip RP to `terraria-mobs-rp.mcpack` → zip both to
  `terraria-mobs-dev.mcaddon` → upload artifact `terraria-mobs-dev` with 7-day retention.
- `release.yml` runs on tags `v*` → same validate and package steps → `terraria-mobs-${VERSION}.mcaddon`
  → GitHub Release with `softprops/action-gh-release@v2`.
- `scripts/validate.py` checks: every `.json` parses; manifest UUID cross-references match; every
  entity has a client entity, geometry, texture, render controller, and lang entries; every item icon is
  listed in `item_texture.json` and the PNG exists; every referenced texture path exists.

Done when: Actions is green on the first push, and the artifact installs on iOS
(Safari → Files → unzip → tap `.mcaddon` → open in Minecraft → activate both packs).

### M1 — Slime family (vertical slice)
Mobs: Blue Slime, Green Slime.
Deliver the full pipeline on the simplest mob first: behavior, spawn rule, loot table, Gel item and
texture, recipes, client entity, geometry and texture generator, animations, render controller, sounds,
lang, `docs/blue-slime.md`, `docs/green-slime.md`, README update.

Done when: both slimes spawn, hop, and attack in-game; Gel drops; both Gel recipes work; Content Log is clean.

### M2 — Night and dark-biome flyers
Mobs: Demon Eye, Cave Bat, Eater of Souls, Crimera.
New items: Lens, Black Lens, Rotten Chunk, Vertebra. Recipes: Rotten Chunk to Leather, Lens to
Suspicious Looking Eye, Vertebra to Bone.
This milestone proves the flyer pattern (section 8) and the biome stand-ins for Corruption and Crimson.

Done when: all four flyers home in on the player, spawn in the correct biomes and light levels, and drop items.

### M3 — Desert and jungle enemies
Mobs: Hornet, Antlion. Projectiles: Stinger projectile, Sand Ball projectile.
New item: Stinger (+ Stinger Arrow), Antlion Mandible. Spawn rules for jungle and desert.

Done when: Hornet and Antlion use their ranged attacks, both projectiles hit the player and despawn,
all 8 v1.0 mobs spawn naturally, and Content Log is clean.

### M4 — Bosses (complete)
- **King Slime** (`terraria:king_slime`): 150 HP, 8 damage, 0.75 entity scale on a 4x-scale dome
  (64×44×56 units) with a ninja silhouette and a gold crown bone (five points, red, green, and blue gems).
  Boss bar (`minecraft:boss`), jump AI, teleport (`minecraft:teleport`), summons 2 Blue Slimes
  (`minecraft:behavior.summon_entity`, cap 4). Slime Crown item, spawn egg, and a rare night spawn
  (weight 2). Drops: Gel 16–32, Royal Gel (25%), Slime Staff (10%).
- **Eye of Cthulhu** (`terraria:eye_of_cthulhu`): 200 HP, 5 damage, 0.5 scale cutout slab of the 55×81
  sprite, boss bar, hover flyer AI, summons 2 Servants of Cthulhu (cap 4). Phase 2 at 100 HP switches the
  render controller texture to the fanged-mouth sprite (damage 7, speed 0.42). Drops: Demonite Ore 8–16,
  Binoculars (15%), Shield of Cthulhu (15%).
- Summon items: `terraria:suspicious_looking_eye` (6 Lens) and `terraria:slime_crown` (5 Gel + 1 Gold Ingot).
  `behavior_pack/scripts/main.js` (`@minecraft/server` 1.11.0, no experimental toggles) consumes the item
  and spawns the boss. The same script triggers Eye of Cthulhu phase 2 through `entityHealthChanged`.

Done when: both bosses work from spawn eggs and from summon items, the boss bar shows, and phase 2 swaps
the texture and stats.

### M5 — Release
Balance pass, spawn weight tuning, README and docs check, tag `v1.0.0`, verify the Release workflow.

---

## 5. Mob Roster and Stat Mapping

Terraria values are Classic Mode. Minecraft values are first-pass targets and must be tuned in M5.

| Mob | ID | Terraria HP / DMG | MC HP | MC DMG | Type | Spawn (MC) | Drops |
|---|---|---|---|---|---|---|---|
| Blue Slime | `terraria:blue_slime` | 25 / 7 | 8 | 2 | Hopper | Overworld surface, any light, weight 30, herd 1–3; underground weight 15 | Gel 1–2 (100%) |
| Green Slime | `terraria:green_slime` | 14 / 6 | 5 | 1 | Hopper | Overworld surface, any light, weight 20, herd 1–2 | Gel 1–2 (100%) |
| Demon Eye | `terraria:demon_eye` | 60 / 18 | 14 | 4 | Flyer | Overworld surface, light 0–7, weight 25, herd 1–2 | Lens (40%), Black Lens (1%) |
| Cave Bat | `terraria:cave_bat` | 16 / 13 | 6 | 2 | Flyer | Underground, light 0–7, weight 20, herd 2–3 | Depth Meter (1%) |
| Antlion | `terraria:antlion` | 45 / 10 | 12 | 2 + 2 projectile | Walker + shooter | Desert, sand/sandstone floor: surface any light weight 15; underground light 0–7 weight 10; herd 1–2 | Antlion Mandible 1–2 (50%) |
| Hornet | `terraria:hornet` | 48 / 26 | 14 | 4 + 2 projectile | Flyer + shooter | Jungle: underground light 0–7 weight 15; surface night weight 5; herd 1–2 | Stinger 1–2 (50%) |
| Eater of Souls | `terraria:eater_of_souls` | 40 / 22 | 12 | 4 | Flyer | Surface, light 0–7: swamp weight 20, dark forest (`roofed`) weight 15, herd 1–2 | Rotten Chunk (40%) |
| Crimera | `terraria:crimera` | 40 / 22 | 12 | 4 | Flyer | Nether crimson forest, crimson nylium floor, weight 20, herd 1–2 | Vertebra (40%) |

Mapping rules:
- Regular mob HP ≈ Terraria HP × 0.32 (range 0.25–0.35).
- Regular mob damage ≈ Terraria damage × 0.22 (range 0.18–0.30).
- Boss HP ≈ Terraria HP × 0.07–0.08. Boss damage ≈ Terraria damage × 0.2–0.3.
- Defense has no Bedrock stat. Fold it into HP and knockback resistance.

Deviation notes (Terraria vs MC):
- Blue Slime is neutral in Terraria during the day. In MC it is always hostile, like vanilla slime.
- No Corruption, Crimson, or Underground Jungle biomes exist in MC. Section 6 gives the stand-ins.
- Terraria slimes come in size variants. v1.0 uses fixed sizes. Size variants are backlog.

---

## 6. Biome and Spawn Mapping

| Terraria environment | Minecraft stand-in | Spawn rule filter | Mobs |
|---|---|---|---|
| Forest (day) and Underground | Overworld surface, any overworld biome | `spawns_on_surface`, `biome_filter: has_biome_tag "overworld"` | Blue Slime, Green Slime |
| Surface + Night | Overworld surface, light 0–7 | `spawns_on_surface`, `brightness_filter` 0–7 | Demon Eye |
| Cavern | Underground, light 0–7 | `spawns_underground`, `brightness_filter` 0–7 | Cave Bat |
| Desert and Underground Desert | Desert biome, sand or sandstone floor | `biome_filter` "desert", `spawns_on_block_filter` sand, red_sand, sandstone | Antlion |
| Underground Jungle | Jungle biome, underground, light 0–7 | `spawns_underground`, `biome_filter` "jungle" | Hornet |
| Corruption | Swamp and dark forest | `biome_filter` "swamp" and "roofed", light 0–7 | Eater of Souls |
| Crimson | Nether crimson forest | `biome_filter` "crimson_forest", `spawns_on_block_filter` crimson nylium | Crimera |
| Underworld | Nether wastes, basalt deltas | Backlog | Demon, Fire Imp, Lava Slime |

Rules:
- All hostile mobs use `"population_control": "monster"` and `"distance_filter": { "min": 24 }`.
- Vanilla reference weights: zombie 100, skeleton 80, spider 50. Custom weights of 15–30 keep vanilla mobs
  dominant and make Terraria mobs a clear but not constant presence.
- Every condition must include `minecraft:herd` and a biome filter. A separate condition block is needed
  for each biome with a different weight.
- Biome tags checked against `Mojang/bedrock-samples` (2026-12-30): `swamp` (swampland), `roofed`
  (roofed_forest), `jungle`, `desert`, `crimson_forest`, and `overworld` all exist.
- Hornet fallback: if underground jungle spawns are too rare in play, add a second condition for jungle
  surface at night (light 0–7, weight 5).

---

## 7. Items, Drops, and Recipes

| Item | ID | Source | Rate | Recipe / Use |
|---|---|---|---|---|
| Gel | `terraria:gel` | Blue Slime, Green Slime | 100% (1–2) | 1 Gel + 1 Stick → 4 Torches; 4 Gel → 1 `minecraft:slime_ball` (feeds vanilla sticky pistons and slime blocks) |
| Lens | `terraria:lens` | Demon Eye | 40% | 6 Lens → 1 Suspicious Looking Eye (M4 boss summon item) |
| Black Lens | `terraria:black_lens` | Demon Eye | 1% | Reserved for M4 boss recipes |
| Depth Meter | `terraria:depth_meter` | Cave Bat | 1% | Flavor item in v1.0; accessory use is backlog |
| Rotten Chunk | `terraria:rotten_chunk` | Eater of Souls | 40% | 1 Rotten Chunk → 1 Leather (Terraria recipe) |
| Vertebra | `terraria:vertebra` | Crimera | 40% | 2 Vertebra → 1 Bone (candidate) |
| Antlion Mandible | `terraria:antlion_mandible` | Antlion | 50% (1–2) | 2 Antlion Mandibles + 2 Sand → 2 Sandstone |
| Stinger | `terraria:stinger` | Hornet | 50% (1–2) | 1 Stinger + 1 Stick → 4 Stinger Arrows (same pattern as Fang Arrow in `minecraft-wildlife`) |
| Stinger Arrow | `terraria:stinger_arrow` | Crafted | — | Custom arrow item (projectile pattern from `minecraft-wildlife`) |
| Suspicious Looking Eye | `terraria:suspicious_looking_eye` | Crafted (6 Lens) | — | Eye of Cthulhu summon item (script) |
| Slime Crown | `terraria:slime_crown` | Crafted (5 Gel + 1 Gold Ingot) | — | King Slime summon item (script) |
| Royal Gel | `terraria:royal_gel` | King Slime | 25% | Collectible trophy |
| Slime Staff | `terraria:slime_staff` | King Slime | 10% | Collectible trophy |
| Demonite Ore | `terraria:demonite_ore` | Eye of Cthulhu | 100% (8–16) | 3 Demonite Ore → 1 Demonite Bar |
| Demonite Bar | `terraria:demonite_bar` | Crafted | — | Crafting material for future gear |
| Binoculars | `terraria:binoculars` | Eye of Cthulhu | 15% | Collectible trophy |
| Shield of Cthulhu | `terraria:shield_of_cthulhu` | Eye of Cthulhu | 15% | Collectible trophy |

Loot table pattern (same as `minecraft-wildlife`):
- Pool 1: 1 roll, weighted entries for the signature drop and a fallback (for example, Gel + `minecraft:slime_ball`).
- Pool 2: 0–1 rolls for a bonus vanilla item.
- Signature drops with a low Terraria rate (33–50%) must be raised to 40–50% in MC so the loop feels fair.
- Item icons are 16x16 recreations of the Terraria item sprites (Gel, Lens, Black Lens, Depth Meter,
  Rotten Chunk, Vertebra, Antlion Mandible, Stinger, Stinger Arrow, Suspicious Looking Eye).

---

## 8. Mob Design and AI Patterns

All mobs must use custom geometry and textures. Do not reskin vanilla mob files.

### 8.1 Hopper (Blue Slime, Green Slime)
- Behavior: copy the vanilla slime pattern (`movement.jump`, `jump.static`, `behavior.slime_attack`,
  `behavior.slime_float`, `behavior.slime_keep_on_jumping`, `behavior.slime_random_direction`,
  `behavior.nearest_attackable_target`, plus `slime_aggressive` and `slime_calm` component groups).
  Reference: `behavior_pack/entities/slime.json` in `Mojang/bedrock-samples`.
- Geometry: stepped dome that matches the Terraria slime sprite: wide flat base, stepped shoulders,
  narrow flat top (3 stacked cubes in one root bone). No inner core cube.
- Texture: exact sprite palette (Blue: `#0A1C42`, `#143884`, `#1A49AC`, `#205AD4`, `#4074E2`).
  Highlight patch at the upper right, shadow at the lower left and base corners, 1 px outline.
  No eyes or mouth (the Terraria slime sprite has none).
- The dome uses the opaque `entity` material, like the fully opaque Terraria slime sprite.
  Optional translucent variant: `entity_alphablend` with body alpha 0.85, outline opaque
  (one-line toggle in `tools/gen_slime.py`). Use it only after an iOS check for depth-sorting artifacts.
- Animations: squash on jump and landing, idle wobble. Scale 1.0 (Blue) and 0.85 (Green).
- Collision: 0.7 × 0.7 (Blue), 0.6 × 0.6 (Green).

### 8.2 Flyer (Demon Eye, Cave Bat, Eater of Souls, Crimera)
- Shared pattern: `minecraft:can_fly`, `minecraft:navigation.fly`, `minecraft:movement.fly`,
  `minecraft:behavior.melee_attack` with `track_target: true`, `minecraft:behavior.nearest_attackable_target`
  (players, max_dist 32), `minecraft:behavior.hurt_by_target`, `minecraft:follow_range`.
- Demon Eye: cube-cluster eyeball. Front: white sclera `#F5F5F5`/`#E6E6E6` with red veins `#DC1C1C`,
  red iris ring, purple-blue iris `#3D44C7`/`#5F38B8`, dark navy pupil `#080A2D`. Back: red jagged
  nerve tail from 2–3 small cubes. Animations: hover bob, tail sway, lunge on attack. Collision 0.7 × 0.7.
- Cave Bat: dark navy bat (`#001D2E`–`#004166`) with mid-blue wing highlights (`#006299`, `#177FBA`) and
  white eyes and fangs. Body, head, and two-segment wings. Animations: fast wing flap, head look.
  Collision 0.5 × 0.5. Spawns underground.
- Eater of Souls: mauve front-facing body (`#5E4C4E`, `#745E61`, `#927679`) with dark plum outline, olive
  horns on top (`#759149`), two small green eyes, wide mouth with cream teeth (`#B9A57F`), olive side
  tendrils and brown-olive legs at the bottom. Animations: tendril wave, jaw snap, lunge. Collision 0.8 × 0.8.
- Crimera: red-brown front-facing insect (`#521C16`, `#8A372B`, `#A94F4A`) with dark maroon outline, pointed
  top, three pairs of spiky side legs, and two front pincers. No large eye. Animations: pincer snap, lunge.
  Collision 0.8 × 0.8.
- Risk: direct homing with `melee_attack` can fail with flight navigation. Fallback: phantom-style
  `behavior.swoop_attack` + `behavior.circle_around_anchor` (dive at the player from above). Validate on
  Demon Eye in M2 before the other three mobs.

### 8.3 Ranged attackers (Antlion, Hornet)
- Antlion: front-facing insect in orange, gold, and tan (`#E3651C`, `#C39318`, `#D3C66F`) with dark olive
  outline (`#363317`), two large cream pincers (`#F8EEC9`) that rise from the head, red eyes (`#FD1C20`)
  with dark rings, segmented abdomen, and 6 legs. Walk cycle, head look, pincer snap, and ranged attack.
  Uses `minecraft:behavior.ranged_attack` + `minecraft:shooter` with `"def": "terraria:sand_ball_projectile"`,
  and melee as a close-range fallback. Collision 0.7 × 0.9, scale 0.55.
- Hornet: pink head and thorax (`#A0517A`, `#D17F93`) with large dark-blue eyes (`#20394C`), pink antenna,
  pale-blue wings (`#6D90AB`, `#BEDAD8`), amber striped abdomen (`#DF9B25`, `#B96B17`, yellow `#CFCD43`),
  dark maroon outline, and a stinger. Flyer navigation plus `minecraft:behavior.ranged_attack` +
  `minecraft:shooter` with `"def": "terraria:stinger_projectile"`. Collision 0.8 × 0.7.
- Projectiles: model after `llama_spit` in `Mojang/bedrock-samples` (`minecraft:projectile` component,
  `impact_damage`, `remove_on_hit`, `power`, `gravity`). Each needs a client entity, small geometry,
  texture, render controller, and lang entry. Stinger: fast, low gravity, 2 damage. Sand Ball: slower,
  gravity 0.06, 2 damage.

### 8.4 Bosses (M4) — 1:1 match to the Terraria sprites
- King Slime: the slime dome rig at 4x logical scale (64×44×56 units, 0.75 entity scale, 256×256 texture).
  Blue gel (`#4E88FF`, `#4878DF`, `#5396FF`, `#59A4FE`, outline `#202C44`) with a ninja silhouette
  (`#79A5FA`, `#3D93D9`) painted on the front and back faces. Gold crown bone on top: band 32×8×24 with
  five points, central red gem (`#A62A32`, `#F16D64`), two green gems (`#1D7650`, `#3DD955`), two blue
  gems (`#3D93D9`), small red side gems, `#3D3000` outline, `#FFE275` highlights. 150 HP, 8 damage,
  `minecraft:boss` HUD, `minecraft:teleport`, `minecraft:behavior.summon_entity` (Blue Slimes), Slime Crown
  summon item.
- Eye of Cthulhu: cutout slab (55×81×20 units, 0.5 entity scale) from the phase 1 sprite grid: white sclera
  (`#F5F5F5`–`#D7D7D7`) with red veins and gray lower-left shading, red flesh crown with long red tendrils,
  blue iris (`#545AD8`, `#4346CB`, `#3731B5`) and dark pupil at the lower front. Phase 2 texture: the
  second-phase sprite with the lower front opened into a mouth with two rows of long teeth (`#B9A57F`,
  `#86724A`, `#5A4C32`, `#403624`), selected by `query.variant == 1`. 200 HP, 5 damage (7 in phase 2),
  boss bar, hover flight, Servant of Cthulhu summons, Suspicious Looking Eye summon item.

### 8.5 Sounds
All mobs reuse vanilla sound events with pitch shifts in `resource_pack/sounds.json`. No custom audio files.

| Mob | Ambient | Hurt / Death | Step |
|---|---|---|---|
| Slime | `mob.slime.big` / `mob.slime.small` | `mob.slime.small` | `mob.slime.small` |
| Demon Eye | `mob.phantom.idle` (low pitch) | `mob.phantom.hurt` | `mob.phantom.flap` |
| Cave Bat | `mob.phantom.idle` (high pitch) | `mob.phantom.hurt` | `mob.phantom.flap` |
| Eater of Souls, Crimera | `mob.spider.say` (low pitch) | `mob.spider.death` | `mob.spider.step` |
| Hornet | `mob.bee.buzz` (low pitch) | `mob.bee.hurt` | `mob.bee.sting` |
| Antlion | `mob.silverfish.say` | `mob.spider.death` | `mob.spider.step` |

Sound event names must be checked in Content Log and against vanilla `sounds.json`. Replace any name that
does not resolve.

---

## 9. Technical Design

### 9.1 Repo layout
```
minecraft-terraria/
├── behavior_pack/
│   ├── manifest.json, pack_icon.png
│   ├── entities/<mob>.json, entities/<name>_projectile.json
│   ├── spawn_rules/<mob>.json
│   ├── loot_tables/entities/<mob>.json
│   ├── items/<item>.json
│   ├── recipes/<recipe>.json
│   └── scripts/main.js         (boss summon items + Eye of Cthulhu phase 2)
├── resource_pack/
│   ├── manifest.json, pack_icon.png
│   ├── entity/<mob>.json, entity/<name>_projectile.json
│   ├── models/entity/<mob>.geo.json
│   ├── textures/entity/<mob>.png, textures/items/<item>.png
│   ├── textures/item_texture.json
│   ├── render_controllers/<mob>.json
│   ├── animations/<mob>.json
│   ├── animation_controllers/<mob>.json   (minimal no-op file, same as wildlife)
│   ├── sounds.json
│   └── texts/languages.json, texts/en_US.lang
├── docs/art-style.md           (visual fidelity rules + sampled sprite palettes)
├── docs/<mob>.md
├── tools/gen_<mob>.py          (geometry + texture generator, stdlib only)
├── scripts/validate.py
├── .github/workflows/dev-build.yml, release.yml
├── .gitignore
├── PLAN.md, README.md, CHANGELOG.md
```

### 9.2 GitHub Actions
Both workflows share the same build logic (validate → bump version → zip → artifact/release).
`dev-build.yml` triggers on every push, not only `main`, so every branch gets an artifact.

```yaml
name: Dev Build
on:
  push:
  workflow_dispatch:

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      - name: Validate pack JSON
        run: python3 scripts/validate.py
      - name: Bump manifest versions
        run: |
          PATCH=$(git rev-list --count HEAD)
          python3 - "$PATCH" <<'EOF'
          import json, sys
          patch = int(sys.argv[1])
          for path in ["behavior_pack/manifest.json", "resource_pack/manifest.json"]:
              with open(path) as f:
                  m = json.load(f)
              m["header"]["version"] = [1, 0, patch]
              for mod in m.get("modules", []):
                  mod["version"] = [1, 0, patch]
              for dep in m.get("dependencies", []):
                  if isinstance(dep.get("version"), list):
                      dep["version"] = [1, 0, patch]
              with open(path, "w") as f:
                  json.dump(m, f, indent=2)
          EOF
      - name: Package behavior pack
        run: cd behavior_pack && zip -r ../terraria-mobs-bp.mcpack .
      - name: Package resource pack
        run: cd resource_pack && zip -r ../terraria-mobs-rp.mcpack .
      - name: Bundle into .mcaddon
        run: zip terraria-mobs-dev.mcaddon terraria-mobs-bp.mcpack terraria-mobs-rp.mcpack
      - name: Upload artifact
        uses: actions/upload-artifact@v4
        with:
          name: terraria-mobs-dev
          path: terraria-mobs-dev.mcaddon
          retention-days: 7
```

`release.yml` triggers on tags `v*`. It runs the validate and package steps (no commit-count bump;
versions come from the manifests), names the bundle `terraria-mobs-${GITHUB_REF_NAME}.mcaddon`, and
attaches it to a GitHub Release (`softprops/action-gh-release@v2`, `generate_release_notes: true`).

### 9.3 Validation script
`scripts/validate.py` runs in CI and locally. Checks:
1. All JSON files parse.
2. BP and RP manifests cross-reference each other by header UUID. The 4 UUIDs are unique.
3. Every `behavior_pack/entities/*.json` has a matching client entity, geometry, texture, render
   controller, and lang entries.
4. Every `resource_pack/textures/...` path referenced by a client entity or `item_texture.json` exists.
5. Every item ID has a `item.terraria:<id>.name` lang entry and an icon in `item_texture.json`.

### 9.4 Per-mob checklist (same order as the skill)
1. `behavior_pack/entities/<mob>.json`
2. `tools/gen_<mob>.py` → geometry + texture (+ item textures when needed)
3. `resource_pack/entity/<mob>.json`
4. `render_controllers/<mob>.json`, `animations/<mob>.json`, `animation_controllers/<mob>.json`
5. `spawn_rules/<mob>.json`, `loot_tables/entities/<mob>.json`
6. Items and recipes + `item_texture.json` + `texts/en_US.lang`
7. `sounds.json` entry
8. `docs/<mob>.md` + README table update + `CHANGELOG.md` entry
9. `python3 scripts/validate.py`, then iOS in-game test and Content Log check

---

## 10. Test Checklist (manual, per milestone)

- `/summon terraria:<mob>` — model renders from all sides, no holes, no stretched faces.
- `/summon terraria:<mob>` — AI moves, targets the player, attacks, and does not get stuck.
- `/loot spawn ~ ~ ~ loot "loot_tables/entities/<mob>.json"` — drops match the table.
- `/give @s terraria:<item>` — icon shows in inventory, recipes appear in the recipe book.
- Natural spawn check: `/locate biome`, wait a few nights, confirm spawn rate is fair.
- Content Log: no errors or warnings for custom entities, animations, or recipes.
- iOS install check on the Actions artifact before the milestone is closed.

---

## 11. Risks and Mitigations

| # | Risk | Impact | Mitigation |
|---|---|---|---|
| 1 | Direct homing with `melee_attack` + flight navigation is unreliable | Flyers hover or stall | Test on Demon Eye first. Fallback: phantom-style `swoop_attack` + `circle_around_anchor`. |
| 2 | Custom projectile setup is not covered by the wildlife repo | Hornet and Antlion ranged attack fails | Copy `llama_spit` from `Mojang/bedrock-samples`. Validate in M3 with `/summon`. |
| 3 | No-script health threshold for boss phase 2 | Eye of Cthulhu stays single-phase | Test `damage_sensor` triggers. Fallback: single-phase boss, or small Script API (only planned script use). |
| 4 | Alpha-blended slime shell has sorting artifacts on iOS | Visual bug | Fallback: opaque shell with shaded pixels. |
| 5 | Wrong biome tags or sound event names | Mobs do not spawn or are silent | Check against `Mojang/bedrock-samples` and Content Log. |
| 6 | Terraria stats do not fit Minecraft balance | Mobs too easy or unfair | Follow section 5 ratios, then tune weights and damage in M5. |
| 7 | No local Minecraft test harness | Visual bugs reach iOS only | CI validates structure. Keep a short manual test list (section 10). |
| 8 | IP concerns | Takedown or policy issue | Private repo, original assets, no copied sprites or audio. |

---

## 12. Confirmed Decisions (2026-12-30)

| # | Question | Decision |
|---|---|---|
| 1 | v1.0 roster | 8 mobs: Blue Slime, Green Slime, Demon Eye, Cave Bat, Antlion, Hornet, Eater of Souls, Crimera |
| 2 | Bosses | M4 after M3. Not in v1.0. |
| 3 | Biome stand-ins | Eater of Souls → swamp + dark forest. Crimera → Nether crimson forest. |
| 4 | Namespace and artifact | `terraria`, `terraria-mobs-dev.mcaddon`, repo `yzen/minecraft-terraria` |
| 5 | Extra content | Items and recipes only in v1.0. No armor or weapons. |
| 6 | Script API | Not in M1–M3. In M4: boss summon items (`suspicious_looking_eye`, `slime_crown`) and the Eye of Cthulhu phase 2 trigger only. Stable `@minecraft/server` 1.11.0, no experimental toggles. |
