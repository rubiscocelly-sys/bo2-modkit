# CLAUDE.md — BO2（Plutonium T6）离线 Mod 工具链项目指南

本文件供使用 Claude Code（或其他 AI 编程助手）协作开发本仓库的开发者阅读，汇总**跨任务的硬规则、引擎上限、常见坑、工作方式与文档/技能索引**。动手改任何具体模块前，请先阅读对应工具的 README 与 [`skills/`](skills/) 下的领域技能文档。

状态用语约定：**已定稿**（实机进游戏测试正常）/ **部分实测** / **未实测** / **已放弃**。

---

## 1. 运行环境与路径约定

- **主客户端**：官方 **Plutonium T6 r5369（LAN 模式）**，位于 `%LOCALAPPDATA%\Plutonium`。
  - Mods 目录：`%LOCALAPPDATA%\Plutonium\storage\t6\mods`（推荐设为指向 `<BO2_GAME>\storage\t6\mods` 的目录联接）。
  - 全局脚本与 Lua 覆盖：源在 `<BO2_GAME>\storage\t6\scripts\mp` 与 `ui_mp`，修改后运行 `python tools/r5369_sync.py` 推到 `%LOCALAPPDATA%\Plutonium\storage\t6\raw\`（自动跳过 `bots*.gsc`、`ranked.gsc` 与较新的官方 Lua）。
  - 日志：`%LOCALAPPDATA%\Plutonium\storage\t6\main\console_mp.log`；存档：`%LOCALAPPDATA%\Plutonium\storage\t6\players\mods\mp_<名>\`。
- **路径配置唯一来源**：[`tools/paths.py`](tools/paths.py)（优先级：环境变量 `BO2_*` > `tools/config.local.json` > 默认值）。
  - **禁止在工具代码中硬编码绝对路径或盘符路径**，一律使用 `paths.TOOLS`、`paths.GAME`、`paths.OAT`、`paths.OAT_341`、`paths.BLENDER` 等常量。
  - 环境初始化与自检见 [`SETUP.md`](SETUP.md)，运行 `python tools/paths.py` 验证本机路径。

---

## 2. 核心加载规则摘要（全文见 [`docs/loading_rules.md`](docs/loading_rules.md)）

- `scripts/mp/*.gsc` 每张图加载**明文源码**，与是否加载 mod 无关；按文件名顺序，所有 `main()` 执行完毕后再依次执行 `init()`。`ui_mp/t6/` 的 Lua 按 `require` 名覆盖原版。
- Mod 结构为 `mods/mp_<名>/mod.ff`（+ `mod.iwd`、`mod.json`）：**文件夹名必须 `mp_` + 纯 ASCII；一次只能加载 1 个 mod**，多内容共存需通过 `tools/WeaponForge/` 合并。
- **红线 1（玩家存档）**：游戏会向 mod 目录写入玩家存档（`mpStats`、`mpClassSets`、`games_mp.log`），**永远不要整个删除 mod 文件夹**，只删/替换 `mod.ff`、`mod.iwd`、`mod.json`。
- **红线 2（热替换崩溃）**：游戏运行期间替换已加载过 mod 的 `mod.ff`，再次载入会直接崩溃 → **重装前先请用户完全关闭游戏（含 Plutonium 进程）**。
- `replacefunc(getfunction("maps/mp/...", "名"), ::新函数)` 替换原版 GSC 函数时，替换函数内不能直接回调原函数，通常需整段复制修改。
- GSC / Lua 注释保持**纯 ASCII**；改完 GSC 必须运行 `python tools/gsc_check.py`。`gsc-tool` 不检查外部函数（`Unresolved external` 进游戏才报），跨文件调用一律写全路径。
- **`getsubstr(s, start, end)` 第三个参数是结束索引不是长度**；切分前后缀用 `strtok`。
- Fastfile 二进制补丁（如 `tools/CharForge/t6ff.py`）修改前必须先做到逐字节复现 Linker 输出。

---

## 3. 引擎硬限制摘要（完整数据表见 [`docs/limits.md`](docs/limits.md)）

- **玩家数**：上限 **18**（房主 + 17 人机）；原版 11 只是菜单限制。
- **武器序号 / 去重表**：**已注册武器 ≤ 256**（8 位硬上限）；3 张武器去重表（弹匣 / 弹药 / 共享弹药上限）原版仅 **`[256]`** 且无边界检查，多武器 mod 极易先爆弹匣表导致全局迷彩失效或崩溃 → r5369 需配合 [`plugins/PoolExpand/r5369_plugin/`](plugins/PoolExpand/r5369_plugin/README.md) 搬迁至 `[4096]`。`attachmentunique` 上限为 **2048**（`pool[30]`）。
- **资源池**：r5369 原生已扩 `image=10752`、`material=9984`、`xanim=10400`、`xmodel=2800`、`weapon=512`、`entrypool`；旧版 r4047 原版 `image 5376 / material 4992 / entrypool 38400` 需 PoolExpand（上限 65536）。
- **音效库（sound）池**：**32**，合并包用 `tools/WeaponForge/modpack.py` 合并为单库 `mpl_merged.all.sabl`。
- **模型 / 动画 / 贴图 / UI**：单角色骨骼 **≤ 160**（构建要求主体 + 附件 **≤ 130**，面部借骨 131）；动画轨道 **≤ 160**（同 mod 物理链骨骼合计 **≤ 49**）；动画模型每 LOD **≤ 32767** 顶点；OAT 构建的 `image` 必须带 **`mod.iwd`** 否则全黑；迷彩普通页最多新增 **1** 槽（17/18，引擎选项表 46/47），DLC 页只能替换；徽章 **32** 层且单层单色；`mod.json` `description` 建议 **< 120 字符**（超 ~1700 会撑爆弹窗）。

---

## 4. 跨任务关键坑摘要（全文见 [`docs/pitfalls.md`](docs/pitfalls.md)）

- **Linker 外部引用**：非自制资产一律写 `image,,名` / `material,,名` / `xmodel,,名`，避免无像素同名图弄黑原版全局贴图（如 `weapon_camo_neutral`）；`--base-folder` 指向含 `raw/` 与 `zone_source/` 的目录，切勿写成 `build/raw`。
- **Zone 声明**：zone 名必须是 `mod`（`>name,mod`），带贴图必加 `>iwd,mod`；构建后用 `Unlinker --list` 检查是否与原版或参照枪重名。
- **双 OAT 版本（极重要）**：**武器构建一律用 OAT 0.34.1+**（`paths.OAT_341`）——0.34.0 会把 `au_*_none` 的 `soundOverrides`/`effectOverrides` 写成 0 导致消音器等全部失效；人物 / 迷彩 / UI 工具继续用 0.34.0（`paths.OAT`）。
- **外部素材与密钥**：UE4 提取检查 `UseUV1`、`TwoSided`；任何解包密钥绝不打印、绝不提交；提取资产仅供个人离线使用。
- **插件安全**：`plugins/` 内存补丁仅限离线 / LAN 模式，Plutonium 更新可能失效（启动时逐字节校验，不符即中止）。

---

## 5. 工作方式（全文见 [`docs/WORKFLOW.md`](docs/WORKFLOW.md)）

1. 先读原版脚本或导出数据确认机制再改；优先脚本、Lua 覆盖、`mod.ff`，尽量不碰内存补丁。
2. **离线静态检查先行**：`python tools/gsc_check.py`、`Unlinker --list` 回读、Python 自测（如 `forge_core.py --selftest`、`verify_static.py`）全部通过后，再请用户进游戏实测；**未实测的结论必须明确标注**。
3. **预览一律用 Blender（EEVEE）**：人物进游戏前先看关节变形与穿模，MW3 移植先在 Blender 面板演示动作，迷彩用 `class_row.py` 出对比图。
4. **安全操作与备份**：改/删游戏目录前先列清单；非自建原件首次修改留 `.bak17`；不要把备份放进会被自动扫描的目录（`tools/AnimForge/packs/`、`skills/`、`scripts/mp/`）；不直接部署未经审查的二进制插件。
5. 批量分析、资料整理或初稿任务可按需委托给子代理（sub-agent）完成，最终仍须执行离线静态验收。

---

## 6. 文档与 Skills 索引

### 核心文档（`docs/`）
| 主题 | 文档 |
|---|---|
| 加载规则（r5369 / 脚本 / Mod / GSC） | [`docs/loading_rules.md`](docs/loading_rules.md) |
| 引擎硬限制与资源池对比 | [`docs/limits.md`](docs/limits.md) |
| 跨任务常见坑 | [`docs/pitfalls.md`](docs/pitfalls.md) |
| 开发流程与备份规范 | [`docs/WORKFLOW.md`](docs/WORKFLOW.md) |
| 环境安装与首次构建 | [`SETUP.md`](SETUP.md) / [`THIRD_PARTY.md`](THIRD_PARTY.md) |
| 17 人机、难度混搭与无 AI 假人 | [`docs/BOTS.md`](docs/BOTS.md) / [`docs/dummy_commands.md`](docs/dummy_commands.md) |
| MW3 发枪控制台编号表 | [`docs/give_weapon_list.md`](docs/give_weapon_list.md) |
| r4047 → r5369 迁移全记录 | [`docs/R5369_MIGRATION.md`](docs/R5369_MIGRATION.md) |
| 工具总地图与更新日志 | [`docs/MODTOOLS_README.txt`](docs/MODTOOLS_README.txt) / [`docs/CHANGELOG.md`](docs/CHANGELOG.md) |

### 任务技能与工具文档（`skills/` & `tools/`）
| 任务类型 | 先读 Skill | 配套工具文档 |
|---|---|---|
| 人物模型（PMX / UE4 → 玩家模型、物理、关节、热成像、面部） | [`skills/bo2-player-model/`](skills/bo2-player-model/) | [`tools/CharForge/README.txt`](tools/CharForge/README.txt)、[`tools/SnowExtract/README.txt`](tools/SnowExtract/README.txt) |
| MW3 武器整把移植 / 铁瞄居中对齐 | [`skills/bo2-mw3-weapon-port/`](skills/bo2-mw3-weapon-port/) | [`tools/MW3Port/README.txt`](tools/MW3Port/README.txt) |
| 第一人称武器动画包 | [`skills/bo2-weapon-anim/`](skills/bo2-weapon-anim/) | [`tools/AnimForge/README.txt`](tools/AnimForge/README.txt) |
| 迷彩机制研究 / 制作双层自定义迷彩 | [`skills/bo2-weapon-camo/`](skills/bo2-weapon-camo/)、[`skills/bo2-custom-camo/`](skills/bo2-custom-camo/) | [`tools/Camo/shared/README.txt`](tools/Camo/shared/README.txt) |
| 外部枪模换皮 / 独立新武器 | [`skills/bo2-weapon-model-swap/`](skills/bo2-weapon-model-swap/) | [`tools/BaishaM27/README.txt`](tools/BaishaM27/README.txt)、[`tools/BaiShaZouMing/README.txt`](tools/BaiShaZouMing/README.txt)、[`tools/QxsqDM/README.txt`](tools/QxsqDM/README.txt) |
| WeaponForge 内部机制与合并打包 | — | [`tools/WeaponForge/DEV_NOTES.md`](tools/WeaponForge/DEV_NOTES.md)、[`tools/WeaponForge/使用说明.txt`](tools/WeaponForge/使用说明.txt) |
| 地图移植（MW3 → BO2 r5369 自定义 BSP） | [`skills/bo2-map-port/`](skills/bo2-map-port/) | [`docs/MAP_PORTING.md`](docs/MAP_PORTING.md)、[`tools/MapPort/HANDOFF.md`](tools/MapPort/HANDOFF.md)、[`tools/MapPort/README.md`](tools/MapPort/README.md) |
| 引擎池扩容 / 名片修复 / 人机引擎难度 / 安卓导出 | — | [`plugins/PoolExpand/r5369_plugin/README.md`](plugins/PoolExpand/r5369_plugin/README.md)、[`plugins/CallingCard/r5369_cardfix/README.md`](plugins/CallingCard/r5369_cardfix/README.md)、[`plugins/BotSkill/README.md`](plugins/BotSkill/README.md)、[`tools/RequiemExport/README.txt`](tools/RequiemExport/README.txt) |
