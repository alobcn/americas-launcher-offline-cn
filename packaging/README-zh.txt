Americas Launcher 离线中文版 {VERSION}
========================================

这是 AmericasLauncher（isaac-btw/AmericasLauncher，GPL-3.0）的离线中文构建：
默认简体中文、便携模式（数据都在本文件夹的 LauncherData 里）、完全不联网。

使用方法
1. 解压到任意可写文件夹（不要放 Program Files）。
2. 运行 AmericasLauncher.exe，在设置里指定你自己的游戏本体目录。
3. 安装 runner/mod 时，启动器只读本文件夹 packages/ 里的本地包：
   - 若 packages/ 里已有对应 zip，会先按 packages/manifest.json 校验 SHA-256 再安装；
   - 若没有，会明确提示离线缺少哪个包，不会尝试联网下载。
     按 manifest.json 里每个组件的 sourceUrl 手动下载对应 file 放进 packages/ 即可。

说明
- 启动不检查更新；Port Status 与在线 mod 浏览已禁用。
- 游戏本体不包含在本包内，需要你自备合法副本。
- 首次运行某个 runner 时仍需在本机编译着色器（与显卡/驱动绑定，无法预置），请耐心等待。
- 更新方式：下载新版离线包，解压到新文件夹，把旧包 LauncherData 里的存档/设置按需拷过去；
  旧包保留即可回滚。
- 包内文件哈希见 SHA256SUMS.txt；各组件版本与来源见 manifest.json。

vodka-bundle 版（预装即玩）
- 本包已预装 Vodka Continued 1.1.3 stable（runners/vodka-continued/）和全部运行库
  （D3D12/SDL3/DLSS/DLSSRR/DLSSINT8/Streamline/MFG/FSR/XeSS/Reflex LateWarp，
  已放在 vodka-continued.exe 旁，Runtime 界面应显示已安装），默认 runner 已选好，
  中文/关自动更新/关启动检查已预设，数据都在包内（便携模式）。
- 你只需要三步：
  1. 解压到任意可写文件夹（不要放 Program Files），运行 AmericasLauncher.exe；
  2. 设置里选游戏文件夹，再选文件夹内的 game_scarlett_master.exe；
  3. 回主页点启动。
- packages/ 里保留了 vodka-continued 原始 zip 与运行库清单（runtimes.json，
  含每个文件的来源与 SHA-256），重装/回滚时启动器只从包内本地安装并校验哈希，不联网。
- 运行库含 NVIDIA DLSS/Streamline 等厂商二进制，再分发受其许可证限制，本包定位内部使用；
  各组件许可证见 packages/runtimes.json 与运行库文件夹内的 LICENSE 文件。
- DLSS 5 Neural Rendering（实验性、约 745MB）未包含，启动器官方“全部下载”同样排除它。

修改器与退出游戏（offline.2 起预装）
- 已预装 VISE v1.2.1 loader + Kerosene 修改器（唯一默认修改器）：游戏内按 F4 开菜单，
  简体中文。VISE 自带菜单已禁用，避免双菜单冲突；ViceHook 只用 VISE 包内版本。
- 已预装 larp-exit-game：暂停菜单会出现 Exit Game 并真正退出游戏（而非重载存档）；
  不想要可设环境变量 LARP_EXIT_GAME=0 禁用，或删 runners/vodka-continued/mods/larp_exit_game.dll。
- 修改器与 vodka-continued 1.1.3 为脚本识别/社区实测口径，若菜单打不开或崩溃，
  删掉 runners/vodka-continued/xinput1_4.dll 即可整体禁用 VISE/Kerosene 回到纯净版。
