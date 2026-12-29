#!/usr/bin/env python3
"""Track upstream AmericasLauncher + runner/mod releases into manifest.json.

Sources: GitHub API and Forgejo API (git.gtahub.st). No third-party deps.

  python3 scripts/track_versions.py            # update manifest.json
  python3 scripts/track_versions.py --check    # exit 10 if anything changed
  python3 scripts/track_versions.py --print    # print current versions only

manifest.json is the single source of truth for: the upstream version the
offline patch is built against, and the local packages/ entries the offline
launcher installs from (id must match the runner id in AmericasLauncher).
"""
import argparse
import datetime
import json
import os
import pathlib
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "manifest.json"

# entry id -> (display name, kind, repo, variant, include tokens, exclude tokens).
# One entry per shipped variant: a single automatic pick must never serve a
# GPU/branch-specific package as the generic one. kind: github | forgejo:<host>
COMPONENTS = {
    "vodka-continued": ("Vodka Continued", "forgejo:git.gtahub.st", "ClemEsBot1/vodka-continued",
                        "windows-x64", ("win64",), ()),
    "larpcity-nvidia": ("LarpCity (NVIDIA)", "forgejo:git.gtahub.st", "gamingwithhomie69/larpcity",
                        "windows-nvidia-full", ("windows-full",), ("amd", "arc")),
    "larpcity-amd": ("LarpCity (AMD)", "forgejo:git.gtahub.st", "gamingwithhomie69/larpcity",
                     "windows-amd-full", ("windows-amd-full",), ()),
    "darner": ("Darner", "forgejo:git.gtahub.st", "TrustNo1/Darner",
               "windows-x64", ("darner.exe",), ()),
    "tequila": ("Tequila", "github", "recompdev/tequila",
                "windows-x64", ("win64",), ()),
    "kerosene-larp": ("Kerosene (larp)", "github", "ACDevkit/Kerosene",
                      "larp", ("-larp.zip",), ()),
    "kerosene-victory-darner": ("Kerosene (victory-darner)", "github", "ACDevkit/Kerosene",
                                "victory-darner", ("victory-darner",), ()),
    "homestead": ("Homestead", "forgejo:git.gtahub.st", "seven/homestead",
                  "windows", (".zip",), ("pengvin",)),
    "homestead-pengvin": ("Homestead (PengVIn)", "forgejo:git.gtahub.st", "seven/homestead",
                          "pengvin", ("pengvin",), ()),
    # Bundled mods (vodka bundle): VISE loader + its offline Kerosene, exit-game dll.
    "vise": ("VISE", "github", "letilav0/VISE",
             "windows-x64", ("vise-runner-bundle", "windows-x64"), ()),
    "larp-exit-game": ("larp-exit-game", "github", "Geofferey/larp-exit-game",
                       "windows-x64", ("larp_exit_game.dll",), ()),
}
UPSTREAM = ("isaac-btw/AmericasLauncher", "https://github.com/isaac-btw/AmericasLauncher")

UNUSABLE = ("linux", "macos", "darwin", "osx", "arm64", "aarch64", "android",
            "ios", "source", "-src", "_src", "symbols", "pdb", "debug",
            "sha256", "checksum")


def fetch_json(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": "americas-launcher-offline-tracker",
                                                "Accept": "application/vnd.github+json"})
    token = os.environ.get("GITHUB_TOKEN", "")
    if token and "api.github.com" in url:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def releases(kind: str, repo: str):
    if kind == "github":
        url = f"https://api.github.com/repos/{repo}/releases?per_page=20"
    else:
        host = kind.split(":", 1)[1]
        url = f"https://{host}/api/v1/repos/{repo}/releases?limit=20"
    data = fetch_json(url)
    return data if isinstance(data, list) else []


def pick_asset(assets, include=(), exclude=()):
    """The single Windows asset matching the variant tokens, else None.

    Fail closed: zero or multiple matches return None instead of guessing.
    Never break a tie by size or order.
    """
    matches = []
    for a in assets or []:
        name = (a.get("name") or "").lower()
        if not (name.endswith(".zip") or name.endswith(".exe")
                or (name.endswith(".dll") and name in include)):
            continue
        if any(w in name for w in UNUSABLE):
            continue
        if "setup" in name or "installer" in name or name.startswith("vc_redist"):
            continue
        if any(w in name for w in ("update", "patch", "delta")):
            continue
        if include and not all(w in name for w in include):
            continue
        if any(w in name for w in exclude):
            continue
        matches.append(a)
    if len(matches) != 1:
        if len(matches) > 1:
            print(f"WARN ambiguous asset match: {[a.get('name') for a in matches]}",
                  file=sys.stderr)
        return None
    return matches[0]


def asset_sha256(asset) -> str:
    digest = (asset or {}).get("digest") or ""
    if digest.startswith("sha256:"):
        return digest.split(":", 1)[1].lower()
    return ""


def sums_sha256(release, filename: str) -> str:
    """SHA-256 for filename from the release's SHA256SUMS asset, if any."""
    for a in release.get("assets") or []:
        name = (a.get("name") or "").lower()
        if "sha256" in name and (name.endswith(".txt") or name.endswith(".sha256")):
            try:
                req = urllib.request.Request(
                    a["browser_download_url"],
                    headers={"User-Agent": "americas-launcher-offline-tracker"})
                text = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
            except Exception:
                return ""
            for line in text.splitlines():
                parts = line.split()
                if len(parts) >= 2 and parts[-1].lstrip("*") == filename and len(parts[0]) == 64:
                    return parts[0].lower()
    return ""


def latest(kind: str, repo: str, include=(), exclude=()):
    """Newest stable release with a usable asset; else newest of any kind."""
    usable = []
    for r in releases(kind, repo):
        if r.get("draft"):
            continue
        asset = pick_asset(r.get("assets"), include, exclude)
        if asset:
            usable.append((r, asset))
    if not usable:
        return None, None
    for r, asset in usable:
        if not r.get("prerelease"):
            return r, asset
    return usable[0]


def build_manifest(old: dict) -> dict:
    manifest = {
        "schema": 1,
        "updatedAt": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "upstream": {},
        "components": {},
    }
    # Upstream launcher: latest stable release tag is what CI builds against.
    repo, url = UPSTREAM
    r, _ = latest("github", repo)
    if r:
        manifest["upstream"] = {
            "repo": repo,
            "version": (r.get("tag_name") or "").lstrip("v"),
            "tag": r.get("tag_name") or "",
            "sourceUrl": url,
            "releaseUrl": r.get("html_url") or "",
        }
    else:
        manifest["upstream"] = old.get("upstream", {"repo": repo, "sourceUrl": url})

    for cid, (name, kind, repo, variant, include, exclude) in COMPONENTS.items():
        host = "github.com" if kind == "github" else kind.split(":", 1)[1]
        entry = {
            "name": name,
            "variant": variant,
            "version": "",
            "sourceUrl": f"https://{host}/{repo}",
            "file": "",
            "assetUrl": "",
            "sha256": "",
            "sha256Source": "",
            "size": 0,
            "prerelease": False,
        }
        try:
            r, asset = latest(kind, repo, include, exclude)
        except Exception as ex:  # keep the old entry; CI must not lose data on a flaky API
            print(f"WARN {cid}: {ex}", file=sys.stderr)
            entry = old.get("components", {}).get(cid, entry)
            manifest["components"][cid] = entry
            continue
        if r and asset:
            sha = asset_sha256(asset)
            sha_source = "release-digest" if sha else ""
            if not sha:
                sha = sums_sha256(r, asset.get("name") or "")
                sha_source = "SHA256SUMS.txt" if sha else "none-published"
            entry.update({
                "version": r.get("tag_name") or "",
                "file": asset.get("name") or "",
                "assetUrl": asset.get("browser_download_url") or "",
                "sha256": sha,
                "sha256Source": sha_source,
                "size": asset.get("size") or 0,
                "prerelease": bool(r.get("prerelease")),
            })
        manifest["components"][cid] = entry
    return manifest


def comparable(m: dict) -> dict:
    m = json.loads(json.dumps(m))
    m.pop("updatedAt", None)
    return m


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="exit 10 if manifest would change")
    ap.add_argument("--print", action="store_true", help="print versions, do not write")
    args = ap.parse_args()

    old = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}
    new = build_manifest(old)

    up = new["upstream"]
    print(f"upstream AmericasLauncher: {up.get('tag') or '?'}")
    for cid, c in new["components"].items():
        print(f"{cid}: {c['version'] or '?'}  file={c['file'] or '-'}  sha256={'yes' if c['sha256'] else 'no'}")

    changed = comparable(old) != comparable(new)
    if args.print:
        return 0
    if args.check:
        print("CHANGED" if changed else "UNCHANGED")
        return 10 if changed else 0
    MANIFEST.write_text(json.dumps(new, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {MANIFEST} ({'changed' if changed else 'unchanged'})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
