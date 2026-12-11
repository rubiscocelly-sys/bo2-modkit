# XAssetEntry 池 (`XASSET_ENTRY_POOL_SIZE`) 静态逆向报告

- 分析目标：`games\t6mp.exe`（32 位 PE，映像基址 `0x00400000`，大小 `13,263,640` 字节，`.text` = `0x00401000..0x00B54400`）
- 只读参考：`bin4047\plutonium-bootstrapper-win32.exe`（核查 Plutonium 是否绕过或缓存相关地址）
- 工具与可复现脚本：`python -I` + `pefile 2024.8.26` + `capstone 5.0.7`，脚本位于 [analyze_entrypool.py](analyze_entrypool.py)

---

## 1. `XAssetEntry` 结构体布局（16 字节）与链接字段宽度

数组基址 `0x014342E0`，原版共 `38400`（`0x9600`）项，步长 `16`（`0x10`）字节，占用 `.data` 区间 `0x014342E0 .. 0x014CA2E0`（`0x96000` = `614,400` 字节）。

从 `DB_InitPools`（`0x007FD3D0`）、`DB_AllocXAssetEntry`（`0x007FD4B0`）、`DB_FindXAssetHeader`（`0x00479C40`）、`DB_FindXAssetEntry`（`0x007FD5B0`）、`DB_CreateDefaultEntry`（`0x007FD620`）、`DB_LinkXAssetEntry`（`0x007FD8C0`）、`DB_TouchXAsset`（`0x007FDD10`）、`DB_UnloadXZone`（`0x007FE4D0`）、`DB_FreeAllXAssetEntries`（`0x007FE790`）、`DB_FreeUnusedXAssets`（`0x007FE910`）等反汇编还原 16 字节各字段：

| 偏移 | 大小 | 类型 | 含义 | 证据指令 |
|---|---|---|---|---|
| `+0x00` | 4 | `XAssetType` (`uint32`) / `XAssetEntry*` | 已分配时为资产类型；在空闲链表上时复用作 `nextFree` 指针 | `0x007FD486: mov [eax+0x14342e0], ecx`、`0x007FD4F1: mov [esi], edi`、`0x007FD5EA: cmp [esi], edi` |
| `+0x04` | 4 | `XAssetHeader` (`void*`) | 资产数据指针（各资产池条目地址） | `0x007FD4FC: mov [esi+4], eax`、`0x00479CD5: mov eax, [esi+4]` |
| `+0x08` | 1 | `uint8_t` | `zoneIndex`（所属 fastfile zone 索引，`g_zones` 步长 `0x4C`） | `0x007FD504: mov [esi+8], cl`、`0x007FDA2E: movzx edx, byte [esi+8]; imul edx, 0x4c` |
| `+0x09` | 1 | `uint8_t` | `inuse` / GC 标记位（`DB_ClearAssetInUseFlags` 清零，`DB_TouchXAsset` 置 1，`DB_FreeUnusedXAssets` 按此释放） | `0x007FD507: mov byte [esi+9], 0`、`0x007FD6F8: mov byte [esi+9], 1`、`0x005CE198: mov [eax+9], dl` |
| `+0x0A` | 2 | **`uint16_t`** | **`nextHash`：16 位无符号数组下标**（哈希桶链下一项） | `0x007FD6DA: mov word [esi+0xa], dx`、`0x007FD605: movzx eax, word [esi+0xa]` |
| `+0x0C` | 2 | **`uint16_t`** | **`nextOverride`：16 位无符号数组下标**（同名资产覆盖链下一项） | `0x00479CB2: movzx eax, word ptr [esi+0xc]`、`0x005BC5A3: movzx ecx, word ptr [ecx+0x14342ec]` |
| `+0x0E` | 2 | `uint16_t` | 结构体尾部填充（全二进制未见读写） | `DB_AllocXAssetEntry` `0x007FD50B` 仅写 `dword [esi+0xa], 0` 同时清零 `+0xA` 和 `+0xC` |

### 关键结论：`0` 保留作空值，`u16` 下标硬上限
- **链接字段是 16 位无符号下标（`uint16_t`）**，所有读取均使用无符号零扩展 `movzx`（`0F B7`），不存在 `movsx` 符号扩展（原版 `38400 > 32767` 本身就已超过有符号 16 位上限）。
- **`0` 严格保留作为空值（NULL sentinel）**：
  - `DB_InitPools` 在 `0x007FD46A` 将空闲链表头 `[0x12EAB34]` 设为 `0x014342F0`（即 `entry[1]`），跳过 `entry[0]`（`0x014342E0`）。
  - 初始化循环 `0x007FD474` 从 `eax = 0x10`（`entry[1]`）开始，以步长 `0x10` 链接至 `0x014CA2D0`（`entry[38399]`），并将 `entry[38399]` 置 `0`（`0x007FD496`）。原版实际可分配条目数为 `38399`（下标 `1..38399`）。
  - 所有判空均检查 `== 0`（如 `test eax, eax`、`cmp word ptr [...], 0`、`test ax, ax`），未见 `0xFFFF` 哨兵。
- **`uint16_t` 下标最大值 = `65535`（`0xFFFF`）**：
  - 因此数组总槽位数上限为 **`65536`**（下标 `0..65535`，其中槽 `[0]` 保留不用，下标 `1..65535` 共 **`65535` 个可用条目**），对应数组总大小 `65536 * 16 = 0x100000` 字节（1 MiB），末尾元素偏移为 `(65536 - 1) * 16 = 0xFFFF0`。

---

## 2. 哈希表 `db_hashTable` 与相关全局状态

- **哈希表基址**：`0x0131D740`（位于 `.data`）。
- **项数与布局**：`38400`（`0x9600`）个桶，每项 `2` 字节，总字节数 `0x12C00`（`76800` 字节，区间 `0x0131D740 .. 0x01330340`）。
- **项类型**：`uint16_t` 数组下标（指向 `XAssetEntry` 槽位 `1..N-1`，`0` 表示空桶）。
- **全 `.text` 引用统计**：共 `20` 处指令直接引用 `0x0131D740`；另有 `9` 处遍历循环使用字节上限 `0x12C00`（`0x4DCF2E`, `0x5BC5B9`, `0x5CE1A6`, `0x5EB60E`, `0x68BAD2`, `0x7FD756`, `0x7FD7DA`, `0x7FE802`, `0x7FE986`；注 `0x9D2581` 为无关音视频计算）、`2` 处循环计数器 `0x9600`（`0x7FE500`, `0x7FE9A4`）、以及 `6` 处编译器生成的无符号除法 `% 38400`（`mul 0x1B4E81B5; shr edx, 0xC; imul edx, edx, 0x9600; sub reg, edx`，位于 `0x479C59`, `0x4F3F8D`, `0x7FD5C1`, `0x7FD6AC`, `0x7FD8FA`, `0x7FDD5F`）。
- **其他相关全局变量**：
  - `0x012EAB34`（17 处引用）：`g_freeXAssetEntryHead`（空闲链表头指针 `XAssetEntry*`）。
  - `0x01805CB0`（9 处引用）：`g_entryCount`（当前已分配条目数，仅 `inc`/`dec`/`sub` 与峰值比较，未写死 `38400` 上限）。
  - `0x01805CB4`（2 处引用）：`g_entryPeak`（历史峰值计数）。
  - 紧邻前缀说明：`0x014342DC`（`base - 4`，位于 `0x712E30`/`0x712E4A`/`0x712F72`/`0x712F8B`/`0x7FF305`/`0x7FF310`）是 DB 锁/嵌套计数；`0x0131D73C`（`hashTable - 4`，位于 `0x57CA53`/`0x7FDC43` 等）是延迟加载列表计数（对应 `0x014DEAD0[0xC00]`）。二者均是独立全局变量，不是数组的一部分。
  - 紧邻后缀说明：`0x014CA2E0`（紧接 `XAssetEntry` 末端）是 `type[50]`（`vehicle`，容量 32）的资产池基址（`0x00D4B458`）。

**设计判定：`db_hashTable` 不需要搬迁也不需要改容量。**
原因：
1. `db_hashTable` 按 `hash % 38400` 寻址，桶内通过 `uint16_t nextHash` 拉链存储条目下标；它**不以条目序号作下标**。
2. 即使可用条目扩到上限 `65535`，平均桶链长度仅 `65535 / 38400 = 1.71`，对哈希性能几乎无影响。
3. 保持 `db_hashTable` 在 `0x0131D740`（`38400` 桶）不动，可以省去改写 20 处哈希表基址、11 处循环边界与 6 处魔数除法指令的风险，且与 Plutonium 自身缓存的 `[0x129B6774] = 0x0131D740` 和 `0x9600` 桶循环（`listassetpool`）完全兼容。

---

## 3. 全 `.text` 线性扫描：`XAssetEntry` 完整引用清单（共 33 处）

对 `.text`（`0x00401000 .. 0x00B54400`）全部指令扫描 `[0x014342E0 .. 0x014CA2EF]` 及初始化循环容量常量 `0x00095FF0..0x00096000`、`0x9600`，精确去重解码后共 **33 处**需要随新数组重定位/扩容而改写：

| # | 指令 VA | 补丁 VA (+偏移) | 原 4 字节值 | 改写公式 | 所属函数 | 用途 |
|---|---|---|---|---|---|---|
| 1 | `0x00479C83` | `0x00479C85` (+2) | `0x014342E0` | `new_base` | `DB_FindXAssetHeader` | 下标→指针（哈希链遍历） |
| 2 | `0x00479CC6` | `0x00479CC8` (+2) | `0x014342E0` | `new_base` | `DB_FindXAssetHeader` | 下标→指针（override 链遍历） |
| 3 | `0x004DCEC3` | `0x004DCEC4` (+1) | `0x014342E0` | `new_base` | `DB_EnumXAssets_WithTimeout` | 下标→指针（哈希链枚举） |
| 4 | `0x004DCF03` | `0x004DCF05` (+2) | `0x014342E0` | `new_base` | `DB_EnumXAssets_WithTimeout` | 下标→指针（override 链枚举） |
| 5 | `0x004F3FB3` | `0x004F3FB4` (+1) | `0x014342E0` | `new_base` | `DB_IsXAssetDefault` | 下标→指针（哈希查找） |
| 6 | `0x005BC583` | `0x005BC584` (+1) | `0x014342E0` | `new_base` | `DB_EnumXAssets_FastFile` | 下标→指针（哈希链遍历） |
| 7 | `0x005BC5A3` | `0x005BC5A6` (+3) | `0x014342EC` | `new_base + 0x0C` | `DB_EnumXAssets_FastFile` | **直接读 `+0x0C`（`nextOverride`）** |
| 8 | `0x005CE193` | `0x005CE194` (+1) | `0x014342E0` | `new_base` | `DB_ClearAssetInUseFlags` | 下标→指针（清 `+9` 标记） |
| 9 | `0x005EB5B3` | `0x005EB5B4` (+1) | `0x014342E0` | `new_base` | `DB_EnumXAssets` | 下标→指针（哈希链遍历） |
| 10 | `0x005EB5E3` | `0x005EB5E5` (+2) | `0x014342E0` | `new_base` | `DB_EnumXAssets` | 下标→指针（override 链遍历） |
| 11 | `0x0068BAB3` | `0x0068BAB4` (+1) | `0x014342E0` | `new_base` | `DB_GetAllXAssetOfType` | 下标→指针（哈希链收集） |
| 12 | `0x007FD46A` | `0x007FD470` (+6) | `0x014342F0` | `new_base + 0x10` | `DB_InitPools` | init：设置空闲链表头 `entry[1]` |
| 13 | `0x007FD480` | `0x007FD482` (+2) | `0x014342F0` | `new_base + 0x10` | `DB_InitPools` | init：计算下一空闲节点地址 |
| 14 | `0x007FD486` | `0x007FD488` (+2) | `0x014342E0` | `new_base` | `DB_InitPools` | init：写当前节点 `nextFree` |
| 15 | `0x007FD48F` | `0x007FD490` (+1) | `0x00095FF0` | `(N - 1) * 16` | `DB_InitPools` | init：循环上界 `cmp eax, (N-1)*16` |
| 16 | `0x007FD496` | `0x007FD498` (+2) | `0x014CA2D0` | `new_base + (N - 1) * 16` | `DB_InitPools` | init：末节点 `entry[N-1].nextFree = 0` |
| 17 | `0x007FD5E3` | `0x007FD5E4` (+1) | `0x014342E0` | `new_base` | `DB_FindXAssetEntry` | 下标→指针（哈希链查找） |
| 18 | `0x007FD6CF` | `0x007FD6D1` (+2) | `0x014342E0` | `new_base` | `DB_CreateDefaultEntry` | **指针→下标**（`(ecx - base) >> 4` 写桶） |
| 19 | `0x007FD733` | `0x007FD734` (+1) | `0x014342E0` | `new_base` | `DB_ReleaseXAssets` | 下标→指针（按桶释放未用类型） |
| 20 | `0x007FD793` | `0x007FD794` (+1) | `0x014342E0` | `new_base` | `DB_UnloadXAssetsMemoryForZone` | 下标→指针（哈希链遍历） |
| 21 | `0x007FD7B8` | `0x007FD7BA` (+2) | `0x014342E0` | `new_base` | `DB_UnloadXAssetsMemoryForZone` | 下标→指针（override 链遍历） |
| 22 | `0x007FD92A` | `0x007FD92C` (+2) | `0x014342E0` | `new_base` | `DB_LinkXAssetEntry` | 下标→指针（查找已有同名项） |
| 23 | `0x007FD9E1` | `0x007FD9E3` (+2) | `0x014342E0` | `new_base` | `DB_LinkXAssetEntry` | **指针→下标**（`(edx - base) >> 4` 插入桶头） |
| 24 | `0x007FDB16` | `0x007FDB18` (+2) | `0x014342E0` | `new_base` | `DB_LinkXAssetEntry` | 下标→指针（override 优先级插入遍历） |
| 25 | `0x007FDB4C` | `0x007FDB4E` (+2) | `0x014342E0` | `new_base` | `DB_LinkXAssetEntry` | **指针→下标**（`(esi - base) >> 4` 插入 override 链） |
| 26 | `0x007FDC15` | `0x007FDC17` (+2) | `0x014342E0` | `new_base` | `DB_LinkXAssetEntry` | **指针→下标**（`(ecx - base) >> 4` 设为 `nextOverride`） |
| 27 | `0x007FDD84` | `0x007FDD85` (+1) | `0x014342E0` | `new_base` | `DB_TouchXAsset` | 下标→指针（哈希链查找并置 `+9` 标记） |
| 28 | `0x007FE527` | `0x007FE529` (+2) | `0x014342E0` | `new_base` | `DB_UnloadXZone` | 下标→指针（卸载 zone 哈希链遍历） |
| 29 | `0x007FE672` | `0x007FE674` (+2) | `0x014342E0` | `new_base` | `DB_UnloadXZone` | 下标→指针（override 条目提升为主条目） |
| 30 | `0x007FE6F7` | `0x007FE6F9` (+2) | `0x014342E0` | `new_base` | `DB_UnloadXZone` | 下标→指针（摘除 override 链中匹配项） |
| 31 | `0x007FE7B9` | `0x007FE7BB` (+2) | `0x014342E0` | `new_base` | `DB_FreeAllXAssetEntries` | 下标→指针（全部释放回空闲链表） |
| 32 | `0x007FE963` | `0x007FE964` (+1) | `0x014342E0` | `new_base` | `DB_FreeUnusedXAssets` | 下标→指针（第一遍扫描标记） |
| 33 | `0x007FE9C6` | `0x007FE9C8` (+2) | `0x014342E0` | `new_base` | `DB_FreeUnusedXAssets` | 下标→指针（第二遍扫描释放未标记项） |

### 写死 `38400`（`0x9600`）与 `0x95FF0` 的排查判定
全 `.text` 扫描到 `1` 处 `0x95FF0`（上表 #15，`DB_InitPools` 循环上界）和 `15` 处 `0x9600`：
- **6 处**为 `db_hashTable` 取模 `% 38400`（`0x479C63`, `0x4F3F97`, `0x7FD5CB`, `0x7FD6B6`, `0x7FD904`, `0x7FDD69`）—— 因哈希表保持 38400 桶不变，**不改**。
- **2 处**为 `db_hashTable` 桶数循环（`0x7FE500`, `0x7FE9A4`）—— 保持 38400 桶不变，**不改**。
- **7 处**为完全无关代码：
  - `0x4A6193` / `0x5CC351`：某 `100 * 0x180 = 0x9600` 字节数组（`0xDE6180`）的遍历与 `memset`。
  - `0x51CF90` / `0x5EAFD3`：某 `0x9600` 字节结构（`0x2432ED0`）的 `memset`。
  - `0x7F08D0` / `0x7F1871` / `0x7F3539`：某结构体内偏移 `+0x9600` 的字段读写。
- 另外核查了 16 位立即数 `0x9600`/`0x95FF`（0 命中）与 `.rdata`/`.data`/`.conceal`/`.interpr` 对 `0x14342E0` 的指针引用（0 命中）。

---

## 4. 是否存在以 `XAssetEntry` 序号为下标的伴随静态数组？

**`t6mp.exe` 内未发现任何伴随静态数组。**
证据：
1. 全 `.text` 仅 4 处执行 `(ptr - 0x14342E0) >> 4`（`sar reg, 4`：`0x7FD6D5`, `0x7FD9EB`, `0x7FDB52`, `0x7FDC1B`），全部只写入 `db_hashTable[bucket]` 或 `entry->nextOverride`，不访问任何其他全局数组。
2. 扫描 `38400*2`（`0x12C00`）、`38400*4`（`0x25800`）、`38400*8`（`0x4B000`）：`0x12C00` 仅用于 `db_hashTable` 和一处无关音视频函数（`0x9D2581`）；`0x25800` 均为局部结构位移 `[reg + idx*2 + 0x25800]`；`0x4B000` 为 0 命中。

---

## 5. 结论、新容量、补丁清单与风险点

### 可行的新容量与上限
- 由于 `nextHash`、`nextOverride` 和 `db_hashTable` 均采用 `uint16_t` 下标且 `0` 保留为空值：
  - 最大有效下标为 **`65535`（`0xFFFF`）**。
  - **数组槽位硬上限 `N = 65536`**（槽 `0` 保留，可用条目 `1..65535` 共 **`65535` 个**，相比原版 `38399` 个多出 `27,136` 个可用条目，约 `+70.7%`，内存 `1 MiB`）。
  - 不能扩到 `76800`（否则下标 `>= 65536` 会在 `mov word ptr [...], cx` 时发生 `uint16_t` 截断回绕，损坏哈希链与覆盖链，并可能回绕到 `0` 被误判为空）。
- 实现中应将默认目标容量设为 **`65536`**（对应可用条目 `65535`），并在代码中强制限制 `new_size <= 65536`（超限时钳位到 `65536` 并记录日志，绝不允许静默溢出 `u16`）。

### 完整补丁清单
1. `VirtualAlloc(NULL, new_size * 16, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE)` 分配 `new_base`。
2. 写前校验上述 **33 处** `patch_va` 的原 4 字节值与预期完全一致（`28` 处 `0x014342E0`、`1` 处 `0x014342EC`、`2` 处 `0x014342F0`、`1` 处 `0x00095FF0`、`1` 处 `0x014CA2D0`），任意一处不符即整体放弃、不写任何字节。
3. 将 33 处全部改写为新值，写后回读并输出日志。
4. 链表初始化处理：
   - 若补丁时机在 `DB_InitPools` 之前（`[0x12EAB34] == 0` 且 `[0x1805CB0] == 0` 且旧数组全零）：不手动建表，交由游戏自己的 `DB_InitPools`（已改写 #12–#16）在 `new_base` 上构建空闲链表。
   - 若 `DB_InitPools` 已运行但尚未分配任何条目（`[0x1805CB0] == 0` 且旧空闲链表完整包含 `38399` 项）：按原逻辑在新内存 `new_base` 重建空闲链表并更新 `[0x12EAB34] = new_base + 0x10`。
   - 若池已被占用（`[0x1805CB0] != 0`）：默认整体放弃（除非 `force=1`）。

### 风险点（含 Plutonium 侧核查）
1. **Plutonium `listassetpool` 控制台命令缓存旧指针**：只读分析 `bin4047\plutonium-bootstrapper-win32.exe` 发现，它在初始化时将 `0x014342E0` 写入 `[0x129B6778]`（VA `0x13992F78`）。全 `.main` 中仅有调试命令 `listassetpool`（`0x13996CF0`）读取 `[0x129B6778]`，游戏正常运行与资产加载、`DB_LinkXAssetEntry` 钩子（`0x139975C9`）均不读取该槽位。因此正常进图安全，但若在控制台手工执行 `listassetpool` 可能会看到空条目（因本任务禁止触碰或补丁 bootstrapper 内存，此点如实记录）。
2. **`DB_LinkXAssetEntry` 钩子兼容性**：Plutonium 在 `0x007FD8C0` 函数入口做 prologue hook，而本补丁改写的 `0x007FD92C`、`0x007FD9E3`、`0x007FDB18`、`0x007FDB4E`、`0x007FDC17` 均在函数体中后段（距入口 `>= 0x6A` 字节），互不冲突。
3. **版本敏感性**：33 处地址均绑定 `games\t6mp.exe`（r4047），若更换 exe 版本，写前校验会安全放弃。
