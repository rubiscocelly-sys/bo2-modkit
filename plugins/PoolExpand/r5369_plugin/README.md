# PoolExpand_WT — Plutonium r5369 (`t6mp` LAN) `weaptables`-only 插件

> **安全与免责声明**：本插件修改游戏进程内存，**严格仅限 Plutonium r5369 LAN 离线模式使用**，切勿在联网或公共服务器加载。本仓库不分发预编译 DLL，请自行从源码编译（需 Visual Studio 2022 x86 与 Plutonium V1 SDK 头文件置于 `untrusted/`）；版本不符时内置校验会自动 `ABORT` 禁用。

用于解决 Plutonium r5369（LAN 模式）加载 `mp_weaponforge` 等多武器 mod 时，在 `sub_624d20`（`0x00624D5F`）因弹匣去重表 `0x0324A958[256]` 越界踩穿相邻计数器 `0x0324AD58` 导致的崩溃。

> **设计边界（只搬 `weaptables`，绝不碰其他池）**
> - r5369 实测 `listassetpool` 已自带：`material=9984`、`image=10752`、`xanim=10400`、`xmodel=2800`、`weapon=512`、`attachmentunique=2048`、`localize=28672`，且已扩 `entrypool` 并重定位 `g_materialTable`。
> - 本插件 **完全移除** P0–P6（image/material/xanim/xmodel/techset/entrypool）补丁，仅做三张 `[256]` 武器去重表及对应计数器的重定位 + 只读 `weaplimit` 计数器监视器。
> - 只对 `t6mp` 生效，`t6zm`（或非 T6 模式）跳过。

---

## 1. 调用时机论证（`on_initialize`）

本插件按官方 `plutonium::sdk::plugin`（V1 SDK）规范实现，导出 `__cdecl on_initialize()`，并在 `on_initialize()` 内完成 `weaptables` 校验、重定位与监视器线程启动。已实证依据如下：

1. **`t6mp.exe` 此时已映射且 `.boot` 补丁已完成**：
   - 旧原型 `%LOCALAPPDATA%\Plutonium\plugins\poolexpand.dll`（仅在 `on_initialize()` 中执行读取）在 `%LOCALAPPDATA%\Plutonium\plugins\poolexpand.log` 打印出 `xanim capacity is 10400, expected 5200`——`0x00D4AFD0` 表中 `xanim` 在原生 `games\t6mp.exe` 为 `5200`，仅在 `.boot` 补丁执行后才变为 `10400`。说明调用 `on_initialize()` 时，宿主已将 `t6mp.exe` 映射至 `0x00400000` 并完成 `.boot` 补丁。
2. **武器去重表此时尚未初始化、尚未使用**：
   - `%LOCALAPPDATA%\Plutonium\console.log` 第 1–6 行实证：插件加载（`loaded plugin "..."!`）发生在 `Bound DW addr`、`--- Cmd Initialization Complete ---` 与 `Loading fastfile code_pre_gfx_mp` **之前**。
   - 静态扫描 `games\t6mp.exe` 证实：初始化三张表与计数器的函数 `0x006BF980` 全二进制唯一调用点为 `0x0069FBA7`（位于 `0x0069FB80`），而 `0x0069FB80` 仅在进图/初始化武器时由 `0x004DB475`（`G_RegisterWeapons` ← `G_InitGame`）和 `0x005D3480`（客户端 `CG_Init`）调用。因此在 `on_initialize()` 阶段三张表与计数器均为 BSS 零值。
   - 崩溃转储 `2026-12-05_12-16-41.dmp` 实时 `.text` 内存比对（Stream 5）证实：r5369 `.boot` 未改动全部 **27 处表基址**与 **16 处计数器** `disp32`。
3. **运行时前置防线**：
   - 写入前检查全部 43 处 `.text` 字节可读且等于 `t6mp.exe` 原值，且 3 个计数器（`0x0324A150/A154/AD58`）与 3 张表首元素（`table[0]`）均为 `0`；任一不符则立即 `ABORT`（不写任何字节）。
   - `CreateThread` 放在 `on_initialize()`（`LoadLibraryA` 返回之后）而非 `DllMain`，避免 Windows 加载器锁死锁。
4. **若未来时机失效需要什么钩子**：
   - 若未来启动器将 `on_initialize()` 提前到 `t6mp.exe` 映射之前（此时 `VirtualQuery` 会失败），需将重定位逻辑迁入 `plugin::on_startup(iinterface*, game)` 或 SDK `callbacks()->on_dvar_init()` / `on_after_dvar_init()`。
   - 若未来宿主在插件加载前就已调用 `0x006BF980`（此时 `cnt != 0` / `table[0] != 0`），则必须在 `0x0069FB80` / `0x006BF980` 入口安装 inline hook，在首次表清零前完成重定位并放行。

---

## 2. 补丁地址清单（27 处表基址 + 16 处计数器 = 43 处，逐项原值校验）

三张静态表及其计数器均重定位至 `VirtualAlloc` 零初始化内存（默认表容量 `capacity=4096`，钳位 `512..16384`；3 个计数器置于独立零初始化 `VirtualAlloc` 页内）。所有 43 处均为 `.text` 段 4 字节绝对 `disp32` 操作数（`.text` VA = 文件偏移 + `0x00400C00`）。

**回滚与校验规则**：
- 第一阶段先校验全部 43 处 `.text` 可读性及原 `disp32` 值，并校验 3 个计数器与 3 张表 `[0]` 均为 `0`；任一失败即记录 `ABORT:` 并退出，零写入。
- 若 `[general] dry_run=1`，逐项打印 `VERIFIED (dry_run)` 后退出，零写入。
- 第二阶段逐项写入前再次检查 `rd32(va) == expected_old`，写入后立即 `FlushInstructionCache` 并回读验证 `rd32(va) == new_val`；若中途任何一处失败，立即按逆序把所有已改写的地址回滚为 `expected_old` 并释放 `VirtualAlloc` 内存，记录 `ABORT:`。

### 2.1 `sharedAmmoCap` 表 `0x0324A158`（9 处）

| # | disp32 VA | 文件偏移 | 指令 VA | 原指令字节 | 汇编 | 写前校验原值 |
|---:|---|---|---|---|---|---|
| 1 | `0x004CD421` | `0x0CC821` | `0x004CD41E` | `8B 14 85 58 A1 24 03` | `mov edx, [eax*4+0x324a158]` | `0x0324A158` |
| 2 | `0x004CD4F2` | `0x0CC8F2` | `0x004CD4EF` | `8B 0C 85 58 A1 24 03` | `mov ecx, [eax*4+0x324a158]` | `0x0324A158` |
| 3 | `0x005C2538` | `0x1C1938` | `0x005C2535` | `8B 04 85 58 A1 24 03` | `mov eax, [eax*4+0x324a158]` | `0x0324A158` |
| 4 | `0x00624D5B` | `0x22415B` | `0x00624D58` | `8B 14 B5 58 A1 24 03` | `mov edx, [esi*4+0x324a158]` | `0x0324A158` |
| 5 | `0x00624D85` | `0x224185` | `0x00624D82` | `89 3C B5 58 A1 24 03` | `mov [esi*4+0x324a158], edi` | `0x0324A158` |
| 6 | `0x00624DA1` | `0x2241A1` | `0x00624D9E` | `8B 0C B5 58 A1 24 03` | `mov ecx, [esi*4+0x324a158]` | `0x0324A158` |
| 7 | `0x00624DDC` | `0x2241DC` | `0x00624DD9` | `8B 14 B5 58 A1 24 03` | `mov edx, [esi*4+0x324a158]` | `0x0324A158` |
| 8 | `0x00624E05` | `0x224205` | `0x00624E02` | `8B 0C B5 58 A1 24 03` | `mov ecx, [esi*4+0x324a158]` | `0x0324A158` |
| 9 | `0x006BF99A` | `0x2BED9A` | `0x006BF998` | `89 15 58 A1 24 03` | `mov [0x324a158], edx` | `0x0324A158` |

### 2.2 `ammo` 表 `0x0324A558`（8 处）

| # | disp32 VA | 文件偏移 | 指令 VA | 原指令字节 | 汇编 | 写前校验原值 |
|---:|---|---|---|---|---|---|
| 10 | `0x00488873` | `0x087C73` | `0x00488870` | `8B 14 B5 58 A5 24 03` | `mov edx, [esi*4+0x324a558]` | `0x0324A558` |
| 11 | `0x004888C7` | `0x087CC7` | `0x004888C4` | `39 0C 85 58 A5 24 03` | `cmp [eax*4+0x324a558], ecx` | `0x0324A558` |
| 12 | `0x004888D0` | `0x087CD0` | `0x004888CD` | `89 0C BD 58 A5 24 03` | `mov [edi*4+0x324a558], ecx` | `0x0324A558` |
| 13 | `0x005E8D53` | `0x1E8153` | `0x005E8D50` | `8B 14 B5 58 A5 24 03` | `mov edx, [esi*4+0x324a558]` | `0x0324A558` |
| 14 | `0x005E8D9F` | `0x1E819F` | `0x005E8D9C` | `39 2C 85 58 A5 24 03` | `cmp [eax*4+0x324a558], ebp` | `0x0324A558` |
| 15 | `0x005E8DF5` | `0x1E81F5` | `0x005E8DF2` | `39 04 8D 58 A5 24 03` | `cmp [ecx*4+0x324a558], eax` | `0x0324A558` |
| 16 | `0x005E8E1A` | `0x1E821A` | `0x005E8E17` | `89 2C 95 58 A5 24 03` | `mov [edx*4+0x324a558], ebp` | `0x0324A558` |
| 17 | `0x006BF98B` | `0x2BED8B` | `0x006BF98A` | `A3 58 A5 24 03` | `mov [0x324a558], eax` | `0x0324A558` |

### 2.3 `clip` 表 `0x0324A958`（10 处）

| # | disp32 VA | 文件偏移 | 指令 VA | 原指令字节 | 汇编 | 写前校验原值 |
|---:|---|---|---|---|---|---|
| 18 | `0x00486763` | `0x085B63` | `0x00486760` | `8B 04 B5 58 A9 24 03` | `mov eax, [esi*4+0x324a958]` | `0x0324A958` |
| 19 | `0x004867AF` | `0x085BAF` | `0x004867AC` | `39 2C 85 58 A9 24 03` | `cmp [eax*4+0x324a958], ebp` | `0x0324A958` |
| 20 | `0x004867B8` | `0x085BB8` | `0x004867B5` | `89 2C BD 58 A9 24 03` | `mov [edi*4+0x324a958], ebp` | `0x0324A958` |
| 21 | `0x005252DA` | `0x1246DA` | `0x005252D7` | `39 0C 95 58 A9 24 03` | `cmp [edx*4+0x324a958], ecx` | `0x0324A958` |
| 22 | `0x005252E3` | `0x1246E3` | `0x005252E0` | `89 0C B5 58 A9 24 03` | `mov [esi*4+0x324a958], ecx` | `0x0324A958` |
| 23 | `0x0052533A` | `0x12473A` | `0x00525337` | `39 0C 95 58 A9 24 03` | `cmp [edx*4+0x324a958], ecx` | `0x0324A958` |
| 24 | `0x00525343` | `0x124743` | `0x00525340` | `89 0C B5 58 A9 24 03` | `mov [esi*4+0x324a958], ecx` | `0x0324A958` |
| 25 | `0x0052539A` | `0x12479A` | `0x00525397` | `39 0C 95 58 A9 24 03` | `cmp [edx*4+0x324a958], ecx` | `0x0324A958` |
| 26 | `0x005253A3` | `0x1247A3` | `0x005253A0` | `89 0C B5 58 A9 24 03` | `mov [esi*4+0x324a958], ecx` | `0x0324A958` |
| 27 | `0x006BF9A5` | `0x2BEDA5` | `0x006BF9A4` | `A3 58 A9 24 03` | `mov [0x324a958], eax` | `0x0324A958` |

### 2.4 `sharedAmmoCap` 计数器 `0x0324AD58`（4 处）

| # | disp32 VA | 文件偏移 | 指令 VA | 原指令字节 | 汇编 | 写前校验原值 |
|---:|---|---|---|---|---|---|
| 28 | `0x00624D4C` | `0x22414C` | `0x00624D4A` | `39 35 58 AD 24 03` | `cmp [0x324ad58], esi` | `0x0324AD58` |
| 29 | `0x00624D76` | `0x224176` | `0x00624D74` | `3B 35 58 AD 24 03` | `cmp esi, [0x324ad58]` | `0x0324AD58` |
| 30 | `0x00624D7E` | `0x22417E` | `0x00624D7C` | `FF 05 58 AD 24 03` | `inc dword ptr [0x324ad58]` | `0x0324AD58` |
| 31 | `0x006BF9A0` | `0x2BEDA0` | `0x006BF99E` | `89 0D 58 AD 24 03` | `mov [0x324ad58], ecx` | `0x0324AD58` |

### 2.5 `ammo` 计数器 `0x0324A154`（7 处）

| # | disp32 VA | 文件偏移 | 指令 VA | 原指令字节 | 汇编 | 写前校验原值 |
|---:|---|---|---|---|---|---|
| 32 | `0x00488836` | `0x087C36` | `0x00488834` | `8B 3D 54 A1 24 03` | `mov edi, [0x324a154]` | `0x0324A154` |
| 33 | `0x004888F0` | `0x087CF0` | `0x004888EE` | `89 3D 54 A1 24 03` | `mov [0x324a154], edi` | `0x0324A154` |
| 34 | `0x005E8D34` | `0x1E8134` | `0x005E8D32` | `8B 1D 54 A1 24 03` | `mov ebx, [0x324a154]` | `0x0324A154` |
| 35 | `0x005E8DEA` | `0x1E81EA` | `0x005E8DE8` | `8B 15 54 A1 24 03` | `mov edx, [0x324a154]` | `0x0324A154` |
| 36 | `0x005E8E13` | `0x1E8213` | `0x005E8E11` | `8B 15 54 A1 24 03` | `mov edx, [0x324a154]` | `0x0324A154` |
| 37 | `0x005E8E27` | `0x1E8227` | `0x005E8E25` | `89 15 54 A1 24 03` | `mov [0x324a154], edx` | `0x0324A154` |
| 38 | `0x006BF994` | `0x2BED94` | `0x006BF992` | `89 0D 54 A1 24 03` | `mov [0x324a154], ecx` | `0x0324A154` |

### 2.6 `clip` 计数器 `0x0324A150`（5 处）

| # | disp32 VA | 文件偏移 | 指令 VA | 原指令字节 | 汇编 | 写前校验原值 |
|---:|---|---|---|---|---|---|
| 39 | `0x00486740` | `0x085B40` | `0x0048673E` | `8B 3D 50 A1 24 03` | `mov edi, [0x324a150]` | `0x0324A150` |
| 40 | `0x004867C5` | `0x085BC5` | `0x004867C3` | `89 3D 50 A1 24 03` | `mov [0x324a150], edi` | `0x0324A150` |
| 41 | `0x00525284` | `0x124684` | `0x00525282` | `8B 35 50 A1 24 03` | `mov esi, [0x324a150]` | `0x0324A150` |
| 42 | `0x005253C0` | `0x1247C0` | `0x005253BE` | `89 35 50 A1 24 03` | `mov [0x324a150], esi` | `0x0324A150` |
| 43 | `0x006BF9AB` | `0x2BEDAB` | `0x006BF9A9` | `89 0D 50 A1 24 03` | `mov [0x324a150], ecx` | `0x0324A150` |

> 说明：只读监视器额外读取 `0x0324D990`（`bg_lastParsedWeaponIndex`，`+1` 为已注册武器数，不修改该地址及其引用）；3 个去重表计数器在启用重定位时读取搬迁后的计数器 VA，在 `dry_run=1` 或 `relocate=0` 时读取原址 `0x0324A150` / `0x0324A154` / `0x0324AD58`。

---

## 3. 构建与静态自检

- **编译（32 位 x86，Visual Studio 2022，自动通过 `vswhere` 或 `VSDEVCMD` 定位 `vcvars32.bat`；需先将 Plutonium V1 SDK 头文件放入 `untrusted/`）**：
  ```bat
  plugins\PoolExpand\r5369_plugin\build.bat
  ```
  生成 `plugins/PoolExpand/r5369_plugin/poolexpand_wt.dll`（仅依赖 `KERNEL32.dll` 和 `VERSION.dll`，导出 `on_initialize`）。
- **静态自检**：
  ```bat
  python plugins/PoolExpand/r5369_plugin/verify_static.py
  ```
  校验结果（2026-12-05）：
  - `games\t6mp.exe`（`13,263,640` 字节，SHA-256 `770318175F0161AA7A1FF0F9A5530336836A99E72900D7608A63973E56004ADF`）全部 43 处指令字节与 `disp32` 100% 匹配，全文件扫描无遗漏无多报；
  - `games\t6zm.exe` 对该 43 处 `disp32` 命中 `0/43`；
  - `poolexpand_wt.dll` 为 PE32 x86（`0x014C`），导出表仅含 `on_initialize`。

---

## 4. 安装位置与卸载方法

> **注意**：当前仅完成源码编译与离线静态自检，**尚未部署**到 `%LOCALAPPDATA%\Plutonium\plugins\`。

### 安装（仅限 LAN 模式）
1. 完全关闭 Plutonium 及游戏进程。
2. 进入 `%LOCALAPPDATA%\Plutonium\plugins\`，**先删除旧原型文件**：
   - `poolexpand.dll`
   - `poolexpand.ini`
   - `poolexpand.log` / `poolexpand.log.1`（可选清理）
3. 将本目录下的以下文件复制到 `%LOCALAPPDATA%\Plutonium\plugins\`：
   - `poolexpand_wt.dll`
   - `poolexpand_wt.ini`（可选；不放则按内置默认 `dry_run=0, relocate=1, capacity=4096, monitor=1, interval_ms=2000`）
4. 建议首次先将 `poolexpand_wt.ini` 里的 `dry_run=1` 启动一次 LAN 模式，查看 `%LOCALAPPDATA%\Plutonium\plugins\poolexpand_wt.log` 确认版本号、`game_detect: t6mp` 与 43 处 `VERIFIED (dry_run)` 通过，再改回 `dry_run=0` 正式测试 `mp_weaponforge`。

### 卸载
1. 完全关闭 Plutonium 及游戏进程。
2. 删除 `%LOCALAPPDATA%\Plutonium\plugins\` 下的：
   - `poolexpand_wt.dll`
   - `poolexpand_wt.ini`
   - `poolexpand_wt.log` / `poolexpand_wt.log.1`
3. 硬盘上的 `games\t6mp.exe` 与 Plutonium 安装文件未被修改，删掉上述插件文件即完全还原。

---

## 5. 风险说明

1. **封号风险（强制只用 LAN 模式）**：
   - 官方规则：**非 LAN 模式下客户端加载 `plugins\*.dll` 会触发反作弊封号**。切勿在联机/在线登录模式下保留 `poolexpand_wt.dll`。
2. **Plutonium 自动更新风险**：
   - r5369 启动器会自动更新；若未来某次更新修改了上述 5 个武器注册函数或自行搬迁了三张去重表，本插件在 `on_initialize()` 校验阶段会记录 `ABORT:` 并跳过写入（不会破坏新版本代码段），但 `weaptables` 补丁将失效，需重新核对地址。
3. **武器主序号 `<= 256` 硬上限未解除**：
   - 本插件只把三张去重表（`sharedAmmoCap` / `ammo` / `clip`）从 `[256]` 扩到 `[4096]`；已注册武器主序号 `0x0324CD88[256]` 仍受 8 位网络字段与 configstring 硬限制，超过 256 把注册武器仍会绕回。
4. **4096 扩容无写入函数上限守卫**：
   - 沿用 r4047 版设计，未给 5 个写入函数加 `>= capacity` 跳板拦截；若极极端配置下某张去重表仍超过 `capacity`（默认 4096），需调大 `capacity`（最大 16384）或后续补加守卫。可通过 `poolexpand_wt.log` 中的 `weaplimit` 行观察实际占用。

---

## 6. 未实测项（必须由用户进游戏实测后确认）

以下项目在本轮任务中**未实测**（本次未部署插件、未修改 `%LOCALAPPDATA%\Plutonium`、未启动游戏）：
1. `poolexpand_wt.dll` 在 Plutonium r5369（LAN 模式）实际启动时的加载、`on_initialize` / `on_startup` ABI 兼容性以及 `poolexpand_wt.log` 实机输出；
2. `dry_run=1` 与 `dry_run=0` 在实机上的校验与 43 处写入行为；
3. 加载 `mp_weaponforge` 进图是否不再发生 `0x00624D5F` 崩溃，以及迷彩 / 武器 / `weaplimit` 监视器实际计数值；
4. 启动 `t6zm`（僵尸模式）时插件是否正确识别并跳过；
5. 退出游戏时 `on_shutdown()` 与监视器线程关闭是否无异常。
