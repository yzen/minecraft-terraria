# Corruption and Crimson Biomes

v1.2.0 adds two custom Overworld biomes for the Corruption and Crimson enemies.

| Biome | Identifier | Surface | Climate category | Mobs |
|-------|------------|---------|------------------|------|
| Corruption | `terraria:corruption` | Mycelium over dirt (purple ground) | `medium`, weight 1 | Eater of Souls |
| Crimson | `terraria:crimson` | Crimson nylium over dirt (red ground) | `warm`, weight 1 | Crimera |

## Files

- `behavior_pack/biomes/corruption.biome.json`
- `behavior_pack/biomes/crimson.biome.json`
- `behavior_pack/spawn_rules/eater_of_souls.json` (biome tag `corruption`)
- `behavior_pack/spawn_rules/crimera.json` (biome tag `crimson`)

Both biomes use format_version 1.26.0: lowlands terrain, stone foundation, water sea, and tags
`overworld`, `monster`, `<biome>`, and `no_legacy_worldgen`. They join world generation through
`minecraft:overworld_generation_rules.generate_for_climates`.

## Test notes

- New biomes only generate in **new worlds** or in **newly generated chunks**. Explored areas in an
  existing test world keep the old terrain. Make a new test world to check them.
- Find them with `/locate biome terraria:corruption` or `/locate biome terraria:crimson`.
- For a fast spawn test without waiting for generation: use the spawn eggs, or build mycelium /
  crimson nylium patches in a new world chunk.
- Spawn rules: Eater of Souls (surface light 0-7 weight 20, underground light 0-7 weight 15);
  Crimera (surface light 0-7 weight 20 on crimson nylium, underground light 0-7 weight 10).
- If a biome is too rare or too common, change the weight in `generate_for_climates` (currently 1).
- Sky, fog, and water colors are default in v1.2.0. The pack does not ship a client
  `biomes_client.json`, because a resource pack file at that path can replace vanilla biome
  client settings.
