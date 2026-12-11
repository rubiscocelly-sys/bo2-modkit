# 工具与插件总览（`tools/` & `plugins/`）

本表列出仓库中所有 `tools/` 目录、顶层公共脚本与 `plugins/` 目录的用途、入口脚本、文档和当前状态。
环境准备与路径配置见 [`SETUP.md`](../SETUP.md) 与 [`tools/paths.py`](../tools/paths.py)（复制 [`tools/config.local.json.example`](../tools/config.local.json.example) 为 `tools/config.local.json` 或设置 `BO2_*` 环境变量）。

---

## 1. 顶层公共脚本（`tools/`）

| 文件 / 目录 | 用途 | 入口命令 | 状态 |
|---|---|---|---|
| [`tools/paths.py`](../tools/paths.py) | 全项目统一路径解析（环境变量 `BO2_*` > `tools/config.local.json` > 默认值）与自检 | `python -I tools/paths.py` | 稳定使用中 |
| [`tools/gsc_check.py`](../tools/gsc_check.py) | 基于 `gsc-tool` 的 GSC 批量语法检查 + 本文件未定义 `::函数` 排查 | `python tools/gsc_check.py` | 稳定使用中 |
| [`tools/r5369_sync.py`](../tools/r5369_sync.py) | 将 `scripts/mp` 与 `ui_mp` 增量同步到 Plutonium r5369 的 `storage/t6/raw/` | `python -I tools/r5369_sync.py [--dry-run]` | 稳定使用中 |
| [`tools/r5369_staging/`](../tools/r5369_staging/README.md) | r5369 迁移辅助脚本（切换 Bot Warfare 脚本组、迁移 r4047 存档 `mpStats`/`mpClassSets`） | `bots_switch.ps1` / `save_compat.ps1` | 实测可用 |

---

## 2. Mod 构建工具与研究工具（`tools/<Tool>/`）

| 目录 | 用途 | 入口脚本 | 文档 | 状态 |
|---|---|---|---|---|
| [`tools/WeaponForge/`](../tools/WeaponForge/README.md) | 图形化武器数值修改器 + 总合并打包器（合并人物、动作包、MW3 枪、迷彩、名片、主菜单背景等到单个 `mp_weaponforge`） | `启动修改器.bat`、`forge_core.py --selftest`、`collection.py`、`build_lite.py` | [`README.md`](../tools/WeaponForge/README.md) / [`使用说明.txt`](../tools/WeaponForge/使用说明.txt) / [`DEV_NOTES.md`](../tools/WeaponForge/DEV_NOTES.md) | 稳定使用中（已实测） |
| [`tools/CharForge/`](../tools/CharForge/README.md) | 将 PMX / UE4 人物模型转为 BO2 六阵营玩家模型（视角手模、碰撞箱、关节修正、热成像、物理骨骼、面部表情） | `python -I charforge.py info\|build\|install\|install-merged` | [`README.md`](../tools/CharForge/README.md) / [`README.txt`](../tools/CharForge/README.txt) | 稳定使用中（已实测） |
| [`tools/AnimForge/`](../tools/AnimForge/README.md) | 第一人称武器动画包重定向与构建（现代 COD 动作 → BO2 枪模骨骼） | `python -I animforge.py pack\|standalone\|selftest`；Blender `blender_dump.py` | [`README.md`](../tools/AnimForge/README.md) / [`README.txt`](../tools/AnimForge/README.txt) | 可用（部分枪型实测） |
| [`tools/MW3Port/`](../tools/MW3Port/README.md) | 将 MW3（IW5）多人武器整把移植为 BO2 独立新武器（动作、音效、配件、第三人称、ADS 对齐、Blender 面板） | `python -I build_mod.py --gun <g> [--install]`、`install_all.py` | [`README.md`](../tools/MW3Port/README.md) / [`MW3_MP_WEAPONS.md`](../tools/MW3Port/MW3_MP_WEAPONS.md) | 稳定使用中（49 把合集实测） |
| [`tools/Camo/`](../tools/Camo/README.md) | 4 套互不冲突的 DLC 槽位双层自定义迷彩（`blackgold`/`whitegold`/`bluewhite`/`redwhite`）与公共库（`shared`） | `python -I <camo>/build.py [--install] [--variant=...]` | [`README.md`](../tools/Camo/README.md) / 各子目录 `README.txt` | 已定稿（部分子变体未实测） |
| [`tools/MapPort/`](../tools/MapPort/README.md) | MW3（IW5）多人地图移植到 BO2（Plutonium r5369 自定义 BSP，需 LJW-Dev `OAT_BSP_2.0`）的转换脚本与研究文档 | `work/shipment/tools/*.py`（见目录文档） | [`README.md`](../tools/MapPort/README.md) / [`HANDOFF.md`](../tools/MapPort/HANDOFF.md) | 研究 / 原型可用（仅 r5369 LAN） |
| [`tools/SnowExtract/`](../tools/SnowExtract/README.md) | 基于 CUE4Parse（.NET 10）与 Blender 的 UE4 本地自提模型、材质检查、PMX 转换与预览工具 | `dotnet build` 后 `python se.py list\|export\|json\|raw <regex>` | [`README.md`](../tools/SnowExtract/README.md) / [`README.txt`](../tools/SnowExtract/README.txt) | 稳定使用中 |
| [`tools/BaishaM27/`](../tools/BaishaM27/README.md) | 武器换皮参考工程：用外部步枪模型替换 BO2 原版 M27（`hk416_mp`）外观（标准版与内置红点版） | Blender `export_geom.py` → `python -I build.py [--variant rds] [--install]` | [`README.md`](../tools/BaishaM27/README.md) / [`README.txt`](../tools/BaishaM27/README.txt) | 已定稿（用户实测） |
| [`tools/BaiShaZouMing/`](../tools/BaiShaZouMing/README.md) | 独立新武器参考工程：外部步枪模型 + M16 动画包 + 双弹匣换弹 + M27 数值（不覆盖原版 M27） | `python -I make_dual.py --check` → `python -I build.py [--install]` | [`README.md`](../tools/BaiShaZouMing/README.md) / [`README.txt`](../tools/BaiShaZouMing/README.txt) | 已离线构建（未进游戏实测） |
| [`tools/QxsqDM/`](../tools/QxsqDM/README.md) | 连杀武器换皮参考工程：用外部加特林模型替换死亡机器（`minigun_mp`）及 4 张连杀图标 | Blender `export_geom.py` → `python -I build.py [--install]` | [`README.md`](../tools/QxsqDM/README.md) / [`README.txt`](../tools/QxsqDM/README.txt) | 已定稿（用户实测） |
| [`tools/CardTest/`](../tools/CardTest/README.md) | 自定义名片（Calling Card，覆盖默认 Hexed 或武器类名片）与多层单色遮罩徽章（Emblem）构建工具 | `python -I build.py`、`cardtest_res.py`、`build_weapon_cards.py` | [`README.md`](../tools/CardTest/README.md) / [`README.txt`](../tools/CardTest/README.txt) | 主流程已实测；批量武器名片状态未明 |
| [`tools/MainMenuBG/`](../tools/MainMenuBG/README.md) | 多人主菜单背景（`menu_mp_soldiers`）自动 16:9 裁切、1:1 预压缩与打包工具 + 机制调研 | `python -I build.py <art.png> [--size 2048] [--format rgba\|dxt1] [--install]` | [`README.md`](../tools/MainMenuBG/README.md) / [`RESEARCH.md`](../tools/MainMenuBG/RESEARCH.md) | 已定稿（用户实测） |
| [`tools/PrestigeClear/`](../tools/PrestigeClear/README.md) | 将最高转生（Prestige 11）等级图标改为全透明的独立 UI Mod 构建与合并脚本 | `python -I build.py [--no-install]`、`merge_into_wf.py` | [`README.md`](../tools/PrestigeClear/README.md) / [`README.txt`](../tools/PrestigeClear/README.txt) | 已定稿（用户实测） |
| [`tools/MenuMusic/`](../tools/MenuMusic/README.md) | BO2 音效库（`.sabs`）48 kHz FLAC 音乐流解包提取工具（纯 Python 标准库） | `python -I sabs_extract.py <file.sabs> <outdir>` | [`README.md`](../tools/MenuMusic/README.md) / [`README.txt`](../tools/MenuMusic/README.txt) | 可用（仅解包，未做重打包） |
| [`tools/RequiemExport/`](../tools/RequiemExport/README.md) | 将脚本编译并增量导出为安卓 T6Requiem 目录结构，含 ARM64 `t6mp_guest.elf` 资源池扩容离线补丁 | `python -I requiem_export.py --list \| --mods ...`、`patch_guest.py` | [`README.md`](../tools/RequiemExport/README.md) / [`README.txt`](../tools/RequiemExport/README.txt) | 导出未全测；guest 池补丁实测可用 |
| [`tools/Release/`](../tools/Release/README.md) | 7-Zip SFX 离线一键安装包打包脚本与卸载/校验模板（**仅面向旧版 Plutonium r4047 布局**） | `python -I make_mw3lite_installer.py`、`make_weaponforge_installer.py` | [`README.md`](../tools/Release/README.md) / 模板 `readme.txt` | 仅 r4047（不随附安装包成品） |
| [`tools/WeaponLimit/`](../tools/WeaponLimit/README.md) | T6 武器 256 序号硬上限、3 张 `[256]` 去重表越界与 `attachmentunique` 池逆向报告及探针 | 静态报告与分析脚本（需自备游戏二进制与逆向环境） | [`README.md`](../tools/WeaponLimit/README.md) / `REPORT*.md` | 逆向结论已定稿 |
| [`tools/CallingCard/`](../tools/CallingCard/README.md) | 18 人局名片退回 Hexed 与徽章泄漏问题的逆向研究报告与 IDA 分析脚本 | IDA Pro / Python 分析脚本（见目录说明） | [`README.md`](../tools/CallingCard/README.md) | 逆向结论已定稿（已落盘为插件） |
| [`tools/BotEngineDiff/`](../tools/BotEngineDiff/REPORT.md) | `t6mp.exe` 引擎层 23 个 `bot_*` dvar 实际读写情况的静态逆向分析（17 个死 dvar，5 个有效） | 静态分析报告与脚本 | [`REPORT.md`](../tools/BotEngineDiff/REPORT.md) | 逆向结论已定稿（已落盘为插件） |

---

## 3. 内存补丁插件源码（`plugins/`，仅源码，不含 DLL）

> **重要免责声明**：`plugins/` 下所有内存补丁**仅供个人离线 / LAN 模式使用，严禁用于任何联机或公开服务器**。Plutonium 更新可能导致偏移失效（插件均内置逐字节预检，不符自动中止）。本仓库不分发编译好的 `.dll`，请自备 Visual Studio 2022（x86）与 Plutonium V1 Plugin SDK 头文件自行编译，风险自负。

| 目录 | 用途 | 入口 / 构建 | 文档 | 状态 |
|---|---|---|---|---|
| [`plugins/PoolExpand/`](../plugins/PoolExpand/r5369_plugin/README.md) | Plutonium r5369 LAN 插件 `poolexpand_wt`：将 3 张 `[256]` 武器去重表搬迁至 `[4096]`，解决多武器 Mod 越界崩溃（含旧版 r4047 研究） | `r5369_plugin/build.bat`（VS2022 x86 + Plutonium SDK） | [`r5369_plugin/README.md`](../plugins/PoolExpand/r5369_plugin/README.md) / [`release/STATUS.md`](../plugins/PoolExpand/release/STATUS.md) | r5369 LAN 已实测 |
| [`plugins/CallingCard/`](../plugins/CallingCard/r5369_cardfix/README.md) | r5369 LAN 插件 `r5369_cardfix`（修复 18 人局名片退回 Hexed、回菜单徽章消失，扩展人机随机名片至 123 张）与只读监视器 `r5369_cardmon` | `r5369_cardfix/build.bat`、`r5369_cardmon/build.bat` | [`r5369_cardfix/README.md`](../plugins/CallingCard/r5369_cardfix/README.md) / [`r5369_cardmon/README.md`](../plugins/CallingCard/r5369_cardmon/README.md) | r5369 LAN 已实测 |
| [`plugins/BotSkill/`](../plugins/BotSkill/README.md) | r5369 LAN 插件 `botskill`：让引擎层 `bot_YawSpeed` / `bot_MinFireTime` / `bot_MaxFireTime` 按单个人机槽位生效，配合 `bots_17.gsc` 难度混搭 | `build.bat`（VS2022 x86 + Plutonium SDK） | [`README.md`](../plugins/BotSkill/README.md) | r5369 LAN 已实测 |
| [`plugins/OmniMovementFix/`](../plugins/OmniMovementFix/patch_omnimovement.py) | 针对第三方 `omnimovement.dll` 侧向冲刺减速问题的离线二进制补丁脚本 | `python -I patch_omnimovement.py <in.dll> <out.dll>` | 脚本内说明 | 离线补丁可用 |
