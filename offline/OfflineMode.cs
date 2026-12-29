// SPDX-License-Identifier: GPL-3.0-only
// Offline mode for the AmericasLauncher offline fork.
// Added by patches/0001-offline-mode.patch; this file is the source of truth
// in the patch repository and is copied into the upstream tree by the patch.
//
// Behaviour is driven by marker files next to AmericasLauncher.exe, so the
// Chinese and English packages are built from identical binaries:
//   offline.txt          -> offline mode on (no network access at all)
//   default-language.txt -> first-run UI language, e.g. "zh-CN" or "en"
//   packages/manifest.json + packages/*.zip -> bundled local runner/mod packs
using System.IO;
using System.Security.Cryptography;
using System.Text.Json;

namespace AmericasLauncher.Services;

public static class OfflineMode
{
    private static string InstallDir => LauncherUpdateService.InstallDir;

    /// <summary>True when offline.txt sits next to the exe (the offline packages always ship it).</summary>
    public static readonly bool Enabled = File.Exists(Path.Combine(InstallDir, "offline.txt"));

    /// <summary>First-run language from default-language.txt ("zh-CN" in the Chinese package, "en" otherwise).</summary>
    public static string DefaultLanguage
    {
        get
        {
            try
            {
                var path = Path.Combine(InstallDir, "default-language.txt");
                if (File.Exists(path))
                {
                    var lang = File.ReadAllText(path).Trim();
                    if (lang.Length > 0) return lang;
                }
            }
            catch (Exception ex) when (ex is IOException or UnauthorizedAccessException) { }
            return "en";
        }
    }

    public static string PackagesDir => Path.Combine(InstallDir, "packages");

    /// <summary>Clear, user-facing offline error. Never falls back to the network.</summary>
    public static InvalidOperationException Error(string what) => new(
        $"Offline build: {what} is disabled and no network access was attempted. " +
        $"Put the required package into the \"packages\" folder next to AmericasLauncher.exe " +
        $"(see packages/manifest.json), or use the online build. / " +
        $"离线版：{what} 已禁用，未尝试联网。请把所需安装包放入 exe 旁的 packages 文件夹（见 packages/manifest.json），或改用在线版。");

    /// <summary>One bundled package entry from packages/manifest.json.</summary>
    public sealed record LocalPackage(string Id, string Version, string File, string Sha256, long Size, string SourceUrl);

    private static List<LocalPackage>? _packages;

    /// <summary>Packages listed in packages/manifest.json (empty when the file is missing or unreadable).</summary>
    public static IReadOnlyList<LocalPackage> Packages
    {
        get
        {
            if (_packages != null) return _packages;
            var list = new List<LocalPackage>();
            try
            {
                var path = Path.Combine(PackagesDir, "manifest.json");
                if (File.Exists(path))
                {
                    using var doc = JsonDocument.Parse(File.ReadAllText(path));
                    if (doc.RootElement.TryGetProperty("components", out var components) &&
                        components.ValueKind == JsonValueKind.Object)
                    {
                        foreach (var entry in components.EnumerateObject())
                        {
                            var c = entry.Value;
                            var file = Text(c, "file");
                            if (file.Length == 0) continue;
                            list.Add(new LocalPackage(
                                entry.Name,
                                Text(c, "version"),
                                file,
                                Text(c, "sha256").ToLowerInvariant(),
                                c.TryGetProperty("size", out var s) && s.TryGetInt64(out var n) ? n : 0,
                                Text(c, "sourceUrl")));
                        }
                    }
                }
            }
            catch (Exception ex) when (ex is IOException or UnauthorizedAccessException or JsonException) { }
            return _packages = list;
        }
    }

    private static string Text(JsonElement el, string name) =>
        el.TryGetProperty(name, out var v) && v.ValueKind == JsonValueKind.String ? v.GetString() ?? "" : "";

    /// <summary>
    /// Finds a bundled package for a download URL (matched by file name) or an
    /// "offline://packages/&lt;file&gt;" pseudo-URL produced by the local release list.
    /// </summary>
    public static LocalPackage? FindForUrl(string url)
    {
        var name = url.StartsWith("offline://", StringComparison.OrdinalIgnoreCase)
            ? Path.GetFileName(url["offline://".Length..].Trim('/'))
            : Path.GetFileName(Uri.TryCreate(url, UriKind.Absolute, out var uri) ? uri.AbsolutePath : url);
        if (name.Length == 0) return null;
        return Packages.FirstOrDefault(p =>
            string.Equals(Path.GetFileName(p.File), name, StringComparison.OrdinalIgnoreCase));
    }

    /// <summary>
    /// Copies a bundled package to <paramref name="destination"/>, verifying its
    /// SHA-256 against packages/manifest.json when one is recorded.
    /// Returns false when no matching local package exists.
    /// </summary>
    public static bool TryCopyLocalPackage(string url, string destination, Action<long, long?>? progress = null)
    {
        var package = FindForUrl(url);
        if (package == null) return false;
        var source = Path.Combine(PackagesDir, package.File);
        if (!File.Exists(source))
            throw Error($"local package {package.File} (listed in manifest.json but missing on disk)");

        if (package.Sha256.Length == 64)
        {
            using var stream = File.OpenRead(source);
            var actual = Convert.ToHexString(SHA256.HashData(stream)).ToLowerInvariant();
            if (actual != package.Sha256)
                throw new InvalidDataException(
                    $"Local package {package.File} does not match the SHA-256 in packages/manifest.json " +
                    $"({actual} != {package.Sha256}), so it was not installed. / 本地包 {package.File} 与 manifest.json 中的 SHA-256 不一致，已拒绝安装。");
        }

        Directory.CreateDirectory(Path.GetDirectoryName(destination)!);
        File.Copy(source, destination, overwrite: true);
        progress?.Invoke(new FileInfo(destination).Length, new FileInfo(destination).Length);
        return true;
    }

    /// <summary>
    /// Preinstalled Vodka Continued inside the bundle (runners/vodka-continued next to the exe,
    /// runtime files already beside vodka-continued.exe), or null when this package has none.
    /// RunnerService points VodkaContinuedRoot here in offline mode, so the runner shows as
    /// installed on first start and no Install step is needed.
    /// </summary>
    public static string? BundledVodkaContinuedDir
    {
        get
        {
            if (!Enabled) return null;
            var dir = Path.Combine(InstallDir, "runners", "vodka-continued");
            return File.Exists(Path.Combine(dir, "vodka-continued.exe")) ? dir : null;
        }
    }

    /// <summary>True when packages/runtimes.json + packages/runtimes/ ship in this package.</summary>
    public static bool HasBundledRuntimes =>
        Enabled && File.Exists(Path.Combine(PackagesDir, "runtimes.json")) &&
        (Directory.Exists(Path.Combine(PackagesDir, "runtimes")) || BundledVodkaContinuedDir != null);

    /// <summary>
    /// Offline replacement for Vodka's scripts/get-runtimes.ps1 download: copies the requested
    /// runtime components from packages/runtimes/ into <paramref name="destination"/> (the folder
    /// of the runner exe), verifying every file's SHA-256 against packages/runtimes.json first.
    /// A component that is not bundled is a clear offline error, never a download.
    /// </summary>
    public static bool InstallBundledRuntimes(string[] keys, string destination, Action<string> log)
    {
        var manifestPath = Path.Combine(PackagesDir, "runtimes.json");
        if (!File.Exists(manifestPath))
        {
            log("[!!] Offline build: no bundled runtimes (packages/runtimes.json missing). / 离线版：包内没有运行库。");
            return false;
        }
        using var doc = JsonDocument.Parse(File.ReadAllText(manifestPath));
        if (!doc.RootElement.TryGetProperty("components", out var components))
        {
            log("[!!] Offline build: packages/runtimes.json has no components. / 离线版：runtimes.json 无组件列表。");
            return false;
        }
        Directory.CreateDirectory(destination);
        foreach (var key in keys)
        {
            if (!components.TryGetProperty(key, out var component) ||
                !component.TryGetProperty("files", out var files))
            {
                log($"[!!] Offline build: runtime {key} is not bundled in this package. / 离线版：运行库 {key} 未包含在本包内。");
                return false;
            }
            var label = Text(component, "label");
            log($"=== Runtime (offline bundle): {(label.Length > 0 ? label : key)} ===");
            foreach (var file in files.EnumerateArray())
            {
                var rel = Text(file, "path").Replace('/', Path.DirectorySeparatorChar);
                var sha = Text(file, "sha256").ToLowerInvariant();
                // Source: packages/runtimes/ when shipped, else the preinstalled
                // runner folder (the bundle keeps one copy, beside the exe).
                var source = Path.Combine(PackagesDir, "runtimes", rel);
                if (!File.Exists(source) && BundledVodkaContinuedDir is { } bundled)
                    source = Path.Combine(bundled, rel);
                if (!File.Exists(source))
                {
                    log($"[!!] Bundled runtime file missing: {Text(file, "path")}");
                    return false;
                }
                if (sha.Length == 64)
                {
                    using var stream = File.OpenRead(source);
                    var actual = Convert.ToHexString(SHA256.HashData(stream)).ToLowerInvariant();
                    if (actual != sha)
                    {
                        log($"[!!] Bundled runtime file {Text(file, "path")} SHA-256 mismatch ({actual} != {sha}); not installed.");
                        return false;
                    }
                }
                var target = Path.Combine(destination, rel);
                Directory.CreateDirectory(Path.GetDirectoryName(target)!);
                if (!string.Equals(Path.GetFullPath(source), Path.GetFullPath(target), StringComparison.OrdinalIgnoreCase))
                    File.Copy(source, target, overwrite: true);
                log($"[ok] {Text(file, "path")}");
            }
        }
        log("[ok] Runtime files installed from the offline bundle. / 运行库已从离线包内安装。");
        return true;
    }
}
