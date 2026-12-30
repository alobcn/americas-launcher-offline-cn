#!/usr/bin/env python3
"""Sync README component-table versions from manifest.json.

Only the version cell of known rows is replaced; all other text and
upstream links stay untouched. Run by build-release workflow after
publishing, in the same step that updates the one-click download link.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def row_versions(manifest):
    comp = manifest["components"]
    vodka = comp["vodka-continued"]
    v = vodka["version"].removeprefix("vodka-continued-")
    if not vodka.get("prerelease"):
        v += " stable"
    return {
        "[AmericasLauncher]": manifest["upstream"]["tag"],
        "[vodka-continued]": v,
        "[VISE]": f"VISE {comp['vise']['version']}（内置 Kerosene）",
        "[larp-exit-game]": comp["larp-exit-game"]["version"],
    }


def update(readme, manifest):
    versions = row_versions(manifest)
    lines = readme.splitlines(keepends=True)
    hit = set()
    for i, line in enumerate(lines):
        if not line.startswith("| ["):
            continue
        for marker, version in versions.items():
            if marker in line:
                cells = line.split("|")
                # cells: ['', ' component ', ' version ', ' role ', ' auto ', '\n']
                if len(cells) >= 5:
                    cells[2] = f" {version} "
                    lines[i] = "|".join(cells)
                    hit.add(marker)
                break
    missing = set(versions) - hit
    if missing:
        raise SystemExit(f"README rows not found: {sorted(missing)}")
    return "".join(lines)


def main():
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    path = ROOT / "README.md"
    old = path.read_text(encoding="utf-8")
    new = update(old, manifest)
    if new != old:
        path.write_text(new, encoding="utf-8")
        print("README component versions updated from manifest.json")
    else:
        print("README component versions already current")
    return 0


if __name__ == "__main__":
    sys.exit(main())
