# AmericasLauncher 离线版（中文）

## ⬇️ 一键下载

**[下载最新中文离线包（约 500MB，解压即用）](https://github.com/alobcn/americas-launcher-offline-cn/releases/latest/download/AmericasLauncher-offline-zh-CN-vodka-bundle.zip)**

备用：[查看全部版本](https://github.com/alobcn/americas-launcher-offline-cn/releases) · [最新版发布页](https://github.com/alobcn/americas-launcher-offline-cn/releases/latest)

下载后三步开玩：

1. 解压 zip，运行 `AmericasLauncher.exe`（默认简体中文、便携模式、完全离线）
2. 设置里选游戏文件夹和 `game_scarlett_master.exe`（游戏本体需自备，本包不含游戏文件）
3. 回主页点启动——vodka-continued、全部运行库、VISE/Kerosene 修改器（F4）、Exit Game 已预装，无需联网、无需再点 Install

> 首次启动着色器编译较慢属正常；账号选择页按**空格**确认 PLAYER。包内含 NVIDIA DLSS/Streamline 等厂商二进制，定位内部使用。

---

把 [AmericasLauncher](https://github.com/isaac-btw/AmericasLauncher)（GPL-3.0）做成**完全离线、默认中文（或英文）、便携模式**的 Windows 包，并用 GitHub Actions **自动追溯上游更新、自动构建发布**中文 vodka-bundle zip（英文为手动选项，默认关）：

- `AmericasLauncher-v<上游版本>-offline.<n>-win-x64-zh-CN-vodka-bundle.zip`（默认简体中文，预装 vodka-continued + 全部运行库 + VISE/Kerosene 修改器 + larp-exit-game，解压选游戏文件夹+exe 直接启动）

## 仓库形态：补丁仓库（不是完整 fork）

本仓库**不包含上游源码**，只包含：

| 路径 | 内容 |
|---|---|
| `patches/0001-offline-mode.patch` | 全部离线化改动（7 个文件，其中 1 个新增文件） |
| `offline/OfflineMode.cs` | 离线逻辑的源文件（补丁的源头，便于审查与再生成） |
| `manifest.json` | 锁定的上游版本 + 各 runner/mod 组件版本、来源、文件、SHA-256 |
| `scripts/track_versions.py` | 检测上游与组件最新 Release，更新 manifest |
| `scripts/generate_patch.py` | 从上游检出重新生成补丁（锚点对不上就大声失败） |
| `scripts/verify_patches.py` | 内存中验证补丁能干净 apply 到上游（只读文本，不执行上游代码） |
| `scripts/make_package.py` | 组装离线 zip（--vodka-bundle 预装 runner/运行库/修改器） |
| `scripts/fetch_runtimes.py` / `scripts/fetch_mods.py` | 按钉版 URL+SHA-256 拉运行库与 VISE/larp-exit-game |
| `.github/workflows/track-upstream.yml` | 每 6 小时追溯更新 → 提交 manifest → 触发构建 |
| `.github/workflows/build-release.yml` | windows-latest 构建中文 vodka-bundle 并发布 Release |

选补丁形态的理由：上游日更频繁（一天多个 Release 是常态），完整 fork 的 merge/rebase 冲突面是整个 10 万行代码库；补丁形态把冲突面压缩到 7 个文件、约 10 处锚点，CI 里 `git apply --check` 一失败就明确报错停发，不会静默发坏包。代价是补丁冲突时需要人工 rebase（见下）。

## 离线化改了什么

全部由 exe 旁的标记文件驱动，中英文包共用同一份二进制：

- `offline.txt`：离线模式开关（离线包必带）
- `default-language.txt`：首次启动语言（`zh-CN` / `en`），之后用户在设置里改的语言优先
- `portable.txt` + 预设 `LauncherData/AmericasLauncher/config.json`：便携模式，关自动更新

代码改动（`patches/0001-offline-mode.patch`）：

1. **新增 `Services/OfflineMode.cs`**：离线开关、默认语言、`packages/manifest.json` 解析、本地包查找与 SHA-256 校验、统一的离线报错文案（中英双语）。
2. **`Models/AppConfig.cs`**：默认语言改为读 `default-language.txt`。
3. **`MainWindow.xaml.cs`**：启动不查自更新；手动点“检查更新”直接提示离线禁用，不联网。
4. **`Services/PortStatusService.cs`**：Port Status 不再拉 portwatch-vi.xyz，离线报错。
5. **`Services/PortwatchClient.cs`**：Mods 在线浏览/下载禁用（本地文件装 mod 不受影响）。
6. **`Services/GitHubReleases.cs`**：Release 列表（包括 vodka-continued 从 git.gtahub.st 拉 zip 的路径）改由 `packages/manifest.json` 提供本地条目，不再调 GitHub/Forgejo API。
7. **`Services/ReleaseDownload.cs`**：所有 release 文件下载改为先读包内 `packages/` 本地 zip 并校验 SHA-256；本地没有就明确报“离线缺少哪个包”，绝不联网。

未覆盖的联网路径（已知限制）：源码型 runner 的 `git clone` + 本地编译、winget 装构建工具、Darner/Tequila/Coroq 等自有下载逻辑不在上述 7 处之内——离线包的定位是**预编译包安装**，请优先使用 `packages/` 里已有的 zip 型 runner（如 vodka-continued、LarpCity、Tequila）；点到源码型安装时仍可能尝试联网并失败。后续可按同一模式逐个加离线守卫。

## 自动追溯与发布如何工作

1. `track-upstream.yml` 每 6 小时（及手动触发）运行 `track_versions.py --check`，比对：
   - 上游 AmericasLauncher 最新 Release；
   - vodka-continued、LarpCity、Darner、Homestead（git.gtahub.st Forgejo API）；
   - Tequila、Kerosene、VISE、larp-exit-game（GitHub API）。
2. 有变化 → 更新并提交 `manifest.json` → 显式 dispatch `build-release.yml`（GITHUB_TOKEN 的 push 不会触发其他 workflow，所以必须显式 dispatch）。
3. `build-release.yml` 在 windows-latest 上：按 manifest 锁定的 tag clone 上游 → `verify_patches.py` + `git apply --check` 验证补丁 → apply → .NET 8 自包含单文件 publish → 拉 vodka-continued 包 + `fetch_runtimes.py` 运行库 + `fetch_mods.py`（VISE/larp-exit-game），全部 SHA-256 校验 → 组装中文 vodka-bundle zip（`include_english` 打开才加英文）→ 创建 GitHub Release。bundle 约 500MB，低于 GitHub 单资产 2GB 上限；只有 WebDAV/Cloudflare 这类限单文件大小的镜像才需要分卷。
4. 版本号规则：`v<上游版本>-offline.<rev>`，如上游 v3.6.5 → `v3.6.5-offline.1`；同一上游版本重发时手动触发并把 `offline_rev` 加一。

bundle 内含 NVIDIA DLSS/Streamline 等厂商二进制，再分发受其许可证限制，定位内部使用；VISE 为 MIT、larp-exit-game 为 GPL-3.0、Kerosene 见包内 licenses。

## 推到 GitHub 后需要做的事

先在 GitHub 建一个**空仓库**（不要勾选初始化 README/LICENSE），然后：

```bash
cd americas-launcher-offline
git remote add origin https://github.com/<你的账号>/americas-launcher-offline.git
git push -u origin main
```

若拿到的是 git bundle 文件，先恢复出仓库再按上面推送：

```bash
git clone americas-launcher-offline.bundle americas-launcher-offline
cd americas-launcher-offline
git remote set-url origin https://github.com/<你的账号>/americas-launcher-offline.git
git push -u origin main
```

1. 仓库 Settings → Actions → General：确认 Actions 已启用；Workflow permissions 设为 **Read and write**（track 需要提交 manifest 并 dispatch 构建，build 需要创建 Release）。
2. 手动跑一次：Actions → **Track upstream** → Run workflow；或直接 Actions → **Build & release offline packages** → Run workflow（可填 `offline_rev`、是否加英文包）。
3. 之后每 6 小时自动追溯；有新版自动出 Release。补丁冲突时 build 会失败并在日志里指出文件——本地 clone 新上游、改 `offline/OfflineMode.cs` 或 `scripts/generate_patch.py` 的锚点、重新生成补丁后推送即可：

```bash
git clone --depth 1 --branch <新tag> https://github.com/isaac-btw/AmericasLauncher.git /tmp/upstream
python3 scripts/generate_patch.py /tmp/upstream
python3 scripts/verify_patches.py /tmp/upstream
```

## 验证状态（如实标注）

- **实机验证通过（2026-12-29，Kris，RTX 3080 Ti，Series S 模式）**：v3.6.8-offline.1 中文 vodka-bundle 解压、选游戏文件夹 + `game_scarlett_master.exe` 后成功进游戏（账号选择页按空格过）。
- offline.1 唯一离线漏洞：首次启动日志出现 `Downloading the D3D12 Agility SDK 1.620.2 (nuget.org)`。根因是预置只带了 `D3D12/D3D12Core.dll`，而上游 `AgilityService.EnsurePinnedRuntimeAsync` 要求 `D3D12Core.dll` 与 `d3d12SDKLayers.dll` 两个都在，缺一个就联网补。**offline.2 已修复**：`fetch_runtimes.py` 补齐 `d3d12SDKLayers.dll`（哈希校验），`make_package.py` 打包时强制校验全部启动标记文件，缺失直接停发。其余运行库标记（SDL3/DLSS/Streamline/FSR/XeSS 等）逐项核对均已预置，无其他二次下载点。
- offline.2 新增预装修改器：VISE v1.2.1 loader + 其离线 Kerosene（唯一默认修改器，游戏内 **F4** 开菜单，简体中文；VISE 自带菜单 vise-menu.asi 已禁用避免双菜单打架，ViceHook 只用 VISE 包内版本不混装），及 larp-exit-game v0.1.1（暂停菜单 Exit Game 真退出，`LARP_EXIT_GAME=0` 可禁用）。VISE/Kerosene 与 vodka-continued 1.1.3 的兼容为安装脚本识别 + 社区实测口径，本包组合尚未实机验证修改器菜单。
- 本地构建：补丁对上游 v3.6.8 干净 apply、Linux 交叉编译 win-x64 成功、zip 完整性与关键文件清单校验通过。
- **未验证**：offline.2 断网首启零下载、修改器菜单实机、Actions 首跑（仓库尚未推送）。

## 已知限制与合规

- **许可证**：AmericasLauncher 为 GPL-3.0，本仓库补丁与脚本同为 GPL-3.0；分发构建产物时须提供对应源码（本仓库 + 上游 tag 即构成对应源码）。各 runner/mod 预编译包再分发前逐个确认其许可证。
- **不含游戏本体**：包里没有游戏文件，用户自备合法副本。
- **DMCA 风险**：同类仓库有被下架先例，建议给本仓库做镜像备份，Release zip 另存一份。
- **着色器缓存**与显卡/驱动绑定，无法预置，首次运行 runner 仍需本机编译。
- 上游若改动补丁锚点，自动构建会停在 apply 检查并报错，这是预期行为，不是静默失败。
