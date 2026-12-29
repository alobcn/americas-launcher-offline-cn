#!/usr/bin/env python3
"""Fetch vodka-continued zip pinned in manifest.json (hash-verified)."""
import argparse, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _download import fetch_verified, sha256

ROOT = pathlib.Path(__file__).resolve().parent.parent

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    comp = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))["components"]["vodka-continued"]
    dest_dir = pathlib.Path(args.out); dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / comp["file"]
    if dest.exists() and sha256(dest.read_bytes()) == comp["sha256"]:
        print("vodka-continued: already verified on disk, skipping download"); return 0
    dest.write_bytes(fetch_verified(comp["assetUrl"], comp["sha256"], "vodka-continued"))
    print("vodka ok", dest.stat().st_size)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
