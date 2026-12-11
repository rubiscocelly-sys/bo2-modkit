# Plutonium r5369 与 r4047 对比分析（T6 / BO2 MapPort 研究 F）

本报告以自包含方式对比便携版 **Plutonium r4047**（`<BO2_GAME>`，含 `bin4047\`、`games\`、`storage\t6\`）与官方 **Plutonium r5369**（`%LOCALAPPDATA%\Plutonium`，含 `bin\`、`games\`、`plugins\`、`storage\t6\`），聚焦《使命召唤9：黑色行动2》（T6，`t6mp` / `t6zm`）的 Mod 加载、自定义地图（MapPort）、资产池扩容与版本迁移影响。

> **分析边界与安全声明**
> - 本文的静态结论（2026-12-04）均来自对本地二进制、FastFile、日志与官方更新日志的只读分析；后续在 2026-12-04 与 2026-12-05 完成的局内实测及纠偏均在对应条目中明确标注日期与实测状态。
> - Plutonium 引导器（`plutonium-bootstrapper-win32.exe`）经过保护/混淆处理，部分初始化与运行时补丁安装代码无法通过静态分析读取；本文不涉及也不提供任何保护机制细节或绕过方法，所有静态不可见的参数均通过官方内置控制台命令（如 `listassetpool`）在离线 LAN 模式实测确认。
> - 任何内存补丁插件（`plugins/` 源码）**仅供个人离线 / LAN 模式使用，严禁在联机或公开服务器加载**；本仓库不分发编译后的 `.dll`，更新客户端可能导致偏移失效（插件均内置逐字节预检），使用者自负风险。

---

## 1. 分析对象与版本清单

完整的两版本文件体积、时间戳与 SHA-256 摘要见同目录 [`F_plutonium_diff.json`](F_plutonium_diff.json)（已跳过敏感的 `%LOCALAPPDATA%\Plutonium\config.json`）。

### 结论 1.1：全部 8 个游戏本体可执行文件（含 `t6mp.exe` / `t6zm.exe`）在 r4047 与 r5369 之间逐字节一致

- **目标版本 / 二进制**：Plutonium r4047（`<BO2_GAME>\games\*.exe`）vs Plutonium r5369（`%LOCALAPPDATA%\Plutonium\games\*.exe`）。
- **证据**：
  - `games/t6mp.exe`：`13,263,640` 字节，SHA-256 `770318175f0161aa7a1ff0f9a5530336836a99e72900d7608a63973e56004adf`（双端完全相同）。
  - `games/t6zm.exe`：`13,090,072` 字节，SHA-256 `2aff340f22f0c68bf46511c7bbc6167e4bb84524817f54cae08e8f60e6f9afc3`（双端完全相同）。
  - 其余 6 个可执行文件（`iw5mp.exe`、`iw5sp.exe`、`t4mp.exe`、`t4sp.exe`、`t5mp.exe`、`t5sp.exe`）SHA-256 亦完全相同（详见 `F_plutonium_diff.json` `identical_game_exes`）。
  - 结论推论：Plutonium 不在磁盘上分发修改后的 `t6mp.exe` / `t6zm.exe`，全部客户端补丁均由 `plutonium-bootstrapper-win32.exe` 在运行期施加。
- **分析方法**：对两套安装目录中 `games\` 下全部可执行文件计算文件大小与 SHA-256 并逐项比对。
- **如何验证与实测状态**：**静态校验确认（2026-12-04）**；任意用户均可对两套安装目录执行 `Get-FileHash -Algorithm SHA256` 复核。

### 结论 1.2：支持文件、启动器架构与引导器版本差异

- **目标版本 / 二进制**：Plutonium r4047（`cdn_info.json` 记 `revision: 4047`）vs Plutonium r5369（`info.json` 记 `{"revision":5369,"launchTarget":"bin/plutonium-launcher-win32.exe"}`）。
- **证据**：
  | 组件 | r4047（`<BO2_GAME>\bin4047\`） | r5369（`%LOCALAPPDATA%\Plutonium\bin\`） | 是否一致 |
  |---|---|---|---|
  | `plutonium-bootstrapper-win32.exe` | `12,902,648` B（PE32，编译时间戳 `2024-05-12T16:16:03Z`，SHA-256 `6fe034ba...61d`） | `19,154,736` B（PE32，编译时间戳 `2026-10-14T21:28:02Z`，SHA-256 `684e8844...7c`） | 否（+6.25 MB） |
  | `plutonium-launcher-win32.exe` | `3,060,472` B（`2024-05-12T16:15:32Z`，SHA-256 `5479cb19...d8`，导入 `AppCore.dll` / `Ultralight.dll` / `UltralightCore.dll` / `WebCore.dll`） | `11,214,128` B（`2026-10-14T21:27:36Z`，SHA-256 `04c89aa1...c1`，导入 `d3d11.dll` / `dwmapi.dll` / `D3DCOMPILER_47.dll`，`.rsrc` 约 `7.85` MB） | 否（r5367/r5369 重构为原生 D3D11 UI） |
  | `VibeCheck.exe` | `6,815,480` B（SHA-256 `4b053f45...2b`） | `6,815,480` B（SHA-256 `4b053f45...2b`） | **是** |
  | `discord_game_sdk.dll` | `3,154,744` B（SHA-256 `d8e7d9fe...df`） | `3,154,744` B（SHA-256 `d8e7d9fe...df`） | **是** |
  | `steam_api64.dll` | `298,856` B（SHA-256 `a44e5537...a9`） | `298,856` B（SHA-256 `a44e5537...a9`） | **是** |
  | Ultralight DLLs + `launcher/assets/` | 4 个 DLL（总计 ~24 MB）+ 43 个前端资源文件 | 已移除 | 已移除 |
- **分析方法**：只读解析 PE 头（Machine、TimeDateStamp、导入表、Authenticode 签名目录）及对比目录清单与 SHA-256。
- **如何验证与实测状态**：**静态校验确认（2026-12-04）**；在 PE 查看器（如 CFF Explorer / `pefile`）核对导入表与时间戳即可复现；r5369 原生启动器于 2026-12-04/05 实机启动确认正常。

---

## 2. r4047 → r5369 关键版本演进与字符串差异

### 结论 2.1：官方更新日志中对 T6 Mod 影响最大的 6 个里程碑

- **目标版本 / 二进制**：Plutonium 官方 T6 更新日志（`r4047` 至 `r5369`）。
- **证据**（来源：`https://plutonium.pw/docs/changelog/`）：
  1. **`r4516`（T6 重构）**：移除 `t6r/` 支持，裸文件迁至 `storage/t6/raw/`；日志迁至 `storage/t6/main/` 并默认开启 `console.log`；更新至 TU17 FFOTD（`ffotd_tu17_zm_147`）；命令行参数强制 `+set <dvar> <val>` / `+<cmd>`；移除旧插件加载器、切至 V1 Plugin SDK；**重构全部人机 GSC 内建**（移除 `botclear*` 一族，改为 `botmantleoverride` / `botclearoverride` / `botmeleeparamsoverride` / `botweaponoverride` / `botmovementoverride` / `botaimoverride` / `botbuttonoverride` 及 `r4542` 新增 `botremoteanglesoverride`）；新增 `fs_*` 沙箱文件 I/O、CSC `replacefunc` 等；修复自定义 FX 越界及 Transit 材质上限问题。
  2. **`r4811` – `r4875`**：`gsc-tool` 升至 `1.4.8`；新增 `usermaps` 下载（`r4837`）、`dvardump`、`meminfo`、`com_loadRawStringtables`（`r4855`）；允许 MP 加载 SP 地图与跨模式地图、新增 `r_skinnedCacheScale`（`r4875`）。
  3. **`r4891` – `r4906`**：**重定位材质表以允许 Mod 加载更多材质**（`r4891`）；配置/按键绑定改为按 Mod 隔离；**Mod 存档改存至 `storage/t6/players/mods/<mod>/`**（`r4906`）；新增 `use_localStats`、`dump_assets`。
  4. **`r5124` – `r5140`**：**支持在加载 Mod（`fs_game` 非空）时正确加载自定义地图与未签名 FastFile**（`r5124`）；**新增 `g_connectpaths` 路点连接与从磁盘 `raw/` 加载 `.paths` 文件**，并支持 `dump_assets` 导出原版路点（`r5140`）。
  5. **`r5162` – `r5278`**：LAN GUID 改为由用户名哈希稳定派生（`r5202`）；对齐自定义 GSC `main()` 时机（`r5214`）；新增 `typeof`/`struct*`/`getfield*` 等 GSC 内建、`fix_mouse_lag`、`raw_input`、`classIsValid`、`g_fix_sound_notify_ref_leak`；`dump_assets` 支持导出武器与配件；支持裸本地化字符串。
  6. **`r5304` – `r5369`**：**强制仅在加载 Mod（`fs_game` 非空）时允许 raw LUI 与 raw CSC**（`r5304`）；内置 LUI 菜单与本地化字符串迁入 `plutonium_mp.ff` / `plutonium_zm.ff`；修复 `BG_AddAmmoClip` 崩溃（详见 [`G_weapon_limits_r5369.md`](G_weapon_limits_r5369.md)）；新增 `replacebuiltinfunction`/`replacebuiltinmethod`/`invokebuiltin`/`getcallstack`；修复从 `mods/` 加载 `.ipak`（`r5338`）；新增 `sv_botsFixSprintIssue`/`sv_botsRecoil`（`r5340`）；LAN 模式跳过补丁与目录校验（`r5354`）；启动器重构为原生 D3D11 UI（`r5367`/`r5369`）。
- **分析方法**：逐条比对官方更新日志并交叉核对两个版本引导器的可读字符串差异。
- **如何验证与实测状态**：
  - `r4516` 人机内建重构（旧 `bots_adapter_pt6.gsc` 调用已移除的 `botclear*`）、`r4906` 存档路径迁移、`r5124`/`r5140` 自定义地图与 `g_connectpaths`、`r5304` raw LUI 门控：**均已在 2026-12-04 / 2026-12-05 局内实测确认**（见 [`docs/R5369_MIGRATION.md`](../../../docs/R5369_MIGRATION.md)）。

### 结论 2.2：引导器可读字符串与符号差异统计

- **目标版本 / 二进制**：`plutonium-bootstrapper-win32.exe`（r4047 vs r5369）。
- **证据**：
  - 从两版引导器可读区域提取长度 `>= 5` 的 ASCII + UTF-16LE 字符串：r4047 共 `53,884` 条，r5369 共 `85,487` 条（新增 `54,958` 条、移除 `23,355` 条；分类计数见 `F_plutonium_diff.json`）。
  - 关键新增字符串样本（原文实证）：
    - 路径与自定义地图：`"usermaps/"`、`"Loading paths from raw..."`、`"Connecting paths..."`、`"Map does not have paths generated."`、`"Run the game with \"g_connectpaths 1\" to generate paths."`、`"Run the game with \"g_connectpaths 2\" to generate paths and auto quit."`、`"Path node count mismatch in bsp file. Recompile the map to fix."`、`"Path_LoadPathsInternal: path has too many links"`、`"Added ipak file: %s"`。
    - 武器相关报错：`"BG_AddAmmoClip: Too many weapons"`、`"BG_SetAmmoInClip: Too many weapons"`、`"BG_SetupWeaponVariantDef: too many weapons loaded"`（其中两条属 T5，一条属 T6 `heldWeapons[15]` 空指针修复，详见 [`G_weapon_limits_r5369.md`](G_weapon_limits_r5369.md)）。
    - 诊断命令与 Dvar：`dump_assets`、`dvardump`、`meminfo`、`scripthashes`、`ui_loadRawMenus`、`com_loadRawStringtables`、`use_localStats`、`modStats`、`r_skinnedCacheScale`、`sv_botsFixSprintIssue`、`sv_botsRecoil`。
    - 新版 Mod 元数据与菜单列表：`ui_mp/mod.txt`、`ui_mp/mod_ingame.txt`、`"/mod.json"`、`"modDescr"`、`"modCompat"`、`"ui_preview"`、`"description.txt"`、`"mod.arena"`。
  - 关键移除字符串样本：`"t6r/data"`、`"gzT6r"`、`"fs_localAppData"`、`"botclearoverrides"`、`"sv_enableItemRestriction"`、`"sv_maxClients"`（驼峰写法）、`"plugin_path"`。
  - 两版均存在的插件加载器字符串（r4047 文件偏移 `0x8e6df` 附近 / r5369 文件偏移 `0x676df` 附近）：`"USAGE: loadplugin <name>"`、`"scanning \"%s\" for plugins..."`、`"loading plugin \"%s\"..."`、`"failed to load plugin \"%s\": 0x%08X."`。
- **分析方法**：对两版引导器可读段做 ASCII 与 UTF-16LE 字符串提取、集合求差与按功能类别分组筛选。
- **如何验证与实测状态**：**静态提取确认（2026-12-04）**；部分新增字符串（`"Connecting paths..."`、`listassetpool`、`meminfo`、`dvardump`、插件加载日志）已于 **2026-12-04 / 2026-12-05 在 r5369 实机日志中观察到**。

---

## 3. Mod、脚本、LUI 与存档加载行为差异

### 结论 3.1：r5369 强制仅在加载 Mod（`fs_game` 非空）时加载 raw LUI 覆盖与 raw CSC

- **目标版本 / 二进制**：Plutonium r4047 vs Plutonium r5369（T6 MP / ZM）。
- **证据**：
  - r4047 启动日志（`<BO2_GAME>\console.log` 第 39–64 行）：在未执行任何 `loadmod`（`fs_game` 为空）时即打印 `Loaded menu file: ui_mp/t6/menus/privategamelobby_project.lua`、`class.lua` 等。
  - r5369 启动日志（`%LOCALAPPDATA%\Plutonium\console.log`）：第 22 行显示搜索路径包含 `%LOCALAPPDATA%\Plutonium\storage\t6/raw`（其下已放 `privategamelobby_project.lua`、`class.lua`），第 50–52 行加载内置 `plutonium_mp.ff` / `plutonium_zm.ff`；在 `fs_game` 为空的第 1–498 行中**出现 0 条 `Loaded menu file:`**。直到第 507 行 `SV_Shutdown: EXE_LOADMOD` 加载 Mod 之后，第 519–531、691–697、780–790 行才打印 `Loaded menu file: ...`。
  - 裸 GSC 源码仍受支持（`storage\t6\raw\scripts\mp\*.gsc` / `scripts\zm\` / `scripts\`），但 `r5214` 调整了 `main()` 执行时机，`r5304` 限制裸 `.csc` 仅在 `fs_game` 生效；Mod 打包进 `mod.ff` 的 `_load.csc`（如面部表情系统）在 r5369 正常工作。
- **分析方法**：比对两版客户端实际运行产生的 `console.log`，并结合官方 `r5304` 更新日志与 `loading-mods` 文档。
- **如何验证与实测状态**：
  - raw LUI 仅在 `fs_game` 生效：**日志实证（2026-12-04）+ 局内实测确认（2026-12-05）**。
  - `mod.ff` 内 `_load.csc` 覆盖在 r5369 生效：**局内实测通过（2026-12-05，见 [`docs/R5369_MIGRATION.md`](../../../docs/R5369_MIGRATION.md)）**。
  - 裸 `storage\t6\ui_mp\`（不放在 `raw\` 下）与 `storage\t6\raw\ui_mp\` 在 r5369 是否完全等价：**仅日志见搜索路径同时含 `raw` 与根，未单独实测**（实际项目统一同步到 `storage\t6\raw\`）。

### 结论 3.2：Mod 存档、配置与日志路径变更

- **目标版本 / 二进制**：Plutonium r4047 vs Plutonium r5369。
- **证据**：
  - r4047：Mod 玩家数据直接写在 `storage\t6\mods\<mod>\`（如 `mpStats`、`mpClassSets`、`games_mp.log`），主日志在游戏根目录 `console.log`。
  - r5369：磁盘实测观察到 Mod 存档与绑定写入 `%LOCALAPPDATA%\Plutonium\storage\t6\players\mods\<mod>\`（内含 `zmStats`/`mpStats`、`mpClassSets`、`bindings_*.bdg`、`plutonium_*.cfg`）；客户端日志写入 `%LOCALAPPDATA%\Plutonium\storage\t6\main\console_mp.log` / `console_zm.log`。
  - 引导器 `r5369` 可读函数（`0x12ae3840` / `0x12dd8170`）以安装目录的 `storage\t6` 解析 `fs_homepath`；因此共享大体积 `mods\` 目录推荐对 `storage\t6\mods` 建 NTFS 目录联接（`mklink /J`），而不是共享整个 `storage\t6`。
- **分析方法**：目录结构对比、引导器路径解析函数静态分析、实机存档复制测试。
- **如何验证与实测状态**：**已实测确认（2026-12-05）**——关闭游戏后将 r4047 的 `mpStats` 与 `mpClassSets` 复制到 `%LOCALAPPDATA%\Plutonium\storage\t6\players\mods\<mod>\`，等级、解锁与自定义配装完整保留；`mods` 目录 junction 实测正常。

---

## 4. 自定义地图加载与 `t6zm.exe` `0x005FFD13` 崩溃根因分析

### 结论 4.1：r4047 运行社区自定义地图（`zm_ShepsNacht`）在 `t6zm.exe` `0x005FFD13` 崩溃的精确机理

- **目标版本 / 二进制**：`games\t6zm.exe`（`13,090,072` B，SHA-256 `2aff340f...9afc3`）运行于 Plutonium r4047；测试样本为社区移植地图 `zm_ShepsNacht v1.4`（`zm_transit.ff`）。
- **证据**：
  - **运行期崩溃日志（2026-12-04，r4047 崩溃记录器捕获）**：
    - `eip = 0x005FFD13`（异常 `0xC0000005`），指令字节 `8b 77 40 0f b7 44 1e 04`（`mov esi, [edi+0x40]; movzx eax, word ptr [esi+ebx+4]`）。
    - 寄存器现场：`edx = 0x02196364`，`edi = 0x2AA043C8`，`eax = 0x00006170`（小端 ASCII `"pa"`），`esi = 0x65646F6E`（ASCII `"node"`），`ebx = (0x6170 - 1) * 0x10 = 0x000616F0`，访问无效地址 `0x65646F6E + 0x000616F0 + 4 = 0x656A8662`。
    - 栈回溯锚点：`0x0058A55C` → `0x0067F00C`。
  - **反编译定位（`t6zm.exe`）**：
    - 调用链：`sub_67e970`（`G_InitGame`，`0x0067F007`）→ `sub_58a520`（`0x0058A557`）→ `sub_5ffb30`（`0x005FFB30..0x005FFE00`，处理与 `DYNAMICPATH` 实体相交的 `pathnode` 连线断开/更新）。
    - `sub_5ffb30` 读取全局指针 `[0x00D65774]`（静态指向 `0x02196364`，即 `DB_XAssetPool[13]` = `g_gameWorldMp`，与崩溃现场 `edx = 0x02196364` 完全吻合），并遍历 `[0x02E05284]`（`pathData.nodeCount`）个步长 `0x90`（144 B）的 `pathnode_t` 结构体（位于 `*(int*)(0x02196364 + 0xC)`）。
    - 在每个相交节点 `edi` 处读取 `totalLinkCount = *(uint16_t*)(edi + 0x3C)` 与 `Links = *(pathlink_s**)(edi + 0x40)`，随后解引用 `Links[k].nodeNum`（`+4`）。
  - **FastFile 资产结构核验**：
    - 解包 `zm_ShepsNacht/zm_transit.ff` 后，偏移 `0xD037380` 处的 `GameWorldMp` 中 `nodeCount = 0`、`originalNodeCount = 0`、`nodes = 0xFFFFFFFF`（紧随 `128 * 0x90 = 0x4800` 零字节，范围 `0xD0373C6..0xD03BBC6`），紧接着偏移 `0xD03BBC6` 即为 `MapEnts`（实体文本始于 `0xD03BC04`，含 `998` 个 `node_pathnode` 与 `24` 个 `node_negotiation_*` 实体，首个 `"pathnode"` 字符串位于 `0xD03D8EC`）。
    - 原版 `t6zm.exe` 的 `sub_4b1310`（`G_Spawn` 处理 `"node_"` 实体）经 `sub_6c6060` → `sub_6c1ba0` 仅允许 `nodeCount - originalNodeCount < 128`（`0x7F`）个动态节点，超出时会报 `Com_Error("Ran out of dynamically spawned pathnodes %d", 128)`。
    - 现场 `edi + 0x3C..+0x43` 恰好为 `"pa??node"`，证实 `sub_5ffb30` 越界读到了相邻 `MapEnts` 实体文本中的 `"pathnode"` 字符串而非合法的 `pathnode_t` 结构。
- **分析方法**：崩溃现场寄存器/指令回溯 + 对 `t6zm.exe` 反汇编/反编译 + 解包自定义地图 `.ff` 检查 `GameWorldMp` 与 `MapEnts` 原始字节布局。
- **如何验证与实测状态**：
  - `0x005FFD13` 崩溃现场与 `sub_5ffb30` 结构体布局：**2026-12-04 实机崩溃日志 + 静态反编译交叉证实**。
  - **证据缺失项**：r4047 在执行到 `0x005FFD13` 之前为何未先触发 `sub_6c1ba0` 的 128 动态路点 `Com_Error`，因未抓取该次完整进程转储且引导器受保护，具体前置绕过路径为 **`evidence missing`（仅静态分析到崩溃点）**。

### 结论 4.2：r5369 针对路点加载与未烘焙路径的补丁直接消除了该崩溃

- **目标版本 / 二进制**：`plutonium-bootstrapper-win32.exe`（r4047 vs r5369）针对 `t6zm.exe` / `t6mp.exe`。
- **证据**：
  - **r4047 引导器可读代码段**：对 `t6zm` `pathData`（`0x00D65774`）、`t6mp` `pathData`（`0x00D708F4`）、`t6zm` `G_ConnectPaths`（`0x0059A370`）、`t6mp` `G_ConnectPaths`（`0x006A4240`）均为 **0 处引用**。
  - **r5369 引导器可读代码段**：
    1. 在 `0x129a4a9e` 解析 `pathData`（`t6zm 0x00D65774` / `t6mp 0x00D708F4` → 全局槽 `0x12658484`），在 `0x129a725e` 解析 `G_ConnectPaths`（`t6zm 0x0059A370` / `t6mp 0x006A4240` → 全局槽 `0x12658a94`）。
    2. 函数 `sub_12c04400`（`0x12c04400`）：当地图缺少预烘焙路点时，若启用 `g_connectpaths 1`/`2` 则调用 `G_ConnectPaths` 并在 `raw/` 生成 `<map>.d3dbsp.paths`（`sub_12c03d00`/`sub_12c03e50`）；否则调用 `sub_12c03880` 从 `raw/` 加载 `.paths`（最高支持 `0x60000` = `393,216` 条连线、`pathVis` 与 `smoothCache`，交由 `t6zm 0x90FF40` / `t6mp 0x911820`）。
    3. 若磁盘上也不存在 `.paths` 文件，`sub_12c04400` 打印 `"Map does not have paths generated. Run the game with \"g_connectpaths 1\" to generate paths."` 并**遍历 `0 .. (*pathData)->nodeCount - 1` 全部节点，显式清零 `node + 0x3C`（`totalLinkCount = 0`）与 `node + 0x68`、将 `node + 0x38` / `+0x3A` 复位为 `0xFFFF`**——从而彻底防止 `sub_5ffb30`（`0x005FFD13`）解引用未初始化的 `Links` 指针。
- **分析方法**：对两版引导器可读代码段扫描 T6 关键地址常量并反编译路点加载函数 `sub_12c04400`。
- **如何验证与实测状态**：**已局内实测通过（2026-12-04 / 2026-12-05）**——
  - 2026-12-04 在 r5369 LAN 模式下运行 `zm_ShepsNacht`（TranZit Classic）可完整游玩整局，僵尸寻路正常，日志生成 `zm_transit.d3dbsp.paths`。
  - 2026-12-04 / 2026-12-05 在 r5369 LAN 模式下连续通过 `mp_test`、`mp_mapport_box`、`mp_shipment` 三个自建 MP 地图测试；确认 `set g_connectpaths 1` 必须在 `map <地图名>` **之前**执行（`G_InitGame` 阶段连线并落盘 `.paths`），完成后原版人机可正常寻路战斗（见 [`tools/MapPort/README.md`](../README.md)）。

---

## 5. 资产池扩容与插件加载机制差异

### 结论 5.1：r5369 原生自带 `XAssetEntry`、`material`、`image` 等大池扩容，但仍未搬迁 3 张 `[256]` 武器去重表

- **目标版本 / 二进制**：`t6mp.exe` 运行于 Plutonium r4047 vs r5369。
- **证据**：
  - **静态证据（2026-12-04，r5369 引导器可读段）**：
    - `listassetpool`（`0x12ae3fdc`）遍历重定位后的 `db_hashTable`（`0x124bd0f8..0x124e28f8`，`0x25800` B = **`76,800` 个 `uint16_t` 桶**，为原版 `38,400` 桶的 2 倍）与重定位后的 `g_assetEntryPool`（`0x124e28f8`，步长 `16` 字节，`uint16_t` 链下标上限 `<= 65,535`）。
    - 解析 `g_materialTable`（`0x035A9380` `t6mp` / `0x03579180` `t6zm` → `0x12658498`，位于 `0x129a4be3`），对应 `r4891` 更新日志的材质表重定位。
    - 存在通用扩容函数 `reallocate_pool(assetType, newCapacity)`（`0x12ae4ae0`），改写 `DB_XAssetPool[type]` 与 `g_poolSize[type]`；其调用点位于受保护代码区，无法静态读出精确数值。
    - 对 3 张 `[256]` 武器去重表（`0x0324A158` / `0x0324A558` / `0x0324A958`）、3 个计数器及 5 个写入函数在可读段均为 **0 处引用**（详见 [`G_weapon_limits_r5369.md`](G_weapon_limits_r5369.md)）。
  - **运行期实测证据（2026-12-04 / 2026-12-05，r5369 LAN 模式）**：
    - 控制台执行 `listassetpool` 实测容量：**`material = 9984`、`image = 10752`、`xanim = 10400`、`xmodel = 2800`、`weapon = 512`、`attachmentunique = 2048`、`localize = 28672`**（与 r4047 + PoolExpand ×2 数值一致）。
    - 不装武器去重表补丁时，加载大武器合并包进 `mp_nuketown_2020` 在 `0x00624D5F`（`sub_624d20`）崩溃，崩溃转储实时 `.text` 校验确认全部 27 处表基址 + 16 处计数器 `disp32` 均未被 r5369 改动。
    - 加载纯 `weaptables` 插件（[`plugins/PoolExpand/r5369_plugin/README.md`](../../../plugins/PoolExpand/r5369_plugin/README.md)）后，43 处校验全部通过，实测进图正常（`weapons = 243/256`、`clip = 317/4096`、`ammo = 211/4096`、`sharedcap = 18/4096`）。
- **分析方法**：引导器可读段反编译 + 局内 `listassetpool` 控制台输出 + 崩溃转储 `.text` 比对 + 插件实机日志。
- **如何验证与实测状态**：
  - `material`/`image`/`xanim`/`xmodel`/`weapon`/`attachmentunique`/`localize` 7 个池容量与 `weaptables` 未搬迁：**已局内实测确认（2026-12-05）**。
  - `g_assetEntryPool` 确切上限数字（`< 65536`）及未记录的其余池（如 `physpreset`/`font`/`attachment`/`weaponcamo`/`fx`）在 r5369 下的精确容量：**`evidence missing`（需在 r5369 控制台运行无参 `listassetpool` 补录）**。

### 结论 5.2：r5369 客户端插件（`plugins\*.dll`）加载行为（含初版静态结论纠偏）

- **目标版本 / 二进制**：Plutonium r4047 vs Plutonium r5369（V1 Plugin SDK）。
- **证据**：
  - **r4047**：无可用客户端 V1 插件加载器（`console.log` 无插件扫描记录，实测放 `plugins\` 无效，故 r4047 只能用 `bin4047\faultrep.dll` 代理，见 [`plugins/PoolExpand/release/STATUS.md`](../../../plugins/PoolExpand/release/STATUS.md)）。
  - **r5369 初版静态判断（2026-12-04）**：依据官方文档（`/docs/modding/plugin-sdk/#faq`："Plugins are only allowed to load on server. Trying to load a plugin on the client will result in a ban."）及一份 ZM 启动日志未见插件行，最初判断客户端不会加载 `plugins\*.dll`。
  - **2026-12-04 / 2026-12-05 实机纠偏**：在 r5369 **LAN 模式**下，客户端**确实会加载 `%LOCALAPPDATA%\Plutonium\plugins\*.dll`**（导出 `__cdecl on_initialize()`），日志打印插件 CRC32 校验与 `loaded plugin "..."!`（位于 `Bound DW addr`、`--- Cmd Initialization Complete ---` 与 `Loading fastfile code_pre_gfx_mp` 之前），且调用 `on_initialize()` 时 `t6mp.exe` 已映射并完成引导器补丁（原型插件读到 `xanim = 10400` 证实）。随后 `poolexpand_wt.dll`（2026-12-05）、`botskill.dll`（2026-12-07）、`cardfix.dll`（2026-12-07）均以此方式在 r5369 LAN 客户端实测通过。
  - **安全红线**：正因为 r5369 客户端会加载 `plugins\*.dll`，且 `VibeCheck.exe` 与 r4047 相同，**凡在 `plugins\` 放有自定义 DLL 时严禁以非 LAN（在线）模式启动客户端**；同时不要将旧版 r4047 `faultrep.dll`（P0–P6 + entrypool）直接搬进 r5369 `bin\`，以免与 r5369 自身材质/条目池补丁冲突。
- **分析方法**：初版对照文档与日志静态推断；后续以 LAN 模式实机启动日志与插件日志实证纠偏。
- **如何验证与实测状态**：**已局内实测确认（2026-12-04 至 2026-12-07）**。
- **仍未确认项**：r5369 启动器自动更新时是否会清理 `%LOCALAPPDATA%\Plutonium\bin\` 或 `plugins\` 下非官方清单文件，仓库中无运行更新器的实测记录（**`evidence missing`，未实测**）。

---

## 6. 迁移要点汇总（r4047 → r5369 LAN 模式）

实际迁移已于 2026-12-05 完成并回归验证，完整步骤与回归批次记录见 [`docs/R5369_MIGRATION.md`](../../../docs/R5369_MIGRATION.md)。核心差异速查：

1. **目录映射**：`%LOCALAPPDATA%\Plutonium\storage\t6\mods` 建议通过 `mklink /J` 指向 `<BO2_GAME>\storage\t6\mods`；全局脚本与 Lua 放入 `%LOCALAPPDATA%\Plutonium\storage\t6\raw\`（不覆盖 r5369 自带的 `ranked.gsc` 与新版官方 Lua）；Mod 存档放入 `storage\t6\players\mods\<mod>\`；日志查看 `storage\t6\main\console_mp.log`。
2. **启动参数与人数**：使用 `+set <dvar> <val>` 与 `+<cmd>` 语法，设置人数用 `sv_maxclients`（勿动 `party_maxplayers`），始终以 `-lan` 离线模式启动。
3. **人机脚本适配**：`r4516` 移除了 `botclear*` 一族内建，旧版 Bot Warfare 适配层需替换为新版 `bot*override` / `botclearoverride(false)` 调用（2026-12-05 实测通过）。
4. **插件精简**：r5369 已内置 `image`/`material`/`XAssetEntry` 扩容，只需保留面向 r5369 的 `poolexpand_wt`（武器去重表）、`botskill`、`cardfix` 插件源码自行编译部署于 LAN 模式，无需再部署旧版 r4047 `faultrep.dll`。

---

## 7. 如何用你自己的工具复现（How to reproduce with your own tools）

不需要本仓库未公开的私有分析脚本；用任意标准逆向工具（IDA Pro、Ghidra、Binary Ninja、x64dbg 或 Python `pefile` + `capstone`）与游戏内置控制台即可复现本文全部结论：

1. **核对文件与游戏本体一致性**：
   - 对 `<BO2_GAME>\games\t6mp.exe`、`t6zm.exe` 与 `%LOCALAPPDATA%\Plutonium\games\t6mp.exe`、`t6zm.exe` 分别计算 SHA-256，确认两者完全一致（`t6mp.exe` = `77031817...04adf`，`t6zm.exe` = `2aff340f...9afc3`）。
   - 用 PE 查看器打开两版 `plutonium-launcher-win32.exe`，对照导入表即可确认 Ultralight/WebCore → D3D11 原生 UI 的变化。
2. **字符串差异与功能锚点定位**：
   - 对两版 `plutonium-bootstrapper-win32.exe` 的可读数据段提取 ASCII 与 UTF-16LE 字符串并求差，重点搜索以下锚点字符串：
     - 路点与自定义地图：`"Map does not have paths generated."`、`"g_connectpaths"`、`"Loading paths from raw..."`、`"usermaps/"`；
     - 资产池与命令：`"listassetpool"`、`"meminfo"`、`"dvardump"`、`"dump_assets"`；
     - 武器报错：`"BG_AddAmmoClip: Too many weapons"`、`"BG_SetAmmoInClip: Too many weapons"`、`"BG_SetupWeaponVariantDef: too many weapons loaded"`。
3. **复现 `t6zm.exe` `0x005FFD13` 崩溃链与 r5369 修复**：
   - 在反汇编器中打开 `games\t6zm.exe`（基址 `0x00400000`），跳转到 `0x005FFD13` 查看所属函数 `sub_5ffb30`，追踪其对全局 `[0x00D65774]`（`g_gameWorldMp` `0x02196364`）与 `[0x02E05284]`（`nodeCount`）的读取，以及调用链 `sub_67e970` → `sub_58a520` → `sub_5ffb30`；搜索 `"Ran out of dynamically spawned pathnodes %d"` 定位 `sub_6c1ba0` 的 `128` 节点检查。
   - 在 r5369 引导器可读代码段中对 `"Map does not have paths generated."` 做字符串交叉引用，即可定位到 `sub_12c04400` 中清零 `node + 0x3C`（`totalLinkCount`）的循环，并向上追到解析 `0x00D65774` / `0x00D708F4` 与 `G_ConnectPaths`（`0x0059A370` / `0x006A4240`）的地址解析桩。
4. **复现 `XAssetEntry` / `g_materialTable` 重定位证据**：
   - 在 r5369 引导器可读代码段中对 `"listassetpool"` 与 `"Total of %i assets in %s pool"` 做字符串交叉引用，查看其枚举循环基址与边界，确认哈希表大小为 `0x25800` 字节（`76,800` 个 `uint16_t` 桶）；搜索立即数 `0x035A9380` / `0x03579180` 确认 `g_materialTable` 被解析。
5. **游戏内离线实测验证（推荐）**：
   - 在离线 **LAN 模式**启动 r5369 MP，打开控制台运行无作弊命令 `listassetpool`（打印全部 60 个资产池实时容量）、`listassetpool 6` / `listassetpool 8` / `listassetpool 25` / `listassetpool 30`、`meminfo`、`dvardump`，并检查 `%LOCALAPPDATA%\Plutonium\storage\t6\main\console_mp.log`。
   - 测试 raw LUI 门控：在 `storage\t6\raw\ui_mp\` 放一个测试菜单文件，对比未加载 Mod 与 `loadmod` 后 `console_mp.log` 中 `Loaded menu file:` 的出现时机。

---

## 参考与关联文档

- 同目录数据与续篇：[`F_plutonium_diff.json`](F_plutonium_diff.json)、[`G_weapon_limits_r5369.md`](G_weapon_limits_r5369.md)、[`G_weapon_limits.json`](G_weapon_limits.json)
- 仓库内相关文档：[`tools/MapPort/README.md`](../README.md)、[`docs/R5369_MIGRATION.md`](../../../docs/R5369_MIGRATION.md)、[`docs/REVERSE_ENGINEERING.md`](../../../docs/REVERSE_ENGINEERING.md)、[`docs/limits.md`](../../../docs/limits.md)、[`plugins/PoolExpand/release/STATUS.md`](../../../plugins/PoolExpand/release/STATUS.md)、[`plugins/PoolExpand/r5369_plugin/README.md`](../../../plugins/PoolExpand/r5369_plugin/README.md)
- 官方外部参考：`https://plutonium.pw/docs/changelog/`、`https://plutonium.pw/docs/modding/loading-mods/`、`https://plutonium.pw/docs/modding/plugin-sdk/`、`https://plutonium.pw/docs/anticheat/`、`https://plutonium.pw/docs/modding/moving-to-another-drive/`
