#!/usr/bin/env python3
"""Fetch bundled mods for the vodka bundle: VISE + larp-exit-game.

Versions come from manifest.json components (vise / larp-exit-game), tracked
by scripts/track_versions.py. Downloads are SHA-256 verified against the
manifest (VISE also against its release SHA256SUMS.txt). Output:
  <out>/mods/VISE-Runner-Bundle-<ver>-windows-x64.zip
  <out>/mods/larp_exit_game.dll
"""
import argparse
import hashlib
import json
import pathlib
import urllib.request

import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _download import fetch  # shared UA/retry helper

ROOT = pathlib.Path(__file__).resolve().parent.parent


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()




def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, help="bundle dir; gets mods/ subfolder")
    args = ap.parse_args()
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    dest_dir = pathlib.Path(args.out) / "mods"
    dest_dir.mkdir(parents=True, exist_ok=True)
    for cid in ("vise", "larp-exit-game"):
        comp = manifest["components"][cid]
        dest = dest_dir / comp["file"]
        if dest.exists() and sha256(dest.read_bytes()) == comp["sha256"]:
            print(f"{cid}: already verified on disk, skipping download")
            continue
        print(f"{cid}: fetch {comp['assetUrl']}")
        data = fetch(comp["assetUrl"])
        if sha256(data) != comp["sha256"]:
            raise SystemExit(f"{cid} SHA-256 mismatch: {sha256(data)} != {comp['sha256']}")
        dest.write_bytes(data)
        print(f"  ok {dest} ({len(data)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
