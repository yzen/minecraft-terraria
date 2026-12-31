# v1.1 Fix Plan — from iOS device test feedback

Status: WP1, WP2, WP3, WP6 shipped in v1.1.0 (2026-12-30). WP4 (3D remodels) and WP5 (biomes) are next for v1.2.0.
Input: user test of v1.0.0 on iOS.
CI note: GitHub incident is over. `v1.0.0` release and dev artifacts are built on GitHub.

### Progress
- [x] WP1.1 Flyer chase (Vex-style flight)
- [x] WP1.2 Ranged attacks (script projectiles for Hornet and Antlion)
- [x] WP1.3 Boss minions via script
- [x] WP1.4 Friendly slime + Slime Staff
- [x] WP2 Depth Meter, Royal Gel, Binoculars, Shield guard + dash
- [x] WP3 Goggles, Sunglasses, Poison Dart, Stinger Bow + Arrow, Asphalt, Demonite gear
- [x] WP6 Validation updates, generators, docs, v1.1.0 release
- [ ] WP4 3D remodels (Eater of Souls, Crimera, Antlion, Eye of Cthulhu) — v1.2.0
- [ ] WP5 Corruption and Crimson biomes — v1.2.0
- [ ] WP6 v1.2.0 verification and release

Legend: **S** = small (1-2 files, low risk), **M** = medium, **L** = large (new models, script systems, or generation).

---

## 1. Feedback → work item map

| # | Feedback | Cause / finding | Fix | Size |
|---|---|---|---|---|
| 1 | King Slime is perfect | — | Keep as is. Use as reference for other bosses. | — |
| 2 | "Painting" mobs don't move; only Antlion and slimes move | Eater of Souls, Crimera, Antlion, Eye of Cthulhu are single cutout slabs. This was a 1:1 sprite translation, but it fails as 3D mobs. | Replace all 4 slabs with multi-box 3D models (WP4). | L |
| 3 | Flyers don't move or attack (Demon Eye, Eater, Crimera, Hornet, Eye of Cthulhu; Servant and Bat attack only) | `navigation.hover` + `movement.hover` + `melee_attack` does not chase for custom mobs. Bat works only in part. Root cause needs device tests. | Rework flyer chase with vanilla-proven Vex flight (`physics` no gravity/collision + `behavior.charge_attack`). Fallback: script flight (WP1). | L |
| 4 | Hornet does not shoot; Antlion does not attack | `behavior.ranged_attack` + custom projectile not firing. | Use the Blaze/Snow Golem schema exactly (`charge_shoot_trigger`, flat vs nested fields), verify projectile entities. Fallback: script `projectile.shoot` (WP1). | M |
| 5 | King Slime does not spawn slimes; Eye of Cthulhu does not spawn mini eyes | `behavior.summon_entity` never fires. | Move minion spawns into the script (cooldown, cap, sound). Remove `summon_entity` (WP1). | S |
| 6 | Slime Staff must spawn friendly slimes that attack enemies and cannot die | Item is a trophy only. | New entity `terraria:friendly_slime` (invulnerable, targets monsters) + script summon on item use (WP1). | M |
| 7 | Depth Meter does not show depth | Item is a collectible only. | Script action bar readout while the item is in the inventory (WP2). | S |
| 8 | Royal Gel does not pacify slimes | No logic behind the item. | Script tags carriers (`royal_gel`); all Terraria slimes ignore tagged players (WP2). Optional: vanilla slime override. | S |
| 9 | Binoculars do not act like binoculars | No logic behind the item. | Hold-to-use zoom (FOV) + Night Vision while zoomed (WP2). | M |
| 10 | Shield of Cthulhu is not a shield and has no dash | No shield component exists for custom items in Bedrock. | Script: damage reduction while guarding + double-tap dash with damage and cooldown (WP2). | M |
| 11 | Stinger Arrow does not shoot | Vanilla bows accept only `minecraft:arrow`. Custom arrows need a custom bow (`minecraft:shooter.ammunition`). | New custom bow + custom arrow projectile entity (WP3). | M |
| 12 | Stingers do not make Poison Darts | Recipe missing. | New item + recipe + throwable poison projectile (WP3). | M |
| 13 | Lenses do not make Goggles | Recipe and item missing. | `terraria:goggles`: 2 Lens → 1, cosmetic helmet + attachable (WP3). | S |
| 14 | Black Lenses do not make Sunglasses | Recipe and item missing. | `terraria:sunglasses`: 2 Black Lenses → 1, cosmetic helmet + attachable (WP3). | S |
| 15 | Stone + Gel do not make Asphalt | Block and recipe missing. | New block `terraria:asphalt` + recipe + speed effect while standing on it (WP3). | M |
| 16 | Demonite Bars do not craft armor or weapons | Recipes and items missing. | Demonite armor set (4 pieces) + Demonite Sword (Light's Bane) + attachables (WP3). | M |
| 17 | Need Corruption and Crimson biomes for Eater of Souls and Crimera | Custom biomes were not built; mobs used swamp / dark forest / Nether stand-ins. | New overworld biomes `terraria:corruption` and `terraria:crimson` with generation rules + spawn rules (WP5). | L |
| 18 | "Antlion who is not supposed to move" | Ambiguous note. Terraria Antlion walks toward the player and shoots sand. | Keep walk AI and add the ranged attack fix. Confirm desired behavior with the user. | — |

---

## 2. Work packages

### WP1 — Combat AI, ranged attacks, minions, Slime Staff (v1.1.0)

**WP1.1 Flyer chase (Demon Eye, Eater of Souls, Crimera, Servant, Hornet, Eye of Cthulhu)**
- Plan A (JSON, preferred): copy the vanilla Vex pattern:
  `minecraft:physics {has_gravity: false, has_collision: false}`, `movement.basic`, `navigation.walk`,
  `behavior.float` (0), `behavior.hurt_by_target` (1), `behavior.nearest_attackable_target` (2),
  `behavior.charge_attack`, plus `jump.static` and `can_climb`.
  Remove `navigation.hover`, `movement.hover`, `behavior.random_hover`, `behavior.melee_attack`.
  Vex chases and damages on contact, and never gets stuck on pathing.
- Plan B (script fallback, if Plan A fails on device): `scripts/ai.js` flight loop.
  Every 2 ticks, move each flyer toward its target with `entity.teleport` steps (0.3-0.5 block),
  avoid solid blocks with `dimension.getBlock`, damage on contact with cooldown.
- Keep existing animations (bob, lunge, tail, wings).
- Test on Demon Eye first, then roll out to the others.

**WP1.2 Ranged attacks (Hornet, Antlion)**
- Schema source: `blaze.json` (`charge_shoot_trigger: 4.0`, `burst_shots`, `burst_interval`) and
  `snow_golem.json` / `drowned.json` (nested `attack_interval` / `attack_range`).
- Probe: test stinger and sand ball entities with `/summon` and direct hits; check Content Log for
  projectile errors.
- Hornet: chase (WP1.1) + `ranged_attack` (range 3-14) + `shooter {def: "terraria:stinger_projectile"}`.
- Antlion: keep walk AI; fix `ranged_attack` (range 2-10) + `shooter {def: "terraria:sand_ball_projectile"}`;
  keep melee.
- Fallback: script fires the projectile with `EntityProjectileComponent.shoot(velocity)`.

**WP1.3 Boss minions via script (`scripts/main.js`)**
- King Slime: every ~10 s, if a player is within 16 blocks, spawn 2 `terraria:blue_slime` around
  the boss (cap 6 alive nearby). Play `mob.slime.big`.
- Eye of Cthulhu: every ~11 s, if a player is within 14 blocks, spawn 2 `terraria:servant_of_cthulhu`
  (cap 6). Play `mob.phantom.swoop`.
- Remove `minecraft:behavior.summon_entity` from both bosses.

**WP1.4 Friendly slime + Slime Staff**
- New entity `terraria:friendly_slime`:
  - Family: `friendly_slime`, `slime`, `mob`. Not hostile to players.
  - `minecraft:damage_sensor` with `cause: "all"`, `deals_damage: "no"` → cannot be killed.
  - Slime hop movement (same as Blue Slime), health 20, no loot, no XP, no despawn.
  - `nearest_attackable_target`: family `monster`, excluding families `slime` and `friendly_slime`.
    Families in the pack: hostile mobs include `monster`; players do not.
  - Uses `behavior.slime_attack` to bounce at targets. Blue slime look (reuse texture, own geometry name).
- Slime Staff: script component `terraria:slime_staff`:
  - On use: spawn a friendly slime near the player (1.5 s cooldown, cap 4 within 24 blocks).
  - Staff is not consumed. Works in creative and survival.

### WP2 — Item mechanics on existing items (`scripts/main.js`, v1.1.0)

| Item | Behavior | Implementation |
|---|---|---|
| Depth Meter | Shows depth while carried | Every 10 ticks, `player.onScreenDisplay.setActionBar("Depth: N m")` where `N = round(63 - y)` (positive = below sea level). |
| Royal Gel | Pacifies all Terraria slimes | Script adds tag `royal_gel` to carriers (removes it when dropped). Blue Slime, Green Slime, King Slime and Friendly Slime add a `has_tag != royal_gel` filter to player targets and `area_attack`. |
| Binoculars | Zoom + see far | Item `use_modifiers` (use_duration 10, movement_modifier 0.5). Script: `itemStartUse` → `/fov 30` + Night Vision; `itemReleaseUse` / `itemStopUse` → `/fov 60`. Fallback: tap to toggle zoom. |
| Shield of Cthulhu | Shield + dash | Guard: hold shield (main or off hand) + sneak → hidden Resistance III refreshed. Dash: double-tap Jump (or Sneak) within 0.35 s while holding the shield → forward burst (`applyKnockback`), 0.4 s guard, 4 damage + knockback to mobs within 2 blocks, 1.5 s cooldown. Fallback if input API differs: double-tap item use. |

Open points to verify on device:
- `/fov` command resets the player's FOV to 60. If the player uses a custom FOV setting, note it in docs.
- Vanilla `minecraft:slime` and `magma_cube` ignore the tag. Optional step: override `slime.json` to add the same filter (risk: vanilla override).
- Check `InputButton.Jump` / `Sneak` availability in `@minecraft/server` 1.11.0. Fallback path is ready.

### WP3 — New items, recipes, gear (v1.1.0)

| Item | Recipe (Terraria-based) | Function |
|---|---|---|
| Goggles | 2 Lens → 1 | Helmet-slot vanity piece (protection 0-1), attachable model + armor texture, Terraria Goggles icon. |
| Sunglasses | 2 Black Lens → 1 | Helmet-slot vanity piece, attachable model + armor texture, Terraria Sunglasses icon. |
| Poison Dart | 1 Stinger → 4 (Terraria uses 1 → 50; scale to MC) | Consumable throwable: script spawns `terraria:poison_dart_projectile` along view, 2 damage + Poison 3 s. Terraria Poison Dart icon. |
| Stinger Bow | 3 Sticks + 3 Stingers (bow pattern) | Custom bow: `minecraft:shooter.ammunition` = `terraria:stinger_arrow`, `max_draw_duration` 1.5, `scale_power_by_draw_duration`. |
| Stinger Arrow | exists (1 Stinger + 1 Stick → 4) | `minecraft:projectile.projectile_entity` → `terraria:stinger_arrow_projectile` (custom arrow entity, 3 damage). |
| Asphalt block | 1 Stone + 1 Gel → 1 Asphalt (check Terraria ratio) | Custom block `terraria:asphalt` (block JSON, texture, terrain_texture, blocks.json, loot, recipe, lang). Script: standing on asphalt → Speed II. |
| Demonite Helmet | 5 Demonite Bars | Helmet, protection 3, attachable + armor texture, repairable with Demonite Bars. |
| Demonite Chestplate | 8 Demonite Bars | Protection 8. |
| Demonite Leggings | 7 Demonite Bars | Protection 6. |
| Demonite Boots | 4 Demonite Bars | Protection 3. |
| Demonite Sword | 7 Demonite Bars | Light's Bane look; `minecraft:damage` 7 (needs item `format_version` 1.26.0), durability 600, `hand_equipped`. |

Notes:
- Icons: Terraria wiki sprites for Goggles, Sunglasses, Poison Dart, Wooden Bow (Terraria bow), Shadow Helmet / Scalemail / Greaves, Light's Bane, Asphalt.
- Armor visuals follow the wildlife repo attachable pattern (helmet/chest/legs/boots geometry + 64×32 armor texture).
- Bedrock bows accept only `minecraft:arrow`. The custom bow is the documented Microsoft pattern for custom arrows.
  Docs must state that the Stinger Bow is the launcher for Stinger Arrows.

### WP4 — 3D remodels of the 4 slab mobs (v1.2.0)

Replace the cutout slabs with multi-box models built from the sampled palettes (same approach as Hornet and Cave Bat).

| Mob | Boxes / bones | Animation |
|---|---|---|
| Eater of Souls | Mauve body (head, torso, lower body), olive horns (3-5 cubes), 2 arm tendrils, 2 leg cubes, painted green eyes and cream teeth | bob, arm sway, lunge |
| Crimera | Red segmented body (3 cubes), pointed tail, 2 front pincers, 6 side spikes | bob, pincer snap, lunge |
| Antlion | Orange head cube + 2 large cream mandible cubes, thorax, 3 striped abdomen cubes, 6 legs, 2 antennae, red eyes | leg rock walk, mandible snap, lunge |
| Eye of Cthulhu | Stepped-sphere eyeball (core + edge cubes), iris / pupil (phase 1) vs open mouth teeth (phase 2) on the front, red top flesh, 5-6 tendril cubes, dark red back; 2 textures 256×256 | hover, tendril sway, lunge |

- Remove `entity_alphatest` cutouts where full boxes are used; keep opaque or alpha test only for thin parts.
- Update `docs/art-style.md` model patterns, mob docs, and generators (`tools/gen_*.py`).

### WP5 — Corruption and Crimson biomes (v1.2.0)

- `behavior_pack/biomes/corruption.biome.json`, identifier `terraria:corruption`
  - Surface: top `minecraft:mycelium`, mid `minecraft:dirt`, foundation `minecraft:stone`, water sea.
  - `generate_for_climates`: one entry (for example `["medium", 1]`), tune weight for rarity.
  - Tags: `overworld`, `monster`, `corruption`, `no_legacy_worldgen`.
- `behavior_pack/biomes/crimson.biome.json`, identifier `terraria:crimson`
  - Surface: top `minecraft:crimson_nylium`, mid `minecraft:dirt`, foundation `minecraft:stone`.
  - `generate_for_climates`: one entry (for example `["lukewarm", 1]` or `["medium", 1]`).
  - Tags: `overworld`, `monster`, `crimson`, `no_legacy_worldgen`.
- Optional client `biomes_client.json`: Corruption purple sky/fog/water, Crimson red sky/fog/water.
- Spawn rules:
  - Eater of Souls → `has_biome_tag == "corruption"` (surface light 0-7 weight 20; underground light 0-7 weight 15).
  - Crimera → `has_biome_tag == "crimson"` (surface light 0-7 weight 20; underground light 0-7 weight 10).
  - Remove swamp / dark forest spawns for Eater of Souls and Nether spawns for Crimera.
- Device notes:
  - New biomes generate only in new worlds or in newly generated chunks. Existing test worlds keep old terrain.
  - Check `/locate biome terraria:corruption` in a fresh world.
  - If biomes do not appear, adjust `generate_for_climates` weight and climate entries.

### WP6 — Verification and release (every milestone)

- Extend `scripts/validate.py`:
  - Blocks: BP block JSON parses, resource `blocks.json` has a matching entry, `terrain_texture.json` texture exists, block loot table exists.
  - Biomes: file name = identifier path, tags present, `generate_for_climates` categories valid, client biome entries match.
  - Items: `minecraft:projectile.projectile_entity` and `minecraft:shooter.ammunition` point at known items/entities; `minecraft:custom_components` names are registered in `scripts/main.js`.
  - Script: `node --check` (already there) plus a small static check for component names.
- New generators: `gen_armor.py` (armor attachables + textures), `gen_block.py` (asphalt texture), `gen_poison_dart.py`, `gen_models_*.py` for remodels. All registered in `tools/gen_all.py`.
- Device test checklist per work package (commands in README/docs).
- Version `1.1.0` tag → CI builds `terraria-mobs-v1.1.0.mcaddon` release; `1.2.0` for remodels + biomes.

---

## 3. Suggested order

1. **v1.1.0 "Combat & gear"**: WP1 → WP2 → WP3 → WP6 → device test → fixes.
2. **v1.2.0 "World & models"**: WP4 → WP5 → WP6 → device test → fixes.

Quick win order inside v1.1.0 (each can ship in one dev build for device test):
1. Boss minions via script + Slime Staff friendly slime (S/M).
2. Flyer chase + Hornet/Antlion ranged (L/M).
3. Depth Meter, Royal Gel, Binoculars, Shield (S/M).
4. Goggles, Sunglasses, Poison Darts, Stinger Bow + Stinger Arrow, Asphalt, Demonite gear (M).

## 4. Confirmed decisions (2026-12-30)

| Question | Decision |
|---|---|
| Antlion behavior | Walk toward the player and shoot sand balls (Terraria-accurate). |
| Binoculars | Hold use to zoom in (FOV 30) with Night Vision; release restores FOV 60. |
| Stinger Arrows | Custom craftable Stinger Bow fires them (custom arrow projectile entity). Not hand-thrown. |
| Shield dash input | Double-tap Jump while holding the Shield of Cthulhu. |
| Royal Gel scope | Terraria slimes only (Blue Slime, Green Slime, King Slime, Friendly Slime). No vanilla file overrides. |
