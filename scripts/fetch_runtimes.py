#!/usr/bin/env python3
"""Fetch Vodka Continued runtime files for the offline bundle.

Mirrors scripts/get-runtimes.ps1 inside vodka-continued 1.1.3
(vodka-continued-win64.zip, SHA-256 1354c980...): same pinned publisher URLs,
same per-file SHA-256. Every archive and file is verified; any mismatch
aborts. Output tree mirrors the install layout next to vodka-continued.exe:

  <out>/runtimes/<Folder>/<file>   (SDL3.dll at the root)
  <out>/runtimes.json              component/file/hash/source manifest

DLSS 5 Neural Rendering is intentionally excluded: experimental, ~745 MB,
and the launcher's own "Download all" excludes it too.
"""
import argparse
import hashlib
import io
import json
import pathlib
import urllib.request
import zipfile

DLSS = "https://github.com/NVIDIA/DLSS/raw/9981c6350dc58c0ce21f024fd65e31e851c31689"
FSR = ("https://github.com/GPUOpen-LibrariesAndSDKs/FidelityFX-SDK/raw/"
       "7539ae8b6568ad29ed78a753404351daf3b5cca7/Kits/FidelityFX")

# key -> label, folder ("" = beside exe), license note, archive (url, sha256) or base,
# files: (installed name, sha256, source path inside archive / under base)
RUNTIMES = {
    "D3D12": dict(
        label="Microsoft Direct3D 12 Agility SDK 1.620.2", folder="D3D12",
        license="Microsoft DirectX license (LICENSE.txt in folder); redistributable runtime",
        archive=("https://api.nuget.org/v3-flatcontainer/microsoft.direct3d.d3d12/1.620.2/microsoft.direct3d.d3d12.1.620.2.nupkg",
                 "70489669c2bbeaf318b62d72b0ac3e753d521387bfc848c9763791c4e920bfcc"),
        # Both DLLs: AmericasLauncher's AgilityService.EnsurePinnedRuntimeAsync
        # requires D3D12Core.dll AND d3d12SDKLayers.dll in D3D12/ beside the exe;
        # shipping only the core made first launch download the SDK from nuget.org
        # (seen in real-device test of offline.1, 2026-12-29).
        files=[("D3D12Core.dll", "70a6d47d335b4a15180544c01a35b84474522a369dc582d85fe057313a3aeaa0", "build/native/bin/x64/D3D12Core.dll"),
               ("d3d12SDKLayers.dll", "3140822f550003d322b0a0681e0c40af7364c561296a1d7eeb96b3258c9cd32d", "build/native/bin/x64/d3d12SDKLayers.dll"),
               ("LICENSE.txt", "c30b054818f141f016901bbb6260069bed3bdb0ee30bbad52f389258ec1a50af", "LICENSE.txt"),
               ("LICENSE-CODE.txt", "903df5512f7d02609fed0c780a9b704f5a3eeb6e4d84ebe42a29845c81899a3c", "LICENSE-CODE.txt")]),
    "SDL3": dict(
        label="SDL3 3.4.20", folder="",
        license="zlib license (sdl3-license.txt beside exe)",
        archive=("https://github.com/libsdl-org/SDL/releases/download/release-3.4.20/SDL3-3.4.20-win32-x64.zip",
                 "368bed8b24e44ad9ea372990814f2343fcfb9e468abb7f8f4a3bc146c7304752"),
        files=[("SDL3.dll", "66844f10251cc1c10619ed5d8e4e3224f564900ee6d69ba87d63de782addae40", "SDL3.dll"),
               ("sdl3-license.txt", "1c040b8271b37e5076359f8fd54240e371114112924d2df81ef87c7d6a1dfdfd", "LICENSE.txt")]),
    "DLSS": dict(
        label="NVIDIA DLSS 310.9.16", folder="dlss",
        license="NVIDIA DLSS SDK license (LICENSE.txt in folder); redistribution restricted - internal use bundle",
        base=DLSS,
        files=[("nvngx_dlss.dll", "d00b5b0ab29c3ca101b70c3a5ecb3a01b7ef33766a3383a28a18623083e6123e", "lib/Windows_x86_64/rel/nvngx_dlss.dll"),
               ("LICENSE.txt", "d4216e39ebef5f9b50a6712ebb37beeb5379862a67733a9999c651f21592aaf0", "LICENSE.txt")]),
    "DLSSRR": dict(
        label="NVIDIA DLSS Ray Reconstruction 310.9.16 (optional)", folder="dlss",
        license="NVIDIA DLSS SDK license; redistribution restricted - internal use bundle",
        base=DLSS + "/lib/Windows_x86_64/rel",
        files=[("nvngx_dlssd.dll", "b49435ae346f227feafe7bbe937d88277ea0ee7323975ec06488f377fdb46cee", "nvngx_dlssd.dll")]),
    "DLSSLATEWARP": dict(
        label="NVIDIA Reflex 2 Frame Warp 310.7 (optional)", folder="dlss",
        license="NVIDIA binary via skuza-oss/vodka-runtimes mirror; redistribution restricted - internal use bundle",
        base="https://github.com/skuza-oss/vodka-runtimes/releases/download/latewarp-310.7",
        files=[("nvngx_latewarp.dll", "4cd075c1602458f731480db39c8c84965fb15c36e77c5ecc3304a6c199a893d2", "nvngx_latewarp.dll")]),
    "DLSSINT8": dict(
        label="DLSS INT8 Accelerator 0.4.3-bugfix2 (optional)", folder="dlss-int8",
        license="sdli1995/dlssg_for_sm86 release; see THIRD_PARTY_NOTICES.txt in folder",
        archive=("https://github.com/sdli1995/dlssg_for_sm86/releases/download/0.4.3-bugfix2/dlssg-release-0.4.3-bugfix2-x64.zip",
                 "032735c063d372d52961ca4583d449fa2f800be74d5d6373da3ee9b574bc0860"),
        files=[("dlssg_sm86.dll", "898190fe1521027cd6b3a2a881a2558a993be7dbf9c94ec90c6128e36f634a56", "version.dll"),
               ("dlssg_sm86/backend/sm86_backend.dll", "2e73ff16db16cf75bd9aecfdbe918520c112db4595572602bab0be311e472fdb", "dlssg_sm86/backend/sm86_backend.dll"),
               ("dlssg_sm86/kernels/fg_kernels.dll", "1b98a185873edefbfac0fbc2874b1da85289b84c963d340f87c7cc5e7eaff7b3", "dlssg_sm86/kernels/fg_kernels.dll"),
               ("dlssg_sm86/runtime/nvngx_dlssg.dll", "cadee1aa6db3907babdc3285da2aebc4553d92b89c38ba3eae8abd8bba1bea72", "dlssg_sm86/runtime/nvngx_dlssg.dll"),
               ("dlssg_sm86/sr/nvngx_dlss.dll", "858ccff96360c3098db9264cd6f13d04a027e09b6ce7ad5bbc297570e824b4f2", "dlssg_sm86/sr/nvngx_dlss.dll"),
               ("dlssg_sm86/sr/sr_kernels.dll", "da77fb2ee39137145545511b68a179c85942b32615ddc615dcc4807a9c48801c", "dlssg_sm86/sr/sr_kernels.dll"),
               ("dlssg_sm86/rr/nvngx_dlssd.dll", "8be37e0da7a04852a84e45315f7d231ca59a3c3c71f6b4ea9680e883966b3cbf", "dlssg_sm86/rr/nvngx_dlssd.dll"),
               ("dlssg_sm86/rr/rr_kernels.dll", "66450c1e516c8341323adb95eb4b872b8165ee6bec0edc0c7919368c94d4cc7a", "dlssg_sm86/rr/rr_kernels.dll"),
               ("THIRD_PARTY_NOTICES.txt", "4963071aad4988b4b2323a35eb36ae0fbb23faba3d50be03cf0d85313f5206b9", "THIRD_PARTY_NOTICES.txt")]),
    "Streamline": dict(
        label="NVIDIA Streamline 2.14.16", folder="streamline",
        license="NVIDIA Streamline SDK license (license.txt in folder); redistribution restricted - internal use bundle",
        archive=("https://github.com/NVIDIA-RTX/Streamline/releases/download/v2.14.16/streamline-sdk-v2.14.16.zip",
                 "32041e51db0cab709a271b72a352281b690c2abbd669a827809401a5dd23956b"),
        files=[("sl.interposer.dll", "b1d7395aebd7b9722841d64dcf7433680020b6a8e421f851c16d5ba0c2182edf", "bin/x64/sl.interposer.dll"),
               ("sl.common.dll", "38eea3b4209afc455636ea372b5933d65fcc13becec6c84d101dcfc4d8648f75", "bin/x64/sl.common.dll"),
               ("sl.dlss_g.dll", "3ed9538df724993bea8a050195a6a78b9c8c8a566d5b05ade477aab3c390e90f", "bin/x64/sl.dlss_g.dll"),
               ("sl.reflex.dll", "443577e869352436ff7ec8f4d9c90418d3e95368436ce219261e0f4f07a38122", "bin/x64/sl.reflex.dll"),
               ("sl.pcl.dll", "5698c38e722318681f215c9fe68e45b9bedd51378acc699d8eee26e961e57770", "bin/x64/sl.pcl.dll"),
               ("nvngx_dlssg.dll", "8d59d49b36410dd6b62fef2503a5871d347415bd85d943fa0848563a95dd50c7", "bin/x64/nvngx_dlssg.dll"),
               ("license.txt", "7b6f23e7d6f3ad6292f9308d2b42cdc3d82ae4e9b2abb55f230279d83bedd43d", "license.txt"),
               ("3rd-party-licenses.md", "cb251639994465f31d2178c16acedf1ff4f9cef1c370a09782ed36d4c86c1dca", "3rd-party-licenses.md"),
               ("nvngx_dlss.license.txt", "3027f23ca5a46dd9cb8183fbd522983a86f64d7daac5982912bf9f214671f294", "bin/x64/nvngx_dlss.license.txt"),
               ("reflex.license.txt", "ebf83c07fb3b2939908c3795d887afde3161c89a28ba391724efc784ce1bdabe", "bin/x64/reflex.license.txt")]),
    "MFG": dict(
        label="Universal MFG-Unlocker 1.8.1", folder="mfg",
        license="dashdogy/MFG-Unlocker release binary",
        archive=("https://github.com/dashdogy/MFG-Unlocker/releases/download/v1.8.1/MFGUnlocker-v1.8.1.zip",
                 "76c935760981f9870f63d5d0295ae75d4eeb69c97ccc6bdfc32fcdfab414fd1a"),
        files=[("MFGUnlocker.dll", "9e2173a119684b0352f3390cd762905239ffcc23ad52b1011949700c5d1e8fa7", "MFGUnlocker.dll")]),
    "FSR": dict(
        label="AMD FidelityFX SDK 2.4.0", folder="fsr",
        license="AMD FidelityFX license (LICENSE.md in folder)",
        base=FSR,
        files=[("amd_fidelityfx_loader_dx12.dll", "e2191d3c0828be45eb8affd4e3ec0378f2293adc345b772a7170edcf3b021ecb", "signedbin/amd_fidelityfx_loader_dx12.dll"),
               ("amd_fidelityfx_upscaler_dx12.dll", "aad4fccccb29084a655f9a4f9f613bd22c8c03fb4a0f8840148cc6543b4ccace", "signedbin/amd_fidelityfx_upscaler_dx12.dll"),
               ("amd_fidelityfx_framegeneration_dx12.dll", "e6843252f58b0341a0d80f6a20bc0d840643ee95bc48c22cac08745344577bb6", "signedbin/amd_fidelityfx_framegeneration_dx12.dll"),
               ("LICENSE.md", "32357259b965d6a8001e9e508ba60eda6034027c5923a7d226ffbaff813c2bfb", "docs/license.md")]),
    "XeSS": dict(
        label="Intel XeSS SDK 3.0.2", folder="xess",
        license="Intel XeSS SDK license (LICENSE.txt in folder)",
        archive=("https://github.com/intel/xess/releases/download/v3.0.2/XeSS_SDK_3.0.2.zip",
                 "88b8a373f30e33f3558a77a93e634f11b8132fc3047ea1a8edeead32b8471990"),
        files=[("libxess.dll", "251659dd84a3e84de67c886a4186e01f3eca49b00641906fe38bb6b807e5d5b7", "bin/libxess.dll"),
               ("libxess_fg.dll", "ec5e0c65e075570c6ede72618bb666d0be0c2e10b2ea9762c0fe8cb8e375ab27", "bin/libxess_fg.dll"),
               ("libxell.dll", "d2030dcd694fda8f2ec7e044b13e6db8f0b56d4ba9113a5efad334e3f3ded8c7", "bin/libxell.dll"),
               ("LICENSE.txt", "784be42c39a4a4d03cf85d88e15e59d75828fca773ce45b8dbfffbd7eaf208df", "LICENSE.txt")]),
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "americas-launcher-offline"})
    with urllib.request.urlopen(req, timeout=300) as resp:
        return resp.read()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, help="output dir; gets runtimes/ tree + runtimes.json")
    args = ap.parse_args()
    out = pathlib.Path(args.out)
    tree = out / "runtimes"
    manifest = {"schema": 1, "source": "vodka-continued 1.1.3 scripts/get-runtimes.ps1 pinned URLs/hashes",
                "components": {}}
    total = 0
    for key, rt in RUNTIMES.items():
        # Reuse already-verified files from a previous run instead of refetching.
        cached = []
        for name, want, src in rt["files"]:
            rel = pathlib.PurePosixPath(rt["folder"], name).as_posix() if rt["folder"] else name
            dest = tree / rel
            if dest.exists() and sha256(dest.read_bytes()) == want:
                cached.append({"path": rel, "sha256": want, "size": dest.stat().st_size})
        if len(cached) == len(rt["files"]):
            print(f"{key}: already verified on disk, skipping download")
            manifest["components"][key] = {"label": rt["label"], "license": rt["license"],
                                           "sourceUrl": rt.get("archive", (rt.get("base", ""),))[0],
                                           "files": cached}
            total += sum(e["size"] for e in cached)
            continue
        archive = None
        source_url = rt.get("base", "")
        if "archive" in rt:
            url, want = rt["archive"]
            source_url = url
            print(f"{key}: fetch {url}")
            data = fetch(url)
            if sha256(data) != want:
                raise SystemExit(f"{key} archive SHA-256 mismatch: {sha256(data)} != {want}")
            archive = zipfile.ZipFile(io.BytesIO(data))
        entries = []
        for name, want, src in rt["files"]:
            if archive is not None:
                try:
                    data = archive.read(src)
                except KeyError:
                    raise SystemExit(f"{key}: archive lacks {src}")
            else:
                data = fetch(f"{rt['base']}/{src}")
            if sha256(data) != want:
                raise SystemExit(f"{key}/{name} SHA-256 mismatch: {sha256(data)} != {want}")
            rel = pathlib.PurePosixPath(rt["folder"], name).as_posix() if rt["folder"] else name
            dest = tree / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
            entries.append({"path": rel, "sha256": want, "size": len(data)})
            total += len(data)
            print(f"  ok {rel} ({len(data)} bytes)")
        manifest["components"][key] = {"label": rt["label"], "license": rt["license"],
                                       "sourceUrl": source_url, "files": entries}
    out.mkdir(parents=True, exist_ok=True)
    (out / "runtimes.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"done: {len(RUNTIMES)} components, {total} bytes -> {tree}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
