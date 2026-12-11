# 从 Plutonium r4047 迁移到 r5369（LAN 模式）：差异分析与迁移实录

整理日期：2026-12-04～2026-12-05。相关静态逆向报告见 [`tools/MapPort/research/F_plutonium_r5369_vs_r4047.md`](../tools/MapPort/research/F_plutonium_r5369_vs_r4047.md) 与 [`tools/MapPort/research/G_weapon_limits_r5369.md`](../tools/MapPort/research/G_weapon_limits_r5369.md)。
可信度标记：**【实测】** 经过实际进游戏验证或日志确认；**【推断】** 基于代码 / 二进制 / 文档分析得出；**【未知】** 尚未验证。

---

## 0. 结论先行

- **迁移难度：中偏高。** 工作量大头不在 mod 本身，而在三件事：① Bot Warfare 适配层要重写（r4516 起移除了旧 `botclear*` 内建）；② 武器 `[256]` 弹匣/弹药去重表仍需 r5369 插件搬迁；③ 安装与脚本同步路径从游戏目录迁至 `%LOCALAPPDATA%\Plutonium`。
- 纯 `mod.ff` / `mod.iwd` 的独立 mod **基本可原样在 r5369 加载**；`mp_weaponforge` 与 `mp_mw3_weapons_lite` 这类大型多武器合并包需配合 `poolexpand_wt` 插件（仅搬迁 3 张 `[256]` 武器去重表）。
- 风险最高的三项：**(a) 17 人机（Bot Warfare 适配器）**，**(b) 武器 256 序号 / `[256]` 弹匣去重表**，**(c) 存档路径与格式兼容**。
- 好处：自建地图可用（MapPort）；r5369 原生自带 `XAssetEntry` 扩容、`image`/`material` 池翻倍、材质重定位、`BG_AddAmmoClip` 修复；TU17 FFOTD；官方持续更新。
- 代价：r4047 是冻结的旧环境，r5369 会自动更新，**任何一次客户端更新都可能让内存补丁插件失效**（所有插件均内置逐字节预检，校验不符会安全中止）。
- **建议策略：并行迁移，不删 r4047。** 保留旧环境直到 r5369 通过全部回归测试。

---

## 1. 需要迁移的资产类别

### 1.1 Mod（`<BO2_GAME>\storage\t6\mods\`）
| 类别 | 内容 | 迁移要点 |
|---|---|---|
| 大型合并包 | `mp_weaponforge`（WeaponForge 总合并包）、`mp_mw3_weapons_lite`（49 把 MW3 武器合集） | **首要回归对象**，武器数量接近 256 上限且弹匣去重表超过 256，必须加载 `poolexpand_wt` 插件 |
| 人物 Mod | CharForge 生成的各阵营人物包（含 `_load.csc` 面部表情覆盖） | 纯 `mod.ff` + `mod.iwd`；`_load.csc` 覆盖在 r5369 **【实测】正常** |
| MW3 武器 | 单枪及分类合集 | 纯 `mod.ff` + `.sabl`；依赖 `checkclasses.lua` 防止自定义武器槽被重置 |
| 迷彩 / UI | 自定义迷彩、`mp_cardtest`、`mp_mainmenubg`、`mp_prestigeclear` | 纯 `mod.ff` + `mod.iwd` |
| 武器换皮 / 动作包 | `BaishaM27`、`BaiShaZouMing`、`QxsqDM`、`AnimForge` 产物 | 纯 `mod.ff` + `mod.iwd` |

### 1.2 全局脚本（`scripts/mp/`）
| 脚本 | 来源 | r5369 风险 |
|---|---|---|
| `bots.gsc`（第三方 Bot Warfare 1.1.1，第 999 行 `level`→`self`）、`bots_adapter_pt6.gsc` | **第三方 + 适配层** | **高，必须更换适配层**（r4516+ 移除了旧 `botclear*` 内建） |
| `bots_17.gsc`、`bots_dummy.gsc`、`bots_melee.gsc` | 原创 | 低–中（`bots_17` / `bots_melee` 低；`bots_dummy` 依赖新适配层，【实测】通过） |
| `give_weapon`、`tvjavelin`、`charforge`、`charface`、`hud_toggle`、`scav_tweak`、`weaponforge_sprint`、`weaponforge_dwvariant` | 原创 | 低（使用 T6 原版内建 + `replacefunc`，【实测】通过） |
| `ranked.gsc`（mp / zm） | r4047 原装 | **不要迁移**，r5369 自带更新版 |

### 1.3 Lua 覆盖（`scripts/ui_mp/`）
自改的只有 3 个：`ui_mp/t6/menus/privategamelobby_project.lua`（解除 11 人机上限 → `EditBotOptions17`）、`ui_mp/t6/menus/checkclasses.lua`（自定义武器槽 ≥60 不被重置）、`ui_mp/t6/hud/class.lua`（nil / `pcall` 防护）。其余散装 Lua 与 r5369 `raw\` 同名文件一致或更旧，**不要迁移**。

### 1.4 补丁与第三方
- **PoolExpand**：r4047 版为 `bin4047\faultrep.dll`（代理 DLL，同时扩 image/material ×2、条目池 65536、weaptables `[4096]`），**与 r4047 内存布局强绑定**；r5369 改为 LAN 插件 `poolexpand_wt`（源码见 [`plugins/PoolExpand/r5369_plugin/README.md`](../plugins/PoolExpand/r5369_plugin/README.md)），仅搬迁 3 张 `[256]` 武器去重表。
- 旧整合包的 `Plugins\*.Red32n` 为 Redacted 客户端专用，**r4047 / r5369 均不加载，不迁移**。
- r4047 原装文件**不要拷进 r5369**：`ffotd_tu13_*.ff`、`soundaliaslists\`、`dvars.json`、`mainmenu.lua`、`scoreboard.lua` 等。

### 1.5 工具链（路径配置）
所有构建工具统一通过 [`tools/paths.py`](../tools/paths.py) 读取路径（支持 `BO2_*` 环境变量与 `tools/config.local.json`）。构建阶段读取 `<BO2_GAME>\zone\all\*.ff` 与 `t6mp.exe`——**两个客户端共用同一份游戏本体**，因此构建产物本身不用重做，只需同步脚本或对 `mods` 目录建 junction。

### 1.6 玩家存档
- r4047：每个 mod 的 `mpStats`（50,176 B）、`mpClassSets`（14,336 B）在 `<BO2_GAME>\storage\t6\mods\<mod>\` 里；基础存档在 `storage\t6\players\`。
- r5369（r4906 起）：在 `%LOCALAPPDATA%\Plutonium\storage\t6\players\mods\<mod>\`；`mpStats` 50,968 B，`mpClassSets` 14,228 B。经实测可直接复制 r4047 的 `mpStats` + `mpClassSets` 过去保留等级、解锁和配装（见 [`tools/r5369_staging/save_compat.ps1`](../tools/r5369_staging/save_compat.ps1)）。

---

## 2. r4047 与 r5369 的关键差异

| 项 | r4047 | r5369 | 状态 |
|---|---|---|---|
| 目录 | `<BO2_GAME>\bin4047`，`storage\t6\` 在游戏目录 | `%LOCALAPPDATA%\Plutonium`，`storage\t6\` 在此；游戏本体仍指向 `<BO2_GAME>`（`zone\all` 共用） | 【实测】 |
| 全局 GSC | `storage\t6\scripts\mp` 加载 | 仍支持；`storage\t6\raw\scripts\mp` 优先于 `storage\t6\`；官方 `ranked.gsc` 放在 `raw` | 【实测】 |
| 散装 Lua | 无 mod 也加载 | **只在 `fs_game` 非空（加载 mod）时加载**；无 mod 时大厅回到内置 11 人机上限 | 【实测】 |
| mod 加载 | `mods\mp_xxx`，单 mod | 同；另有 `mod.json` 新字段，`.ipak` 可放 `mods` | 【实测】 |
| 存档 | 在 mod 目录内 | `players\mods\<mod>\` | 【实测】 |
| 日志 | 游戏根目录 `console.log` | `%LOCALAPPDATA%\Plutonium\storage\t6\main\console_mp.log` | 【实测】 |
| 人机内建 | 旧 `botclear*` 等 | r4516 起重构：删 7 个 `*clear*`，改 `botclearoverride`、`botmeleeparamsoverride`、`botbuttonoverride` 新语法（`+`/`-`/`~`） | 【实测】 |
| 命令行 | 旧写法 | `+set dvar val` / `+cmd` | changelog |
| 池容量 | 原版 + PoolExpand | 原生已扩：`image` 10752、`material` 9984、`xanim` 10400、`xmodel` 2800、`weapon` 512、`attachmentunique` 2048、`localize` 28672；**但武器 256 序号与 3 张 `[256]` 弹匣/弹药表未扩** | 【实测】 |
| 插件 | 无插件加载器（需 proxy DLL） | **LAN 模式客户端会加载 `plugins\*.dll`**；官方规定非 LAN 下客户端加载插件会封号 | 【实测】 |
| 自建地图 | 运行崩溃 | 可运行（`g_connectpaths`） | 【实测】 |
| 人数上限 | `sv_maxclients` 1..18 | 同域 1..18；默认 12，不经大厅直接 `map` 可能卡 12 | 【实测】 |

> 注：早期静态分析曾误判「r5369 客户端不加载插件」，实际已通过 LAN 模式日志证实客户端会加载 `plugins\*.dll`，以本文为准。

---

## 3. 迁移步骤（参考流程）

### 阶段 0：备份与基线
1. 备份 `%LOCALAPPDATA%\Plutonium\storage\t6\` 和 `<BO2_GAME>\storage\t6\` 中的 `scripts`、`ui_mp` 以及各 mod 的 `mpStats` / `mpClassSets`（只备份存档，不用备份可重建的 `mod.ff`）。
2. 记录 r5369 当前版本号（`info.json`），以防后续自动更新导致偏移变化。
3. 确认 r5369 一律使用 **LAN 模式**启动（含插件时严禁联机）。

### 阶段 1：搬运纯资源与脚本
4. **mods 目录**（二选一）：
   - **A. junction（过渡期推荐）**：先把 r5369 独有的地图 mod 合并到 `<BO2_GAME>\storage\t6\mods`，再执行：
     ```powershell
     cmd /c mklink /J "$env:LOCALAPPDATA\Plutonium\storage\t6\mods" "<BO2_GAME>\storage\t6\mods"
     ```
     两边共享 mod（存档路径独立不冲突）；替换 `mod.ff` 前须关闭所有客户端。
   - **B. 直接复制**：彼此完全隔离，占用双倍磁盘空间。
5. 将 3 个 Lua 覆盖复制到 `%LOCALAPPDATA%\Plutonium\storage\t6\raw\ui_mp\t6\`（或使用 `python tools/r5369_sync.py` 自动同步）。
6. 将非第三方全局 GSC 复制到 `raw\scripts\mp\`（**不要复制** `ranked.gsc`、旧版 `bots*.gsc`、`.bak*`），运行 `python tools/gsc_check.py`。

### 阶段 2：验证基础环境与资产池
7. 在 r5369 LAN 模式先测试不加载 mod 与加载小 mod，进游戏控制台运行 `listassetpool` 确认容量：
   - **【实测】**：`material` 9984、`image` 10752、`xanim` 10400、`xmodel` 2800、`weapon` 512、`attachmentunique` 2048、`localize` 28672。
   - **结论**：`image` / `material` / `XAssetEntry` 池 r5369 已原生满足需求，旧版 PoolExpand 的这几项在 r5369 退役。
8. 不带插件直接加载大型多武器包（如 `mp_weaponforge`）进图会在 `0x00624D5F`（`sub_624d20`，登记共享弹药上限名到 `[256]` 表）崩溃——因为 r5369 未搬迁 3 张 `[256]` 武器去重表（27 处表引用、16 处计数器引用）。
9. 解决：编译并安装 [`plugins/PoolExpand/r5369_plugin/`](../plugins/PoolExpand/r5369_plugin/README.md)（`poolexpand_wt.dll`，仅搬迁 3 张 `[256]`→`[4096]` 表）。

### 阶段 3：Bot Warfare 适配
10. 上游 `ineedbots/t6_bot_warfare` master（`bw_version 1.2.0`）已改用 r4516+ 新内建（`botclearoverride(false)`、`botmeleeparamsoverride`、`botbuttonoverride` 的 `+`/`-`/`~` 语法）。
11. 最小迁移方案：只替换 `bots_adapter_pt6.gsc` 为新内建适配版，保留 `bots.gsc`（含第 999 行改动）、`bots_17.gsc`、`bots_dummy.gsc`、`bots_melee.gsc`；可用 [`tools/r5369_staging/bots_switch.ps1`](../tools/r5369_staging/bots_switch.ps1) 快速切换开关。若不需要 Bot Warfare 增强，也可退回原版 AI 凑 18 人（不放 `bots*.gsc`）。

### 阶段 4：存档迁移
12. 先让 r5369 为 mod 生成初始存档目录，关闭游戏后使用 [`tools/r5369_staging/save_compat.ps1`](../tools/r5369_staging/save_compat.ps1) 将 r4047 的 `mpStats` / `mpClassSets` 复制到 `%LOCALAPPDATA%\Plutonium\storage\t6\players\mods\<mod>\`（自动保留旧版备份以便回滚）。
13. 基础 `players\*.cfg` / 键位建议手工对照，不要整目录覆盖。

### 阶段 5：工具链同步
14. [`tools/paths.py`](../tools/paths.py) 已增加 `R5369`、`R5369_RAW`、`R5369_PLAYERS_MODS`、`R5369_LOG`（可通过 `BO2_R5369` 覆盖）。
15. [`tools/r5369_sync.py`](../tools/r5369_sync.py) 负责将 `<BO2_GAME>\storage\t6\scripts\mp` 与 `ui_mp` 同步到 `R5369_RAW`（自动跳过 `bots*.gsc`、`ranked.gsc`、`.bak*`、`mainmenu.lua` 以及 r5369 侧更新的官方文件如 `scoreboard.lua`）。
16. [`tools/Release/`](../tools/Release/README.md) 中的一键打包脚本仍保留 r4047 布局（供旧整合包环境使用）。

---

## 4. 常见问题与注意事项

1. **插件 + 非 LAN = 封号风险**：`plugins/` 下有自定义 DLL 时必须严格使用 LAN 模式启动；不用时请移出 DLL。
2. **官方自动更新**：r5369 启动器会自动更新，可能改动内存地址或内建函数；所有插件加载前会校验目标地址字节，不符则跳过补丁并在日志报错。
3. **散装 Lua 在无 mod 时不生效**：无 mod 进大厅时只显示原版 11 人机；加载任意 mod 后 17 人机菜单与 `checkclasses.lua` 正常生效。
4. **武器 256 序号仍是硬上限**：r5369 的 `weapon` 池虽扩至 512，但引擎武器索引字段仍为 8 位（`uint8_t`，上限 256），继续加枪前务必查看 `poolexpand_wt` 日志余量。
5. **控制台日志位置变化**：r5369 日志位于 `%LOCALAPPDATA%\Plutonium\storage\t6\main\console_mp.log`。
6. **并发与文件占用**：两个客户端共用 `zone\all`（及 junction 后的 `mods`），同一时间只运行一个客户端，替换 `mod.ff` 前必须完全关闭游戏进程。

---

## 5. 回归测试记录（2026-12-05，全部【实测】）

- **武器去重表插件**：`mp_weaponforge` + `poolexpand_wt.dll`（43 处补丁全部 OK）在 r5369 进 `mp_nuketown_2020` 正常、配装预览无棋盘格；多次切图稳定。监视器峰值：`weapons 243/256`（余量 13，WARN）、`clip 317/4096`、`ammo 211/4096`、`sharedcap 18/4096`。证实弹匣表确实超过 256，无插件必崩。
- **17 人机与假人**：Bot Warfare 1.1.1 `bots.gsc` + 新适配层 + `bots_17.gsc` + `bots_dummy.gsc` 全部正常：17 人机满房、近战/趴射/瞄准正常、`bots17_mix` 难度混搭正常、`bots17_fill 0` 关闭补位不残留、`dummy_lineup` / `dummy_kick` 正常。
- **武器合集与脚本**：`mp_mw3_weapons_lite` 进图无棋盘格；`give_weapon`、`tvjavelin`、`hud_toggle` 正常；无脚本报错。
- **面部表情与存档**：`_load.csc` 覆盖在 r5369 正常工作；r4047 的 `mpStats` + `mpClassSets` 复制到 `players\mods\mp_weaponforge\` 后等级、解锁与自定义配装全部保留。
