#!/usr/bin/env python3
"""Regenerate patches/0001-offline-mode.patch from an upstream checkout.

Usage: python3 scripts/generate_patch.py /path/to/AmericasLauncher

This only reads upstream source as text and writes a unified diff; it never
executes upstream code. Every edit is anchored on an exact upstream snippet:
if upstream changed that snippet, generation fails loudly instead of
producing a patch that silently does the wrong thing. That failure is the
signal to rebase the offline changes by hand.
"""
import difflib
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = "src/AmericasLauncher"


def replace_once(text: str, old: str, new: str, where: str) -> str:
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"ANCHOR FAILED in {where}: expected exactly 1 match, found {count}:\n{old!r}")
    return text.replace(old, new, 1)


def edits(upstream: pathlib.Path):
    """Yield (relative path, original text, modified text)."""
    def read(rel):
        return (upstream / rel).read_text(encoding="utf-8")

    # 1. New file: the whole offline implementation lives in one place.
    offline_cs = (ROOT / "offline" / "OfflineMode.cs").read_text(encoding="utf-8")
    yield f"{SRC}/Services/OfflineMode.cs", "", offline_cs

    # 2. Default UI language comes from default-language.txt (zh-CN / en package).
    rel = f"{SRC}/Models/AppConfig.cs"
    text = read(rel)
    text = replace_once(
        text,
        "using System.Text.Json;\nusing System.Text.Json.Serialization;\n",
        "using System.Text.Json;\nusing System.Text.Json.Serialization;\nusing AmericasLauncher.Services;\n",
        rel,
    )
    text = replace_once(
        text,
        '    public string Language { get; set; } = "en";',
        "    // Offline fork: first-run language from default-language.txt next to the exe (zh-CN / en package).\n"
        "    public string Language { get; set; } = OfflineMode.DefaultLanguage;",
        rel,
    )
    yield rel, read(rel), text

    # 3. No startup self-update check, and the manual check explains itself.
    rel = f"{SRC}/MainWindow.xaml.cs"
    text = read(rel)
    text = replace_once(
        text,
        "    private async Task AutoCheckUpdateAsync()\n    {\n",
        "    private async Task AutoCheckUpdateAsync()\n    {\n"
        "        // Offline fork: never check for launcher updates on startup.\n"
        "        if (OfflineMode.Enabled) return;\n",
        rel,
    )
    text = replace_once(
        text,
        "    private async void CheckLauncherUpdate_Click(object sender, RoutedEventArgs e)\n    {\n",
        "    private async void CheckLauncherUpdate_Click(object sender, RoutedEventArgs e)\n    {\n"
        "        // Offline fork: manual update checks are disabled too; say so instead of going online.\n"
        "        if (OfflineMode.Enabled)\n"
        "        {\n"
        "            LauncherUpdateStatusText.Text = \"Offline build: update checks are disabled. / 离线版：已禁用更新检查。\";\n"
        "            return;\n"
        "        }\n",
        rel,
    )
    # 3b. Global mod likes (v3.6.13): InitializeModLikes force-fetches counts
    #     from Cloudflare Workers on startup; never initialize it offline.
    text = replace_once(
        text,
        "        InitializeModLikes();\n",
        "        // Offline fork: mod likes sync with Cloudflare on startup; skip entirely.\n"
        "        if (!OfflineMode.Enabled) InitializeModLikes();\n",
        rel,
    )
    yield rel, read(rel), text

    # 4. Port Status tab: no PortWatch fetch.
    rel = f"{SRC}/Services/PortStatusService.cs"
    text = read(rel)
    text = replace_once(
        text,
        "    internal static async Task<string> DownloadAsync(CancellationToken ct = default)\n    {\n",
        "    internal static async Task<string> DownloadAsync(CancellationToken ct = default)\n    {\n"
        "        // Offline fork: Port Status stays empty instead of fetching portwatch-vi.xyz.\n"
        "        if (OfflineMode.Enabled) throw OfflineMode.Error(\"Port Status\");\n",
        rel,
    )
    yield rel, read(rel), text

    # 5. Mods online browsing/downloading (PortWatch catalogue): disabled.
    rel = f"{SRC}/Services/PortwatchClient.cs"
    text = read(rel)
    text = replace_once(
        text,
        "    internal async Task<PortwatchCatalog> FetchAsync(CancellationToken token)\n    {\n",
        "    internal async Task<PortwatchCatalog> FetchAsync(CancellationToken token)\n    {\n"
        "        // Offline fork: online mod browsing is disabled; install mods from local files instead.\n"
        "        if (OfflineMode.Enabled) throw OfflineMode.Error(\"online mod browsing\");\n",
        rel,
    )
    yield rel, read(rel), text

    # 6. Release lists (incl. vodka-continued from gtahub): served from the
    #    bundled packages/manifest.json instead of the GitHub/Forgejo API.
    rel = f"{SRC}/Services/GitHubReleases.cs"
    text = read(rel)
    text = replace_once(
        text,
        "using System.Text.Json;\n",
        "using System.IO;\nusing System.Text.Json;\n",
        rel,
    )
    text = replace_once(
        text,
        "    public static async Task<IReadOnlyList<Release>> ListAsync(RunnerProfile profile, CancellationToken ct = default)\n    {\n",
        "    public static async Task<IReadOnlyList<Release>> ListAsync(RunnerProfile profile, CancellationToken ct = default)\n    {\n"
        "        // Offline fork: the only \"releases\" are the packages bundled in packages/ (see manifest.json).\n"
        "        // ReleaseDownload.DownloadAsync resolves the offline:// URL to the local file and verifies its SHA-256.\n"
        "        if (OfflineMode.Enabled)\n"
        "        {\n"
        "            return OfflineMode.Packages\n"
        "                .Where(p => string.Equals(p.Id, profile.Id, StringComparison.OrdinalIgnoreCase))\n"
        "                .Select(p => new Release(p.Version, false,\n"
        "                    new Asset(Path.GetFileName(p.File), \"offline://packages/\" + Path.GetFileName(p.File), p.Size)))\n"
        "                .ToList();\n"
        "        }\n",
        rel,
    )
    yield rel, read(rel), text

    # 7. Every release-file download: local package first, clear offline
    #    error instead of any network access.
    rel = f"{SRC}/Services/ReleaseDownload.cs"
    text = read(rel)
    text = replace_once(
        text,
        "        Action<long, long?>? progress = null, CancellationToken ct = default)\n    {\n",
        "        Action<long, long?>? progress = null, CancellationToken ct = default)\n    {\n"
        "        // Offline fork: install from the bundled packages/ folder (SHA-256 verified against\n"
        "        // packages/manifest.json). A missing package is a clear offline error, never a download.\n"
        "        if (OfflineMode.Enabled)\n"
        "        {\n"
        "            if (OfflineMode.TryCopyLocalPackage(url, file, progress)) return;\n"
        "            throw OfflineMode.Error($\"downloading {Path.GetFileName(url)}\");\n"
        "        }\n",
        rel,
    )
    yield rel, read(rel), text

    # 8. Preinstalled Vodka Continued: in the bundle package the runner (with its
    #    runtime files) ships unpacked in runners/vodka-continued next to the exe,
    #    so first start already shows it installed - no Install step, no download.
    rel = f"{SRC}/Services/RunnerService.cs"
    text = read(rel)
    text = replace_once(
        text,
        "    public static string VodkaContinuedRoot => RunnerInstallPaths.Resolve(RunnerIds.VodkaContinued,\n"
        "        DefaultVodkaContinuedRoot, VodkaContinuedDir);\n",
        "    // Offline fork: a bundled preinstalled copy (runners/vodka-continued) wins over the\n"
        "    // LocalAppData default, keeping runner, runtimes, data and cache inside the package.\n"
        "    // Explicit/configured locations still win via RunnerInstallPaths.Resolve.\n"
        "    public static string VodkaContinuedRoot => RunnerInstallPaths.Resolve(RunnerIds.VodkaContinued,\n"
        "        OfflineMode.BundledVodkaContinuedDir ?? DefaultVodkaContinuedRoot, VodkaContinuedDir);\n",
        rel,
    )
    yield rel, read(rel), text

    # 9. Runtime files (D3D12/DLSS/Streamline/...): offline, install from the
    #    bundled packages/runtimes/ tree with SHA-256 verification instead of
    #    running get-runtimes.ps1 downloads. DownloadVodkaRuntimesAsync is the
    #    single choke point (Runtime dialog, Runtime page, pre-launch D3D12).
    rel = f"{SRC}/MainWindow.Vodka.cs"
    text = read(rel)
    text = replace_once(
        text,
        "        _runtimeDownloads++;\n"
        "        try { return await RunVodkaRuntimeDownloadAsync(profile, keys, Report, destination); }\n",
        "        _runtimeDownloads++;\n"
        "        try\n"
        "        {\n"
        "            // Offline fork: copy bundled runtime files (packages/runtimes, SHA-256 verified)\n"
        "            // beside the runner exe; never run the downloading get-runtimes.ps1.\n"
        "            if (OfflineMode.Enabled)\n"
        "            {\n"
        "                var dir = destination ?? VodkaOutputDir(profile);\n"
        "                if (dir == null) { Report(\"[!!] Install the runner first. / 请先安装 runner。\"); return false; }\n"
        "                return OfflineMode.InstallBundledRuntimes(keys, dir, Report);\n"
        "            }\n"
        "            return await RunVodkaRuntimeDownloadAsync(profile, keys, Report, destination);\n"
        "        }\n",
        rel,
    )
    # The Runtime dialog greys its buttons when the source checkout (and its
    # get-runtimes.ps1) is absent; bundled runtimes make them usable offline.
    text = replace_once(
        text,
        "            var hasSource = IsBogdy(profile) || isSuspect\n"
        "                ? dir != null\n"
        "                : File.Exists(Path.Combine(RuntimeScriptRoot(profile), \"scripts\", \"get-runtimes.ps1\"));\n",
        "            var hasSource = OfflineMode.HasBundledRuntimes || (IsBogdy(profile) || isSuspect\n"
        "                ? dir != null\n"
        "                : File.Exists(Path.Combine(RuntimeScriptRoot(profile), \"scripts\", \"get-runtimes.ps1\")));\n",
        rel,
    )
    yield rel, read(rel), text


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    upstream = pathlib.Path(sys.argv[1])
    chunks = []
    for rel, original, modified in edits(upstream):
        diff = difflib.unified_diff(
            original.splitlines(keepends=True),
            modified.splitlines(keepends=True),
            fromfile="/dev/null" if original == "" else f"a/{rel}",
            tofile=f"b/{rel}",
            n=3,
        )
        body = "".join(diff)
        if not body:
            raise SystemExit(f"empty diff for {rel}")
        header = f"diff --git a/{rel} b/{rel}\n"
        if original == "":
            header += "new file mode 100644\n"
        chunks.append(header + body)
    out = ROOT / "patches" / "0001-offline-mode.patch"
    out.write_text("".join(chunks), encoding="utf-8")
    print(f"wrote {out} ({out.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
