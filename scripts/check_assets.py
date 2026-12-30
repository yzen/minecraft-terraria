#!/usr/bin/env python3
"""Verify that generated files in behavior_pack/ and resource_pack/ match the generators.

JSON outputs are compared byte for byte. PNG outputs are compared by decoded pixels,
because zlib compression can differ between platforms (macOS zlib vs Ubuntu zlib-ng)
while the image pixels are identical.

Runs locally and in CI. Exits with code 1 when any generated file is out of date.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import validate

ROOT = Path(__file__).resolve().parent.parent
PACKS = ("behavior_pack", "resource_pack")


def snapshot() -> dict[str, tuple]:
    files: dict[str, tuple] = {}
    for pack in PACKS:
        base = ROOT / pack
        for path in sorted(base.rglob("*")):
            if not path.is_file():
                continue
            key = str(path.relative_to(ROOT))
            if path.suffix == ".png":
                width, height, pixels = validate.read_png(path)
                files[key] = ("png", width, height, pixels)
            elif path.suffix == ".json":
                files[key] = ("json", path.read_bytes())
    return files


def main() -> int:
    before = snapshot()

    proc = subprocess.run([sys.executable, str(ROOT / "tools" / "gen_all.py")], capture_output=True, text=True)
    if proc.returncode != 0:
        print(proc.stdout)
        print(proc.stderr)
        print("FAILED: a generator exited with an error")
        return 1

    # Drop cached PNG pixels so the second snapshot decodes the regenerated files.
    validate._png_cache.clear()  # noqa: SLF001
    after = snapshot()

    problems: list[str] = []
    for key in sorted(set(before) | set(after)):
        if key not in before:
            problems.append(f"generator wrote a file that is not committed: {key}")
            continue
        if key not in after:
            problems.append(f"file is missing after regeneration: {key}")
            continue
        old, new = before[key], after[key]
        if old[0] != new[0]:
            problems.append(f"file type changed after regeneration: {key}")
        elif old[0] == "png":
            if old[1:] != new[1:]:
                problems.append(f"PNG pixels changed after regeneration: {key}")
        elif old != new:
            problems.append(f"file changed after regeneration: {key}")

    if problems:
        print(f"FAILED: {len(problems)} generated file(s) are out of date")
        for message in problems:
            print(f"  - {message}")
        print("Run python3 tools/gen_all.py and commit the changes.")
        return 1

    pngs = sum(1 for value in before.values() if value[0] == "png")
    jsons = sum(1 for value in before.values() if value[0] == "json")
    print(f"OK: generated assets are current ({jsons} JSON files, {pngs} PNG files verified)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
