# Terraria Mobs

A Minecraft Bedrock add-on that adds enemies from Terraria as custom mobs, with original models, textures, animations, sounds, spawn rules, drops, and crafting recipes.

Built for iOS (Bedrock Edition) and all other Bedrock platforms. Every push builds a `.mcaddon` artifact with GitHub Actions.

## Status

- **M0** (scaffold and CI): complete.
- **M1** (slime family): complete. Blue Slime, Green Slime, Gel, and both Gel recipes.
- **M2** (night and dark-biome flyers): complete. Demon Eye, Cave Bat, Eater of Souls, Crimera, and their drops.
- **M3** (desert and jungle enemies): complete. Hornet, Antlion, both projectiles, Stinger Arrows, and Antlion Mandible recipes.
- **M4** (bosses): complete. King Slime, Eye of Cthulhu (two phases), Servant of Cthulhu, summon items, and the boss script.
- **M5** (release): complete. **v1.0.0**: 8 regular mobs, 2 bosses, 1 minion, 2 projectiles, 17 items, 9 recipes.

See [PLAN.md](PLAN.md) for the full roadmap and [docs/art-style.md](docs/art-style.md) for the visual style.

## Mobs (v1.0)

| Mob | Status | Type | Spawn (Minecraft) | Drops |
|-----|--------|------|-------------------|-------|
| [Blue Slime](docs/blue-slime.md) | Done | Hopper | Overworld surface, any light; underground in the dark | Gel, Slimeball |
| [Green Slime](docs/green-slime.md) | Done | Hopper | Overworld surface, any light | Gel, Slimeball |
| [Demon Eye](docs/demon-eye.md) | Done | Flyer | Overworld surface, night | Lens, Black Lens |
| [Cave Bat](docs/cave-bat.md) | Done | Flyer | Underground, darkness | Depth Meter |
| [Eater of Souls](docs/eater-of-souls.md) | Done | Flyer | Swamp and dark forest, darkness | Rotten Chunk |
| [Crimera](docs/crimera.md) | Done | Flyer | Nether crimson forest, crimson nylium | Vertebra |
| [Antlion](docs/antlion.md) | Done | Shooter | Desert, on sand (surface and underground) | Antlion Mandible |
| [Hornet](docs/hornet.md) | Done | Flyer and shooter | Jungle, underground (and surface at night) | Stinger |
| [King Slime](docs/king-slime.md) | Done | Boss | Slime Crown, spawn egg, rare night spawn | Gel, Royal Gel, Slime Staff |
| [Eye of Cthulhu](docs/eye-of-cthulhu.md) | Done | Boss | Suspicious Looking Eye, spawn egg | Demonite Ore, Binoculars, Shield of Cthulhu |

## Items

| Item | Source | Use |
|------|--------|-----|
| Gel (`terraria:gel`) | Blue Slime, Green Slime | 1 Gel + 1 Stick → 4 Torches; 4 Gel → 1 Slimeball |
| Lens (`terraria:lens`) | Demon Eye | 6 Lens → 1 Suspicious Looking Eye |
| Black Lens (`terraria:black_lens`) | Demon Eye | Rare collectible; boss recipe in M4 |
| Depth Meter (`terraria:depth_meter`) | Cave Bat | Collectible; accessory use is backlog |
| Rotten Chunk (`terraria:rotten_chunk`) | Eater of Souls | 1 Rotten Chunk → 1 Leather |
| Vertebra (`terraria:vertebra`) | Crimera | 2 Vertebra → 1 Bone |
| Suspicious Looking Eye (`terraria:suspicious_looking_eye`) | Crafted | Eye of Cthulhu summon item in M4 |
| Stinger (`terraria:stinger`) | Hornet | 1 Stinger + 1 Stick → 4 Stinger Arrows |
| Stinger Arrow (`terraria:stinger_arrow`) | Crafted | Custom arrow item |
| Antlion Mandible (`terraria:antlion_mandible`) | Antlion | 2 Antlion Mandibles + 2 Sand → 2 Sandstone |
| Slime Crown (`terraria:slime_crown`) | Crafted (5 Gel + 1 Gold Ingot) | Use to summon King Slime |
| Royal Gel (`terraria:royal_gel`) | King Slime | Collectible trophy |
| Slime Staff (`terraria:slime_staff`) | King Slime | Collectible trophy |
| Demonite Ore (`terraria:demonite_ore`) | Eye of Cthulhu | 3 Demonite Ore → 1 Demonite Bar |
| Demonite Bar (`terraria:demonite_bar`) | Crafted | Crafting material for future gear |
| Binoculars (`terraria:binoculars`) | Eye of Cthulhu | Collectible trophy |
| Shield of Cthulhu (`terraria:shield_of_cthulhu`) | Eye of Cthulhu | Collectible trophy |

## Installation (iOS)

1. Open the [Actions](../../actions) tab and select the latest **Dev Build** run for your branch.
2. Download the `terraria-mobs-dev` artifact.
3. Open the downloaded zip in the Files app and unzip it.
4. Tap `terraria-mobs-dev.mcaddon` and open it with Minecraft.
5. In your world settings, activate both **Terraria Mobs** packs (behavior and resource).

Tagged releases attach `terraria-mobs-vX.Y.Z.mcaddon` to [Releases](../../releases).

## Development

Every push to any branch runs `.github/workflows/dev-build.yml`:

1. `python3 scripts/check_assets.py` runs every generator and fails if a committed output is stale (JSON byte-for-byte, PNG by decoded pixels).
2. `python3 scripts/validate.py` runs the full pack verification (see below).
3. Manifest versions are set to `[1, 0, commit count]` for the artifact.
4. The packs are zipped into `terraria-mobs-bp.mcpack` and `terraria-mobs-rp.mcpack`, then bundled into `terraria-mobs-dev.mcaddon`.
5. The `.mcaddon` is uploaded as an artifact with 7-day retention.

Tags like `v1.0.0` run `.github/workflows/release.yml` and create a GitHub Release.

Local commands:

```
python3 tools/gen_all.py          # regenerate every asset (pack icons, mobs, items)
python3 scripts/check_assets.py   # verify generated assets are current (CI step)
python3 scripts/validate.py       # full pack verification
```

The validator checks JSON syntax, manifests and UUID links, geometry UV bounds and overlaps,
bone links, animation bones and scale arrays, client/behavior entity links, texture sizes,
opaque-material alpha, item icons, spawn rules, loot tables, recipes, sounds, lang entries,
and JavaScript syntax.

The boss script (`behavior_pack/scripts/main.js`, stable `@minecraft/server` 1.11.0, no
experimental toggles) handles two things only: boss summon items (`terraria:suspicious_looking_eye`
and `terraria:slime_crown`) and the Eye of Cthulhu phase 2 trigger at 50% HP.

## Layout

| Path | Contents |
|------|----------|
| `behavior_pack/` | Entities, spawn rules, loot tables, items, recipes |
| `resource_pack/` | Client entities, models, textures, animations, sounds, lang |
| `scripts/validate.py` | Full pack verification (CI and local) |
| `scripts/check_assets.py` | Regenerates assets and checks the committed outputs are current |
| `tools/` | Python asset generators (stdlib only) and sprite data |
| `docs/` | Art style guide and one doc per mob |
| `PLAN.md` | Roadmap, mob roster, stat mapping, risks |

## License

MIT
