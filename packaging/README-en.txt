Americas Launcher Offline (English) {VERSION}
==============================================

Offline build of AmericasLauncher (isaac-btw/AmericasLauncher, GPL-3.0):
English by default, portable mode (all data lives in LauncherData next to the
exe), and no network access at all.

How to use
1. Unzip into any writable folder (not Program Files).
2. Run AmericasLauncher.exe and point it at your own game folder in Settings.
3. Runner/mod installs only read local packages from the packages/ folder:
   - If the zip is present, its SHA-256 is verified against
     packages/manifest.json before installing.
   - If it is missing, you get a clear offline error naming the package;
     nothing is downloaded. Fetch the file listed in manifest.json from its
     sourceUrl and drop it into packages/.

Notes
- No startup update check; Port Status and online mod browsing are disabled.
- The game itself is not included; bring your own legally owned copy.
- First run of a runner still compiles shaders on your machine (bound to your
  GPU/driver, cannot be pre-bundled).
- To update, unzip the new offline package into a new folder and copy saves /
  settings from the old LauncherData as needed. Keep the old folder to roll back.
- File hashes: SHA256SUMS.txt. Component versions and sources: manifest.json.

vodka-bundle edition (preinstalled, ready to play)
- Vodka Continued 1.1.3 stable is preinstalled (runners/vodka-continued/) with all
  runtime files (D3D12/SDL3/DLSS/DLSSRR/DLSSINT8/Streamline/MFG/FSR/XeSS/Reflex
  LateWarp) already beside vodka-continued.exe, so the Runtime page shows them
  installed. The runner is preselected, auto-update/startup checks are off, and
  all data stays inside the package (portable mode).
- You only need three steps:
  1. Unzip into any writable folder (not Program Files) and run AmericasLauncher.exe;
  2. In Settings, pick your game folder, then game_scarlett_master.exe inside it;
  3. Go back Home and press Play.
- packages/ keeps the original vodka-continued zip and the runtime manifest
  (runtimes.json with per-file sources and SHA-256); reinstalls copy from the preinstalled runner folder and are
  local and hash-verified, never downloaded.
- Runtimes include NVIDIA DLSS/Streamline binaries whose redistribution is
  license-restricted; this bundle is for internal use. See packages/runtimes.json
  and the LICENSE files in the runtime folders.
- DLSS 5 Neural Rendering (experimental, ~745 MB) is not included; the launcher's
  own "Download all" excludes it too.
