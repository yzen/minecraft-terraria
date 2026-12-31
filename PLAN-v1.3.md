# v1.3 Fix Plan — second iOS device test feedback (v1.2.0)

Status: implemented in v1.3.0 (2026-12-31). Input: user test of v1.2.0 on iOS.
Previous plan: `PLAN-v1.1.md` (v1.1.0 and v1.2.0 shipped).

### Confirmed decisions (2026-12-31)
- Biomes: not tested yet. Keep the custom biomes, raise weight to 2, and ask the user to test in a NEW world.
- Eater of Souls and Crimera attack on sight: good, keep.
- Stinger Bow ammo: Stinger Arrows first, Poison Darts fallback.

### Progress
- [x] Issue 1 + 2 + 4: script flight with collision, guarded intervals, stationary Antlion, script ranged attacks
- [x] Issue 3: script-driven Stinger Bow (Stinger Arrows, then Poison Darts)
- [x] Issue 5: Friendly Slime targets family `monster` only
- [x] Issue 6: King Slime always hostile (Royal Gel on Blue Slime and Green Slime only)
- [x] Issue 7: biome weight 2 and test notes (new world required)
- [x] Verification, docs, v1.3.0 release

---

## 1. Feedback → root cause → fix

| # | Feedback | Root cause | Fix | Size |
|---|---|---|---|---|
| 1 | All flyers (Demon Eye, Cave Bat, Eater of Souls, Crimera, Hornet, Servant, Eye of Cthulhu) go through walls and only attack after being hit | Vex-pattern JSON: `physics.has_collision: false` lets them pass through blocks. `nearest_attackable_target` does not acquire players for these entities, so only `hurt_by_target` starts the chase. | Move flyer flight, targeting, and contact damage into the script: step the mob toward the nearest player with collision checks (never enters solid blocks), climb around walls, damage on contact with a cooldown. Remove JSON target/charge behaviors from flyers. | L |
| 2 | Hornet does not shoot; Antlion does not shoot | Script periodic tasks (`tickShooters`, `tickBossMinions`, `tickPlayers`) seem not to run or to abort early. Custom item components and `itemUse` work (Slime Staff spawns a slime), so the module loads. Likely one failing subscription or callback stops the shared interval. | Harden the script: one `system.runInterval` per subsystem, each callback wrapped in try/catch with a one-time Content Log warning, intervals registered before all event subscriptions, and a load message in Content Log (`[terraria_mobs] loaded`). Ranged shots no longer depend on JSON target acquisition because flyer targeting moves to the script. | M |
| 3 | Stinger Bow cannot fire Poison Darts and the projectile goes straight down | JSON `minecraft:shooter` + custom arrow ammo fires unreliably, and Poison Darts are not in the bow ammunition list. | Script-driven bow: remove `minecraft:shooter` from the item; on `itemReleaseUse` / `itemStopUse` the script fires the projectile with `EntityProjectileComponent.shoot` along the player's view and consumes one ammo item. Accepts Stinger Arrows and Poison Darts. | M |
| 4 | Antlion still moves, but it should not move | Antlion uses walk navigation and `random_stroll`. | Make Antlion stationary: remove movement/navigation/stroll components, keep gravity so it sits on the ground, keep script sand ball shots and add script contact damage when a player is adjacent. | S |
| 5 | Friendly slime does not attack; it should attack enemies and not the player | Target filter uses `all_of` with negative `is_family` filters; target selection fails or misbehaves. | Use a single `is_family monster` filter. Players and friendly slimes are not family `monster`, so only enemies are targeted. Faster jump delay. Verify it attacks Blue Slime, zombies, and other monsters. | S |
| 6 | Royal Gel makes King Slime passive, but King Slime must always be hostile | `royal_gel` tag filter was added to King Slime along with Blue and Green Slime. | Remove the Royal Gel filter from King Slime target and area attack. Keep it on Blue Slime and Green Slime only. | S |
| 7 | "You also need to make the corruption" (message cut off) | Custom biomes only generate in worlds created with the pack version active. Existing test worlds keep their biome map even in new chunks. Weight 1 may also make them rare. | Increase generation weight (corruption medium 2, crimson warm 2). Document clearly: create a NEW world after installing v1.3.0. If a new world still has no biome, fallback: override vanilla biomes (swamp to Corruption look, roofed forest to Crimson look) with our tags. | S/M |
| 8 | Crimera and Eater of Souls "attack automatically" | Likely confirmation that these two work (they acquire targets and attack on sight). | Keep automatic attack behavior with the new script flight. Confirm with user. | — |

---

## 2. Script flight design (Issue 1 + 2 + 4)

### Entity JSON for flyers (Demon Eye, Cave Bat, Eater of Souls, Crimera, Hornet, Servant of Cthulhu, Eye of Cthulhu)
- Keep: identifier, type_family, health, attack (for reference), collision_box, scale, nameable, loot (non-boss), experience_reward, despawn (non-boss), ambient_sound_interval, conditional_bandwidth_optimization, boss + variant + phase_two group (Eye of Cthulhu), fire_immune (Crimera).
- Physics: `{ "has_gravity": false, "has_collision": true }` so mobs float, collide with blocks, and never fall.
- Remove: `movement.basic`, `navigation.walk`, `jump.static`, `can_climb`, `behavior.float`, `behavior.hurt_by_target`, `behavior.nearest_attackable_target`, `behavior.charge_attack`.
- Client entities: remove the `lunge` conditional animation (`query.has_target` no longer triggers); keep idle animations (bob, wings, tail, abdomen, arm sway, pincers, tendrils).

### Antlion JSON
- Stationary: keep `physics: {}`, collision, health, attack, loot, scale, type_family, look behaviors.
- Remove: `movement`, `movement.basic`, `navigation.walk`, `jump.static`, `pushable` (optional), `behavior.nearest_attackable_target`, `behavior.melee_attack`, `behavior.random_stroll`, `behavior.hurt_by_target`, `follow_range`.
- Script: sand ball every 2-3.5 s at players 2-10 blocks away; contact damage 2 when a player is within 1.3 blocks (1 s cooldown).

### Script flight module (`behavior_pack/scripts/main.js`)
- Config per flyer type: aggro radius, move step per 2 ticks, attack reach, damage, attack cooldown (20 ticks), aim height.
  - Demon Eye: radius 20, step 0.34, reach 1.4, dmg 4.
  - Cave Bat: radius 16, step 0.36, reach 1.2, dmg 2.
  - Eater of Souls: radius 20, step 0.22, reach 1.5, dmg 4.
  - Crimera: radius 20, step 0.22, reach 1.5, dmg 4.
  - Hornet: radius 24, step 0.32, reach 1.5, dmg 4 (+ script stinger shots).
  - Servant of Cthulhu: radius 24, step 0.36, reach 1.1, dmg 2.
  - Eye of Cthulhu: radius 40, step 0.26, reach 2.2, dmg 5 (7 with variant 1).
- Every 2 ticks for each flyer:
  1. Find the nearest player within the aggro radius.
  2. If none: do nothing (idle hover animation).
  3. Aim at player location + aim height (1.0, EoC 1.4).
  4. Compute desired position = current + direction * step.
  5. Collision test for the body cells at the desired position (feet + 0.3 and head - 0.3): passable if the block is air, liquid, or undefined. If blocked, try: up only, x-only, z-only. If all blocked, stay.
  6. `entity.teleport(next, { checkForBlocks: true, facingLocation: aim })`.
  7. If distance <= reach: damage the player with `applyDamage(dmg, { cause: "entityAttack", damagingEntity: entity })` if the per-entity cooldown elapsed.
- All wrapped in try/catch per entity; errors logged once per subsystem.

### Script hardening (Issue 2)
- Register intervals right after helper definitions, before event subscriptions.
- Separate intervals: players/items (10 ticks), boss minions (20 ticks), shooters (10 ticks), flyers (2 ticks), dashes (2 ticks).
- Every callback body: `try { ... } catch (error) { warnOnce("name", error); }`.
- Startup log: `console.info("[terraria_mobs] script loaded v1.3.0")`.

---

## 3. Stinger Bow (Issue 3)

- `behavior_pack/items/stinger_bow.json` (format 1.26.30): icon, display name, max_stack_size 1, hand_equipped, durability 465, `use_animation: "bow"`, `use_modifiers: { use_duration: 72000, movement_modifier: 0.35 }`. Remove `minecraft:shooter`.
- Script `fireBow(player, itemStack, useDuration)`:
  - Guard: 5 ticks between shots.
  - Ammo choice (confirmed with user): Stinger Arrow first, else Poison Dart.
  - Charge = clamp(useDuration / 24, 0.3, 1.0).
  - Stinger Arrow: spawn `terraria:stinger_arrow_projectile` at eye + view * 0.8, shoot along view at speed `1.4 + 1.4 * charge`.
  - Poison Dart: spawn `terraria:poison_dart_projectile`, speed `1.1 + 1.2 * charge`.
  - Consume one ammo from the inventory (any slot). Play `random.bow`. If no ammo: action bar "Stinger Bow needs Stinger Arrows or Poison Darts".
- Events: `world.afterEvents.itemReleaseUse` and `itemStopUse` with `itemStack.typeId === stinger_bow`; `useDuration` from the event.

---

## 4. Friendly slime (Issue 5)

- `behavior_pack/entities/friendly_slime.json`:
  - `nearest_attackable_target` filters: single `{"test": "is_family", "subject": "other", "value": "monster"}`, max_dist 16, must_see true, reselect_targets true.
  - `movement.jump.jump_delay`: [0.2, 0.5].
- Family list stays `["friendly_slime", "slime", "mob"]` (no `monster`), so it is not a target of itself and it never targets players.

---

## 5. Royal Gel (Issue 6)

- `king_slime.json`: player target filter and `area_attack.entity_filter` back to plain `is_family player` (no `royal_gel` tag check).
- Blue Slime and Green Slime keep the `has_tag != royal_gel` filter.
- Docs and README updated: Royal Gel pacifies Blue Slime and Green Slime only. King Slime is always hostile.

---

## 6. Biomes (Issue 7)

- Increase generation weight: corruption `[["medium", 2]]`, crimson `[["warm", 2]]`.
- Confirm the JSON structure stays valid (validator passes).
- Test note for user: the world must be created AFTER installing the pack version with the biomes (v1.2.0+ / v1.3.0). Existing worlds keep their original biome map.
- If a fresh world still does not generate the biomes: fallback plan (v1.3.1): override `minecraft:swampland` (Corruption look: mycelium surface + `corruption` tag) and `minecraft:roofed_forest` (Crimson look: crimson nylium surface + `crimson` tag) using full vanilla biome copies.

---

## 7. Verification and release (v1.3.0)

- Update docs: demon-eye, cave-bat, eater-of-souls, crimera, hornet, antlion, eye-of-cthulhu, king-slime, README, CHANGELOG, PLAN-v1.1 progress note, this plan.
- `scripts/validate.py`: keep checks; add a static check that every script interval callback is wrapped? Not needed.
- `scripts/check_assets.py` (no texture changes expected unless the antlion model changes).
- Local release build simulation for `v1.3.0`; unzipped artifact validation.
- Commit, tag `v1.3.0`, push. CI builds release + dev artifact.
- Device test checklist: flyers stay out of blocks and chase on sight; Hornet/Antlion shoot; Stinger Bow fires arrows and darts; Antlion stays still; Friendly Slime attacks monsters only; King Slime ignores Royal Gel; biomes found in a NEW world.

---

## 8. Open questions

1. Biomes: did you run `/locate biome terraria:corruption` in a world created after installing v1.2.0?
2. "Crimera and Eater of Souls attack automatically": is that working as intended (they attack on sight), or is this a problem?
3. Stinger Bow ammo: Stinger Arrows first and Poison Darts as fallback, or the reverse, or sneak to switch?
