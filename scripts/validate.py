#!/usr/bin/env python3
"""Validate the Terraria Mobs Bedrock packs.

Runs locally and in CI before packaging. Exits with code 1 on any error.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BP = ROOT / "behavior_pack"
RP = ROOT / "resource_pack"
NS = "terraria"

UUID_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)

errors: list[str] = []
_json_cache: dict[Path, object] = {}


def err(message: str) -> None:
    errors.append(message)


def rel(path: Path) -> str:
    return str(path.relative_to(ROOT))


def load_json(path: Path):
    """Parse a JSON file once. Record an error and return None on failure."""
    if path in _json_cache:
        return _json_cache[path]
    data = None
    try:
        with path.open(encoding="utf-8") as handle:
            data = json.load(handle)
    except FileNotFoundError:
        err(f"{rel(path)}: missing file")
    except json.JSONDecodeError as exc:
        err(f"{rel(path)}: invalid JSON: {exc}")
    _json_cache[path] = data
    return data


def dict_of(value) -> dict:
    return value if isinstance(value, dict) else {}


def list_of(value) -> list:
    return value if isinstance(value, list) else []


def texture_exists(texture_ref) -> bool:
    if not isinstance(texture_ref, str) or not texture_ref:
        return False
    if texture_ref.endswith(".png"):
        return (RP / texture_ref).is_file()
    return (RP / f"{texture_ref}.png").is_file()


def check_all_json() -> None:
    count = 0
    for base in (BP, RP):
        if not base.is_dir():
            err(f"{rel(base)}: missing directory")
            continue
        for path in sorted(base.rglob("*.json")):
            load_json(path)
            count += 1
    print(f"Parsed {count} JSON files")


def check_manifests() -> None:
    bp = dict_of(load_json(BP / "manifest.json"))
    rp = dict_of(load_json(RP / "manifest.json"))
    pack_uuids: dict[str, str] = {}
    module_uuids: list[str] = []

    for label, manifest in (("behavior_pack", bp), ("resource_pack", rp)):
        header = dict_of(manifest.get("header"))
        if manifest.get("format_version") != 2:
            err(f"{label}/manifest.json: format_version must be 2")
        for field in ("name", "description", "uuid", "version", "min_engine_version"):
            if field not in header:
                err(f"{label}/manifest.json: header.{field} is missing")
        header_uuid = header.get("uuid")
        if not isinstance(header_uuid, str) or not UUID_RE.match(header_uuid):
            err(f"{label}/manifest.json: header.uuid is not a valid UUID: {header_uuid!r}")
        pack_uuids[label] = str(header_uuid or "").upper()

        modules = list_of(manifest.get("modules"))
        if len(modules) != 1:
            err(f"{label}/manifest.json: must have exactly one module")
        expected_type = "data" if label == "behavior_pack" else "resources"
        for module in modules:
            module = dict_of(module)
            module_uuid = module.get("uuid")
            if not isinstance(module_uuid, str) or not UUID_RE.match(module_uuid):
                err(f"{label}/manifest.json: module uuid is not a valid UUID: {module_uuid!r}")
            else:
                module_uuids.append(module_uuid.upper())
            if module.get("type") != expected_type:
                err(f"{label}/manifest.json: module type must be {expected_type!r}")

        if not (ROOT / label / "pack_icon.png").is_file():
            err(f"{label}/pack_icon.png: missing")

    all_uuids = [pack_uuids["behavior_pack"], pack_uuids["resource_pack"], *module_uuids]
    if len(set(all_uuids)) != len(all_uuids):
        err("manifest UUIDs must be 4 unique values")

    bp_deps = [str(dict_of(dep).get("uuid", "")).upper() for dep in list_of(bp.get("dependencies"))]
    rp_deps = [str(dict_of(dep).get("uuid", "")).upper() for dep in list_of(rp.get("dependencies"))]
    if pack_uuids["resource_pack"] not in bp_deps:
        err("behavior_pack/manifest.json: dependencies must reference the resource pack header UUID")
    if pack_uuids["behavior_pack"] not in rp_deps:
        err("resource_pack/manifest.json: dependencies must reference the behavior pack header UUID")


def load_lang() -> dict[str, str]:
    langs = load_json(RP / "texts" / "languages.json")
    if not isinstance(langs, list) or "en_US" not in langs:
        err("resource_pack/texts/languages.json: must include 'en_US'")
    path = RP / "texts" / "en_US.lang"
    entries: dict[str, str] = {}
    if not path.is_file():
        err("resource_pack/texts/en_US.lang: missing file")
        return entries
    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            err(f"resource_pack/texts/en_US.lang:{lineno}: missing '=' in {raw!r}")
            continue
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip()
        if key in entries:
            err(f"resource_pack/texts/en_US.lang:{lineno}: duplicate key {key!r}")
        if not value:
            err(f"resource_pack/texts/en_US.lang:{lineno}: empty value for {key!r}")
        entries[key] = value
    return entries


def client_entity_descriptions() -> dict[str, dict]:
    result: dict[str, dict] = {}
    folder = RP / "entity"
    if not folder.is_dir():
        return result
    for path in sorted(folder.glob("*.json")):
        data = dict_of(load_json(path))
        desc = dict_of(dict_of(data.get("minecraft:client_entity")).get("description"))
        ident = desc.get("identifier")
        if ident:
            result[ident] = desc
    return result


def geometry_ids() -> set[str]:
    ids: set[str] = set()
    folder = RP / "models"
    if not folder.is_dir():
        return ids
    for path in sorted(folder.rglob("*.geo.json")):
        data = dict_of(load_json(path))
        for geo in list_of(data.get("minecraft:geometry")):
            ident = dict_of(dict_of(geo).get("description")).get("identifier")
            if ident:
                ids.add(ident)
    return ids


def top_level_keys(folder: Path, key: str) -> set[str]:
    ids: set[str] = set()
    if not folder.is_dir():
        return ids
    for path in sorted(folder.glob("*.json")):
        data = dict_of(load_json(path))
        ids.update(dict_of(data.get(key)).keys())
    return ids


def check_entities(lang: dict[str, str]) -> None:
    folder = BP / "entities"
    clients = client_entity_descriptions()
    geometries = geometry_ids()
    controllers = top_level_keys(RP / "render_controllers", "render_controllers")
    animations = top_level_keys(RP / "animations", "animations")
    animation_controllers = top_level_keys(RP / "animation_controllers", "animation_controllers")
    count = 0

    if not folder.is_dir():
        print("Checked 0 behavior entities")
        return

    for path in sorted(folder.glob("*.json")):
        data = dict_of(load_json(path))
        if data.get("format_version") is None:
            err(f"{rel(path)}: format_version is missing")
        entity = dict_of(data.get("minecraft:entity"))
        desc = dict_of(entity.get("description"))
        ident = desc.get("identifier")
        if not ident:
            err(f"{rel(path)}: minecraft:entity.description.identifier is missing")
            continue
        count += 1
        client = clients.get(ident)
        if client is None:
            err(f"{rel(path)}: no client entity for {ident}")
        else:
            for texture_ref in dict_of(client.get("textures")).values():
                if not texture_exists(texture_ref):
                    err(f"client entity {ident}: texture not found: {texture_ref!r}")
            for geo_ref in dict_of(client.get("geometry")).values():
                if geo_ref not in geometries:
                    err(f"client entity {ident}: geometry not found: {geo_ref!r}")
            for controller_ref in list_of(client.get("render_controllers")):
                if isinstance(controller_ref, str) and controller_ref not in controllers:
                    err(f"client entity {ident}: render controller not found: {controller_ref!r}")
            for anim_ref in dict_of(client.get("animations")).values():
                if not isinstance(anim_ref, str):
                    continue
                if anim_ref.startswith("controller.animation."):
                    if anim_ref not in animation_controllers:
                        err(f"client entity {ident}: animation controller not found: {anim_ref!r}")
                elif anim_ref.startswith("animation."):
                    if anim_ref not in animations:
                        err(f"client entity {ident}: animation not found: {anim_ref!r}")
        if f"entity.{ident}.name" not in lang:
            err(f"missing lang entry: entity.{ident}.name")
        if desc.get("is_spawnable") and f"item.spawn_egg.entity.{ident}.name" not in lang:
            err(f"missing lang entry: item.spawn_egg.entity.{ident}.name")
    print(f"Checked {count} behavior entities ({len(clients)} client entities)")


def check_items(lang: dict[str, str]) -> None:
    folder = BP / "items"
    atlas_path = RP / "textures" / "item_texture.json"
    atlas = dict_of(dict_of(load_json(atlas_path)).get("texture_data"))
    count = 0

    if not folder.is_dir():
        print("Checked 0 items")
        return

    for path in sorted(folder.glob("*.json")):
        data = dict_of(load_json(path))
        if data.get("format_version") is None:
            err(f"{rel(path)}: format_version is missing")
        item = dict_of(data.get("minecraft:item"))
        desc = dict_of(item.get("description"))
        comps = dict_of(item.get("components"))
        ident = desc.get("identifier")
        if not ident:
            err(f"{rel(path)}: minecraft:item.description.identifier is missing")
            continue
        count += 1
        if f"item.{ident}.name" not in lang:
            err(f"missing lang entry: item.{ident}.name")

        icon = comps.get("minecraft:icon")
        icon_key = None
        if isinstance(icon, str):
            icon_key = icon
        elif isinstance(icon, dict):
            textures = icon.get("textures")
            if isinstance(textures, dict):
                icon_key = textures.get("default")
            if not icon_key:
                icon_key = icon.get("texture")
        if not icon_key:
            err(f"{rel(path)}: minecraft:icon is missing or not supported: {icon!r}")
            continue
        entry = dict_of(atlas.get(icon_key))
        texture_ref = entry.get("textures")
        if not isinstance(texture_ref, str):
            err(f"{rel(path)}: icon {icon_key!r} is not registered in resource_pack/textures/item_texture.json")
            continue
        if not texture_exists(texture_ref):
            err(f"{rel(path)}: item texture not found: {texture_ref!r}")
    print(f"Checked {count} items")


def entity_ids() -> set[str]:
    ids: set[str] = set()
    folder = BP / "entities"
    if not folder.is_dir():
        return ids
    for path in sorted(folder.glob("*.json")):
        data = dict_of(load_json(path))
        entity = dict_of(data.get("minecraft:entity"))
        ident = dict_of(entity.get("description")).get("identifier")
        if ident:
            ids.add(ident)
    return ids


def custom_item_ids() -> set[str]:
    ids: set[str] = set()
    folder = BP / "items"
    if not folder.is_dir():
        return ids
    for path in sorted(folder.glob("*.json")):
        data = dict_of(load_json(path))
        item = dict_of(data.get("minecraft:item"))
        ident = dict_of(item.get("description")).get("identifier")
        if ident:
            ids.add(ident)
    return ids


def check_references() -> None:
    entities = entity_ids()
    items = custom_item_ids()

    # Spawn rules must point at a known entity.
    folder = BP / "spawn_rules"
    if folder.is_dir():
        for path in sorted(folder.glob("*.json")):
            data = dict_of(load_json(path))
            desc = dict_of(dict_of(data.get("minecraft:spawn_rules")).get("description"))
            ident = desc.get("identifier")
            if not ident:
                err(f"{rel(path)}: description.identifier is missing")
            elif ident not in entities:
                err(f"{rel(path)}: spawn rule for unknown entity {ident}")

    # Entity loot tables must exist, and custom drops must be defined items.
    folder = BP / "entities"
    if folder.is_dir():
        for path in sorted(folder.glob("*.json")):
            data = dict_of(load_json(path))
            entity = dict_of(data.get("minecraft:entity"))
            comps = dict_of(entity.get("components"))
            loot = dict_of(comps.get("minecraft:loot")).get("table")
            if not loot:
                continue
            if not (BP / loot).is_file():
                err(f"{rel(path)}: loot table not found: {loot}")
                continue
            table = dict_of(load_json(BP / loot))
            for pool in list_of(table.get("pools")):
                for entry in list_of(dict_of(pool).get("entries")):
                    name = dict_of(entry).get("name")
                    if isinstance(name, str) and name.startswith(f"{NS}:") and name not in items:
                        err(f"{loot}: unknown custom item {name}")

    # Recipes must only use defined custom items.
    folder = BP / "recipes"
    if folder.is_dir():
        for path in sorted(folder.glob("*.json")):
            data = dict_of(load_json(path))
            body = None
            for key in (
                "minecraft:recipe_shapeless",
                "minecraft:recipe_shaped",
                "minecraft:recipe_furnace",
            ):
                if key in data:
                    body = dict_of(data.get(key))
                    break
            if body is None:
                err(f"{rel(path)}: no supported recipe type")
                continue
            if not dict_of(body.get("description")).get("identifier"):
                err(f"{rel(path)}: description.identifier is missing")
            refs = []
            result = body.get("result")
            if isinstance(result, dict):
                refs.append(result.get("item"))
            elif isinstance(result, list):
                refs.extend(dict_of(r).get("item") for r in result)
            for ing in list_of(body.get("ingredients")):
                refs.append(dict_of(ing).get("item"))
            for val in dict_of(body.get("key")).values():
                if isinstance(val, dict):
                    refs.append(val.get("item"))
            for output in list_of(body.get("output")):
                refs.append(dict_of(output).get("item"))
            for ref in refs:
                if isinstance(ref, str) and ref.startswith(f"{NS}:") and ref not in items:
                    err(f"{rel(path)}: unknown custom item {ref}")

    # Sounds and client entities must point at known entities.
    sounds = dict_of(load_json(RP / "sounds.json"))
    sound_entities = dict_of(dict_of(sounds.get("entity_sounds")).get("entities"))
    for ident in sound_entities:
        if ident not in entities:
            err(f"resource_pack/sounds.json: sound entry for unknown entity {ident}")
    for ident in sorted(client_entity_descriptions()):
        if ident not in entities:
            err(f"client entity {ident} has no behavior entity")

    print(f"Checked references for {len(entities)} entities ({len(items)} custom items)")


def main() -> int:
    check_all_json()
    check_manifests()
    lang = load_lang()
    check_entities(lang)
    check_items(lang)
    check_references()

    if errors:
        print(f"\nFAILED: {len(errors)} error(s)")
        for message in errors:
            print(f"  - {message}")
        return 1
    print("\nOK: pack validation passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
