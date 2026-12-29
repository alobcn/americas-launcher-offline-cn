#!/usr/bin/env python3
"""Assemble one offline package zip (Chinese or English) from a publish dir.

  python3 scripts/make_package.py --publish publish --lang zh-CN \
      --version v3.6.5-offline.1 --out dist/AmericasLauncher-v3.6.5-offline.1-win-x64-zh-CN.zip
  ... --fetch-packages   # also download runner/mod assets into packages/

Without --fetch-packages the zip ships packages/manifest.json only: users drop
the listed zips into packages/ themselves. With it, assets are downloaded in
CI, SHA-256 verified when the source publishes a digest, and the packaged
manifest is completed with the computed hashes either way.
"""
import argparse
import hashlib
import json
import pathlib
import urllib.request
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent


def sha256_of(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(url: str, dest: pathlib.Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "americas-launcher-offline-ci"})
    with urllib.request.urlopen(req, timeout=300) as resp, open(dest, "wb") as f:
        while chunk := resp.read(1 << 20):
            f.write(chunk)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--publish", required=True, help="dotnet publish output folder")
    ap.add_argument("--lang", required=True, choices=["zh-CN", "en"])
    ap.add_argument("--version", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--fetch-packages", action="store_true")
    ap.add_argument("--vodka-bundle", action="store_true",
                    help="preinstall vodka-continued + runtimes from --bundle-dir; preset config; ready to play after picking the game folder/exe")
    ap.add_argument("--bundle-dir", default="build/bundle-packages",
                    help="dir with vodka-continued-win64.zip, runtimes/ tree and runtimes.json (scripts/fetch_runtimes.py)")
    args = ap.parse_args()

    publish = pathlib.Path(args.publish)
    if not (publish / "AmericasLauncher.exe").exists():
        raise SystemExit(f"{publish}/AmericasLauncher.exe not found; build first")
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    stage = out.parent / (out.stem + ".stage")
    if stage.exists():
        raise SystemExit(f"staging folder already exists: {stage}")
    stage.mkdir(parents=True)

    # Launcher binaries.
    for item in sorted(publish.rglob("*")):
        if item.is_file():
            dest = stage / item.relative_to(publish)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(item.read_bytes())

    # Offline markers + first-run language + preset portable config.
    (stage / "portable.txt").write_text("", encoding="utf-8")
    (stage / "offline.txt").write_text(
        "Offline build: no network access. See packages/manifest.json.\n", encoding="utf-8")
    (stage / "default-language.txt").write_text(args.lang + "\n", encoding="utf-8")
    config_dir = stage / "LauncherData" / "AmericasLauncher"
    config_dir.mkdir(parents=True, exist_ok=True)
    config = {
        "Language": args.lang,
        "AutoUpdate": False,
        "LimitStartupChecks": False,
        "DiscordRpcEnabled": False,
    }
    if args.vodka_bundle:
        # Ready to play: skip welcome setup and first-launch notices, preselect
        # the preinstalled runner; the user only picks game folder + exe.
        config.update({
            "WelcomeSetupDone": True,
            "GameSearchDone": True,
            "SelectedRunnerId": "vodka-continued",
            "DismissedFirstLaunchNotices": ["vodka-continued"],
            "VodkaRuntimePromptShown": True,
            "VodkaReleaseNoticeShown": True,
        })
    (config_dir / "config.json").write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")

    # Bundled local packages (runner/mod zips) + manifest.
    packages = stage / "packages"
    packages.mkdir()
    if args.vodka_bundle:
        bundle = pathlib.Path(args.bundle_dir)
        comp = manifest["components"]["vodka-continued"]
        zip_path = bundle / comp["file"]
        if not zip_path.exists():
            raise SystemExit(f"{zip_path} not found; download it first")
        if sha256_of(zip_path) != comp["sha256"]:
            raise SystemExit(f"SHA-256 mismatch for {zip_path}")
        # Keep the zip in packages/ too (reinstall/rollback source), and unpack
        # it preinstalled into runners/vodka-continued with runtimes beside the exe.
        (packages / comp["file"]).write_bytes(zip_path.read_bytes())
        runner_dir = stage / "runners" / "vodka-continued"
        runner_dir.mkdir(parents=True)
        with zipfile.ZipFile(zip_path) as z:
            z.extractall(runner_dir)
        runtimes = bundle / "runtimes"
        if not (runtimes.is_dir() and (bundle / "runtimes.json").exists()):
            raise SystemExit(f"{bundle}/runtimes + runtimes.json not found; run scripts/fetch_runtimes.py")
        for item in sorted(runtimes.rglob("*")):
            if item.is_file():
                # One copy only, preinstalled beside the exe; packages/runtimes.json
                # records hashes/sources and the launcher copies from here on reinstall.
                dest = runner_dir / item.relative_to(runtimes)
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(item.read_bytes())
        (packages / "runtimes.json").write_bytes((bundle / "runtimes.json").read_bytes())
        # Fail closed: every marker the launcher checks before/at launch must be
        # preinstalled, or first launch falls back to a network download.
        # (VodkaRuntimes markers in MainWindow.Vodka.cs + AgilityService's pair.)
        required = [
            "D3D12/D3D12Core.dll", "D3D12/d3d12SDKLayers.dll", "SDL3.dll",
            "dlss/nvngx_dlss.dll", "dlss/nvngx_dlssd.dll", "dlss/nvngx_latewarp.dll",
            "dlss-int8/dlssg_sm86.dll", "streamline/sl.interposer.dll",
            "mfg/MFGUnlocker.dll", "fsr/amd_fidelityfx_loader_dx12.dll",
            "xess/libxess.dll", "vodka-continued.exe",
        ]
        missing = [r for r in required if not (runner_dir / r).exists()]
        if missing:
            raise SystemExit(f"bundle missing preinstalled files {missing}; run scripts/fetch_runtimes.py")
        # Release record so the launcher treats the preinstalled copy as the
        # active stable release (same format RunnerService.WriteRelease uses).
        (runner_dir / ".al-release.txt").write_text(
            f"tag={comp['version']}\nexe=vodka-continued.exe\nasset={comp['file']}\n"
            f"prerelease=0\nactive=1\nurl={comp['sourceUrl']}\n", encoding="utf-8")
        # Bundled mods, preinstalled ready to use (scripts/fetch_mods.py):
        # VISE loader + its offline Kerosene as the single default trainer
        # (F4, zh-CN locales; vise-menu.asi parked in plugins/.disabled so two
        # trainer menus never fight), ViceHook from the VISE bundle only, and
        # larp-exit-game in mods/. Layout mirrors Install-VISE -Menu kerosene-only.
        mods_dir = bundle / "mods"
        for cid in ("vise", "larp-exit-game"):
            mc = manifest["components"][cid]
            mp = mods_dir / mc["file"]
            if not mp.exists() or sha256_of(mp) != mc["sha256"]:
                raise SystemExit(f"{mp} missing or SHA-256 mismatch; run scripts/fetch_mods.py")
            (packages / mc["file"]).write_bytes(mp.read_bytes())
        import io
        with zipfile.ZipFile(mods_dir / manifest["components"]["vise"]["file"]) as z:
            names = z.namelist()
            root = names[0].split("/")[0] + "/"
            for name in names:
                if name.endswith("/") or not name.startswith(root):
                    continue
                rel = name[len(root):]
                if rel.startswith(("sdk/", "tools/", "optional/", "docs/")) or rel in (
                        "Install-VISE.cmd", "Install-VISE.ps1", "Install-VISE.sh", "SHA256SUMS.txt"):
                    continue
                if rel == "plugins/vise-menu.asi":
                    rel = "plugins/.disabled/vise-menu.asi"
                dest = runner_dir / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(z.read(name))
            kerosene = zipfile.ZipFile(io.BytesIO(z.read(root + "optional/kerosene.zip")))
            for name in kerosene.namelist():
                if name.endswith("/") or not name.startswith("mods/"):
                    continue
                dest = runner_dir / "plugins" / name[len("mods/"):]
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(kerosene.read(name))
        # VISE/Kerosene offline + overlay settings (installer defaults).
        vise_ini = runner_dir / "vise.ini"
        text = vise_ini.read_text(encoding="utf-8")
        if "enable_overlay" not in text:
            vise_ini.write_text(text + "enable_overlay = true\n", encoding="utf-8")
        (runner_dir / "ViceHook.ini").write_text("[keys]\nreload_key=145\n", encoding="utf-8")
        ksettings = runner_dir / "plugins" / "Kerosene" / "settings.ini"
        if not ksettings.exists():
            ksettings.write_text(
                "; Written by offline bundle. menu_key=auto keeps Kerosene's F4 binding.\n"
                "menu_key=auto\nupdate_check=0\n", encoding="utf-8")
        exit_dll = runner_dir / "mods" / "larp_exit_game.dll"
        exit_dll.parent.mkdir(parents=True, exist_ok=True)
        exit_dll.write_bytes((mods_dir / "larp_exit_game.dll").read_bytes())
        for rel in ("xinput1_4.dll", "vise_core.dll", "ViceHook.dll", "vise.ini",
                    "plugins/Kerosene.asi", "plugins/.disabled/vise-menu.asi",
                    "mods/larp_exit_game.dll"):
            if not (runner_dir / rel).exists():
                raise SystemExit(f"bundle missing preinstalled mod file {rel}")
        # Bundle manifest lists only what is actually inside.
        manifest["components"] = {cid: manifest["components"][cid]
                                  for cid in ("vodka-continued", "vise", "larp-exit-game")}
    for cid, comp in manifest.get("components", {}).items():
        if not comp.get("file"):
            continue
        if args.fetch_packages and not args.vodka_bundle and comp.get("assetUrl"):
            dest = packages / comp["file"]
            print(f"fetch {cid}: {comp['assetUrl']}")
            fetch(comp["assetUrl"], dest)
            actual = sha256_of(dest)
            if comp.get("sha256") and actual != comp["sha256"]:
                raise SystemExit(f"SHA-256 mismatch for {comp['file']}: {actual} != {comp['sha256']}")
            comp["sha256"] = actual
            comp["size"] = dest.stat().st_size
    manifest_text = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    (packages / "manifest.json").write_text(manifest_text, encoding="utf-8")
    (stage / "manifest.json").write_text(manifest_text, encoding="utf-8")
    if not args.fetch_packages and not args.vodka_bundle:
        (packages / "PUT-PACKAGES-HERE.txt").write_text(
            "Download the files listed in manifest.json from their sourceUrl and put them in this folder.\n"
            "把 manifest.json 中列出的文件按 sourceUrl 下载后放进这个文件夹。\n", encoding="utf-8")

    # Human readme for this language.
    readme = ROOT / "packaging" / ("README-zh.txt" if args.lang == "zh-CN" else "README-en.txt")
    (stage / readme.name).write_text(
        readme.read_text(encoding="utf-8").replace("{VERSION}", args.version), encoding="utf-8")

    # Hash list of everything in the zip, then the zip itself.
    sums = []
    for item in sorted(stage.rglob("*")):
        if item.is_file():
            sums.append(f"{sha256_of(item)}  {item.relative_to(stage).as_posix()}")
    (stage / "SHA256SUMS.txt").write_text("\n".join(sums) + "\n", encoding="utf-8")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for item in sorted(stage.rglob("*")):
            if item.is_file():
                z.write(item, item.relative_to(stage).as_posix())
    print(f"wrote {out} ({out.stat().st_size} bytes, lang={args.lang})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
