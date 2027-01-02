# v1.4 Fix Plan — third iOS device test feedback (v1.3.0)

Status: planned and implemented in v1.4.0 (2027-01-01). Input: user test of v1.3.0 on iOS.
Earlier plans: `PLAN-v1.1.md` (v1.1.0, v1.2.0) and `PLAN-v1.3.md` (v1.3.0).

---

## 1. Feedback → root cause → fix

| # | Feedback | Root cause | Fix | Size |
|---|---|---|---|---|
| 1 | Stinger Bow does not shoot | Script fires on `itemReleaseUse` / `itemStopUse`, but the custom bow item never enters a "using" state (no vanilla bow behavior), so these events never fire. | Switch the bow to the proven pattern used by Poison Dart and Slime Staff: custom item component `terraria:stinger_bow` (`onUse` on tap / right-click) plus the `itemUse` fallback with a guard. Fires along the player's view, Stinger Arrows first, Poison Darts fallback, one ammo consumed. | S |
| 2 | Slime Staff slime does not damage enemies | Friendly Slime has `minecraft:attack` but no `minecraft:area_attack` (vanilla slimes deal contact damage through `area_attack`), so its hits do 0 damage. | Add `minecraft:area_attack` (damage 3, filter family `monster`, not `friendly_slime`) and a script contact damage check: every 10 ticks, friendly slimes damage family `monster` entities within 1.6 blocks (3 damage, 1 s cooldown per target). | S |
| 3 | Antlion cannot move | v1.3.0 made Antlion stationary on the earlier request. New feedback asks for movement again. | Restore walk AI on Antlion (movement 0.25, walk navigation, random stroll, look behaviors). Script keeps sand ball shots and contact damage. | S |
| 4 | Eye of Cthulhu cannot go through blocks | v1.3.0 script flight uses block collision checks for every flyer, so the boss gets stuck behind walls. | Boss only: Eye of Cthulhu ignores block checks and flies straight through blocks toward the player (`ignoreBlocks: true` in the flyer config). Other flyers keep collision checks. | S |
| 5 | Eye of Cthulhu should disappear in the morning | No day/night logic for the boss. | Script check every 20 ticks: when `world.getTimeOfDay()` is in the morning window (0–1000, about 6:00–7:00 AM), Eye of Cthulhu and its Servants of Cthulhu despawn (sound + remove). | S |
| 6 | Antlion and Hornet cannot shoot projectiles | Script `dimension.spawnEntity(projectile)` silently fails for the custom projectile entities because they have `is_summonable: false` (same failure also broke the Stinger Bow). The try/catch hid the error. | Set `is_summonable: true` on all four custom projectile entities (`stinger_projectile`, `sand_ball_projectile`, `stinger_arrow_projectile`, `poison_dart_projectile`). Keep `is_spawnable: false` (no spawn eggs). Verify with `/summon terraria:stinger_projectile` and with Hornet / Antlion / Stinger Bow in-game. | S |

Note: item 6 is the likely shared cause for the failed projectiles from v1.1.0 to v1.3.0. The same
fix enables script-fired stinger shots, sand balls, Stinger Bow arrows, and Poison Darts.

---

## 2. Details

### Projectiles (`behavior_pack/entities/*_projectile.json`)
- `is_summonable: true`, `is_spawnable: false` for all four projectile entities.
- Script spawn + `EntityProjectileComponent.shoot(velocity)` stays the same.
- Errors from shooting remain logged once to the Content Log (`[terraria_mobs] ...`).

### Stinger Bow (`behavior_pack/items/stinger_bow.json`, `behavior_pack/scripts/main.js`)
- Item: icon, display name, max_stack_size 1, hand_equipped, durability 465, `minecraft:custom_components: ["terraria:stinger_bow"]`. Remove `use_animation` and `use_modifiers` (no hold state needed).
- Script: register `terraria:stinger_bow` in `system.beforeEvents.startup` (`onUse` -> `fireStingerBow(player)`); keep the `itemUse` fallback. Guard: 8 ticks between shots.
- Ammo: Stinger Arrow first (speed 2.5), Poison Dart fallback (speed 2.0). Consume one ammo from the inventory (not in creative). Action bar message when no ammo.
- Remove the bow logic from `itemReleaseUse` / `itemStopUse` (binoculars reset stays there).

### Friendly Slime (`friendly_slime.json`, `main.js`)
- JSON: add `minecraft:area_attack` damage 3, `damage_range` 0.35, `damage_cooldown` 0.5, filter `all_of` [is_family monster, is_family != friendly_slime].
- Script `tickFriendlySlimes` (10 ticks): for each friendly slime in each dimension, `getEntities({ location, maxDistance: 1.6, families: ["monster"] })`, skip `friendly_slime`, apply 3 damage (`entityAttack`, damagingEntity = slime) with a per-pair 20-tick cooldown.

### Antlion (`antlion.json`, `main.js`)
- JSON: restore `movement` 0.25, `movement.basic`, `navigation.walk` (avoid water, can walk), `jump.static`, `physics {}`, `behavior.float` (0), `behavior.random_stroll` (6), `behavior.look_at_player` (7), `behavior.random_look_around` (8).
- Script: sand ball shots every 2–3.5 s at 2–10 blocks, contact damage 2 within 1.4 blocks, face the player on shots.

### Eye of Cthulhu (`main.js`)
- Flyer config `ignoreBlocks: true`: movement candidate is the direct step only; teleport without block checks. Contact damage 5 (phase 1) / 7 (phase 2) stays.
- Morning despawn: `tickMorning` (20 ticks): `time = world.getTimeOfDay()`; if `0 <= time <= 1000`: for each dimension, remove `terraria:eye_of_cthulhu` and `terraria:servant_of_cthulhu` (play `mob.phantom.death` at the boss once per boss).

### Script hardening
- New subsystem interval `friendly_slimes` (10 ticks) and `morning` (20 ticks); both guarded like the others.
- Script version string `v1.4.0` in the load message: `[terraria_mobs] script loaded v1.4.0`.

---

## 3. Verification and release (v1.4.0)

- `tools/gen_all.py` + `scripts/check_assets.py` (no asset changes expected; check anyway).
- `scripts/validate.py` (script `node --check`, items, entities, projectiles, biomes).
- Build simulation `terraria-mobs-v1.4.0.mcaddon`, unzip and validate the packs independently.
- Docs updates: antlion, hornet, eye-of-cthulhu, king-slime, README, CHANGELOG, this plan.
- Manifest versions `[1, 4, 0]`; commit, tag `v1.4.0`, push; CI builds Dev + Release.

## 4. Device test notes for v1.4.0

- Content Log: `[terraria_mobs] script loaded v1.4.0`.
- `/summon terraria:stinger_projectile` now works (sanity check for projectiles).
- Stinger Bow: tap / right-click with the bow to fire. Carry Stinger Arrows or Poison Darts.
- Friendly Slime: spawn with Slime Staff, bring a zombie or hostile mob near it; it hops at it and deals 3 damage per hit.
- Antlion: walks and shoots sand balls.
- Eye of Cthulhu: flies through walls to reach you; at about 6:00–7:00 AM it despawns.
