#!/usr/bin/env python3
"""Generate Chinese Release body: template + component table from manifest
+ upstream release notes (original, folded). Usage: release_notes.py <tag> <out>"""
import json, os, pathlib, sys, urllib.request
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _download import UA

ROOT = pathlib.Path(__file__).resolve().parent.parent
tag, out = sys.argv[1], sys.argv[2]
m = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
c = m["components"]

upstream_body = ""
try:
    req = urllib.request.Request(
        f"https://api.github.com/repos/isaac-btw/AmericasLauncher/releases/tags/{tag}",
        headers={"User-Agent": UA, "Accept": "application/vnd.github+json",
                 **({"Authorization": f"Bearer {os.environ['GH_TOKEN']}"} if os.environ.get("GH_TOKEN") else {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        upstream_body = json.loads(r.read()).get("body") or ""
except Exception as e:
    upstream_body = f"(上游更新说明拉取失败: {e})"

body = f"""## AmericasLauncher 完全离线中文版 {tag}

完全离线、默认简体中文、解压即用：预装 vodka-continued + 全部运行库 + VISE/Kerosene 修改器 + Exit Game，选好游戏 exe 直接启动，全程不联网。

**⬇️ 下载**：`AmericasLauncher-{tag}-zh-CN.zip`（约 500MB）

### 三步使用
1. 解压，运行 `AmericasLauncher.exe`
2. 设置里选游戏文件夹和 `game_scarlett_master.exe`（游戏本体需自备，本包不含游戏文件）
3. 回主页点启动。游戏内 **F4** 开修改器菜单，账号选择页按**空格**确认 PLAYER，暂停菜单 Exit Game 真正退出

### 组件版本
| 组件 | 版本 |
|---|---|
| AmericasLauncher（上游） | {tag} |
| vodka-continued | {c['vodka-continued']['version']} |
| VISE（含 Kerosene） | {c['vise']['version']} |
| Kerosene（独立追踪） | {c['kerosene-larp']['version']} |
| larp-exit-game | {c['larp-exit-game']['version']} |

### 注意事项
- 首次启动着色器编译较慢属正常；断网可玩，首启零下载（✅ 已实机验证，2026-12-30）
- VISE/Kerosene 修改器 F4 菜单 ✅ 已实机验证（2026-12-30）
- Exit Game 暂停菜单真正退出 ✅ 已实机验证（2026-12-30）
- 不想用修改器：删 `runners\\vodka-continued\\xinput1_4.dll`
- 包内含 DLSS/Streamline 等厂商二进制，定位内部使用；GPL-3.0，源码即本仓库 + 上游 {tag}

<details>
<summary>上游 AmericasLauncher {tag} 更新说明（原文）</summary>

{upstream_body}

</details>
"""
pathlib.Path(out).write_text(body, encoding="utf-8")
print("wrote", out, len(body))
