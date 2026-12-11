# Plutonium r5369 武器上限与去重表分析（T6 / BO2 MP 对照 r4047 与原版 `t6mp.exe`）

本报告以自包含方式回答：**官方 Plutonium r5369 相比便携版 r4047 与原版 `games\t6mp.exe`，是否提高了 BO2 多人模式（T6 MP）的武器数量上限或搬迁了 3 张 `[256]` 武器去重表？**

> **核心结论速览**
> 1. **已注册武器序号 `256`（8 位，`0..255`）硬上限在 r5369 中未改变**（高置信度，静态 + 2026-12-05 实测计数 `243/256` 吻合）。
> 2. **3 张 `[256]` 武器去重表（`0x0324A158` 共享弹药上限 / `0x0324A558` 弹药 / `0x0324A958` 弹匣）在 r5369 中均未被搬迁或扩容**（2026-12-04 静态判定 + **2026-12-05 实机崩溃转储与插件实测证实**）。
> 3. r5369 引导器中新增的 3 条 `"Too many weapons"` 报错字符串**均不是 T6 武器上限扩容或弹匣表 `[256]` 守卫**：其中两条属于 **T5（BO1）** 补丁，第三条（`"BG_SetAmmoInClip: Too many weapons"`）修复的是 T6 `sub_6d88a0` 在玩家 **`heldWeapons[15]`** 未命中时的空指针崩溃（`*(int*)0`）。
> 4. **资产池扩容**：r5369 实机 `listassetpool`（2026-12-05）已自带 **`material = 9984`、`image = 10752`、`xanim = 10400`、`xmodel = 2800`、`weapon = 512`、`attachmentunique = 2048`、`localize = 28672`** 及 `XAssetEntry` / `g_materialTable` 重定位，因此 r5369 上只需针对 3 张去重表的纯 `weaptables` 插件（[`plugins/PoolExpand/r5369_plugin/README.md`](../../../plugins/PoolExpand/r5369_plugin/README.md)），无需旧版 r4047 的 image/material/entrypool 补丁。

> **分析边界与安全声明**
> - 本文静态分析（2026-12-04）对象为磁盘只读二进制：`games\t6mp.exe`（`13,263,640` B，SHA-256 `770318175f0161aa7a1ff0f9a5530336836a99e72900d7608a63973e56004adf`）、`games\t6zm.exe`（`13,090,072` B，SHA-256 `2aff340f...9afc3`）、r4047 引导器（`12,902,648` B）与 r5369 引导器（`19,154,736` B）。
> - Plutonium 引导器经过保护/混淆处理，部分补丁安装与扩容调用点在静态分析下不可见；本文不包含保护细节或绕过指引，相关运行期数值以 2026-12-05 离线 LAN 模式局内实测为准。
> - 内存补丁插件**仅供离线 / LAN 模式使用，严禁在联机或公开服务器加载**；本仓库仅提供源码，需自行编译并承担更新失效风险（插件内置逐字节预检）。

---

## 1. 三条新增 `"Too many weapons"` 字符串的真实归属

### 结论 1.1：r5369 引导器同时服务多款 CoD 游戏，三条报错中两条属于 T5、一条属于 T6 `heldWeapons[15]` 空指针修复

- **目标版本 / 二进制**：Plutonium r5369 `%LOCALAPPDATA%\Plutonium\bin\plutonium-bootstrapper-win32.exe`（`19,154,736` B，SHA-256 `684e8844...7c`）与原版 `games\t6mp.exe`（`13,263,640` B）。
- **证据**：
  - r5369 引导器用不同辅助函数区分游戏目标：
    - **`0x12ab9220`（T5 检测）**：检查 UTF-16LE 字符串 `"t5mp"`（`0x127413d4`），填充 `0x12496xxx`/`0x124bcxxx` 处的 T5 地址槽。
    - **`0x12ae3970`（T6 检测）**：检查 UTF-16LE 字符串 `"t6mp"`（`0x12742f68`），填充 `0x12622xxx`/`0x12657xxx`/`0x12658xxx`/`0x1271cxxx` 处的 T6 地址槽（可读代码段中共有 `1,425` 处 `CALL 0x12ae3970`，其中 `1,321` 个为标准 `(t6zm, t6mp)` 地址解析桩）。
  - 三条新增字符串在可读段中的交叉引用与行为：
    | 字符串（虚拟地址） | 引用处 | 所属函数 | 目标游戏 | 地址证据与行为 |
    |---|---|---|---|---|
    | `"BG_AddAmmoClip: Too many weapons"` (`0x12741484`) | `0x12abdac1` | `0x12abdac0`（被 `0x12abdae0` 调用） | **T5**（`0x12ab9220`） | 调用 `[0x12496afc]`（T5 `Com_Error`：`t5sp 0x651d90` / `t5mp 0x627380`，解析于 `0x129989a0`）；钩子 `0x12abdae0` 随后跳回 `[0x12496c84]`（`t5sp 0x76b2c0` / `t5mp 0x7c2420`）。 |
    | `"BG_SetupWeaponVariantDef: too many weapons loaded"` (`0x1275bbb0`) | `0x12bd9840` | `0x12bd9820`（被 `0x12bd9860` 调用） | **T5**（`0x12ab9220`） | 读取 `[0x124bcf20]`（T5 武器计数：`t5sp 0xbe1fb0` / `t5mp 0xc86260`），执行 `cmp dword ptr [eax], 0xff`（255），`>= 255` 时调 T5 `Com_Error`，否则跳往 T5 `0x76b9e0`/`0x7c2a60`。 |
    | `"BG_SetAmmoInClip: Too many weapons"` (`0x12745094`) | `0x12b03b81` | `0x12b03b80` | **T6**（`0x12ae3970`） | 压入 `0x12745094` 与 `1`，调用 **`[0x12622218]`**（**T6 `Com_Error`**：`t6zm 0x6013a0` / `t6mp 0x58fc30`，解析于 `0x1299f810`）。其挂钩调用点位于受保护代码区，可读段内无静态交叉引用。 |
  - **原版 `t6mp.exe` 中 `BG_SetAmmoInClip`（`sub_6d88a0`，`0x006D88A0..0x006D88F0`）反编译证据**：
    1. `sub_6d88a0(playerState_t* ps, Weapon w, int amount)` 调用 `sub_61c2d0(w)`（`BG_ClipForWeapon`，返回 32 位打包 `Weapon` 值，而非 `clipIndex`）。
    2. 循环 `ecx = 0 .. 14`（`0x006D88C8: cmp ecx, 0xf; jl 0x6d88c0`）搜索 `ps->heldWeapons[15]`（`ps + 0x248`，步长 `0x1C`），命中则写入 `ps->ammoclip[ecx]`（`[esi + ecx*4 + 0x428]`）。
    3. **若 15 槽全部未命中**（`0x006D88CD..0x006D88DE`），原版执行 `xor eax, eax; mov dword ptr [eax], edx`（即 **`*(int*)0 = edx`**），立刻触发 `0x00000000` 空指针访问崩溃。
    4. r5369（`r5304` 起）把该空指针崩溃替换为 `Com_Error(1, "BG_SetAmmoInClip: Too many weapons")`，作用对象是玩家持枪槽位 `[15]`，与全局 `[256]` 武器表或 `[256]` 弹匣去重表无关。
- **分析方法**：在 r5369 引导器可读段做字符串交叉引用、地址解析桩识别，并与原版 `t6mp.exe` 的 `sub_6d88a0` 反编译结果对照。
- **如何验证与实测状态**：
  - 字符串归属与 `sub_6d88a0` 空指针逻辑：**静态分析确认（2026-12-04）**。
  - `0x12b03b80` 在 `t6mp.exe` 中的精确 Hook 注入指令偏移：**`evidence missing`（调用点位于受保护代码区，静态不可见）**。

### 结论 1.2：r5369 可读段中的其余 T6 武器相关钩子均未修改武器上限

- **目标版本 / 二进制**：Plutonium r5369 引导器可读代码段 + `games\t6mp.exe`。
- **证据**：遍历全部 `1,321` 个 `(t6zm, t6mp)` 解析桩与武器字符串锚点，确认可读的 T6 武器钩子仅包括：
  - **武器卸载 / 引用计数钩子**（`0x12bfd9e0`、`0x12bfdc60`、`0x12bfdc80`）：挂钩 `t6mp 0x955690` 附近（`0x95569c` / `0x95575d` / `0x9557a3` / `0x9557ae`），并在 `0x129a8480` 解析 `bg_lastParsedWeaponIndex`（`t6mp 0x0324D990` / `t6zm 0x0321D800` → 槽 `0x12658cb4`）。
  - **DSR-50 预补丁**（`0x12c00480`）：日志 `"Applying pre-patched weapon values for 'dsr50_mp'"`（`0x1276c1e0`），调用 `BG_FindWeaponIndexForName`（`0x00699500`）与 `BG_GetWeaponVariantDef`（`0x005C35B0`）。
  - **迷彩资产池覆盖**（`0x12bfe2d0` / `0x12bfe320`）：读取 `pool[31]`（`weaponcamo`，`push 0x1f`）写入 `[ecx+0x974]`。
  - **武器配置串位图拷贝**（`0x12b048e0` / `0x12b04910`）：挂钩 `CG_ReadWeaponBitmask`（`t6mp 0x004DA8AA` / `t6zm 0x0066539A`），固定拷贝 `256` 字节（`push 0x100`、`mov byte ptr [esi+0xff], 0`）。
  - **武器资产导出**（`0x12bfe340`）：`dump_assets` 启用时导出 `weapons/mp/` 与 `attachmentunique/`。
- **分析方法**：全量扫描标准 `(t6zm, t6mp)` 地址解析桩并过滤武器相关地址区间与字符串。
- **如何验证与实测状态**：**静态分析确认（2026-12-04）**。

---

## 2. 已注册武器序号 256 上限（8 位硬限制）

### 结论 2.1：r5369 未解除已注册武器 `<= 256`（`0..255`）的 8 位硬上限，且自身 T6 钩子同样按 8 位截断

- **目标版本 / 二进制**：`games\t6mp.exe`（原版）、Plutonium r4047、Plutonium r5369。
- **证据**：
  1. **零引用原版 256 武器表结构**：扫描 r5369 引导器全部可读段，对以下原版 `t6mp.exe` 核心表与函数均为 **0 处引用**：
     - `bg_weaponVariantDefs`（`0x0324CD88[256]`）、`bg_weaponHashTable`（`0x0324D188[256]`）；
     - `BG_SetupWeaponIndex`（`0x00955D60`）及其唯一调用点 `0x0069956E`；
     - `SaveRegisteredWeapons`（`0x005B7F30`，在 `0x005B7F7B` 执行 `cmp edx, 0x100` 检查 `CS_WEAPONS` `0x092A..0x0A29`）；
     - `g_weaponRegisteredFlags`（`0x021EA230[256]`）、`cg_weaponSoundHandles`（`0x0113F208[256]`）、`bg_itemInfoTable`（`0x0323ED90[256]`）。
  2. **r5369 自身 T6 钩子显式执行 8 位与 256 字节硬约束**：
     - `0x12bfdc80..0x12bfdca5`（读取 `bg_lastParsedWeaponIndex` `0x0324D990`）：在 `0x12bfdc8a` 执行 **`movzx ecx, byte ptr [ebp + 0x8]`**，在 `0x12bfdc9a` 执行 **`movzx eax, dl`**，将武器序号严格截断为 8 位。
     - `0x12b048e0..0x12b0491c`（挂钩 `CG_ReadWeaponBitmask` `0x004DA8AA`）：执行 **`push 0x100`** 与 **`mov byte ptr [esi + 0xff], 0`**，沿用 256 槽位图上限。
  3. **引擎底层结构制约**：如 [`tools/WeaponLimit/REPORT_r2b_bitwidth.md`](../../WeaponLimit/REPORT_r2b_bitwidth.md) 所示，突破 256 需同时改写 20+ 张 `netField_t` 表（26 位 `Weapon` 与 8 位 `offHandWeapon`/`meleeWeapon`/`inventoryWeapon`/`cursorHintWeapon`）、`usercmd_s`（`0x004832A0`）、`CS_WEAPONS`（`0x092A..0x0A29`，紧邻 `0x0A2A` `CS_STATUS_ICONS`）以及 77+ 函数中的 114+ 处 `and ..., 0xff` 掩码，r5369 未触碰任何一处。
- **分析方法**：常量与指令模式扫描 + 反汇编对照原版 `t6mp.exe` 与 r4047/r5369 引导器。
- **如何验证与实测状态**：**静态确认（2026-12-04）+ 局内监视器实测吻合（2026-12-05）**——在 r5369 下使用 `poolexpand_wt` 只读监视器读取 `0x0324D990 + 1`，多武器大包加载后稳定记录 **`weapons = 243/256`**（触发 `>= 240` WARN 提示，余量 13）。

---

## 3. 三张 `[256]` 武器去重表（弹匣 / 弹药 / 共享弹药上限）

### 结论 3.1：r5369 未搬迁也未扩容 3 张 `[256]` 去重表，大武器 Mod 不打补丁会在 `0x00624D5F` 崩溃

- **目标版本 / 二进制**：`games\t6mp.exe`（原版）、Plutonium r4047、Plutonium r5369。
- **证据**：
  1. **原版 `t6mp.exe` 无边界检查的三张去重表**（均由 `0x006BF980` 初始化、由 `0x006E0CA0` 填充）：
     - `sharedAmmoCap` 表：`0x0324A158[256]`，计数器 `0x0324AD58`，写入函数 `0x00624D20`（`0x00624D7C: inc dword ptr [0x324ad58]`）。
     - `ammoName` 表：`0x0324A558[256]`，计数器 `0x0324A154`，写入函数 `0x005E8D20` / `0x00488820`。
     - `clipName` + 改弹匣配件表：`0x0324A958[256]`，计数器 `0x0324A150`，写入函数 `0x00486710` / `0x00525260`（3 路展开写 `mov [esi*4+0x324a958], ecx`，无 `cmp ..., 0x100`）。越界第 257 格（`0x0324AD58`）立刻踩坏 `sharedAmmoCap` 计数器，越界至 `0x0324AD60..0x0324AD74` 踩坏 `g_weaponOptionGroupCounts[6]`（`camo`/`tag`/`emblem`/`reticle`/`lens`/`reticle_color`）。
  2. **r5369 引导器静态扫描（2026-12-04）**：可读段对上述 3 张表基址、3 个计数器、`t6zm` 对应偏移区间（`0x0321A000..0x0321E000`）及 5 个写入函数 / `0x006E0CA0` / `0x006BF980` 均为 **0 处引用**。
  3. **r5369 局内实测与崩溃转储实证（2026-12-05）**：
     - **未装去重表补丁时**：在 r5369 LAN 模式加载多武器合并包进 `mp_nuketown_2020`，于 `G_InitGame` 早期直接崩溃在 **`0x00624D5F`**（`sub_624d20`，读取被越界踩坏的 `sharedAmmoCap` 计数器/空指针解引用 `+0x3D4`）。对该次崩溃转储内存镜像 `.text` 逐项比对，证实 r5369 运行期**未修改全部 27 处表基址与 16 处计数器 `disp32`（共 43 处）**。
     - **加载纯 `weaptables` 插件（`poolexpand_wt`，搬迁 3 表与 3 计数器至 `[4096]`）后**：启动阶段 43 处预检全部 `VERIFIED` 并写入，多局换图实测全部正常、无崩溃无配装预览棋盘格；实机监视器日志稳定记录 **`weapons = 243/256`、`clip = 317/4096`、`ammo = 211/4096`、`sharedcap = 18/4096`**（`clip = 317 > 256`，直接证实无补丁必越界）。
- **分析方法**：引导器常量扫描（2026-12-04）+ 局内实机崩溃转储 `.text` 核对 + `poolexpand_wt` 43 处原字节校验与局内实测（2026-12-05）。
- **如何验证与实测状态**：**已局内实测完全证实（2026-12-05）**（详见 [`plugins/PoolExpand/r5369_plugin/README.md`](../../../plugins/PoolExpand/r5369_plugin/README.md) 与 [`docs/R5369_MIGRATION.md`](../../../docs/R5369_MIGRATION.md)）。

---

## 4. 资产池容量对比（原版 `t6mp.exe` vs r4047 vs r5369）

### 结论 4.1：r4047 与 r5369 资产池容量实证对照表

- **目标版本 / 二进制**：原版 `games\t6mp.exe`（`g_poolSize` `0x00D4AFD0`、`g_assetNames` `0x00D4A8F0`、`DB_XAssetPool` `0x00D4B390`）、Plutonium r4047 引导器（`0x13997250..0x1399743d`）、Plutonium r5369 引导器（`0x12ae4ae0` `reallocate_pool` + 实机 `listassetpool`）。
- **证据**：
  - r4047 引导器 `0x13997250..0x1399743d`（`plutonium::t6::assets::assets::vfunc_2`）显式扩容了 **10** 个池（直接写 `DB_XAssetPool` 与 `g_poolSize`），但**未扩 `image`（5376）与 `attachmentunique`（2048），未重定位 `g_materialTable`（`0x035A9380[4992]`），也未重定位 `g_assetEntryPool`（38400）**。
  - r5369 引导器在可读段提供通用 `reallocate_pool(assetType, newSize)`（`0x12ae4ae0..0x12ae4b17`），解析 `g_materialTable`（`0x035A9380`/`0x03579180` → `0x12658498`），并将 `db_hashTable`（`0x124bd0f8..0x124e28f8`，`76,800` 个 `u16` 桶）与 `g_assetEntryPool`（`0x124e28f8`）重定位。由于 `reallocate_pool` 调用点位于受保护区域，具体数值需在局内通过 `listassetpool` 读取。

  | 池编号与名称 | 原版 `t6mp.exe`（`0x00D4AFD0`） | r4047（`0x13997250` 静态证据） | r5369 容量与状态 | 验证状态 |
  |---|---|---|---|---|
  | `[1] physpreset` | `65` (`0x41`) | **`130`** (`0x82` @ `0x13997436`) | **`evidence missing`**（受保护区设置，未在实机日志抄录） | r4047 静态确认；r5369 未抄录 |
  | `[4] xanim` | `5,200` (`0x1450`) | **`10,400`** (`0x28a0` @ `0x139972cd`) | **`10,400`** | **r5369 实机确认（2026-12-04/05）** |
  | `[5] xmodel` | `1,400` (`0x578`) | **`2,800`** (`0xaf0` @ `0x139973ab`) | **`2,800`** | **r5369 实机确认（2026-12-05）** |
  | `[6] material` | `4,992` (`0x1380`) | **`9,984`**（`0x2700` @ `0x13997408`，但**未搬迁** `g_materialTable`） | **`9,984`**（已重定位 `g_materialTable`，`r4891`） | **r5369 实机确认（2026-12-05）** |
  | `[8] image` | `5,376` (`0x1500`) | **`5,376`**（未扩；需 PoolExpand → `10,752`） | **`10,752`**（官方自带 ×2） | **r5369 实机确认（2026-12-05）** |
  | `[9] sound` | `32` (`0x20`) | **`32`**（未扩） | **`evidence missing`**（未单独抄录，实务合并为单库） | 原版静态确认；r5369 未抄录 |
  | `[20] font` | `16` (`0x10`) | **`32`** (`0x20` @ `0x139972a0`) | **`evidence missing`**（未抄录） | r4047 静态确认；r5369 未抄录 |
  | `[24] localize` | `14,336` (`0x3800`) | **`28,672`** (`0x7000` @ `0x139973db`) | **`28,672`** | **r5369 实机确认（2026-12-05）** |
  | `[25] weapon` | `256` (`0x100`) | **`512`** (`0x200` @ `0x1399732a`) | **`512`** | **r5369 实机确认（2026-12-05）** |
  | `[27] weaponvariant` | `0` | **`0`**（T6 未启用，变体存于 `pool[25]`） | **`0`** | 静态确认 |
  | `[29] attachment` | `128` (`0x80`) | **`256`** (`0x100` @ `0x1399737e`) | **`evidence missing`**（未抄录） | r4047 静态确认；r5369 未抄录 |
  | `[30] attachmentunique` | `2,048` (`0x800`) | **`2,048`**（未扩；旧说法 1024 实为 `pool[48]`） | **`2,048`** | **r5369 实机确认（2026-12-05）** |
  | `[31] weaponcamo` | `128` (`0x80`) | **`256`** (`0x100` @ `0x13997354`) | **`evidence missing`**（未抄录） | r4047 静态确认；r5369 未抄录 |
  | `[33] fx` | `600` (`0x258`) | **`1,200`** (`0x4b0` @ `0x139972fd`) | **`evidence missing`**（未抄录） | r4047 静态确认；r5369 未抄录 |
  | `[48] scriptparsetree` | `1,024` (`0x400`) | **`1,024`**（原版） | **`evidence missing`**（未抄录） | 原版静态确认；r5369 未抄录 |
  | `XAssetEntry` (`0x014342E0`) | `38,400` | **`38,400`**（未重定位；需 PoolExpand → `65,536`） | **已重定位**（`76,800` 桶 `db_hashTable`，`u16` 下标理论上限 `<= 65,535`；精确上限数值 **`evidence missing`**） | 重定位静态确认 + 2026-12-05 实测大包未报 `XASSET_ENTRY_POOL_SIZE` |

  > 注：官方更新日志中 `"Increase the weapon asset pool size in MP"`（`r4822`）属于 **T5（BO1）** 条目，并非 T6（T6 的 `weapon` 池早在 r4047 就已是 `512`）。

- **分析方法**：读取 `t6mp.exe` 静态池表 + 反汇编 r4047 `0x13997250` + 分析 r5369 `listassetpool` 实现 + 局内运行 `listassetpool`（2026-12-05）。
- **如何验证与实测状态**：7 个关键池与大包加载已于 **2026-12-05 实机验证**；其余池在 r5369 下的实时容量可在控制台无参执行 `listassetpool` 一次读全。

---

## 5. 官方内置只读诊断命令（无需 `sv_cheats`）

### 结论 5.1：r5369 在可读代码段注册了 4 个非作弊只读诊断命令 / Dvar，可直接测量实时池容量与占用

- **目标版本 / 二进制**：Plutonium r5369 引导器可读代码段（注册入口 `0x12aeda40` → T6 `Cmd_AddCommandInternal` `0x005B3070`，非作弊包装器）。
- **证据**：
  1. **`listassetpool`**（注册于 `0x12ae4210..0x12ae4222`，处理函数 `0x12ae3a90` → `0x12ae3fd0`）：
     - 无参执行：读取 `g_poolSize[0..59]` 与 `DB_GetXAssetTypeName(i)`（`t6mp 0x005D2510`），打印全部 60 个池的编号、名称与实时容量（`0 xmodelpieces <cap>` … `59 zbarrier <cap>`）。
     - 带数字编号执行（`listassetpool <0..59>`，**参数必须是数字编号而非池名**，如 `6`=material、`8`=image、`25`=weapon、`30`=attachmentunique）：遍历重定位后的 `db_hashTable` 与 `g_assetEntryPool`，末尾打印 `Total of <count> assets in <poolName> pool, max <capacity>, size <bytes>`。所有输出同步写入 `storage\t6\main\console_mp.log`。
  2. **`meminfo`**（注册于 `0x12c29680`，处理函数 `0x12c26ec0`）：打印 hunk 水位与进程 RAM / 峰值 RAM。
  3. **`dvardump`**（注册于 `0x12c11127`，处理函数 `0x12c0d3f0`）：把全部 dvar 及当前值输出至日志通道 8。
  4. **`set dump_assets 1`**（dvar 注册于 `0x12ae41e0`，`flags = 0`）：加载地图/Mod 前设为 `1`（测完改回 `0`），可将已加载的 `weapons/mp/*`、`attachmentunique/*` 等导出到 `storage\t6\dump\<zone>\`。
- **分析方法**：扫描 r5369 引导器中对 `0x12aeda40`（`Cmd_AddCommand`）的调用并反编译对应命令处理函数。
- **如何验证与实测状态**：`listassetpool` 已于 **2026-12-05 实机验证有效**；`meminfo`、`dvardump`、`dump_assets` 为**静态确认（2026-12-04）**，在离线 LAN 模式控制台执行即可直接核对输出。

---

## 6. 如何用你自己的工具复现（How to reproduce with your own tools）

不需要任何未公开脚本，按以下步骤使用标准反汇编器（IDA Pro / Ghidra / Binary Ninja）与游戏控制台即可独立复现本文全部结论：

1. **核对三条 `"Too many weapons"` 字符串的真实目标游戏**：
   - 在反汇编器中打开 r5369 `plutonium-bootstrapper-win32.exe` 的可读段，搜索 UTF-16LE 字符串 `"t5mp"` 与 `"t6mp"`，找到它们各自所在的检测函数（分别为 T5 判定 `0x12ab9220` 与 T6 判定 `0x12ae3970`）。
   - 搜索 ASCII 字符串 `"BG_AddAmmoClip: Too many weapons"`、`"BG_SetupWeaponVariantDef: too many weapons loaded"` 与 `"BG_SetAmmoInClip: Too many weapons"`，查看交叉引用函数所调用的 `Com_Error` 指针槽位；回溯该槽位的赋值桩，即可立刻分辨前两条解析到 T5 地址，第三条解析到 T6 `Com_Error`（`t6mp 0x0058FC30` / `t6zm 0x006013A0`）。
   - 在 `games\t6mp.exe` 中反编译 `0x006D88A0`（`BG_SetAmmoInClip`），观察其 `cmp ecx, 0xf`（15 槽 `ps + 0x248`）与未命中后的 `xor eax, eax; mov [eax], edx` 空指针写入。
2. **核对 r5369 是否触碰 256 武器表与 3 张 `[256]` 去重表**：
   - 在 r5369 引导器可读段中按 4 字节小端常量搜索 `0x0324CD88`、`0x0324D188`、`0x00955D60`、`0x005B7F30`（主武器表/注册/配置串）以及 `0x0324A158`、`0x0324A558`、`0x0324A958`、`0x0324A150`、`0x0324A154`、`0x0324AD58`、`0x00486710`、`0x00525260`、`0x005E8D20`、`0x00488820`、`0x00624D20`（三张去重表及写入函数），确认均为 0 命中。
   - 搜索 `0x0324D990`（`bg_lastParsedWeaponIndex`）定位到解析桩 `0x129a8480` 及其唯一读者 `0x12bfdc80`，检查 `movzx ecx, byte ptr [ebp+8]` 与 `movzx eax, dl` 的 8 位截断。
3. **核对原版与 r4047 资产池容量**：
   - 在 `games\t6mp.exe` 中定位字符串 `"physpreset"` 及其表指针，找到 `g_assetNames`（`0x00D4A8F0`），按索引 `0..59` 读取 `g_poolSize`（`0x00D4AFD0`）与 `DB_XAssetPool`（`0x00D4B390`），即可确认 `pool[25]`（`weapon`）= `256`、`pool[30]`（`attachmentunique`）= `2048`、`pool[48]`（`scriptparsetree`）= `1024`。
   - 在 r4047 引导器中定位 `0x13997250..0x1399743d`，即可逐一读出 r4047 扩大的 10 个池倍数。
4. **运行期实测（离线 LAN 模式）**：
   - 启动 r5369 MP（`-lan`），在控制台依次执行 `listassetpool`、`listassetpool 6`、`listassetpool 8`、`listassetpool 25`、`listassetpool 30`，检查 `%LOCALAPPDATA%\Plutonium\storage\t6\main\console_mp.log` 即可获得全部 60 个资产池的实时容量与占用。
   - 若要验证 3 张 `[256]` 去重表是否未搬迁，可编译 [`plugins/PoolExpand/r5369_plugin/`](../../../plugins/PoolExpand/r5369_plugin/README.md) 并在 `poolexpand_wt.ini` 设置 `dry_run=1`（只读预检、不写内存），查看日志确认 43 处原字节未被修改及 `weaplimit` 实时计数。

---

## 参考与关联文档

- 同目录数据与前篇：[`G_weapon_limits.json`](G_weapon_limits.json)、[`F_plutonium_r5369_vs_r4047.md`](F_plutonium_r5369_vs_r4047.md)、[`F_plutonium_diff.json`](F_plutonium_diff.json)
- 武器上限系列报告：[`tools/WeaponLimit/README.md`](../../WeaponLimit/README.md)、[`REPORT.md`](../../WeaponLimit/REPORT.md)、[`REPORT_r2a_register.md`](../../WeaponLimit/REPORT_r2a_register.md)、[`REPORT_r2b_bitwidth.md`](../../WeaponLimit/REPORT_r2b_bitwidth.md)、[`REPORT_r3_relocate.md`](../../WeaponLimit/REPORT_r3_relocate.md)
- 插件与迁移文档：[`plugins/PoolExpand/r5369_plugin/README.md`](../../../plugins/PoolExpand/r5369_plugin/README.md)、[`plugins/PoolExpand/release/STATUS.md`](../../../plugins/PoolExpand/release/STATUS.md)、[`docs/R5369_MIGRATION.md`](../../../docs/R5369_MIGRATION.md)、[`docs/REVERSE_ENGINEERING.md`](../../../docs/REVERSE_ENGINEERING.md)
