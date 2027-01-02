# Terraria Mobs

A Minecraft Bedrock add-on that adds enemies from Terraria as custom mobs, with original models, textures, animations, sounds, spawn rules, drops, crafting recipes, bosses, armor, and scripted item mechanics.

Built for iOS (Bedrock Edition) and all other Bedrock platforms, Minecraft Bedrock 1.26+. Every push builds a `.mcaddon` artifact with GitHub Actions.

## Status

- **v1.0.0**: 8 mobs, 2 bosses, 1 minion, 2 projectiles, 17 items.
- **v1.1.0**: combat and gear pass from device test feedback:
  - Flyers use Vex-style flight (charge attack, no gravity) for reliable chase and contact damage.
  - Boss minions, Hornet/Antlion ranged attacks, and the Slime Staff friendly slime are driven by the script.
  - Depth Meter, Royal Gel, Binoculars, Shield of Cthulhu (guard + double-tap Jump dash) work.
  - New: Goggles, Sunglasses, Poison Darts, Stinger Bow + Stinger Arrows, Asphalt block, Demonite armor set + Demonite Sword.
- **v1.2.0**: 3D box models replace the flat cutout slabs for Eater of Souls, Crimera, Antlion, and Eye of Cthulhu; two new Overworld biomes: Corruption (`terraria:corruption`) for Eater of Souls and Crimson (`terraria:crimson`) for Crimera. See [docs/biomes.md](docs/biomes.md) and [PLAN-v1.1.md](PLAN-v1.1.md).
- **v1.3.0** (second test feedback): flyer flight, targeting, and contact damage moved to the script with block collision checks (no wall phasing, attacks on sight). Antlion is stationary and shoots. Stinger Bow fires Stinger Arrows first, Poison Darts as fallback (script-driven). Friendly Slime attacks monsters only. King Slime ignores Royal Gel. Script loops split and guarded per subsystem. See [PLAN-v1.3.md](PLAN-v1.3.md).
- **v1.4.0** (third test feedback): projectiles are summonable so Hornet, Antlion, and Stinger Bow shots spawn through the script. Stinger Bow fires on tap / right-click (custom component + itemUse). Friendly Slime deals 3 contact damage to monsters (script + `area_attack`). Antlion walks again and shoots. Eye of Cthulhu flies through blocks and despawns at dawn (time 0–1000) with its Servants. See [PLAN-v1.4.md](PLAN-v1.4.md).

See [PLAN.md](PLAN.md) for the v1.0 roadmap and [docs/art-style.md](docs/art-style.md) for the visual style.

## Mobs

| Mob | Type | Spawn (Minecraft) | Drops | Docs |
|-----|------|-------------------|-------|------|
| Blue Slime | Hopper | Overworld surface, any light; underground in the dark | Gel, Slimeball | [docs](docs/blue-slime.md) |
| Green Slime | Hopper | Overworld surface, any light | Gel, Slimeball | [docs](docs/green-slime.md) |
| Demon Eye | Flyer | Overworld surface, night | Lens, Black Lens | [docs](docs/demon-eye.md) |
| Cave Bat | Flyer | Underground, darkness | Depth Meter | [docs](docs/cave-bat.md) |
| Eater of Souls | Flyer | Corruption biome (`terraria:corruption`), surface and underground | Rotten Chunk | [docs](docs/eater-of-souls.md) |
| Crimera | Flyer | Crimson biome (`terraria:crimson`), surface and underground | Vertebra | [docs](docs/crimera.md) |
| Hornet | Flyer + shooter | Jungle, underground (and surface at night) | Stinger | [docs](docs/hornet.md) |
| Antlion | Walker + shooter | Desert, on sand (surface and underground) | Antlion Mandible | [docs](docs/antlion.md) |
| King Slime | Boss | Slime Crown, spawn egg, rare night spawn | Gel, Royal Gel, Slime Staff | [docs](docs/king-slime.md) |
| Eye of Cthulhu | Boss | Suspicious Looking Eye, spawn egg | Demonite Ore, Binoculars, Shield of Cthulhu | [docs](docs/eye-of-cthulhu.md) |

## Items and mechanics

| Item | Source / Recipe | Function |
|------|-----------------|----------|
| Gel (`terraria:gel`) | Blue Slime, Green Slime | 1 Gel + 1 Stick → 4 Torches; 4 Gel → 1 Slimeball |
| Lens (`terraria:lens`) | Demon Eye | 6 Lens → Suspicious Looking Eye; 2 Lens → Goggles |
| Black Lens (`terraria:black_lens`) | Demon Eye (1%) | 2 Black Lenses → Sunglasses |
| Depth Meter (`terraria:depth_meter`) | Cave Bat (1%) | Shows `Depth: N m` in the action bar while carried (relative to sea level 63) |
| Rotten Chunk (`terraria:rotten_chunk`) | Eater of Souls | 1 Rotten Chunk → 1 Leather |
| Vertebra (`terraria:vertebra`) | Crimera | 2 Vertebra → 1 Bone |
| Antlion Mandible (`terraria:antlion_mandible`) | Antlion | 2 Antlion Mandibles + 2 Sand → 2 Sandstone |
| Stinger (`terraria:stinger`) | Hornet | 1 Stinger + 1 Stick → 4 Stinger Arrows; 1 Stinger → 4 Poison Darts; 3 Sticks + 3 Stingers → Stinger Bow |
| Stinger Arrow (`terraria:stinger_arrow`) | Crafted | Ammo for the Stinger Bow (custom arrow projectile, 3 damage) |
| Stinger Bow (`terraria:stinger_bow`) | 3 Sticks + 3 Stingers | Tap / right-click to fire. Fires Stinger Arrows first, then Poison Darts (needs ammo in inventory, 8-tick cooldown) |
| Poison Dart (`terraria:poison_dart`) | 1 Stinger → 4 | Tap to throw; 2 damage + Poison 3 s |
| Suspicious Looking Eye (`terraria:suspicious_looking_eye`) | 6 Lens | Use to summon Eye of Cthulhu |
| Slime Crown (`terraria:slime_crown`) | 5 Gel + 1 Gold Ingot | Use to summon King Slime |
| Royal Gel (`terraria:royal_gel`) | King Slime (25%) | While carried, Blue Slime and Green Slime ignore you. King Slime is always hostile |
| Slime Staff (`terraria:slime_staff`) | King Slime (10%) | Use to summon a friendly Blue Slime (max 4, invulnerable, attacks monsters) |
| Binoculars (`terraria:binoculars`) | Eye of Cthulhu (15%) | Hold use to zoom in (FOV 30) with Night Vision; release to reset (needs cheats for the camera command) |
| Shield of Cthulhu (`terraria:shield_of_cthulhu`) | Eye of Cthulhu (15%) | Hold + sneak to guard (Resistance III); double-tap Jump while holding to dash (4 damage + knockback, 1.5 s cooldown) |
| Demonite Ore (`terraria:demonite_ore`) | Eye of Cthulhu | 3 Demonite Ore → 1 Demonite Bar |
| Demonite Bar (`terraria:demonite_bar`) | Crafted | Crafts Demonite armor and sword; repairs them |
| Demonite Helmet / Chestplate / Leggings / Boots | 5 / 8 / 7 / 4 Demonite Bars | Armor: protection 3 / 8 / 6 / 3 |
| Demonite Sword (`terraria:demonite_sword`) | 2 Demonite Bars + 1 Stick | 7 attack damage, 600 durability |
| Goggles (`terraria:goggles`) | 2 Lens | Vanity helmet (protection 1) |
| Sunglasses (`terraria:sunglasses`) | 2 Black Lenses | Vanity helmet (protection 1) |
| Asphalt (`terraria:asphalt`) | 1 Stone + 1 Gel | Block; standing on it gives Speed II |

## Installation (iOS)

1. Open the [Actions](https://github.com/yzen/minecraft-terraria/actions) tab and select the latest **Dev Build** run.
2. Download the `terraria-mobs-dev` artifact.
3. Open the downloaded zip in the Files app and unzip it.
4. Tap `terraria-mobs-dev.mcaddon` and open it with Minecraft.
5. In your world settings, activate both **Terraria Mobs** packs (behavior and resource). Enable **cheats** for the Binoculars zoom and test commands.

Tagged releases attach `terraria-mobs-vX.Y.Z.mcaddon` to [Releases](https://github.com/yzen/minecraft-terraria/releases).

## Development

Every push runs `.github/workflows/dev-build.yml`:

1. `python3 scripts/check_assets.py` runs every generator and fails if a committed output is stale.
2. `python3 scripts/validate.py` runs the full pack verification.
3. Manifest versions are set to `[1, 0, commit count]` (for example `[1, 0, 12]`); release tags keep the version from the repo.
4. Packs are zipped into `terraria-mobs-bp.mcpack` and `terraria-mobs-rp.mcpack`, then bundled into `terraria-mobs-dev.mcaddon`.
5. The artifact is uploaded with 7-day retention.

Tags like `v1.1.0` run `.github/workflows/release.yml` and create a GitHub Release.

Local commands:

```
python3 tools/gen_all.py          # regenerate every asset
python3 scripts/check_assets.py   # verify generated assets are current
python3 scripts/validate.py       # full pack verification
```

## Layout

| Path | Contents |
|------|----------|
| `behavior_pack/` | Entities, spawn rules, loot tables, items, recipes, blocks, scripts/main.js |
| `resource_pack/` | Client entities, models, textures, animations, attachables, sounds, lang |
| `scripts/` | Asset freshness check and full validation (CI and local) |
| `tools/` | Python asset generators (stdlib only), item and mob sprite data |
| `docs/` | Art style guide and one doc per mob |
| `PLAN.md`, `PLAN-v1.1.md` | Roadmaps, roster, stat mapping, fix plan |

## Notes and limits

- The script uses stable `@minecraft/server` 2.0.0 and the packs require Bedrock 1.26+.
- Custom shields and custom arrow ammo are limited in Bedrock: guard, dash and the Stinger Bow are script and JSON workarounds.
- Binoculars zoom uses the `/camera @s fov_set` command and needs cheats. Without cheats the item still gives Night Vision while held.
- Vanilla slimes ignore Royal Gel. Only Blue Slime and Green Slime respect it; King Slime stays hostile.
- The Corruption and Crimson biomes are custom Overworld biomes (weight 2). They generate only in worlds created AFTER installing the pack version with biomes (v1.2.0+). Existing worlds keep their biome map. Use `/locate biome terraria:corruption` or `/locate biome terraria:crimson` in a fresh world.
- Flyers never pass through blocks, except Eye of Cthulhu: the boss flies straight through blocks to reach you, and despawns at dawn (time 0–1000). Antlion walks and shoots.
- Custom projectiles (`terraria:stinger_projectile`, `sand_ball_projectile`, `stinger_arrow_projectile`, `poison_dart_projectile`) are now summonable so the script can spawn them. `/summon terraria:stinger_projectile` is a quick sanity check.
- The script writes `[terraria_mobs] script loaded v1.4.0` to the Content Log on world load. Check it to confirm the script is active.

## License

MIT
