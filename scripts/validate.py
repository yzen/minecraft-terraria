#!/usr/bin/env python3
"""Full verification of the Terraria Mobs Bedrock packs.

Checks JSON, manifests, UUID links, entity/client/geometry/animation wiring,
UV bounds and overlaps, texture dimensions, opaque-material alpha, item icons,
spawn rules, loot tables, recipes, sounds, lang entries, and script syntax.

Runs locally and in CI before packaging. Exits with code 1 on any error.
"""

from __future__ import annotations

import json
import re
import shutil
import struct
import subprocess
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BP = ROOT / "behavior_pack"
RP = ROOT / "resource_pack"
NS = "terraria"

UUID_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)

# Vanilla Bedrock entity materials approved for this pack.
ALLOWED_MATERIALS = {
    "entity",
    "entity_alphatest",
    "entity_alphablend",
    "entity_nocull",
    "entity_emissive",
    "entity_emissive_alpha",
}
OPAQUE_MATERIALS = {"entity"}

errors: list[str] = []
_json_cache: dict[Path, object] = {}
_png_cache: dict[Path, tuple[int, int, list[tuple[int, int, int, int]] | None]] = {}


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


def read_png(path: Path) -> tuple[int, int, list[tuple[int, int, int, int]] | None]:
    """Return (width, height, rgba pixels) for 8-bit RGB/RGBA non-interlaced PNGs."""
    if path in _png_cache:
        return _png_cache[path]
    result: tuple[int, int, list[tuple[int, int, int, int]] | None] = (0, 0, None)
    try:
        data = path.read_bytes()
        if data[:8] != b"\x89PNG\r\n\x1a\n":
            raise ValueError("not a PNG file")
        pos = 8
        idat = bytearray()
        width = height = bit_depth = color_type = interlace = 0
        while pos < len(data):
            length = struct.unpack(">I", data[pos:pos + 4])[0]
            tag = data[pos + 4:pos + 8]
            chunk = data[pos + 8:pos + 8 + length]
            pos += 12 + length
            if tag == b"IHDR":
                width, height, bit_depth, color_type, _, _, interlace = struct.unpack(">IIBBBBB", chunk)
            elif tag == b"IDAT":
                idat.extend(chunk)
            elif tag == b"IEND":
                break
        if bit_depth != 8 or color_type not in (2, 6) or interlace != 0:
            result = (width, height, None)
        else:
            channels = 4 if color_type == 6 else 3
            stride = width * channels
            raw = zlib.decompress(bytes(idat))
            pixels: list[tuple[int, int, int, int]] = []
            prev = bytearray(stride)
            offset = 0
            for _ in range(height):
                ftype = raw[offset]
                offset += 1
                line = bytearray(raw[offset:offset + stride])
                offset += stride
                if ftype == 1:
                    for i in range(channels, stride):
                        line[i] = (line[i] + line[i - channels]) & 255
                elif ftype == 2:
                    for i in range(stride):
                        line[i] = (line[i] + prev[i]) & 255
                elif ftype == 3:
                    for i in range(stride):
                        a = line[i - channels] if i >= channels else 0
                        line[i] = (line[i] + ((a + prev[i]) >> 1)) & 255
                elif ftype == 4:
                    for i in range(stride):
                        a = line[i - channels] if i >= channels else 0
                        b = prev[i]
                        c = prev[i - channels] if i >= channels else 0
                        p = a + b - c
                        pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                        pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                        line[i] = (line[i] + pr) & 255
                prev = line
                for x in range(width):
                    if channels == 4:
                        pixels.append(tuple(line[x * 4:x * 4 + 4]))
                    else:
                        pixels.append((line[x * 3], line[x * 3 + 1], line[x * 3 + 2], 255))
            result = (width, height, pixels)
    except Exception as exc:  # noqa: BLE001
        err(f"{rel(path)}: cannot read PNG: {exc}")
    _png_cache[path] = result
    return result


def check_texture(texture_ref, context: str, opaque: bool = False, must_be_opaque: bool = False) -> Path | None:
    """Validate a texture reference ('textures/...' without extension). Returns the PNG path."""
    if not isinstance(texture_ref, str) or not texture_ref:
        err(f"{context}: texture reference is missing")
        return None
    path = RP / f"{texture_ref}.png"
    if not path.is_file():
        err(f"{context}: texture not found: {texture_ref!r}")
        return None
    width, height, pixels = read_png(path)
    if width <= 0 or height <= 0:
        err(f"{context}: texture has invalid dimensions: {texture_ref!r}")
    if opaque and pixels is not None:
        transparent = sum(1 for p in pixels if p[3] == 0)
        if transparent and must_be_opaque:
            err(f"{context}: opaque material texture has {transparent} transparent pixels: {texture_ref!r}")
    return path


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


def check_manifests() -> dict:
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
        for field in ("version", "min_engine_version"):
            value = header.get(field)
            if not (isinstance(value, list) and len(value) == 3 and all(isinstance(v, int) for v in value)):
                err(f"{label}/manifest.json: header.{field} must be a list of 3 integers")

        modules = list_of(manifest.get("modules"))
        allowed_types = {"data", "script"} if label == "behavior_pack" else {"resources"}
        type_counts: dict[str, int] = {}
        for module in modules:
            module = dict_of(module)
            module_uuid = module.get("uuid")
            if not isinstance(module_uuid, str) or not UUID_RE.match(module_uuid):
                err(f"{label}/manifest.json: module uuid is not a valid UUID: {module_uuid!r}")
            else:
                module_uuids.append(module_uuid.upper())
            mtype = module.get("type")
            type_counts[mtype] = type_counts.get(mtype, 0) + 1
            if mtype not in allowed_types:
                err(f"{label}/manifest.json: module type {mtype!r} is not allowed (allowed: {sorted(allowed_types)})")
            if mtype == "script":
                entry = module.get("entry")
                if not isinstance(entry, str) or not entry:
                    err(f"{label}/manifest.json: script module needs an entry file")
                elif not (ROOT / label / entry).is_file():
                    err(f"{label}/manifest.json: script entry not found: {entry}")
                if module.get("language") != "javascript":
                    err(f"{label}/manifest.json: script module language must be 'javascript'")
        if type_counts.get("data" if label == "behavior_pack" else "resources", 0) != 1:
            err(f"{label}/manifest.json: must have exactly one {'data' if label == 'behavior_pack' else 'resources'} module")
        if type_counts.get("script", 0) > 1:
            err(f"{label}/manifest.json: must have at most one script module")

        if not (ROOT / label / "pack_icon.png").is_file():
            err(f"{label}/pack_icon.png: missing")

    all_uuids = [pack_uuids["behavior_pack"], pack_uuids["resource_pack"], *module_uuids]
    if len(set(all_uuids)) != len(all_uuids):
        err("manifest UUIDs must be unique values")

    bp_deps = [dict_of(dep) for dep in list_of(bp.get("dependencies"))]
    rp_deps = [dict_of(dep) for dep in list_of(rp.get("dependencies"))]
    if pack_uuids["resource_pack"] not in [str(dep.get("uuid", "")).upper() for dep in bp_deps]:
        err("behavior_pack/manifest.json: dependencies must reference the resource pack header UUID")
    if pack_uuids["behavior_pack"] not in [str(dep.get("uuid", "")).upper() for dep in rp_deps]:
        err("resource_pack/manifest.json: dependencies must reference the behavior pack header UUID")
    return {"behavior_pack": bp, "resource_pack": rp}


def check_pack_icons() -> None:
    for pack in ("behavior_pack", "resource_pack"):
        path = ROOT / pack / "pack_icon.png"
        if not path.is_file():
            err(f"{pack}/pack_icon.png: missing")
            continue
        width, height, _ = read_png(path)
        if (width, height) != (256, 256):
            err(f"{pack}/pack_icon.png: must be 256x256, got {width}x{height}")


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


def client_entity_descriptions() -> dict[str, tuple[Path, dict]]:
    result: dict[str, tuple[Path, dict]] = {}
    folder = RP / "entity"
    if not folder.is_dir():
        return result
    for path in sorted(folder.glob("*.json")):
        data = dict_of(load_json(path))
        desc = dict_of(dict_of(data.get("minecraft:client_entity")).get("description"))
        ident = desc.get("identifier")
        if not ident:
            err(f"{rel(path)}: description.identifier is missing")
        elif ident in result:
            err(f"{rel(path)}: duplicate client entity identifier {ident}")
        else:
            result[ident] = (path, desc)
    return result


def geometry_index() -> dict[str, dict]:
    """Return geometry identifier -> parsed info, and validate geometry structure."""
    index: dict[str, dict] = {}
    folder = RP / "models"
    if not folder.is_dir():
        return index
    for path in sorted(folder.rglob("*.geo.json")):
        data = dict_of(load_json(path))
        if data.get("format_version") != "1.12.0":
            err(f"{rel(path)}: format_version must be '1.12.0'")
        geos = list_of(data.get("minecraft:geometry"))
        if not geos:
            err(f"{rel(path)}: minecraft:geometry must not be empty")
        for geo in geos:
            geo = dict_of(geo)
            desc = dict_of(geo.get("description"))
            ident = desc.get("identifier")
            if not ident:
                err(f"{rel(path)}: geometry description.identifier is missing")
                continue
            if ident in index:
                err(f"{rel(path)}: duplicate geometry identifier {ident}")
                continue
            tex_w = desc.get("texture_width")
            tex_h = desc.get("texture_height")
            if not (isinstance(tex_w, int) and isinstance(tex_h, int) and tex_w > 0 and tex_h > 0):
                err(f"{rel(path)}: {ident}: texture_width/height must be positive integers")
                tex_w = tex_h = 0
            bones: dict[str, str | None] = {}
            cubes: list[dict] = []
            for bone in list_of(geo.get("bones")):
                bone = dict_of(bone)
                name = bone.get("name")
                if not isinstance(name, str) or not name:
                    err(f"{rel(path)}: {ident}: bone name is missing")
                    continue
                if name in bones:
                    err(f"{rel(path)}: {ident}: duplicate bone {name!r}")
                bones[name] = bone.get("parent")
                for cube in list_of(bone.get("cubes")):
                    cube = dict_of(cube)
                    cubes.append(cube)
                    for field in ("origin", "size"):
                        value = cube.get(field)
                        if not (isinstance(value, list) and len(value) == 3 and all(isinstance(v, (int, float)) for v in value)):
                            err(f"{rel(path)}: {ident}: cube {field} must be 3 numbers")
                    size = cube.get("size")
                    if isinstance(size, list) and len(size) == 3 and any(not isinstance(v, (int, float)) or v <= 0 for v in size):
                        err(f"{rel(path)}: {ident}: cube size must be positive")
                    if "uv" not in cube:
                        err(f"{rel(path)}: {ident}: cube uv is missing")
            for name, parent in bones.items():
                if parent is not None and parent not in bones:
                    err(f"{rel(path)}: {ident}: bone {name!r} parent {parent!r} does not exist")
            index[ident] = {"file": path, "tex": (tex_w, tex_h), "bones": bones, "cubes": cubes}
            check_geometry_uv(ident, path, index[ident])
    return index


def cube_face_rects(cube: dict) -> list[tuple[str, float, float, float, float]] | None:
    """Box-UV face rectangles for a cube (None for per-face UV objects)."""
    uv = cube.get("uv")
    if not isinstance(uv, list) or len(uv) != 2:
        return None
    u, v = uv
    sx, sy, sz = cube["size"]
    u1, u2, u3 = u + sz, u + sz + sx, u + 2 * sz + sx
    v1 = v + sz
    return [
        ("up", u1, v, sx, sz),
        ("down", u2, v, sx, sz),
        ("west", u, v1, sz, sy),
        ("north", u1, v1, sx, sy),
        ("east", u2, v1, sz, sy),
        ("south", u3, v1, sx, sy),
    ]


def check_geometry_uv(ident: str, path: Path, geo: dict) -> None:
    tex_w, tex_h = geo["tex"]
    rects: list[tuple[str, float, float, float, float]] = []
    for cube_index, cube in enumerate(geo["cubes"]):
        faces = cube_face_rects(cube)
        if faces is None:
            continue
        for face, x, y, w, h in faces:
            if x < 0 or y < 0 or x + w > tex_w or y + h > tex_h:
                err(f"{rel(path)}: {ident}: cube {cube_index} face {face} ({w}x{h} at {x},{y}) exceeds the {tex_w}x{tex_h} texture")
            rects.append((f"cube{cube_index}.{face}", x, y, w, h))
    for i in range(len(rects)):
        a_name, ax, ay, aw, ah = rects[i]
        for j in range(i + 1, len(rects)):
            b_name, bx, by, bw, bh = rects[j]
            if ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah:
                err(f"{rel(path)}: {ident}: overlapping UV regions {a_name} and {b_name}")


def top_level_keys(folder: Path, key: str) -> set[str]:
    ids: set[str] = set()
    if not folder.is_dir():
        return ids
    for path in sorted(folder.glob("*.json")):
        data = dict_of(load_json(path))
        ids.update(dict_of(data.get(key)).keys())
    return ids


def check_entities(lang: dict[str, str], geometries: dict[str, dict]) -> None:
    folder = BP / "entities"
    clients = client_entity_descriptions()
    controllers = top_level_keys(RP / "render_controllers", "render_controllers")
    animations = top_level_keys(RP / "animations", "animations")
    animation_controllers = top_level_keys(RP / "animation_controllers", "animation_controllers")
    count = 0

    for path in sorted(folder.glob("*.json")) if folder.is_dir() else []:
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

        # Component groups used by events must exist; event targets must exist.
        groups = dict_of(entity.get("component_groups"))
        for event_name, event in dict_of(entity.get("events")).items():
            event = dict_of(event)
            for action in ("add", "remove"):
                for group in list_of(dict_of(event.get(action)).get("component_groups")):
                    if group not in groups:
                        err(f"{rel(path)}: event {event_name}: unknown component group {group!r}")

        client_entry = clients.get(ident)
        if client_entry is None:
            err(f"{rel(path)}: no client entity for {ident}")
        else:
            client_path, client = client_entry
            context = f"client entity {ident}"
            materials = dict_of(client.get("materials"))
            for mat_name, mat_value in materials.items():
                if mat_value not in ALLOWED_MATERIALS:
                    err(f"{context}: material {mat_name!r} uses unknown vanilla material {mat_value!r}")
            default_material = materials.get("default")
            textures = dict_of(client.get("textures"))
            geo_ids = list(dict_of(client.get("geometry")).values())
            geo = geometries.get(geo_ids[0]) if geo_ids else None
            for geo_ref in geo_ids:
                if geo_ref not in geometries:
                    err(f"{context}: geometry not found: {geo_ref!r}")
            for tex_name, texture_ref in textures.items():
                tex_path = check_texture(texture_ref, f"{context} texture {tex_name!r}",
                                         opaque=default_material in OPAQUE_MATERIALS,
                                         must_be_opaque=tex_name == "default")
                if tex_path and geo is not None:
                    tex_w, tex_h, _ = read_png(tex_path)
                    if (tex_w, tex_h) != geo["tex"]:
                        err(f"{context}: texture {texture_ref!r} is {tex_w}x{tex_h}, geometry expects {geo['tex'][0]}x{geo['tex'][1]}")
            for controller_ref in list_of(client.get("render_controllers")):
                if isinstance(controller_ref, str) and controller_ref not in controllers:
                    err(f"{context}: render controller not found: {controller_ref!r}")
            for anim_ref in dict_of(client.get("animations")).values():
                if not isinstance(anim_ref, str):
                    continue
                if anim_ref.startswith("controller.animation."):
                    if anim_ref not in animation_controllers:
                        err(f"{context}: animation controller not found: {anim_ref!r}")
                elif anim_ref.startswith("animation."):
                    if anim_ref not in animations:
                        err(f"{context}: animation not found: {anim_ref!r}")
            spawn_egg = dict_of(client.get("spawn_egg"))
            for color_key in ("base_color", "overlay_color"):
                color = spawn_egg.get(color_key)
                if color is not None and not re.match(r"^#[0-9A-Fa-f]{6}$", str(color)):
                    err(f"{context}: spawn_egg.{color_key} must be #RRGGBB, got {color!r}")

        if f"entity.{ident}.name" not in lang:
            err(f"missing lang entry: entity.{ident}.name")
        if desc.get("is_spawnable") and f"item.spawn_egg.entity.{ident}.name" not in lang:
            err(f"missing lang entry: item.spawn_egg.entity.{ident}.name")

    for ident in sorted(clients):
        if ident not in entity_ids():
            err(f"client entity {ident} has no behavior entity")
    print(f"Checked {count} behavior entities ({len(clients)} client entities, {len(geometries)} geometries)")


def check_animations(geometries: dict[str, dict]) -> None:
    folder = RP / "animations"
    count = 0
    if not folder.is_dir():
        return
    for path in sorted(folder.glob("*.json")):
        data = dict_of(load_json(path))
        if data.get("format_version") is None:
            err(f"{rel(path)}: format_version is missing")
        for name, anim in dict_of(data.get("animations")).items():
            count += 1
            anim = dict_of(anim)
            parts = name.split(".")
            geo = geometries.get("geometry." + parts[1]) if len(parts) >= 3 and parts[0] == "animation" else None
            for bone_name, channels in dict_of(anim.get("bones")).items():
                if geo is not None and bone_name not in geo["bones"]:
                    err(f"{rel(path)}: {name}: bone {bone_name!r} does not exist in geometry.{parts[1]}")
                for channel, value in dict_of(channels).items():
                    if channel not in ("rotation", "position", "scale"):
                        continue
                    samples = [value] if isinstance(value, list) else list(dict_of(value).values())
                    for sample in samples:
                        if isinstance(sample, list):
                            if len(sample) != 3:
                                err(f"{rel(path)}: {name}: {bone_name}.{channel} values must have 3 numbers")
                        elif isinstance(sample, (int, float)) and channel == "scale":
                            err(f"{rel(path)}: {name}: {bone_name}.scale must use [x, y, z] arrays, not a scalar")
    print(f"Checked {count} animations")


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


def check_items(lang: dict[str, str]) -> None:
    folder = BP / "items"
    atlas_path = RP / "textures" / "item_texture.json"
    atlas = dict_of(dict_of(load_json(atlas_path)).get("texture_data"))
    count = 0

    for path in sorted(folder.glob("*.json")) if folder.is_dir() else []:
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
        tex_path = check_texture(texture_ref, f"item {ident} icon {icon_key!r}")
        if tex_path:
            width, height, pixels = read_png(tex_path)
            if width != height or width not in (16, 32):
                err(f"item {ident} icon {icon_key!r}: icon texture must be 16x16 or 32x32, got {width}x{height}")
            if pixels is not None and not any(p[3] > 0 for p in pixels):
                err(f"item {ident} icon {icon_key!r}: icon texture is fully transparent")

        # Custom components referenced by items must be registered in the behavior script.
        for component in list_of(comps.get("minecraft:custom_components")):
            if component not in script_components():
                err(f"item {ident}: custom component {component!r} is not registered in behavior_pack/scripts")
        # Shooter ammunition and projectile entities must exist.
        for ammo in list_of(dict_of(comps.get("minecraft:shooter")).get("ammunition")):
            ammo_item = dict_of(ammo).get("item")
            if isinstance(ammo_item, str) and ammo_item.startswith(f"{NS}:") and ammo_item not in custom_item_ids():
                err(f"item {ident}: shooter ammunition {ammo_item} is not a defined item")
        projectile_ref = dict_of(comps.get("minecraft:projectile")).get("projectile_entity")
        if isinstance(projectile_ref, str) and projectile_ref.startswith(f"{NS}:") and projectile_ref not in entity_ids():
            err(f"item {ident}: projectile entity {projectile_ref} is not defined")
    print(f"Checked {count} items")


def script_components() -> set[str]:
    """Custom item component names registered in behavior_pack/scripts/*.js."""
    names: set[str] = set()
    folder = BP / "scripts"
    if folder.is_dir():
        for path in folder.glob("*.js"):
            text = path.read_text(encoding="utf-8")
            names.update(re.findall(r'registerCustomComponent\(\s*["\']([^"\']+)["\']', text))
    return names


def block_ids() -> set[str]:
    ids: set[str] = set()
    folder = BP / "blocks"
    if not folder.is_dir():
        return ids
    for path in sorted(folder.glob("*.json")):
        data = dict_of(load_json(path))
        block = dict_of(data.get("minecraft:block"))
        ident = dict_of(block.get("description")).get("identifier")
        if ident:
            ids.add(ident)
    return ids


def check_blocks(lang: dict[str, str]) -> None:
    folder = BP / "blocks"
    if not folder.is_dir():
        print("Checked 0 blocks")
        return
    terrain = dict_of(dict_of(load_json(RP / "textures" / "terrain_texture.json")).get("texture_data"))
    client_blocks = dict_of(load_json(RP / "blocks.json"))
    count = 0
    for path in sorted(folder.glob("*.json")):
        data = dict_of(load_json(path))
        block = dict_of(data.get("minecraft:block"))
        desc = dict_of(block.get("description"))
        comps = dict_of(block.get("components"))
        ident = desc.get("identifier")
        if not ident:
            err(f"{rel(path)}: minecraft:block.description.identifier is missing")
            continue
        count += 1
        if f"tile.{ident}.name" not in lang:
            err(f"missing lang entry: tile.{ident}.name")
        if ident not in client_blocks:
            err(f"resource_pack/blocks.json: missing client entry for {ident}")
        for mat_name, instance in dict_of(comps.get("minecraft:material_instances")).items():
            texture_key = dict_of(instance).get("texture")
            if not isinstance(texture_key, str):
                err(f"{rel(path)}: material instance {mat_name!r} has no texture")
                continue
            texture_ref = dict_of(terrain.get(texture_key)).get("textures")
            if not isinstance(texture_ref, str):
                err(f"{rel(path)}: texture {texture_key!r} is not registered in terrain_texture.json")
            elif not (RP / f"{texture_ref}.png").is_file():
                err(f"{rel(path)}: block texture not found: {texture_ref!r}")
        loot = comps.get("minecraft:loot")
        if isinstance(loot, str):
            if not (BP / loot).is_file():
                err(f"{rel(path)}: block loot table not found: {loot}")
            else:
                table = dict_of(load_json(BP / loot))
                for pool in list_of(table.get("pools")):
                    for entry in list_of(dict_of(pool).get("entries")):
                        name = dict_of(entry).get("name")
                        if isinstance(name, str) and name.startswith(f"{NS}:") and name not in (custom_item_ids() | block_ids()):
                            err(f"{loot}: unknown custom item {name}")
    print(f"Checked {count} blocks")


def check_biomes() -> set[str]:
    """Validate custom biomes and return the set of biome tags they provide."""
    folder = BP / "biomes"
    provided: set[str] = set()
    if not folder.is_dir():
        print("Checked 0 biomes")
        return provided
    categories = {"medium", "warm", "lukewarm", "cold", "frozen"}
    count = 0
    for path in sorted(folder.glob("*.biome.json")):
        data = dict_of(load_json(path))
        biome = dict_of(data.get("minecraft:biome"))
        ident = dict_of(biome.get("description")).get("identifier")
        if not ident:
            err(f"{rel(path)}: minecraft:biome.description.identifier is missing")
            continue
        count += 1
        if ident.split(":", 1)[-1] != path.name.replace(".biome.json", ""):
            err(f"{rel(path)}: file name must match the biome name ({ident})")
        comps = dict_of(biome.get("components"))
        for required in ("minecraft:climate", "minecraft:overworld_height", "minecraft:overworld_generation_rules", "minecraft:tags"):
            if required not in comps:
                err(f"{rel(path)}: {required} is missing")
        rules = dict_of(comps.get("minecraft:overworld_generation_rules"))
        climates = list_of(rules.get("generate_for_climates"))
        if not climates:
            err(f"{rel(path)}: generate_for_climates must not be empty (biome will not generate)")
        for entry in climates:
            if not (isinstance(entry, list) and len(entry) == 2 and entry[0] in categories and isinstance(entry[1], int) and entry[1] > 0):
                err(f"{rel(path)}: invalid generate_for_climates entry {entry!r} (expected [category, positive weight])")
        tags = list_of(dict_of(comps.get("minecraft:tags")).get("tags"))
        if "overworld" not in tags:
            err(f"{rel(path)}: biome tags must include 'overworld'")
        provided.update(tags)
    print(f"Checked {count} biomes ({len(provided)} tags)")
    return provided


def check_attachables() -> None:
    folder = RP / "attachables"
    if not folder.is_dir():
        return
    count = 0
    for path in sorted(folder.glob("*.json")):
        data = dict_of(load_json(path))
        desc = dict_of(dict_of(data.get("minecraft:attachable")).get("description"))
        ident = desc.get("identifier")
        if not ident:
            err(f"{rel(path)}: description.identifier is missing")
            continue
        count += 1
        for texture_ref in dict_of(desc.get("textures")).values():
            if texture_ref == "textures/misc/enchanted_actor_glint" or texture_ref == "textures/misc/enchanted_item_glint":
                continue
            if not (RP / f"{texture_ref}.png").is_file():
                err(f"{rel(path)}: attachable texture not found: {texture_ref!r}")
        if not list_of(desc.get("render_controllers")):
            err(f"{rel(path)}: render_controllers is missing")
    print(f"Checked {count} attachables")


def check_references() -> None:
    entities = entity_ids()
    items = custom_item_ids()

    # Spawn rules must point at a known entity and have sensible values.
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
            conditions = list_of(dict_of(data.get("minecraft:spawn_rules")).get("conditions"))
            if not conditions:
                err(f"{rel(path)}: spawn rule has no conditions")
            for cond_index, cond in enumerate(conditions):
                cond = dict_of(cond)
                weight = dict_of(cond.get("minecraft:weight")).get("default")
                if not (isinstance(weight, (int, float)) and weight > 0):
                    err(f"{rel(path)}: condition {cond_index}: weight must be > 0")
                brightness = dict_of(cond.get("minecraft:brightness_filter"))
                if brightness and brightness.get("min", 0) > brightness.get("max", 15):
                    err(f"{rel(path)}: condition {cond_index}: brightness min > max")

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
                entries = list_of(dict_of(pool).get("entries"))
                if not entries:
                    err(f"{loot}: pool has no entries")
                for entry in entries:
                    entry = dict_of(entry)
                    etype = entry.get("type")
                    if etype not in ("item", "empty", "loot_table"):
                        err(f"{loot}: unknown loot entry type {etype!r}")
                    name = entry.get("name")
                    if etype == "item" and isinstance(name, str) and name.startswith(f"{NS}:") and name not in items:
                        err(f"{loot}: unknown custom item {name}")
                    if etype == "loot_table" and isinstance(name, str) and not (BP / name).is_file():
                        err(f"{loot}: referenced loot table not found: {name}")

    # Recipes must only use defined custom items.
    folder = BP / "recipes"
    if folder.is_dir():
        for path in sorted(folder.glob("*.json")):
            data = dict_of(load_json(path))
            body = None
            for key in ("minecraft:recipe_shapeless", "minecraft:recipe_shaped", "minecraft:recipe_furnace"):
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
            known = items | block_ids()
            for ref in refs:
                if isinstance(ref, str) and ref.startswith(f"{NS}:") and ref not in known:
                    err(f"{rel(path)}: unknown custom item {ref}")

    # Sounds must point at known entities.
    sounds = dict_of(load_json(RP / "sounds.json"))
    sound_entities = dict_of(dict_of(sounds.get("entity_sounds")).get("entities"))
    for ident in sound_entities:
        if ident not in entities:
            err(f"resource_pack/sounds.json: sound entry for unknown entity {ident}")

    print(f"Checked references for {len(entities)} entities ({len(items)} custom items)")


def check_scripts(manifests: dict) -> None:
    bp = manifests["behavior_pack"]
    script_modules = [dict_of(m) for m in list_of(bp.get("modules")) if dict_of(m).get("type") == "script"]
    if not script_modules:
        print("Checked scripts: none")
        return
    deps = [dict_of(d) for d in list_of(bp.get("dependencies"))]
    if not any(d.get("module_name") == "@minecraft/server" and isinstance(d.get("version"), str) for d in deps):
        err("behavior_pack/manifest.json: script module needs an @minecraft/server dependency with a string version")
    node = shutil.which("node")
    for module in script_modules:
        entry = BP / str(module.get("entry", ""))
        if not entry.is_file():
            continue
        if node:
            proc = subprocess.run([node, "--check", str(entry)], capture_output=True, text=True)
            if proc.returncode != 0:
                err(f"{rel(entry)}: JavaScript syntax error: {proc.stderr.strip().splitlines()[0] if proc.stderr.strip() else 'unknown'}")
        print(f"Checked script {rel(entry)} ({'node --check' if node else 'node not available, syntax check skipped'})")


def main() -> int:
    check_all_json()
    manifests = check_manifests()
    check_pack_icons()
    lang = load_lang()
    geometries = geometry_index()
    check_entities(lang, geometries)
    check_animations(geometries)
    check_items(lang)
    check_blocks(lang)
    check_biomes()
    check_attachables()
    check_references()
    check_scripts(manifests)

    if errors:
        print(f"\nFAILED: {len(errors)} error(s)")
        for message in errors:
            print(f"  - {message}")
        return 1
    print("\nOK: pack validation passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
