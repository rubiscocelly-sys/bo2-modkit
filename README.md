# BO2 (Plutonium T6) 离线 Mod 工具集

[English Introduction](README.en.md)

这是一套给《使命召唤9：黑色行动2》（Call of Duty: Black Ops II / T6）多人模式用的离线 Mod 构建脚本、GSC/Lua 脚本、引擎限制笔记和内存补丁源码，平时我自己离线打人机时一点点做出来的。主要面向同样想在本地改 BO2 武器、人物模型、迷彩、地图或调整人机对局的玩家与开发者。

默认跑在正版 BO2 加官方 Plutonium T6（r5369 LAN 模式）下，只做离线自用。纯 `mod.ff` / `mod.iwd` 类型的 mod 也可以回退到旧版 r4047 客户端运行，不过自建地图（MapPort）只支持 r5369，两个版本之间的迁移与兼容差异可以看 [`docs/R5369_MIGRATION.md`](docs/R5369_MIGRATION.md)。

---

## 工具与脚本

### Mod 构建与逆向研究工具（`tools/`）

| 工具 | 做什么的 | 文档 |
|---|---|---|
| WeaponForge | 图形化武器数值修改器，也是总合并打包器，能把人物、动作包、MW3 武器、迷彩、名片徽章、主菜单背景和自定义地图打进同一个 `mp_weaponforge` | [`tools/WeaponForge/使用说明.txt`](tools/WeaponForge/使用说明.txt) / [`DEV_NOTES.md`](tools/WeaponForge/DEV_NOTES.md) |
| CharForge | 把 PMX / UE4 导出的人物模型转成 BO2 六阵营玩家模型，处理视角手模、碰撞箱、关节修正、热成像、物理链骨骼和面部表情 | [`tools/CharForge/README.txt`](tools/CharForge/README.txt) |
| MW3Port | 把 MW3（IW5）多人武器整把移植成 BO2 独立新武器，带动作、音效、配件、第三人称模型、铁瞄对齐和 Blender 预览面板 | [`tools/MW3Port/README.txt`](tools/MW3Port/README.txt) |
| AnimForge | 第一人称武器动画包重定向和构建，可把外部现代 COD 动作重定向到 BO2 骨骼 | [`tools/AnimForge/README.txt`](tools/AnimForge/README.txt) |
| Camo | 4 套互不冲突的 DLC 槽位双层迷彩工具（`blackgold`、`whitegold`、`bluewhite`、`redwhite`）以及公共贴图和 Blender 预览库（`shared`） | [`tools/Camo/shared/README.txt`](tools/Camo/shared/README.txt) |
| MapPort | 把 MW3（IW5）多人地图移植到 BO2 r5369 自定义 BSP 的脚本、笔记和交接文档，MW3 装卸货场已实测通过 | [`docs/MAP_PORTING.md`](docs/MAP_PORTING.md) / [`tools/MapPort/README.md`](tools/MapPort/README.md) / [`HANDOFF.md`](tools/MapPort/HANDOFF.md) |
| SnowExtract | 基于 CUE4Parse（.NET 10）和 Blender 的本地 Snowbreak 模型自提、材质检查、PMX 转换和 EEVEE 预览脚本 | [`tools/SnowExtract/README.txt`](tools/SnowExtract/README.txt) |
| BaishaM27 | 外部枪模替换 BO2 原版 M27 外观的参考工程 | [`tools/BaishaM27/README.txt`](tools/BaishaM27/README.txt) |
| BaiShaZouMing | 外部枪模做独立新武器（含自定义动作与双弹匣）的参考工程 | [`tools/BaiShaZouMing/README.txt`](tools/BaiShaZouMing/README.txt) |
| QxsqDM | 外部加特林枪模替换死亡机器（Death Machine）和连杀图标的参考工程 | [`tools/QxsqDM/README.txt`](tools/QxsqDM/README.txt) |
| CardTest | 自定义名片（Calling Card）和多层单色遮罩徽章（Emblem）工具 | [`tools/CardTest/README.txt`](tools/CardTest/README.txt) |
| MainMenuBG | 替换多人模式主菜单背景图（`menu_mp_soldiers`）的自动裁切与打包工具 | [`tools/MainMenuBG/README.txt`](tools/MainMenuBG/README.txt) |
| PrestigeClear | 把最高转生（Prestige 11）等级图标改成全透明的独立 UI Mod | [`tools/PrestigeClear/README.txt`](tools/PrestigeClear/README.txt) |
| MenuMusic | BO2 音效库（`.sabs`）音乐流解包提取工具 | [`tools/MenuMusic/README.txt`](tools/MenuMusic/README.txt) |
| RequiemExport | 把本机脚本和 Mod 增量编译并导出成安卓端 T6Requiem 目录结构的工具 | [`tools/RequiemExport/README.txt`](tools/RequiemExport/README.txt) |
| Release | 打包离线安装包的脚本和模板 | [`tools/Release/`](tools/Release/) |
| WeaponLimit | T6 武器 256 序号上限、3 张 `[256]` 去重表越界和 `attachmentunique` 池的逆向报告与探针脚本 | [`tools/WeaponLimit/README.md`](tools/WeaponLimit/README.md) |
| CallingCard | 18 人局名片退回 Hexed 与徽章泄漏问题的逆向报告和分析脚本 | [`tools/CallingCard/README.md`](tools/CallingCard/README.md) |
| BotEngineDiff | `t6mp.exe` 引擎层 23 个 `bot_*` dvar 实际读写情况的静态逆向分析报告 | [`tools/BotEngineDiff/REPORT.md`](tools/BotEngineDiff/REPORT.md) |

### 公共脚本、GSC/Lua 与技能文档

- [`tools/paths.py`](tools/paths.py)：统一路径配置入口，支持 `BO2_*` 环境变量和 `tools/config.local.json`，自带命令行自检。
- [`tools/gsc_check.py`](tools/gsc_check.py)：调用 `gsc-tool` 做 GSC 语法检查，额外排查本文件未定义的 `::函数` 引用。
- [`tools/r5369_sync.py`](tools/r5369_sync.py)：把 `scripts/mp` 和 `ui_mp` 同步到 Plutonium r5369 的 `storage/t6/raw/`。
- [`scripts/mp/`](scripts/mp/) 与 [`scripts/ui_mp/`](scripts/ui_mp/)：17 人机与难度混搭（`bots_17.gsc`）、无 AI 站桩假人（`bots_dummy.gsc`）、发枪调试（`give_weapon.gsc`）、电视制导标枪（`tvjavelin.gsc`）、面部表情（`charface.gsc`）以及大厅和配装界面的 Lua 覆盖，具体用法见 [`docs/BOTS.md`](docs/BOTS.md)。
- [`CLAUDE.md`](CLAUDE.md) 与 `skills/`：按任务整理的项目约定和分步技能文档（方便配合支持技能文档的 AI 编程助手使用），包含 [`skills/bo2-player-model/`](skills/bo2-player-model/)（人物模型、骨骼、物理与面部表情）、[`skills/bo2-mw3-weapon-port/`](skills/bo2-mw3-weapon-port/)（MW3 武器移植与铁瞄对齐）、[`skills/bo2-weapon-anim/`](skills/bo2-weapon-anim/)（第一人称动画包）、[`skills/bo2-weapon-camo/`](skills/bo2-weapon-camo/) 与 [`skills/bo2-custom-camo/`](skills/bo2-custom-camo/)（迷彩机制与双层自定义迷彩）、[`skills/bo2-weapon-model-swap/`](skills/bo2-weapon-model-swap/)（外部枪模换皮与独立新武器）、[`skills/bo2-map-port/`](skills/bo2-map-port/)（MW3 地图移植）。

### 内存补丁插件源码（`plugins/`，仅源码，不含 DLL）

- [`plugins/PoolExpand/`](plugins/PoolExpand/r5369_plugin/README.md)：Plutonium r5369 武器去重表搬迁插件源码（`poolexpand_wt`，解决多武器 Mod 弹匣表 `[256]` 越界崩溃），同目录下也留有旧版 r4047 扩容研究与记录（[`plugins/PoolExpand/release/STATUS.md`](plugins/PoolExpand/release/STATUS.md)）。
- [`plugins/CallingCard/r5369_cardfix/`](plugins/CallingCard/r5369_cardfix/README.md)：修复 18 人局名片退回 Hexed、回菜单后徽章不渲染，并把人机随机名片扩到 123 张。
- [`plugins/BotSkill/`](plugins/BotSkill/README.md)：让引擎层有效人机难度 dvar（转向速度、连射间隔）按单个人机分别生效。
- [`plugins/OmniMovementFix/`](plugins/OmniMovementFix/patch_omnimovement.py)：针对第三方 `omnimovement.dll` 侧向冲刺减速的离线二进制补丁脚本。

注：`plugins/` 下的内存补丁只限个人离线或 LAN 模式使用，不能用于任何联机或公开服务器。Plutonium 客户端更新后内存偏移可能变化，插件内置了逐字节预检，校验不通过会直接中止不写入。仓库里不放编译好的 `.dll`，需要用的话请自己读源码并在 Visual Studio 编译，风险自负。

---

## 怎么开始

具体的软件清单、目录联接方法和首次构建步骤写在 [`SETUP.md`](SETUP.md)，大致流程是这样：

1. 按 [`SETUP.md`](SETUP.md) 备好正版 BO2、Plutonium r5369（LAN 模式）、Python 3.10+、`gsc-tool`，以及两个版本的 OpenAssetTools——`MW3Port` 和 `WeaponForge` 必须用 0.34.1+，`CharForge`、迷彩和 UI 工具继续用 0.34.0（原因见 [`docs/pitfalls.md`](docs/pitfalls.md)）。
2. 把 [`tools/config.local.json.example`](tools/config.local.json.example) 复制成 `tools/config.local.json` 并填好本机路径（或者配置 `BO2_*` 环境变量）。
3. 跑一下路径自检：
   ```powershell
   python tools/paths.py
   ```
   看到 `GAME`、`R5369`、`OAT`、`OAT_341`、`GSC_TOOL` 都显示 `ok` 再往下走。
4. 动手改东西之前建议先看 [`docs/loading_rules.md`](docs/loading_rules.md) 和 [`docs/WORKFLOW.md`](docs/WORKFLOW.md)，尤其注意别整个删除 mod 文件夹（里面有玩家存档），替换已经加载过的 `mod.ff` 前要先关掉游戏和 Plutonium 进程。
5. 跟着 [`SETUP.md`](SETUP.md) 末尾的首次构建步骤，先拿 `PrestigeClear` 或 `Camo` 跑通一次打包，或者直接启动 `WeaponForge` 导出原版武器并生成第一个 `mp_weaponforge`。

---

## 已知限制

逆向和实测下来的引擎硬上限全部记在 [`docs/limits.md`](docs/limits.md) 里，常见的几个卡点先列在这里：

- 游戏一次只能加载 1 个 mod，想让人物、武器、迷彩、自定义地图同时生效，需要通过 `WeaponForge` 合并成一个 `mp_weaponforge`。
- 已注册武器硬上限是 256（8 位序号，无法扩容），而 3 张武器去重表（弹匣 / 弹药 / 共享弹药上限）原版只有 `[256]` 大小。多武器合并包最先爆的就是弹匣表，越界会直接导致迷彩失效甚至崩溃，在 r5369 下需要配合 `poolexpand_wt` 把这 3 张表搬迁到 `[4096]`。
- 局内人数上限 18 人（房主 + 17 人机），原版大厅限制 11 个人机只是 UI 菜单问题，需要配合 `scripts/` 下的脚本和 Bot Warfare 1.1.1 使用。
- 单角色骨骼不能超过 160 根（构建时要求主体 + 附件 ≤ 130，启用面部借骨时为 131），单条动画轨道 ≤ 160 根（同一 mod 内物理链骨骼合计 ≤ 49）。OAT 打出来的 `image` 在 `mod.ff` 里不带像素数据，必须配 `mod.iwd`，否则游戏里贴图全黑。
- 自建地图（`MapPort`）只支持 Plutonium r5369 LAN，r4047 加载会崩溃；由于 OAT BSP 2.0 编译器限制，目前没有 PVS 遮挡剔除，BSP 世界面片也不显示弹孔（详细能力边界见 [`docs/MAP_PORTING.md`](docs/MAP_PORTING.md)）。

---

## 本仓库不包含什么

下面这些东西没有放进仓库，需要自己合法获取或在本地生成：

1. 游戏本体和提取资产：不含 BO2、MW3、Snowbreak 或其他任何游戏的 `.ff`、`.iwd`、模型、贴图、音效和脚本转储（`zone/`、`vanilla/`、解包工作目录等）。
2. 已构建的 Mod 成品：不含任何成品 `mod.ff`、`mod.iwd` 或合并包。
3. 第三方工具与编译产物：不含 OpenAssetTools、gsc-tool、GrayWolf、Bot Warfare、Plutonium 客户端、.NET SDK，也不含 `plugins/` 编译出来的 `.dll`，完整清单与来源见 [`THIRD_PARTY.md`](THIRD_PARTY.md)。
4. 本机路径配置与密钥：不含 `tools/config.local.json`（只提供模板 [`tools/config.local.json.example`](tools/config.local.json.example)）和任何解包密钥。

---

## 免责声明与开源许可

- 这是一个非官方的玩家自制开源工具链，与 Activision、Treyarch、Infinity Ward、Plutonium 项目组以及 Snowbreak 的开发商、发行商没有任何关联、授权或背书关系。
- 使用前你必须合法拥有对应游戏的正版拷贝。通过本仓库工具提取或转换的模型、贴图、音频和数据只限个人离线学习与游玩，请勿在网络上传播，也不要用于商业用途。
- 仓库里的内存补丁插件只限个人离线或 LAN 模式使用，严禁用于联机或公开服务器。
- 本项目以 GNU General Public License v3.0（GPL-3.0）开源发布，完整条款见 [`LICENSE`](LICENSE)；第三方依赖各自遵守其原有许可证，见 [`THIRD_PARTY.md`](THIRD_PARTY.md)。
