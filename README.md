# Terraria Mobs

A Minecraft Bedrock add-on that adds enemies from Terraria as custom mobs, with original models, textures, animations, sounds, spawn rules, drops, and crafting recipes.

Built for iOS (Bedrock Edition) and all other Bedrock platforms. Every push builds a `.mcaddon` artifact with GitHub Actions.

## Status

Milestone **M0** (scaffold and CI) is complete. The mobs, items, and recipes arrive in milestones. See [PLAN.md](PLAN.md) for the full roadmap.

## Planned v1.0 Mobs

| Mob | Type | Spawn (Minecraft) | Drops |
|-----|------|-------------------|-------|
| Blue Slime | Hopper | Overworld surface, any light | Gel |
| Green Slime | Hopper | Overworld surface, any light | Gel |
| Demon Eye | Flyer | Overworld surface, night | Lens, Black Lens |
| Cave Bat | Flyer | Underground, darkness | Depth Meter |
| Antlion | Shooter | Desert, on sand | Antlion Mandible |
| Hornet | Flyer and shooter | Jungle, underground | Stinger |
| Eater of Souls | Flyer | Swamp and dark forest, darkness | Rotten Chunk |
| Crimera | Flyer | Nether crimson forest | Vertebra |

## Installation (iOS)

1. Open the [Actions](../../actions) tab and select the latest **Dev Build** run.
2. Download the `terraria-mobs-dev` artifact.
3. Open the downloaded zip in the Files app and unzip it.
4. Tap `terraria-mobs-dev.mcaddon` and open it with Minecraft.
5. In your world settings, activate both **Terraria Mobs** packs (behavior and resource).

Tagged releases attach `terraria-mobs-vX.Y.Z.mcaddon` to [Releases](../../releases).

## Development

Every push to any branch runs `.github/workflows/dev-build.yml`:

1. `python3 scripts/validate.py` checks JSON, manifest UUID links, textures, icons, and lang entries.
2. Manifest versions are set to `[1, 0, commit count]` for the artifact.
3. The packs are zipped into `terraria-mobs-bp.mcpack` and `terraria-mobs-rp.mcpack`, then bundled into `terraria-mobs-dev.mcaddon`.
4. The `.mcaddon` is uploaded as an artifact with 7-day retention.

Tags like `v1.0.0` run `.github/workflows/release.yml` and create a GitHub Release.

Local validation:

```
python3 scripts/validate.py
```

Pack icons are generated with:

```
python3 tools/gen_pack_icon.py
```

## Layout

| Path | Contents |
|------|----------|
| `behavior_pack/` | Entities, spawn rules, loot tables, items, recipes |
| `resource_pack/` | Client entities, models, textures, animations, sounds, lang |
| `scripts/validate.py` | Pack validation (CI and local) |
| `tools/` | Python asset generators (stdlib only) |
| `docs/` | One doc per mob (arrives with M1) |
| `PLAN.md` | Roadmap, mob roster, stat mapping, risks |

## License

MIT
