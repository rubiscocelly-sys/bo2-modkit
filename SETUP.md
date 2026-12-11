# 环境搭建与首次构建指南（SETUP）

本文说明在 Windows 机器上配置本工具链的全部前置依赖、路径配置方法、Mod 目录规则及首次构建入口。所有第三方软件均不随仓库分发，来源与许可证见 [`THIRD_PARTY.md`](THIRD_PARTY.md)。

---

## 1. 系统与基础环境要求

### 1.1 必需环境
- **操作系统**：Windows 10 / 11（64 位推荐；BO2 `t6mp.exe` 与插件为 32 位 x86）。
- **游戏本体**：Steam 正版《使命召唤9：黑色行动2》（目录中应包含 `zone/all/`、`sound/` 等目录，后文记为 `<BO2_GAME>`）。
- **客户端**：官方 **Plutonium T6（r5369）**，安装目录通常为 `%LOCALAPPDATA%\Plutonium`，务必以 **LAN 模式**启动离线游玩。
  - 若需使用自建地图（MapPort）或 r5369 生态插件，必须使用 r5369；与旧版 r4047 的迁移差异见 [`docs/R5369_MIGRATION.md`](docs/R5369_MIGRATION.md)。
- **Python 3.10+**（Windows 官方安装包，保留内置 `tkinter`，供 `WeaponForge` GUI 使用）。
- **OpenAssetTools（需准备两个版本，原因见下文第 2 节）**：
  - **OpenAssetTools 0.34.1+**：用于**武器构建**（`MW3Port`、`WeaponForge`）。
  - **OpenAssetTools 0.34.0**：用于**人物、迷彩、UI 构建**（`CharForge`、`Camo`、`MainMenuBG`、`PrestigeClear`、`CardTest`）。
- **gsc-tool（1.6.2）**：用于 GSC 语法检查（[`tools/gsc_check.py`](tools/gsc_check.py)）以及安卓导出编译（`RequiemExport`）。

### 1.2 Python 第三方依赖（按实际脚本导入整理）

对本仓库全部 `.py` / `.pyw` 脚本扫描后的实际第三方依赖如下：

```powershell
# 日常构建与预览必需（约 40+ 个脚本用到 Pillow，13+ 个用到 NumPy）
pip install Pillow numpy
```

按需安装的可选依赖：
```powershell
# 仅 CharForge 部分网格拼接分析脚本需要
pip install scipy

# 仅运行 plugins/ 静态校验脚本（verify_static.py、patch_omnimovement.py）或 WeaponLimit 离线分析脚本需要
pip install pefile capstone
```

> 说明：`bpy`、`bmesh`、`mathutils`、`bpy_extras` 由 Blender 内置 Python 提供，无需 pip 安装；`ida_*` / `idapro` / `idautils` / `idc` 仅限在 IDA Pro 环境中运行逆向研究脚本时使用。

### 1.3 按功能选装的外部工具
- **Blender**（推荐 4.x / 5.x，支持命令行无界面运行）：所有模型/迷彩/动作进游戏前的 EEVEE 预览、部分枪模几何导出与 MW3Port 动作演示面板都需要 Blender。
- **Visual Studio 2022**（安装「使用 C++ 的桌面开发」工作负载，需包含 **x86 工具集 `vcvars32.bat`**）：仅在需要自行从源码编译 `plugins/` 下的 32 位内存补丁 DLL 时需要。
- **GrayWolf 0.13.0**：仅在运行 `MW3Port` 特效导出或 `MapPort` 读取 MW3 地图几何时需要。
- **LJW-Dev OpenAssetTools BSP 2.0 分支**：仅 `MapPort` 编译自定义地图 BSP 时需要（主线 OAT 不支持编译 T6 BSP）。
- **.NET 10 SDK**：仅运行 `SnowExtract`（CUE4Parse 提取 UE4 资源）时需要。
- **7-Zip**：仅运行 `tools/Release/` 一键打包脚本时需要。

---

## 2. 为什么武器与其他工具要分开两个 OAT 版本？

详见 [`docs/pitfalls.md`](docs/pitfalls.md#15-构建武器必须使用-oat-0341重要)：

- **OpenAssetTools 0.34.0** 在编译武器资产时，会把 `au_*_none` 的 `soundOverrides` 和 `effectOverrides` 写成 `0`。T6 引擎恰好只读取这个槽位，导致**所有配件的枪声与枪口火光覆盖（例如消音器）全部失效**。
- **OpenAssetTools 0.34.1+** 修复了该问题，因此 `MW3Port` 与 `WeaponForge` 默认走 `paths.OAT_341`。
- `CharForge`、迷彩构建与 UI Mod 已在 **0.34.0** 上长期实测稳定，因此保留 `paths.OAT` 指向 0.34.0。

---

## 3. 配置 `tools/paths.py`

所有脚本都通过 [`tools/paths.py`](tools/paths.py) 解析路径。每个配置项按以下优先级读取（从高到低）：

1. **环境变量**（名称均为 `BO2_<KEY>`，如 `BO2_GAME`、`BO2_OAT_341`）
2. **本地配置文件 `tools/config.local.json`**（键名为去掉 `BO2_` 前缀的小写名，如 `"game"`、`"oat_341"`；支持 `%LOCALAPPDATA%` 等 Windows 环境变量展开；**切勿提交到 git**）
3. **内置默认值**（如果把 `tools/` 放在 BO2 游戏目录下并命名为 `_modtools`，`GAME` 会自动识别父目录）

### 3.1 生成本地配置
复制模板文件：
```powershell
Copy-Item tools/config.local.json.example tools/config.local.json
```
然后编辑 `tools/config.local.json`（模板中列出了 `paths.py` 读取的全部 16 个键）：

| JSON 键 | 对应环境变量 | 用途 | 是否必需 |
|---|---|---|---|
| `game` | `BO2_GAME` | BO2 游戏根目录（含 `zone/all`） | **必需** |
| `r5369` | `BO2_R5369` | Plutonium r5369 根目录（默认 `%LOCALAPPDATA%\Plutonium`） | **必需**（r5369 用户） |
| `oat` | `BO2_OAT` | OpenAssetTools 0.34.0 目录（含 `Linker.exe` 等） | **必需** |
| `oat_341` | `BO2_OAT_341` | OpenAssetTools 0.34.1+ 目录（武器构建必需） | **必需**（构建武器时） |
| `gsc_tool` | `BO2_GSC_TOOL` | `gsc-tool.exe` 完整路径 | 推荐（改 GSC 必需） |
| `blender` | `BO2_BLENDER` | `blender.exe` 完整路径（留空则从 `PATH` 查找） | 推荐（预览/导出） |
| `graywolf` | `BO2_GRAYWOLF` | GrayWolf 0.13.0 目录 | 可选（MW3Port / MapPort） |
| `sevenz` | `BO2_SEVENZ` | 7-Zip 目录（默认 `%ProgramFiles%\7-Zip`） | 可选（Release 打包） |
| `kuna` | `BO2_KUNA` | 反汇编辅助工具路径（留空则从 `PATH` 查找） | 可选（WeaponLimit 研究） |
| `material` | `BO2_MATERIAL` | 本地自提素材总目录 | 可选（CharForge / 换皮） |
| `iw5` | `BO2_IW5` | 本地导出的 MW3 零售版解包目录 | 可选（MW3Port / 迷彩预览） |
| `mw3_game` | `BO2_MW3_GAME` | 正版 MW3 游戏安装目录 | 可选（MW3Port 音效 / MapPort） |
| `snow_paks` | `BO2_SNOW_PAKS` | 本地 Snowbreak `Content/Paks` 目录 | 可选（SnowExtract） |
| `helper_dir` | `BO2_HELPER_DIR` | 供部分 MW3Port 辅助脚本使用的本地工作目录 | 可选 |
| `clean_pack` | `BO2_CLEAN_PACK` | 未改动过的干净 BO2 客户端目录（仅 Release 打包用） | 可选 |
| `rea_proj` | `BO2_REA_PROJ` | 本地 IDA/逆向工程项目目录（仅研究脚本用） | 可选 |

### 3.2 运行路径自检

配置完成后，在仓库根目录运行：
```powershell
python tools/paths.py
```
输出会逐项显示 `ok`（已找到）、`unset`（未配置，可选项正常）或 `MISSING`（已配置但路径不存在，需要修正）。在确保 `GAME`、`ZONE_ALL`、`OAT`、`OAT_341`、`GSC_TOOL` 等必需项均为 `ok` 之前，不要运行构建脚本。

---

## 4. Plutonium r5369 目录联动与 Mods 规则

完整规则见 [`docs/loading_rules.md`](docs/loading_rules.md)，初次配置请重点注意以下 4 条：

1. **Mods 文件夹联接（推荐）**：
   工具默认将 mod 构建到 `<BO2_GAME>\storage\t6\mods\`，而 Plutonium r5369 读取 `%LOCALAPPDATA%\Plutonium\storage\t6\mods\`。在确认后者为空（或已备份原有 mod）后，可用管理员 PowerShell / CMD 建立目录联接，让两端共用同一个 mods 目录：
   ```powershell
   # 示例：先确认 %LOCALAPPDATA%\Plutonium\storage\t6\mods 不存在或已备份移走
   cmd /c mklink /J "%LOCALAPPDATA%\Plutonium\storage\t6\mods" "<BO2_GAME>\storage\t6\mods"
   ```
2. **同步全局脚本与 Lua 到 r5369**：
   修改或复制 [`scripts/mp/`](scripts/mp/) 与 [`scripts/ui_mp/`](scripts/ui_mp/) 到 `<BO2_GAME>\storage\t6\` 后，运行同步脚本推送到 r5369 的 `raw\`：
   ```powershell
   python tools/r5369_sync.py --dry   # 先预览将同步的文件
   python tools/r5369_sync.py         # 正式同步
   ```
   （同步会自动跳过 `bots*.gsc`、`ranked.gsc` 和较新的官方 Lua；人机脚本开关可参考 [`tools/r5369_staging/bots_switch.ps1`](tools/r5369_staging/bots_switch.ps1)。）
3. **Mod 文件夹红线**：
   - 文件夹名必须 `mp_` + 纯 ASCII；游戏一次只能加载 1 个 mod。
   - **永远不要删整个 mod 文件夹**（里面或 `players\mods\mp_<名>\` 存有你的配装与战绩存档），只删/换 `mod.ff`、`mod.iwd`、`mod.json`。
   - **替换已加载过 mod 的 `mod.ff` 前，必须完全关闭游戏与 Plutonium 进程**，否则再次载入直接崩溃。
4. **多武器合并包需配 `poolexpand_wt` 插件**：
   如果加载包含大量自定义武器的大合并包（弹匣组合超过 256 个），r5369 原生会因弹匣去重表 `[256]` 越界崩溃。请按 [`plugins/PoolExpand/r5369_plugin/README.md`](plugins/PoolExpand/r5369_plugin/README.md) 使用 Visual Studio 2022（x86）自行编译 `poolexpand_wt.dll` 并放入 `%LOCALAPPDATA%\Plutonium\plugins\`（**严格仅限 LAN 模式**）。

---

## 5. 首次构建引导（选一条开始）

确认 `python tools/paths.py` 通过后，建议按从易到难的顺序跑通第一条构建链路：

1. **最简 UI Mod 闭环（1 分钟验证 OAT 0.34.0）**
   阅读 [`tools/PrestigeClear/README.txt`](tools/PrestigeClear/README.txt)，运行 `python -I tools/PrestigeClear/build.py`，检查生成的 `mod.ff` 与 `mod.iwd`，进游戏 MODS 菜单加载 `mp_prestigeclear` 验证链路畅通。
2. **WeaponForge 武器修改与合并打包（验证 OAT 0.34.1+）**
   阅读 [`tools/WeaponForge/使用说明.txt`](tools/WeaponForge/使用说明.txt)，启动 `tools/WeaponForge/启动修改器.bat`（或 `python tools/WeaponForge/WeaponForge.pyw`）。首次启动会自动用 OAT 从你的 `<BO2_GAME>\zone\all\common_mp.ff` 导出原版武器数据到本地 `vanilla/`（约 1 分钟），随后即可修改武器属性或勾选其他已构建的 mod 一键打包为 `mp_weaponforge`。先跑自测：
   ```powershell
   python tools/WeaponForge/forge_core.py --selftest
   ```
3. **全局脚本验证（17 人机 / 无 AI 假人）**
   阅读 [`docs/BOTS.md`](docs/BOTS.md) 与 [`docs/dummy_commands.md`](docs/dummy_commands.md)，配置 Bot Warfare 1.1.1 后运行 `python tools/gsc_check.py` 与 `python tools/r5369_sync.py`。
4. **进阶专题构建**
   - 自定义人物模型：[`tools/CharForge/README.txt`](tools/CharForge/README.txt) + [`skills/bo2-player-model/`](skills/bo2-player-model/)
   - 自定义双层迷彩：[`tools/Camo/shared/README.txt`](tools/Camo/shared/README.txt) + [`skills/bo2-custom-camo/`](skills/bo2-custom-camo/)
   - MW3 武器整把移植：[`tools/MW3Port/README.txt`](tools/MW3Port/README.txt) + [`skills/bo2-mw3-weapon-port/`](skills/bo2-mw3-weapon-port/)
   - 第一人称武器动画：[`tools/AnimForge/README.txt`](tools/AnimForge/README.txt) + [`skills/bo2-weapon-anim/`](skills/bo2-weapon-anim/)
   - 自定义地图移植（r5369）：[`tools/MapPort/HANDOFF.md`](tools/MapPort/HANDOFF.md) + [`tools/MapPort/README.md`](tools/MapPort/README.md)
