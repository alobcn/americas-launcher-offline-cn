# AmericasLauncher 完全离线中文版

**完全离线、默认简体中文、解压即用的 AmericasLauncher Windows 包** —— 预装 vodka-continued + 全部运行库 + 修改器，选好游戏 exe 直接启动，全程不联网。GitHub Actions 每 6 小时自动追溯上游更新并发布新版。

[![Latest Release](https://img.shields.io/github/v/release/alobcn/americas-launcher-offline-cn?label=最新版&color=brightgreen)](https://github.com/alobcn/americas-launcher-offline-cn/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/alobcn/americas-launcher-offline-cn/total?label=下载量&color=blue)](https://github.com/alobcn/americas-launcher-offline-cn/releases)
[![Build](https://img.shields.io/github/actions/workflow/status/alobcn/americas-launcher-offline-cn/build-release.yml?label=自动构建)](https://github.com/alobcn/americas-launcher-offline-cn/actions/workflows/build-release.yml)
[![License](https://img.shields.io/badge/License-GPL--3.0-orange.svg)](https://github.com/isaac-btw/AmericasLauncher)

---

## ⬇️ 一键下载

### 👉 [下载最新完全离线中文包（约 500MB）](https://github.com/alobcn/americas-launcher-offline-cn/releases/latest/download/AmericasLauncher-v3.6.13-zh-CN.zip)

### 👉 网络不畅？[迅雷网盘镜像下载](https://pan.xunlei.com/s/VPA0xEZemVWYuVB6BCrM5_ItA1?pwd=3327)（提取码 3327）

镜像由维护者同步，版本以 GitHub Release 为准。[全部版本](https://github.com/alobcn/americas-launcher-offline-cn/releases) · [最新版发布说明](https://github.com/alobcn/americas-launcher-offline-cn/releases/latest)

## 💬 QQ 交流群

### GTA6 移植交流群 · 群号 1130680013

<img src="assets/qq-group.png" alt="GTA6 移植交流群二维码（群号 1130680013）" width="240">

扫码或搜群号加入，交流安装、mod 与故障排查。

## 🎮 三步开玩

| 步骤 | 操作 |
|---|---|
| 1️⃣ 解压 | 解压 zip，运行 `AmericasLauncher.exe`（默认简体中文、便携模式、完全离线） |
| 2️⃣ 选游戏 | 设置里选游戏文件夹和 `game_scarlett_master.exe`（游戏本体需自备，本包不含游戏文件） |
| 3️⃣ 启动 | 回主页点启动。runner、运行库、修改器都已预装，无需联网、无需再点 Install |

## 📦 包里有什么

| 组件 | 版本 | 作用 | 自动更新 |
|---|---|---|---|
| [AmericasLauncher](https://github.com/isaac-btw/AmericasLauncher)（离线补丁版） | v3.6.13 | 启动器：默认中文、便携模式、关自动更新、全部下载改为本地包 | ✅ 每 6 小时追上游 Release |
| [vodka-continued](https://git.gtahub.st/ClemEsBot1/vodka-continued) | 1.1.5 stable | runner：实际运行游戏的兼容层，已预装激活 | ✅ 追 git.gtahub.st 最新 stable |
| 运行库全套 | D3D12 Agility / SDL3 / DLSS / Streamline / FSR / XeSS 等 | 预置在 runner 目录，首次启动零下载（来源：Microsoft/NVIDIA/AMD/Intel/SDL 官方钉版） | ⚠️ 随 vodka-continued 的 get-runtimes 清单更新时同步 |
| [VISE](https://github.com/letilav0/VISE) + [Kerosene](https://github.com/ACDevkit/Kerosene) 修改器 | VISE v1.2.2（内置 Kerosene） | 兼容面最广的 loader + 简体中文 trainer，唯一默认修改器 | ✅ 追 VISE Release，Kerosene 随其 bundle 一起更新（独立 Kerosene 版本也单独追踪监测） |
| [larp-exit-game](https://github.com/Geofferey/larp-exit-game) | v0.1.1 | 暂停菜单显示 Exit Game 并真正退出（原版点退出是重载存档） | ✅ 追 GitHub Release |

## ⌨️ 快捷键

| 按键 | 功能 |
|---|---|
| **F4** | 打开/关闭 Kerosene 修改器菜单 |
| **空格** | 账号选择页确认 PLAYER（进游戏第一步） |
| 暂停菜单 → **Exit Game** | 真正退出游戏 |

## ❓ 常见问题

- **断网能玩吗？** 能。启动器自更新、Port Status、在线 Mods、runner/运行库下载全部离线化，首次启动也不下载任何东西。
- **游戏本体呢？** 本包不含游戏本体，需自备 Xbox Series 1.0.2.1 构建；设置里选游戏文件夹与 `game_scarlett_master.exe`。exe 自查：大小 120,181,760 字节，SHA-256 `e95020b2fa4a721db3df59fdecf75621730ac559d8835252f6c3b658d5a08993`，对不上说明文件不完整或不对版。
- **不想用修改器？** 删掉 `runners\vodka-continued\xinput1_4.dll` 即整体禁用，回纯净版。Exit Game 可用环境变量 `LARP_EXIT_GAME=0` 禁用。
- **第一次启动很慢？** 着色器缓存与显卡/驱动绑定，无法预置，首次运行本机编译属正常，之后就快了。
- **DLSS 帧生成没开？** 需在 Windows 设置 → 游戏 → 图形 里开启硬件加速 GPU 计划并重启，可选。

## 🛠️ 自定义指引（照着做就能改）

<details>
<summary><b>打包某个 mod</b></summary>

1. **来源要求**：只用官方 Release，并拿到 SHA-256（官方 SHA256SUMS/.sha256 或自己下载后算）。来历不明的 trainer 不要进包。
2. **登记版本**：在 `manifest.json` 的 `components` 加条目：`name / version / sourceUrl / file / assetUrl / sha256 / size`（照 `vise`、`larp-exit-game` 的格式抄）。要自动追新版，在 `scripts/track_versions.py` 加对应追踪逻辑。
3. **下载脚本**：在 `scripts/fetch_mods.py` 的组件列表里加你的 id，下载走共享 helper（UA/重试/哈希校验自动）。
4. **预置路径**：在 `scripts/make_package.py` 里把文件放进包内正确位置——DLL 型 mod 放 `runners/vodka-continued/mods/`，loader 型按其官方安装方式放 runner 目录。
5. **本地验证**：`python3 scripts/fetch_mods.py --out /tmp/bundle-test` 能下且哈希过，再本地组包检查 zip 清单。
6. **推送**：push 后手动跑一次 Build workflow，Actions 自动出新包发 Release。

原则：**只默认启用一个修改器**，多开易冲突；禁用方法写进 README（如删 `xinput1_4.dll`）。

</details>

<details>
<summary><b>集合其他 runner（Darner / LarpCity / Tequila 等）</b></summary>

1. `manifest.json` 已有这些组件条目（含 variant 拆分），先确认版本与哈希是最新的（track workflow 会自动更新）。
2. **variant 选择 fail-closed**：N 卡选 `larpcity-nvidia`、A 卡选 `larpcity-amd`，别把 AMD 专用包发给 N 卡用户；选不准就宁可不打包，不要猜。
3. 在 `scripts/make_package.py` 扩展预置逻辑：解压 runner 到 `runners/<id>/`、写激活记录、预设 `SelectedRunnerId`。
4. **体积提示**：每个 runner 约 +35~135MB，运行库可能重复；全集合包可达 700MB+，先想清楚是否值得。
5. 本地组包验证后推送，手动跑 Build 出包；新 runner 务必实机验证再标 ✅。

</details>

<details>
<summary><b>切换语言</b></summary>

1. 已下载的包：改 exe 旁 `default-language.txt` 为 `en` 或 `zh-CN`（首次启动生效；之后设置里改的语言优先于标记文件）。
2. 构建英文包：Actions → Build → Run workflow，`include_english` 勾选 true，会多发一份 en zip。
3. 默认语言由 `make_package.py --lang` 决定，中文包固定 `zh-CN`。

</details>


---

<details>
<summary><b>🔧 技术细节：仓库形态（补丁仓库，不是完整 fork）</b></summary>

本仓库不包含上游源码，只包含离线补丁、脚本、manifest 与两条 workflow：

| 路径 | 内容 |
|---|---|
| `patches/0001-offline-mode.patch` | 全部离线化改动（7 个文件，其中 1 个新增） |
| `offline/OfflineMode.cs` | 离线逻辑源文件（补丁源头，便于审查与再生成） |
| `manifest.json` | 锁定上游版本 + 各组件版本、来源、文件、SHA-256 |
| `scripts/track_versions.py` | 检测上游与组件最新 Release，更新 manifest |
| `scripts/generate_patch.py` / `verify_patches.py` | 重新生成补丁 / 验证补丁干净 apply（锚点对不上大声失败） |
| `scripts/make_package.py` | 组装离线 zip（`--vodka-bundle` 预装 runner/运行库/修改器） |
| `scripts/fetch_runtimes.py` / `fetch_mods.py` | 按钉版 URL + SHA-256 拉运行库与 VISE/larp-exit-game |
| `.github/workflows/track-upstream.yml` | 每 6 小时追溯更新 → 提交 manifest → 触发构建 |
| `scripts/update_readme_versions.py` | 发版后从 manifest 同步 README 组件表版本号 |
| `.github/workflows/build-release.yml` | windows-latest 构建中文 vodka-bundle、发布 Release 并同步 README 下载链接与组件版本 |

上游日更频繁，完整 fork 的冲突面是整个代码库；补丁形态把冲突面压缩到 7 个文件、约 10 处锚点，CI 里 `git apply --check` 失败就明确报错停发，不会静默发坏包。代价是补丁冲突时需人工 rebase。

</details>

<details>
<summary><b>🔌 离线化改了什么</b></summary>

全部由 exe 旁的标记文件驱动：`offline.txt`（离线开关）、`default-language.txt`（首次语言）、`portable.txt` + 预设 config（便携模式、关自动更新）。

| 改动 | 效果 |
|---|---|
| 新增 `Services/OfflineMode.cs` | 离线开关、默认语言、本地 manifest 解析、本地包 SHA-256 校验、双语离线报错 |
| `Models/AppConfig.cs` | 默认语言读 `default-language.txt` |
| `MainWindow.xaml.cs` | 启动不查自更新；手动检查直接提示离线禁用 |
| `Services/PortStatusService.cs` | Port Status 不再联网 |
| `Services/PortwatchClient.cs` | Mods 在线浏览/下载禁用（本地装 mod 不受影响） |
| `Services/GitHubReleases.cs` | Release 列表改由包内 `packages/manifest.json` 提供 |
| `Services/ReleaseDownload.cs` | 下载改读包内本地 zip 并校验哈希；缺包明确报错，绝不联网 |

已知限制：源码型 runner 的 `git clone` + 本地编译、winget 装构建工具不在上述改动内——离线包定位是预编译包安装，请用包内已有的 zip 型 runner。

</details>

<details>
<summary><b>🤖 自动追溯与发布</b></summary>

1. `track-upstream.yml` 每 6 小时比对上游 AmericasLauncher、vodka-continued、LarpCity、Darner、Homestead、Tequila、Kerosene、VISE、larp-exit-game 的最新版；
2. 有变化 → 更新并提交 `manifest.json` → 显式 dispatch 构建；
3. `build-release.yml` 在 windows-latest 上 clone 锁定 tag → 验证并套用补丁 → .NET 8 自包含 publish → 拉 vodka 包/运行库/修改器（全部 SHA-256 校验）→ 组装中文 bundle zip → 发 Release；
4. 版本号直接用上游版本，如 `v3.6.8`；同版本重发覆盖同一 Release。

维护：Actions 已启用（Workflow permissions: Read and write）。补丁冲突时 build 失败并指出文件，本地 rebase 后推送：

```bash
git clone --depth 1 --branch <新tag> https://github.com/isaac-btw/AmericasLauncher.git /tmp/upstream
python3 scripts/generate_patch.py /tmp/upstream
python3 scripts/verify_patches.py /tmp/upstream
```

</details>

<details>
<summary><b>✅ 验证状态（如实标注）</b></summary>

| 项目 | 状态 |
|---|---|
| 中文 UI、预装 runner、选 exe 进游戏（RTX 3080 Ti 实机，2026-12-29） | ✅ 通过 |
| 账号选择页空格过 PLAYER | ✅ 通过 |
| 旧版首启下载 D3D12（缺 `d3d12SDKLayers.dll`） | ✅ 当前版已修复，打包强制校验全部启动标记 |
| 补丁对上游干净 apply、zip 完整性、关键文件清单 | ✅ 本地构建验证 |
| 断网首启零下载 | ✅ 实机验证通过（2026-12-30） |
| VISE/Kerosene 修改器菜单实机（F4） | ✅ 实机验证通过（2026-12-30） |
| Exit Game（暂停菜单真正退出） | ✅ 实机验证通过（2026-12-30） |
| Actions 自动构建发布（v3.6.8） | ✅ 首跑成功，一键链接可达 |

</details>

<details>
<summary><b>🏗️ 项目架构</b></summary>

```
上游 AmericasLauncher ──(track 每6h)──> manifest.json ──> build-release.yml
组件(vodka/VISE/…) ────(track 追版本)─┘        │
patches/0001-offline-mode.patch ────────────────┤ clone上游→验补丁→publish
scripts/fetch_*.py (共享 _download: UA/重试/哈希) ┤ 拉 runner/运行库/mod
scripts/make_package.py ────────────────────────┘ 组装 bundle zip → Release
```

| 层 | 职责 |
|---|---|
| `manifest.json` | 唯一版本真相：上游 tag + 各组件版本/来源/哈希 |
| `patches/` + `offline/` | 离线化改动，与上游的全部差异 |
| `scripts/fetch_*.py` | 按 manifest 拉取并校验，共享 `_download.py` |
| `scripts/make_package.py` | 组装最终 zip（预置 runner/运行库/mod/预设配置） |
| `.github/workflows/` | track 追更新、build 构建发布，逻辑都在 scripts 里 |

</details>

<details>
<summary><b>⚖️ 已知限制与合规</b></summary>

- **许可证**：AmericasLauncher 为 GPL-3.0，本仓库补丁与脚本同为 GPL-3.0；分发产物须提供对应源码（本仓库 + 上游 tag）。VISE 为 MIT、larp-exit-game 为 GPL-3.0、Kerosene 见包内 licenses。
- **厂商二进制**：bundle 内含 NVIDIA DLSS/Streamline 等，再分发受其许可证限制，定位内部使用。
- **不含游戏本体**：包里没有游戏文件，用户自备合法副本。
- **镜像备份**：同类仓库有被下架先例，建议给本仓库做镜像，Release zip 另存一份。
- 上游若改动补丁锚点，自动构建停在 apply 检查并报错，这是预期行为。

</details>

---

## ⭐ Star History

觉得有用就点个 Star ⭐，上游出新版这里会自动跟进发布。

[![Star History Chart](https://api.star-history.com/svg?repos=alobcn/americas-launcher-offline-cn&type=Date)](https://star-history.com/#alobcn/americas-launcher-offline-cn&Date)

## 🙏 致谢

- [AmericasLauncher](https://github.com/isaac-btw/AmericasLauncher)（isaac-btw）——上游启动器，GPL-3.0
- vodka-continued（ClemEsBot1）——默认 runner
- VISE / Kerosene ——loader 与中文修改器
- [larp-exit-game](https://github.com/Geofferey/larp-exit-game)（Geofferey）——Exit Game，GPL-3.0

本仓库补丁与脚本为 GPL-3.0；各组件许可证见包内 licenses，厂商运行库（DLSS/Streamline 等）再分发受其许可证限制，定位内部使用。本项目与 Rockstar Games 无关，不含任何游戏文件。
