# Black Ops 2 (`t6mp.exe` r4047) 武器序号位宽 / 网络 / 配置串 / 存档限制与 9 位以上扩容评估报告（第二轮 B）

> **分析范围与约定**
> - 目标二进制：`games\t6mp.exe`（PE32，ImageBase `0x00400000`，`.text` `0x00401000..0x00B54400`，共 `7,681,024` 字节）。
> - 前置文档：[`REPORT.md`](REPORT.md)。
> - 工具：Kuna CLI (`decompile` / `disassemble` / `strings` / `xrefs`) + `python -I` 只读静态分析脚本（位于 [`r2b/`](r2b/)）。
> - 证据标注约定：**[实证]** 表示本轮通过 Kuna 反编译/反汇编或脚本解析二进制直接观测；**[推测]** 表示基于结构体布局或调用上下文推断。

---

## 1. Weapon 位域布局（32 位 `Weapon` 值）

### 1.1 位图推导与核心证据

对 [`REPORT.md`](REPORT.md) 待查清单给出的拆包/打包函数 `0x00405F40`、`0x0068DDE0`、`0x0056B9B0`、`0x004A6D50`、`0x006D2B60` 及相关函数 `0x00448E90`、`0x009502B0`、`0x005C35B0`、`0x005225F0` 进行反编译，结果一致证明 32 位 `Weapon` 值的位分配如下 **[实证]**：

```text
31        26 25      20 19      14 13       8 7          0
+-----------+----------+----------+----------+------------+
|  unused   | attach 2 | attach 1 | attach 0 | weaponIdx  |
|  (6 bits) | (6 bits) | (6 bits) | (6 bits) |  (8 bits)  |
+-----------+----------+----------+----------+------------+
 0xFC000000  0x03F00000 0x000FC000 0x00003F00  0x000000FF
```

各分段证据如下：

1. **bits `[7:0]`（8 bits，掩码 `0x000000FF`）= `weaponIdx`（`0..255`）[实证]**
   - `BG_GetWeaponVariantDef` (`0x005C35B0`) 与 `BG_GetWeaponDef` (`0x005225F0`) 对入参执行 `and eax, 0xff`，直接用低 8 位下标 `bg_weaponVariantDefs` (`0x0324CD88`)。
   - 替换 `weaponIdx` 而不改动高位的函数普遍使用 `0xFFFFFF00` / `0xFFFFFF01` 异或掩码习惯用法（MSVC 对位域低 8 位赋值生成的序列 `(newIdx ^ orig) & 0xFF ^ orig`，或在保存低 8 位外高 24 位时用 `and reg, 0xFFFFFF00`）：例如 `0x006D2B60` 返回 `(*(v1 + 0x18) ^ v2) & 0xff ^ v2`，`0x00554D60` 返回 `(*(v2 + 0x20) ^ v3) & 0xff ^ v3`，`0x005B7F30` 初始化 `v6 = a0 & 0xffffff01 | 1` 并用 `v6 ^= (v6 + 1 ^ v6) & 0xff` 递增。
2. **bits `[13:8]`、`[19:14]`、`[25:20]`（3 × 6 bits = 18 bits）= 3 个配件槽索引（各 `0..63`）[实证]**
   - `0x00405F40`（解包 3 个 `WeaponAttachment*` 到 `a1[0..2]`）：依次计算 `a0 >> 8 & 0x3f`、`a0 >> 0xe & 0x3f`、`a0 >> 0x14 & 0x3f`，分别下标 `*(WeaponVariantDef + 0x18)` 的指针数组。
   - `0x0068DDE0`（解包 3 个 `WeaponAttachmentUnique*`）：使用完全相同的 `>> 8 & 0x3f`、`>> 0xe & 0x3f`、`>> 0x14 & 0x3f` 下标 `*(WeaponVariantDef + 0x1c)`。
   - `0x0056B9B0` 与 `BG_GetWeaponName` (`0x009502B0`) 同样分别按 `>> 8 & 0x3f`、`>> 0xe & 0x3f`、`>> 0x14 & 0x3f` 取出 3 个配件槽。
   - `0x00448E90`（配件槽规范化排序）：将 3 个 6-bit 槽按升序重排（`0` 空槽置高），使用掩码 `0xfff000ff`（保留 `[31:20]` 与 `[7:0]`）和 `0xfc003fff`（保留 `[31:26]` 与 `[13:0]`）。
   - `0x004A6D50`（按名称+配件打包 `Weapon`）：
     ```c
     sub_448e90((((v7[2] & 0x3f) << 6 | v7[1] & 0x3f) << 6 | v9 & 0x3f) << 8 | v2 & 0xfc0000ff);
     ```
     其中 `0xFC0000FF = ~0x03FFFF00`，作用是清零 `[25:8]` 的 3 个 6-bit 配件槽再拼入新配件索引，同时保留 `[7:0]`（`weaponIdx`）与 `[31:26]`。
3. **Camo / 准星等外观选项不在 32 位 `Weapon` 内 [实证]**
   - Netfield 表显示迷彩与外观选项通过独立的 `renderOptions`（`entityState +0x8C` / `playerState +0x1B0`，`bits=20` 或 `27`）或 `stowedWeaponCamo` / `meleeWeaponCamo`（`bits=7`）同步，而非编码在 32 位 `Weapon` 内。

### 1.2 weaponIdx 位宽与剩余位可借性结论

- **`weaponIdx` 严格为 8 位**（最大值 `255`）[实证]。
- **高 6 位（bits `[31:26]`，掩码 `0xFC000000`）在当前 `Weapon` 本地表示中空闲未用**：
  - 在 `.text` 中扫描 `0xFC000000`（10 处）、`0x03FFFFFF`（50 处）及 `shl/shr r32, 0x1A`（26）并结合 648 个武器函数复查，未发现任何针对 `Weapon` 值的 bits `[31:26]` 读写（`0x44e410`/`0x6b7ac0` 为 CEG 反调试哈希、`0x728c20` 为 `R_AddDObjSurfaces`、`0x51afb0`/`0x94da70`/`0x950940` 的 `0x04000000`/`>> 0x1A` 操作对象为 `ps->weapFlags` 64 位标志而非 `Weapon`）。
  - **关键限制**：尽管 32 位整数内有 6 个空闲高位，**网络层的完整 `Weapon` 字段当前仅传输 `26` bits（`0x1A`）**（见第 2 节）。因此无法仅靠"借用内存高位"透明扩容；只要 `weaponIdx >= 256`，就**必须**同时扩宽网络层位宽并整体上移 3 个配件槽的位偏移（例如改为 `weaponIdx` 9~10 位 + `3 × 6` 位配件 = `27~28` bits）。

---

## 2. Netfield 表结构与武器相关字段位宽

### 2.1 Netfield 表结构（stride `0x14` = 20 字节）

通过 [`analyze_r2b_tables.py`](r2b/analyze_r2b_tables.py) 与 [`inspect_netfields_and_q5.py`](r2b/inspect_netfields_and_q5.py) 解析 `.rdata` 并反编译校验函数 `0x00407E00`，确认每条 `netField_t` 结构为 20 字节 **[实证]**：

| 偏移 | 大小 | 类型 | 含义 |
|---|---|---|---|
| `+0x00` | 4 | `const char*` | 字段名字符串指针 |
| `+0x04` | 4 | `uint32_t` | 目标结构体（`entityState_t` / `playerState_t` / `clientState_t` 等）内的字节偏移 |
| `+0x08` | 4 | `uint32_t` | 内存字段字节大小（`1` / `2` / `4` / `8`） |
| `+0x0C` | 4 | `int32_t` | 网络传输位宽（正数为固定 bit 数；负数为浮点/时间/特殊编码类型） |
| `+0x10` | 4 | `uint32_t` | 标志/预测标志（常见 `0` / `1` / `2` / `3`） |

`0x00407E00` 对每条记录仅取 `+0x00`（名字）、`+0x0C`（4 字节 `bits`）与 `+0x10`（1 字节标志）参与校验哈希。`.rdata` 中 `0x00C80870`（stride `0x24`）存放各实体类型/状态的 netfield 描述符，原报告所列 5 个地址分别属于以下连续静态区域 **[实证]**：

| 线索地址 | 所属表头 | 该连续块条目数 | `0x00407E00` 校验表段说明 |
|---|---|---|---|
| `0x00D557A4` | `0x00D55010` | 157（表头段 `74` 项） | `eType` 实体表 + `origin[0]` (`0x00D55B50`) |
| `0x00D56400` | `0x00D55C58` | 369（含 `0x00D567E8` `221` 项） | `eType` 实体表紧接 `playerState_t`（`0x00D567E8` 起于 `commandTime`） |
| `0x00D58664`、`0x00D5A0E0` | `0x00D57930` | 793（多组实体+`playerState` 拼接） | `0x00D57930` (`68`) 等与重复 `playerState_t` 副本 |
| `0x00D5DB18` | `0x00D5CE48` | 357（多组拼接） | `0x00D5CE48` (`70`) 等与 `playerState_t` 副本 |

### 2.2 全量武器相关网络字段与位宽清单

扫描 `0x00D54A58..0x00D5EA2C`（全部实体/玩家 netfield 表）、`0x00C7A2C8`（`clientState_t` 67 项）及 `MSG_WriteDeltaUsercmdKey` (`0x004832A0`)，所有直接携带或关联武器序号/位域的字段如下 **[实证]**：

| 所属结构/位置 | 字段名 | 结构体偏移 | 内存大小 (B) | 网络位宽 (`bits`) | 扩到 9+ 位影响 |
|---|---|---|---|---|---|
| `entityState_t` | `weapon` | `0x00E4` | 4 | **26** | **受阻**：需扩宽以容纳 `weaponIdx` 9+ 位与配件 |
| `entityState_t` | `lastStandPrevWeapon` | `0x00E8` | 4 | **26** | **受阻**：同上 |
| `entityState_t` | `lerp.u.player.primaryWeapon` | `0x0060` | 4 | **26** | **受阻**：同上 |
| `entityState_t` | `lerp.u.player.stowedWeapon` | `0x0064` | 4 | **26** | **受阻**：同上 |
| `entityState_t` | `lerp.u.player.offhandWeapon` | `0x0068` | 4 | **8** | **致命截断**：仅传裸 index，>255 直接回绕 |
| `entityState_t` | `lerp.u.player.meleeWeapon` | `0x006C` | 4 | **8** | **致命截断**：同上 |
| `playerState_t` (`0x00D567E8`) | `weapon` | `0x01B8` | 4 | **26** | **受阻**：需扩宽 |
| `playerState_t` | `lastStandPrevWeapon` | `0x01BC` | 4 | **26** | **受阻**：同上 |
| `playerState_t` | `lastWeaponAltModeSwitch` | `0x01C0` | 4 | **26** | **受阻**：同上 |
| `playerState_t` | `stowedWeapon` | `0x01C4` | 4 | **26** | **受阻**：同上 |
| `playerState_t` | `offHandWeapon` | `0x01A4` | 4 | **8** | **致命截断**：仅传 8 位索引 |
| `playerState_t` | `meleeWeapon` | `0x01CC` | 4 | **8** | **致命截断**：仅传 8 位索引 |
| `playerState_t` | `inventoryWeapon` | `0x0570` | 4 | **8** | **致命截断**：仅传 8 位索引 |
| `playerState_t` | `cursorHintWeapon` | `0x04A0` | 4 | **8** | **致命截断**：仅传 8 位索引 |
| `usercmd_s` (`0x004832A0`) | 3 个武器字段 (`+0x18/+0x1C/+0x20`) | `v2[6..8]` | 4 | **26** (`0x1a`) | **受阻**：`0x4836a2`/`b3`/`c4` 调用 `0x00573570(..., 0x1a)` |
| `entityState_t` | `lerp.u.player.stowedWeaponCamo` | `0x0075` | 1 | **7** | 不影响 weaponIdx（`camo` 索引） |
| `entityState_t` | `lerp.u.player.meleeWeaponCamo` | `0x0070` | 1 | **7** | 不影响 weaponIdx |
| `entityState_t` / `playerState_t` | `renderOptions` | `0x008C` / `0x01B0` | 4 | **20** 或 **27** | 不影响 weaponIdx |
| `entityState_t` | `weaponModel` / `meleeWeaponModel` | `0x00F5` / `0x0071` | 1 | **4** | 不影响 weaponIdx |
| `playerState_t` | `weapAnim` / `weapAnimLeft` | `0x0580` / `0x0584` | 4 | **11** | 不影响 weaponIdx |
| `playerState_t` | `weaponstate` / `weaponstateLeft` | `0x01D0` / `0x01D4` | 4 | **7** | 不影响 weaponIdx |
| `clientState_t` (`0x00C7A2C8`) | `offhandWeaponVisible` | `0x0118` | 4 | **1** | 仅布尔标志 |

> **说明**：在所有 `netField_t` 表（含 `playerState_t` 221 项）中**未见** `weapons[]` 或 `heldWeapons[]` 字段名（此外在全 `.text` 搜索 `0x00573570` 传 `push 0x1a` 仅命中 `0x004832A0` 的 3 处）；若 `playerState_t` 持枪数组在 `MSG_WriteDeltaPlayerstate` 外部循环单独同步，本轮未能定位该手写循环，需列为**不确定/未覆盖**。

---

## 3. 配置串（`CS_WEAPONS`）与紧邻区段

### 3.1 `CS_WEAPONS` 范围及前后紧邻区段图谱

反编译 `0x005B7F30` (`SaveRegisteredWeapons`)、`0x005C93E0`、`0x005CFE00`、`0x007D0F60`、`0x0084D8D0`、`0x005867E0`、`0x0056DD50`、`0x00685F60`、`0x004DA880` 后，得出 `0x080A` 之后的关键配置串分区如下 **[实证]**：

| 槽位范围 (Hex) | 槽位范围 (Dec) | 容量 | 区间用途 | 关键函数与字符串证据 |
|---|---|---|---|---|
| `0x080A..0x0829` | `2058..2089` | 32 | `CS_MENUS` [推测命名] | `0x0084D8D0`: `"Too many menus precached. Max allowed menus is %i", 0x20` |
| `0x082A..0x0929` | `2090..2345` | 256 | `CS_MODELS` [推测命名] | `0x005C93E0` 与 `0x007D0F60` 对 `0x082B..0x0929` 调用 `0x00734CC0` 注册模型 |
| **`0x092A..0x0A29`** | **`2346..2601`** | **256** | **`CS_WEAPONS`** | **`0x005B7F30`** (`SaveRegisteredWeapons`, `"Max is %i.\n", 0x100`)、**`0x005CFE00`** |
| **`0x0A2A..0x0A31`** | **`2602..2609`** | **8** | **`CS_STATUS_ICONS`** [推测命名] | **`0x005867E0`**: `v3 < 8`, `"Status icon '%s' was not precached\n"` |
| **`0x0A32..0x0A40`** | **`2610..2624`** | **15** | **`CS_HEAD_ICONS`** [推测命名] | **`0x0056DD50`**: `v3 < 0xf`, `"Head icon '%s' was not precached\n"` |
| `0x0A41..` | `2625..` | — | 其余配置串区段 | `0x00449830` 等 24 处引用 `0x0A41` |
| `0x0A81` | `2689` | 1 串 | 预缓存武器位图 hex 串 | `0x00685F60` 写（256-bit）、`0x004DA880` 读（`< 0x100`） |
| `0x0A82..0x0AA1` | `2690..2721` | 32 | 连杀/载具或预设对象 | `0x00707DE0` 循环 `0xa82..0xaa1` 并 `*v7 = sub_4c0080(v1) & 0xff` |

### 3.2 扩容碰撞与客户端解析函数

1. **直接扩容必然发生区段碰撞 [实证]**：紧随 `CS_WEAPONS`（止于 `0x0A29`）之后即是 `0x0A2A`（`CS_STATUS_ICONS`，8 槽）与 `0x0A32`（`CS_HEAD_ICONS`，15 槽）。若只扩 `CS_WEAPONS` 到 512（`0x092A..0x0B29`）而不平移 `0x0A2A` 之后的所有配置串区段起点（及检查总 `MAX_CONFIGSTRINGS` 缓冲大小），索引 `256+` 的武器会直接覆写状态图标、头顶图标、`0x0A81` 武器位图、以及后续区段。
2. **客户端解析与相关硬编码函数 [实证]**：
   - **`0x005CFE00` (`CG_SetupWeaponConfigString`)**（由 `0x005D2E90` 在 `0x005D3613` 调用）：硬编码遍历 `v1 = 0 .. < 0x100`，读取 `CS (v1 + 0x92a)`，解析 `"idx name [variantCount]"`；其中存在 **`sub_a7301a(v2) & 0xff`**、循环步进 `v6 ^ (v6 + 1 ^ v6) & 0xff` 与结束条件 **`0x100 <= v1`**。
   - **`0x005C93E0`（客户端初始 configstring 批处理）**：按硬编码区间分别处理 `0x80a..0x82a`、`0xa2a..0xa32`、`0xa32..0xa41`、`0x82b..0x92a`（跳过了 `0x92a..0xa2a`，交由 `0x005CFE00` 处理）。
   - **`0x007D0F60`（configstring 热更新分发器）**：在 `0x007D0F9B` 显式判断 `if (0x92a <= v7 && v7 <= 0xa29) return;`，且在 `v7 == 0xa81` 时直接调用 `0x004DA880`；并在后续分支硬编码检查 `0xa2a..0xa31`、`0xa32..0xa40`、`0x82a..0x929`。
   - **`0x00685F60`（服务端写 `0x0A81`）与 `0x004DA880`（客户端读 `0x0A81`）**：服务端按 `0x021EA230..0x021EA630`（256 项）生成 256-bit hex 串，客户端循环 `v6 = 1..255`（`< 0x100`）调用 `CG_RegisterWeapon` (`0x0054E430`)。

---

## 4. 存档 / CAC 配装与 `statstable` 上限

### 4.1 CAC 职业存储的是 `statstable itemIndex`，而非 `weaponIndex` [实证]

1. **DDL 读写机制**：
   - `0x00889C90`、`0x0055F000`、`0x0068DE80` 打开并校验 `"cacLoadouts"` 与 `"mpClassSets"`；`0x00467230` 注册 CAC 菜单/脚本命令（`equipClass` `0x0094B070`、`equipDefaultItemToSlot` `0x0094B110` 等）。
   - `0x00796230`（读 `customClass` 槽位）与 `0x005B2A50`（写 `customClass` 槽位）分别调用 `0x0048C700` 与 `0x00461760` 按 DDL 定义的字段位宽（1..32 bits）读写数值。
2. **写入内容实证**：
   - 当调用 `equipClass`（`0x0094B070`）或向槽位写入武器时，`0x00949B40(controller, itemIndex)` 检查 `v5 <= 0xff && v5 != -1 && (bg_itemInfo[v5].flags & 4)` 后，读取 `bg_itemInfo[v5]` 的槽位类型（`+0x14`），随后经 `0x004B5230` -> `0x005B2A50` 把 **`itemIndex`** 直接写入 `customClass` DDL；若更换主/副武器，`0x004438E0` 清空 `primaryattachment1..3`、`primarycamo` 等关联槽位。
3. **`itemIndex` 与 `weaponIndex` 的解耦关系**：
   - `0x00406D50` 调用 `0x0094BB10` 加载 `mp/statstable.csv` 到 `bg_itemInfoTable`（`0x0323ED90`，每项 `0x8C` 字节），记录项编号（col 0）、名称/资源名哈希（col 3/4，写入 `+0x20`/`+0x24`）、槽位/组别等，**表内不存储 `weaponIndex`**。
   - 运行时仅通过字符串名称按需映射：例如 `0x005CFE00` 与 `0x009557D0` 用 `WeaponDef+0x40` (`parentWeaponName`) 调用 `0x006BB6B0` 在 `0x0323ED90` 查找并把 `itemIndex` 写入 `WeaponDef+0x3C`（供 `GetBaseWeaponItemIndex` `0x00854F50` -> `0x005A6A70` 查询）；将武器名转为 `weaponIndex` 则走 `BG_GetWeaponIndexForName` (`0x004C0080`) / `BG_FindWeaponIndexForName` (`0x00699500`)。

### 4.2 `itemIndex` 上限（256）与武器数的关系

- **`itemIndex` 硬上限为 `256`（`0..255`）**：`0x00406D50` 循环条件为 `while ((short)v3 < 0x100)`，总大小 `256 * 0x8C = 0x8C00` 字节；`0x0094BB10`、`0x00635A30` (`0x00635B3C`)、`0x00949B40`、`0x0094AB50`、`0x0094B7C0` 均显式限制 `itemIndex <= 0xFF`（`< 0x100`）。
- **与 `weaponIndex` 数量没有直接 1:1 绑定关系 [实证]**：
  - `mp/statstable.csv` 的 `itemIndex` 面向"可在 CAC 菜单/解锁系统选配的项目"（涵盖武器、连杀、Perk、装备等总计 ≤ 256 项），而运行时注册到 `bg_weaponVariantDefs[256]`（`0x0324CD88`）的每一种武器+配件组合/关联武器/脚本给予武器都会各占一个 `weaponIndex`（这也是武器数极易超过 256 的主因）。
  - 换言之：**只要新增武器不加入 CAC 自定义配装表（例如地图/GSC/人机专武或武器变体），就不受 `0x0323ED90` 256 上限制约**；只有当可进 CAC 菜单的物品总条目超过 256 时，才会同时受限于 `0x0323ED90` 与 `mp/stats.ddl` 位宽。

---

## 5. `.text` 工程量统计与"扩到 512"可行性评估

### 5.1 统计方法（[`scan_q5_patterns.py`](r2b/scan_q5_patterns.py)）

1. **全 `.text` 精确字节编码扫描**：在 `.text`（`7,681,024` B）扫描 x86-32 指令编码：`and eax, 0xff` (`25 FF 00 00 00`) 与 `and r/m32, 0xff` (`81 /4 ... FF 00 00 00`)、`movzx r32, r/m8` (`0F B6 ModRM`)、`cmp eax, 0x100` (`3D 00 01 00 00`) 与 `cmp r/m32, 0x100` (`81 /7 ... 00 01 00 00`)，并结合全 `.text` 常量 `0xFFFFFF00` / `0xFFFFFF01` 引用计数（`u32` 索引）。
2. **武器相关函数收敛扫描**：汇总 19 个核心武器 API（`0x5C35B0`、`0x5225F0`、`0x9502B0`、`0x4C0080`、`0x699500`、`0x4707B0`、`0x554D60`、`0x405F40`、`0x68DDE0`、`0x56B9B0`、`0x4A6D50`、`0x6D2B60`、`0x54E430`、`0x526860`、`0x955D60`、`0x5B7F30`、`0x5CFE00`、`0x4DA880`、`0x43CF60`）的直接调用者及 17 个武器全局表的引用函数（以 `CC CC` 界定函数边界，去重后共 **701 个函数**），统计这些函数内部上述模式命中数。
   - *说明*：部分紧邻小函数未以 `CC CC` 分隔时边界会略有并入（如 `0x005AD240` 实为浮点查找表而非武器循环），故 `movzx` 与小部分命中含非武器字节字段（如标志位/字符长度），本统计用于估算工程量级，未逐条人工甄别。

### 5.2 统计结果 [实证]

| 扫描范围 | `and reg/mem, 0xFF` | `movzx r32, r/m8` | `cmp reg/mem, 0x100` | `0xFFFFFF00` / `0xFFFFFF01` |
|---|---|---|---|---|
| **全 `.text` 原始命中** | **494** 处 | **11,905** 处 | **277** 处 | **331** / **68** 处 |
| **701 个武器相关函数内** | **114** 处（**77** 个函数） | **314** 处（**150** 个函数） | **7** 处（**7** 个函数） | — |

- **701 函数内 `cmp ..., 0x100` 的 7 处**：`0x004832A0`、`0x004DA880`、`0x004E3630`、`0x005AD240`（经 Kuna 核实为无关浮点表）、`0x005B7F10` (`0x005B7F30`)、`0x005CFE00`、`0x00839DF0`。
- **`and ..., 0xFF` 高频函数**：`0x006E0CA0` (5)、`0x00955B20` (4)、`0x00955E50` (4)、`0x0054E430` (3)、`0x00554D60` (3)、`0x00583040` (3)、`0x005B7F10` (3)、`0x006D2B40` (3)、`0x00839DF0` (3)、`0x009557D0` (3)、`0x009558E0` (3)。
- **外延调用规模**：仅 `BG_GetWeaponDef` (`0x005225F0`) 就有 650 处调用跨越 **500 个函数**、`BG_GetWeaponVariantDef` (`0x005C35B0`) 有 196 处调用跨越 **168 个函数**；任何将返回值低 8 位存为 `uint8_t`/`char` 或用 `0xFFFFFF00` 拼装 `Weapon` 的调用点均需排查。

### 5.3 "扩到 512"可行性分级与主要障碍

- **可行性分级**：**有风险（重度工程量，在无源码纯二进制 Patch 条件下处于"有风险 / 接近不可行"边界）**。
  - 若要求同时支持**网络同步（含离线房主+人机快照/usercmd）与客户端不崩溃**，只靠局部 Hook 少数几个函数（如仅改 `BG_SetupWeaponIndex` 与静态表）**不可行**，必须进行系统级二进制重编/大范围 Hook。
- **五大核心障碍**：
  1. **网络层 26-bit 与 8-bit 硬编码字段**：必须修改至少 20+ 张 netfield 表中的 `weapon`/`primaryWeapon`/`stowedWeapon`/`lastStandPrevWeapon`/`lastWeaponAltModeSwitch`（`26` → `27+` bits）和 `offHandWeapon`/`meleeWeapon`/`inventoryWeapon`/`cursorHintWeapon`（`8` → `9+` bits），以及 `usercmd_s` (`0x004832A0`) 3 个 `0x1a` 字段，破坏与原版客户端/Demo 的协议兼容。
  2. **32 位 `Weapon` 位域重排**：`weaponIdx` 从 8 位扩到 ≥9 位（如 `9` 位索引 + `3 × 6` 位配件 = `27` 位），必须同步修改所有拆包/打包/规范化函数（`0x405F40`、`0x68DDE0`、`0x56B9B0`、`0x9502B0`、`0x4A6D50`、`0x448E90`、`0x5C35B0`、`0x5225F0` 等）及所有使用 `0xFF`/`0xFFFFFF00`/`0xFFFFFF01`（跨 77~240 个函数）的索引读写点。
  3. **`CS_WEAPONS` 与 `0x0A81` 配置串撞车**：必须平移 `0x0A2A` (`CS_STATUS_ICONS`)、`0x0A32` (`CS_HEAD_ICONS`) 及后续全部配置串枚举起点，并改写 `0x005B7F30`、`0x005CFE00`、`0x005C93E0`、`0x007D0F60`、`0x00685F60`（扩 `0x0A81` 至 512-bit）、`0x004DA880` 等，还要检查 `MAX_CONFIGSTRINGS` 缓冲是否够用。
  4. **8+ 张 256 容量全局静态数组整体搬迁**：需重定位 `0x0324A158`、`0x0324A558`、`0x0324A958`、`0x0324CD88`、`0x0324D188`、`0x021EA230`、`0x0113F208`、`0x010A7E28` (`cg_weapons` 分配 `0x2400` → `0x4800`) 并替换全 `.text` 数十至上百处硬编码基址与清零长度。
  5. **隐藏的单字节截断与序列化点**：例如 `0x0043CF60`/`0x004D74C0`（`return *(unsigned char *)(v2 + 4)`）、`0x00707DE0`（`sub_4c0080(v1) & 0xff`）、`0x00839DF0`（存档序列化单字节长度与 `0xFF` 掩码循环）等，遗漏任意一处即会导致高索引武器在特定玩法（如回放/存档/连杀/双持/副手）静默回绕为 `idx % 256`。
