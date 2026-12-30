#!/usr/bin/env python3
"""Run every asset generator in tools/ (sorted). Used by CI to verify the repo is current."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent


def main() -> int:
    scripts = sorted(p for p in TOOLS.glob("gen_*.py") if p.name != "gen_all.py")
    for script in scripts:
        print(f"== {script.name}")
        proc = subprocess.run([sys.executable, str(script)])
        if proc.returncode != 0:
            print(f"FAILED: {script.name} exited with {proc.returncode}")
            return proc.returncode
    print(f"Ran {len(scripts)} generators")
    return 0


if __name__ == "__main__":
    sys.exit(main())
