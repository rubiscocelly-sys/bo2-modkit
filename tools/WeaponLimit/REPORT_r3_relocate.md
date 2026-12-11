# Black Ops 2 (`t6mp.exe` r4047) 静态逆向第三轮报告：三张 `[256]` 去重表整体搬迁可行性评估

> **分析范围与约定**
> - 目标二进制：`games\t6mp.exe`（PE32，ImageBase `0x00400000`，`.text` `0x00401000..0x00B54400`，`.data` `0x00D42000..0x043A7C04`）。只读静态分析，未改 exe/dll、未部署、未运行游戏。
> - 前置文档：[`README.md`](README.md)、[`REPORT_r2a_register.md`](REPORT_r2a_register.md)、[`REPORT_r2b_bitwidth.md`](REPORT_r2b_bitwidth.md)。
> - 辅助脚本与中间产物（均位于 `tools/WeaponLimit/r3/`）：
>   - [`scan_raw_u32.py`](r3/scan_raw_u32.py) / `raw_u32_hits.json`
>   - [`decode_all_hits.py`](r3/decode_all_hits.py) / `decoded_hits.json`
>   - [`build_q1_q3_tables.py`](r3/build_q1_q3_tables.py)
>   - [`scan_wider_and_netfields.py`](r3/scan_wider_and_netfields.py) / [`dump_ps_netfields.py`](r3/dump_ps_netfields.py) / [`find_index_uses.py`](r3/find_index_uses.py) / [`check_q2_q3_details.py`](r3/check_q2_q3_details.py)
> - 命名标注约定：**[实证]** 为本次 Kuna 反编译/反汇编或 PE 字节扫描直接观测；**[推测]** 为基于逻辑上下文推断；无直接证据之处明确标注 **「未确认」**。

---

## 1. 完整引用清单（`0x0324A150..0x0324AD5B`）

### 1.1 扫描方法与覆盖度校验

1. **全文件 4 字节扫描**：对 `games\t6mp.exe` 全文件（`13,263,640` 字节）逐字节（未对齐步长 1）搜索小端 `uint32` ∈ `[0x0324A140, 0x0324AE50]`，共命中 **113** 处，全部位于 `.text` 段（`.rdata`/`.data`/其他段为 **0 命中**）。另扩扫 `[0x03249000, 0x0324B000]` 确认不存在以更小基址加正位移间接寻址这三张表或计数器的指令。
2. **指令解码与误报剔除**：使用 Kuna `disassemble` 对全部 113 处命中所处函数解码并核对文件偏移处的原字节：
   - `0x0074BB94`（文件偏移 `0x34AF94`，原始 4 字节为 `0x0324A7E8`）：真实指令为 `0x0074BB94: CALL 0x77e040`（机器码 `e8 a7 24 03 00`），系 `rel32` 位移字节与下条指令首字节 `0xE8` 巧合拼接，**已剔除**。
   - `0x00B512F8`（`MOVDQA xmmword ptr [0x324a140], XMM0`）：位于紧邻表前的 `0x0324A140..0x0324A14F` 区间（由 `0x00B512C0` 初始化），不在目标区间内。
3. **以表基址 ± 常量形式引用的核查**：**0 处**。三张表在全二进制中的所有引用均严格使用精确基址 `0x0324A158`、`0x0324A558`、`0x0324A958`（无 `0x0324A95C`、`0x0324AD54` 等元素偏移或尾指针常量）。

在 `0x0324A150..0x0324AD5B`（三张 `[256]` 表 + 三个计数器，含 `0x0324AD58`）范围内，全二进制共有 **43 条** 真实指令引用（表基址共 **27** 条，计数器共 **16** 条）：

### 1.2 `0x0324A150`（`clip` 表计数器，5 条）

| # | 指令 VA | 所在函数起始 VA | 反汇编原文 | 常量文件偏移 | 读/写 |
|---|---|---|---|---|---|
| 1 | `0x0048673E` | `0x00486710` | `MOV EDI,dword ptr [0x324a150]` | `0x085B40` | R |
| 2 | `0x004867C3` | `0x00486710` | `MOV dword ptr [0x324a150],EDI` | `0x085BC5` | W |
| 3 | `0x00525282` | `0x00525260` | `MOV ESI,dword ptr [0x324a150]` | `0x124684` | R |
| 4 | `0x005253BE` | `0x00525260` | `MOV dword ptr [0x324a150],ESI` | `0x1247C0` | W |
| 5 | `0x006BF9A9` | `0x006BF980` | `MOV dword ptr [0x324a150],ECX` | `0x2BEDAB` | W |

### 1.3 `0x0324A154`（`ammo` 表计数器，7 条）

| # | 指令 VA | 所在函数起始 VA | 反汇编原文 | 常量文件偏移 | 读/写 |
|---|---|---|---|---|---|
| 1 | `0x00488834` | `0x00488820` | `MOV EDI,dword ptr [0x324a154]` | `0x087C36` | R |
| 2 | `0x004888EE` | `0x00488820` | `MOV dword ptr [0x324a154],EDI` | `0x087CF0` | W |
| 3 | `0x005E8D32` | `0x005E8D20` | `MOV EBX,dword ptr [0x324a154]` | `0x1E8134` | R |
| 4 | `0x005E8DE8` | `0x005E8D20` | `MOV EDX,dword ptr [0x324a154]` | `0x1E81EA` | R |
| 5 | `0x005E8E11` | `0x005E8D20` | `MOV EDX,dword ptr [0x324a154]` | `0x1E8213` | R |
| 6 | `0x005E8E25` | `0x005E8D20` | `MOV dword ptr [0x324a154],EDX` | `0x1E8227` | W |
| 7 | `0x006BF992` | `0x006BF980` | `MOV dword ptr [0x324a154],ECX` | `0x2BED94` | W |

### 1.4 `0x0324A158`（`sharedAmmoCap` 去重表 `[256]`，`WeaponDef*`，9 条）

| # | 指令 VA | 所在函数起始 VA | 反汇编原文 | 常量文件偏移 | 读/写 |
|---|---|---|---|---|---|
| 1 | `0x004CD41E` | `0x004CD3F0` | `MOV EDX,dword ptr [EAX*0x4 + 0x324a158]` | `0x0CC821` | R |
| 2 | `0x004CD4EF` | `0x004CD3F0` | `MOV ECX,dword ptr [EAX*0x4 + 0x324a158]` | `0x0CC8F2` | R |
| 3 | `0x005C2535` | `0x005C2470` | `MOV EAX,dword ptr [EAX*0x4 + 0x324a158]` | `0x1C1938` | R |
| 4 | `0x00624D58` | `0x00624D20` | `MOV EDX,dword ptr [ESI*0x4 + 0x324a158]` | `0x22415B` | R |
| 5 | `0x00624D82` | `0x00624D20` | `MOV dword ptr [ESI*0x4 + 0x324a158],EDI` | `0x224185` | W |
| 6 | `0x00624D9E` | `0x00624D20` | `MOV ECX,dword ptr [ESI*0x4 + 0x324a158]` | `0x2241A1` | R |
| 7 | `0x00624DD9` | `0x00624D20` | `MOV EDX,dword ptr [ESI*0x4 + 0x324a158]` | `0x2241DC` | R |
| 8 | `0x00624E02` | `0x00624D20` | `MOV ECX,dword ptr [ESI*0x4 + 0x324a158]` | `0x224205` | R |
| 9 | `0x006BF998` | `0x006BF980` | `MOV dword ptr [0x324a158],EDX` | `0x2BED9A` | W |

### 1.5 `0x0324A558`（`ammo` 去重表 `[256]`，`WeaponVariantDef*`，8 条）

| # | 指令 VA | 所在函数起始 VA | 反汇编原文 | 常量文件偏移 | 读/写 |
|---|---|---|---|---|---|
| 1 | `0x00488870` | `0x00488820` | `MOV EDX,dword ptr [ESI*0x4 + 0x324a558]` | `0x087C73` | R |
| 2 | `0x004888C4` | `0x00488820` | `CMP dword ptr [EAX*0x4 + 0x324a558],ECX` | `0x087CC7` | R |
| 3 | `0x004888CD` | `0x00488820` | `MOV dword ptr [EDI*0x4 + 0x324a558],ECX` | `0x087CD0` | W |
| 4 | `0x005E8D50` | `0x005E8D20` | `MOV EDX,dword ptr [ESI*0x4 + 0x324a558]` | `0x1E8153` | R |
| 5 | `0x005E8D9C` | `0x005E8D20` | `CMP dword ptr [EAX*0x4 + 0x324a558],EBP` | `0x1E819F` | R |
| 6 | `0x005E8DF2` | `0x005E8D20` | `CMP dword ptr [ECX*0x4 + 0x324a558],EAX` | `0x1E81F5` | R |
| 7 | `0x005E8E17` | `0x005E8D20` | `MOV dword ptr [EDX*0x4 + 0x324a558],EBP` | `0x1E821A` | W |
| 8 | `0x006BF98A` | `0x006BF980` | `MOV [0x324a558],EAX` | `0x2BED8B` | W |

### 1.6 `0x0324A958`（`clip` 去重表 `[256]`，`WeaponVariantDef*`，10 条）

| # | 指令 VA | 所在函数起始 VA | 反汇编原文 | 常量文件偏移 | 读/写 |
|---|---|---|---|---|---|
| 1 | `0x00486760` | `0x00486710` | `MOV EAX,dword ptr [ESI*0x4 + 0x324a958]` | `0x085B63` | R |
| 2 | `0x004867AC` | `0x00486710` | `CMP dword ptr [EAX*0x4 + 0x324a958],EBP` | `0x085BAF` | R |
| 3 | `0x004867B5` | `0x00486710` | `MOV dword ptr [EDI*0x4 + 0x324a958],EBP` | `0x085BB8` | W |
| 4 | `0x005252D7` | `0x00525260` | `CMP dword ptr [EDX*0x4 + 0x324a958],ECX` | `0x1246DA` | R |
| 5 | `0x005252E0` | `0x00525260` | `MOV dword ptr [ESI*0x4 + 0x324a958],ECX` | `0x1246E3` | W |
| 6 | `0x00525337` | `0x00525260` | `CMP dword ptr [EDX*0x4 + 0x324a958],ECX` | `0x12473A` | R |
| 7 | `0x00525340` | `0x00525260` | `MOV dword ptr [ESI*0x4 + 0x324a958],ECX` | `0x124743` | W |
| 8 | `0x00525397` | `0x00525260` | `CMP dword ptr [EDX*0x4 + 0x324a958],ECX` | `0x12479A` | R |
| 9 | `0x005253A0` | `0x00525260` | `MOV dword ptr [ESI*0x4 + 0x324a958],ECX` | `0x1247A3` | W |
| 10 | `0x006BF9A4` | `0x006BF980` | `MOV [0x324a958],EAX` | `0x2BEDA5` | W |

### 1.7 `0x0324AD58`（`sharedAmmoCap` 表计数器，4 条）

| # | 指令 VA | 所在函数起始 VA | 反汇编原文 | 常量文件偏移 | 读/写 |
|---|---|---|---|---|---|
| 1 | `0x00624D4A` | `0x00624D20` | `CMP dword ptr [0x324ad58],ESI` | `0x22414C` | R |
| 2 | `0x00624D74` | `0x00624D20` | `CMP ESI,dword ptr [0x324ad58]` | `0x224176` | R |
| 3 | `0x00624D7C` | `0x00624D20` | `INC dword ptr [0x324ad58]` | `0x22417E` | R+W |
| 4 | `0x006BF99E` | `0x006BF980` | `MOV dword ptr [0x324ad58],ECX` | `0x2BEDA0` | W |

*(注：Plutonium `bin4047\plutonium-bootstrapper-win32.exe` 是否引用上述地址未在本轮重复扫描；按 `REPORT.md` 记录其仅缓存了 `0x0324D990` 与 `0x0324CD88`。)*

---

## 2. 序号的去向与 `playerState_t` 弹匣/弹药数组核实

### 2.1 三类序号的存储字段与位宽 **[实证]**

| 序号 | 写入位置 | 结构体字段偏移与类型 | 读取位置（除写入函数自身外） | 是否存在 byte/short 截断 |
|---|---|---|---|---|
| **`clipIndex`**（`0x0324A958` 下标） | - `0x00486710`: `((unsigned int *)a2)[0x83]`<br>- `0x00525260`: `*(int *)(au + 0x158)` | - **`WeaponVariantDef + 0x20C`**（`int32`，4 字节有符号整数；`unlimitedAmmo != 0` 写 `-1`）<br>- **`AttachmentUnique + 0x158`**（`int32`，4 字节有符号整数） | **全二进制没有任何运行时读取点！** `0x0324A958`、`WVD+0x20C` 和 `AU+0x158` 仅在 `0x00486710` 与 `0x00525260` 自身内部读写；对全 `.text` 608 个武器函数扫描 `0x20C` / `0x158` 后逐一反编译核查，其余命中均属 `WeaponDef` 音效指针、`playerState_t + 0x20C` 视角高度或 `gentity_t + 0x158` 等其他结构。 | **无**（全程 `int32`）。 |
| **`ammoIndex`**（`0x0324A558` 下标） | - `0x005E8D20`: `((unsigned int *)a2)[0x81]`<br>- `0x00488820`: `*(unsigned int *)(au + 0x154)` | - **`WeaponVariantDef + 0x204`**（`int32`，4 字节有符号整数）<br>- **`AttachmentUnique + 0x154`**（`int32`，4 字节有符号整数） | **`0x0324A558` 在写入函数外无任何读取点；`WVD+0x204` 仅在 `0x005E8D20` 内被双持主武器复用时读取（`*(int *)(v6 + 0x204)`）。** 全 `.text` 其余武器函数内 `0x204` / `0x154` 经逐一反编译核实均为 `playerState_t+0x204` / `gentity_t+0x154` (`client`) 等无关字段。 | **无**（全程 `int32`）。 |
| **`sharedAmmoCapIndex`**（`0x0324A158` 下标） | - `0x00624D20`: `((unsigned int *)a1)[0xF6]` | - **`WeaponDef + 0x3D8`**（`int32`，4 字节有符号整数；空 `sharedAmmoCapName` 写 `-1`） | - `0x004CD3F0` (`0x004CD41E`, `0x004CD4EF`)：读 `*(int *)(v + 0x3D8)`，若 `>= 0` 则取 `*(int *)(*(int *)(idx * 4 + 0x324A158) + 0x3DC)`<br>- `0x005C2470` (`0x005C2535`)：同上<br>- `0x00562BA0`、`0x0067AE70`、`0x00830390`、`0x00830550`：以 32 位有符号 `int` 比较 `*(int *)(wd + 0x3D8) >= 0` 或相等比较。 | **无**（全程 `int32`）。 |

### 2.2 重大发现：`playerState_t` 的弹匣/备弹数组**不按 `clipIndex` / `ammoIndex` 下标** **[实证]**

与早代 CoD（CoD4/MW2/BO1 在 `playerState_t` 里存 `ammo[128]` / `ammoclip[128]` 并用 `ammoIndex` / `clipIndex` 下标）不同，**BO2（`t6mp.exe`）已经彻底改成了按「持枪槽位 `[15]`」存储**。反编译 `0x004D00E0`（`MSG_WriteDeltaPlayerstate`）、`0x00618F40`（`MSG_ReadDeltaPlayerstate`）、`0x0041E0B0`（换弹）、`0x00471050` / `0x00482320`（读写备弹）、`0x006B9180` / `0x006D88A0`（读写弹匣）、`0x00506630`（`BG_AmmoForWeapon` [推测命名]）和 `0x0061C2D0`（`BG_ClipForWeapon` [推测命名]）证实如下布局：

```text
playerState_t（总大小 0x2A08 字节，见 0x004D00E0 / 0x00618F40）:
  +0x248 .. +0x3EB : heldWeapons[15]   (共 15 槽 × 0x1C = 0x1A4 字节)
                     每槽 +0x00 为 32 位打包 Weapon 值（bits[7:0] = weaponIdx）
  +0x3EC .. +0x427 : ammo[15]          (共 15 × uint32 = 0x3C 字节，即 a0[0xFB..0x109])
                     按 heldWeapons 槽位 i ∈ [0..14] 下标，存放备弹数
  +0x428 .. +0x463 : ammoclip[15]      (共 15 × uint32 = 0x3C 字节，即 a0[0x10A..0x118])
                     按 heldWeapons 槽位 i ∈ [0..14] 下标，存放弹匣余弹数
```

- **下标映射过程**：每次读写弹匣/备弹时，代码先调用 `BG_ClipForWeapon` (`0x0061C2D0`) 或 `BG_AmmoForWeapon` (`0x00506630`)，返回值是一个 **32 位 `Weapon` 值**（而不是 `clipIndex` / `ammoIndex`），然后在 `ps + 0x248` 的 `15` 个 `heldWeapons` 槽位中线性比较 `*v == targetWeapon` 找到槽位号 `v ∈ [0..14]`，再读写 `ps + 0x3EC + v*4` (`ammo`) 或 `ps + 0x428 + v*4` (`ammoclip`)。
- 这说明 `0x0324A558`（`ammo`）与 `0x0324A958`（`clip`）两张表及其写入的 `+0x204`/`+0x20C`/`+0x154`/`+0x158` 索引字段在 BO2 中是**历史遗留的纯注册期去重表**——`BG_SetupWeaponIndex` (`0x00955D60`) 在注册武器时照旧调用 `0x006E0CA0` 填充它们，但运行时弹药与弹匣逻辑**从未读取过它们**。

### 2.3 是否进入网络字段、存档/统计、configstring、demo **[实证]**

| 通道 | 是否携带 `clipIndex` / `ammoIndex` / `sharedAmmoCapIndex` | 实证依据 |
|---|---|---|
| **网络字段 (`netfields` & `MSG_WriteDeltaPlayerstate`)** | **否** | 1. 扫描 `.rdata` 全部 `netField_t` 表（包括 `playerState_t` 221 项 `0x00D567E8`），**没有任何** `clipIndex`/`ammoIndex`/`sharedAmmoCapIndex` 或按其下标的 `ammo`/`clip` 字段（`0x0248..0x0463` 正是 `netField_t` 表从 `0x0230` 跳到 `0x0464` 的空档）。<br>2. `MSG_WriteDeltaPlayerstate` (`0x004D00E0`) 与 `MSG_ReadDeltaPlayerstate` (`0x00618F40`) 在表后手写同步：`heldWeapons[15]`（26-bit `Weapon`）+ `ammo[15]`（**4-bit 槽号 `0..14`** + 10-bit 弹数 `0..1023`）+ `ammoclip[15]`（**4-bit 槽号 `0..14`** + 10-bit 弹数 `0..1023`）。 |
| **Demo** | **否** | Demo 录制/回放的快照玩家状态复用 `MSG_WriteDeltaPlayerstate` / `MSG_ReadDeltaPlayerstate` 编码格式（4-bit 槽号 `0..14`），不编码 `clipIndex` / `ammoIndex` / `sharedAmmoCapIndex`。 |
| **Configstring** | **否** | `SaveRegisteredWeapons` (`0x005B7F30`) 与 `CG_SetupWeaponConfigString` (`0x005CFE00`) 仅传输 `weaponIdx` 与武器名称（`0x092A..0x0A29`）；客户端加载武器后自行调用 `0x00955D60 -> 0x006E0CA0` 在本地重建三张表。 |
| **存档 / 统计 (`CAC` / `Savegame`)** | **否**（`stats`/配装不存）；Savegame 另作说明 | - CAC/配装统计存储的是 `statstable` 的 `itemIndex`（见 `REPORT_r2b_bitwidth.md` §4）。<br>- 读档恢复函数 `0x00839EF0` 按武器名调用 `0x00699500 -> 0x00955D60 -> 0x006E0CA0` 本地重建武器表与三张子表；至于单人/联机存档是否将整块 `playerState_t` 原始结构体（含 `heldWeapons[15]`/`ammo[15]`/`ammoclip[15]`）落盘，本轮未单独反编译 `G_WriteSaveGame` 全部字段，但其即便落盘也是 `[15]` 持枪槽位而非 `clipIndex`/`ammoIndex`。 |

---

## 3. `0x0324AD58..0x0324AE00` 逐 DWORD 映射与名片/徽章问题排查

### 3.1 `0x0324AD58..0x0324AE00` 内存布局清单 **[实证]**

| 地址范围 | 相对 `A958` 下标 | 大小 | 读写函数 | 真实对应变量与字符串证据 |
|---|---|---|---|---|
| `0x0324AD58` | `A958[256]` | 4 B | - 写：`0x006BF980` (初始化为 `1`)<br>- 读/写：`0x00624D20` (查表上限与 `INC`) | **`cnt_A158`** [推测命名]：`0x0324A158` (`sharedAmmoCap`) 表计数器。被踩成指针大数后，若后续再有带 `sharedAmmoCapName` 且未命中前几项的武器注册，`0x00624D20` 会顺延越界扫描 `0x0324A158` 直到空指针崩溃。 |
| `0x0324AD5C` | `A958[257]` | 4 B | **全二进制 0 引用** | **4 字节未引用对齐填充**（使紧随其后的 `0x0324AD60` 对齐到 16 字节，配合 `0x00955601` 的 `MOVQ` 清零）。 |
| `0x0324AD60` | `A958[258]` | 4 B | - 写：`0x00955520` (`MOVQ` 清零后逐组写入)<br>- 读：`0x00693F20` (`GetNumWeaponOptions`)、`0x006108B0` (`GetWeaponOptionGroupIndex`)，以及 9 个校验函数（`0x0042F1B0`、`0x0045E0B0`、`0x00508730`、`0x00514C60`、`0x005A8F40`、`0x005D0900`、`0x005FDB20`、`0x00603AB0`、`0x00647400`）求和。 | **`g_weaponOptionGroupCounts[0]` = `"camo"` 组数量**（组名表 `0x0104B978[0]` 字符串证据 `"camo"`）。 |
| `0x0324AD64` | `A958[259]` | 4 B | 同上（`0x00955520` via `MOVQ` 清零 + `MOV [ESI*4+0x324ad60]`; 9 个校验函数以 `MOV EAX, [0x324ad64]` 起手求和；`0x00693F20` / `0x006108B0` 经 `[eax*4+0x324ad60]` 索引） | **`g_weaponOptionGroupCounts[1]` = `"tag"` 组数量**（`0x0104B978[1]` 字符串证据 `"tag"`）。 |
| `0x0324AD68` | `A958[260]` | 4 B | 同上 | **`g_weaponOptionGroupCounts[2]` = `"emblem"` 组数量**（`0x0104B978[2]` 字符串证据 `"emblem"`，即武器上的徽章选项计数）。 |
| `0x0324AD6C` | `A958[261]` | 4 B | 同上 | **`g_weaponOptionGroupCounts[3]` = `"reticle"` 组数量**（`0x0104B978[3]` 字符串证据 `"reticle"`）。 |
| `0x0324AD70` | `A958[262]` | 4 B | 同上 | **`g_weaponOptionGroupCounts[4]` = `"lens"` 组数量**（`0x0104B978[4]` 字符串证据 `"lens"`）。 |
| `0x0324AD74` | `A958[263]` | 4 B | 同上 | **`g_weaponOptionGroupCounts[5]` = `"reticle_color"` 组数量**（`0x0104B978[5]` 字符串证据 `"reticle_color"`）。 |
| `0x0324AD78..0x0324ADEC` | `A958[264..293]` | `0x78` B (30 × 4B) | - 写：`0x00625CE0` (`0x00625D4E`) 从 `0x0104B8E0` 计算 djb2 小写哈希<br>- 读：`0x006100E0`、`0x00681F00`、`0x009553C0` | **`g_attachmentHashes[30]`** [推测命名]：30 个配件槽名（`'none'`, `'acog'`, `'dualclip'`, ..., `'vzoom'`，字符串表 `0x0104B8E0`）的哈希表。 |
| `0x0324ADF0..0x0324ADFC` *(延续至 `0x0324B74F`)* | `A958[294..297]` *(延续至 `893`)* | `0x960` B (6×100×4B) | - 写：`0x00955520` (`0x009555EE` `memset` 清零、`0x00955643` 写入)<br>- 读：`0x006108B0` (`GetWeaponOptionGroupIndex` 调用) | **`g_weaponOptionGroupTable[6][100]`** [推测命名]：`(group, subIndex) -> g_weaponOptions` 下标映射表（`0x0324ADF0..ADFC` 为 `camo` 组前 4 项）。 |

### 3.2 关于「名片显示 hexed、徽章不显示」与 `0x0324AD58..0x0324AD6C` 的对应关系

1. **已实证的重叠关系**：当实测 `0x0324A150` 达到 `261~262` 时，越界写（下标 `256..260/261`）精准落入 `0x0324AD58..0x0324AD68/0x0324AD6C`，覆盖的正是：
   - `0x0324AD58`：`cnt_A158`
   - `0x0324AD5C`：未引用填充
   - `0x0324AD60`：`camo` 选项计数
   - `0x0324AD64`：`tag` 选项计数
   - `0x0324AD68`：**武器选项 `"emblem"` 计数**
   - `0x0324AD6C`（`262` 时）：`reticle` 选项计数
2. **为什么「迷彩和准星正常」**：
   - 迷彩/准星显示图片调用的是 `GetWeaponOptionImage` (`0x008BB9D0 -> 0x00514C60`)，其合法性检查是**有符号比较** `a0 < *(int*)AD60 + AD64 + AD68 + AD6C + AD70 + AD74`。只要这 4 个被写成指针值的 DWORD 与未踩的 `AD70`/`AD74` 之和**恰好溢出回正整数区间**（`0 < sum <= 0x7FFFFFFF`），`0x00514C60` 仍能通过检查并正确返回 `g_weaponOptions[a0].image`（而若总和落入负数区间 `>= 0x80000000`，才会变成全局迷彩失效 / `nil`）。
   - 同时，`0x00625CE0 -> 0x00955520` 仅在启动初始化时（`0x00467230`）执行一次，不会在局内被武器注册重刷。
3. **关于玩家名片（Calling Card / `hexed`）与玩家徽章（Emblem）的真实归属 —— 「未确认」**：
   - 经反编译确认，玩家名片背景与玩家徽章列表（`mp/emblemsOrBackings.csv`，`sub_4a5e50`、`sub_972a80`、`sub_6ae180`）存储在全局指针 **`dat_322c298` (`0x0322C298`)** 所指结构体中，个人/战绩徽章文件（`ddl_mp/player.ddl`、`bg_emblems.cpp`）亦不在 `0x0324AD58..0x0324AE00` 区间内；`0x0324AD68` 的 `"emblem"` 仅是**武器外观选项 `"emblem"` 分组**（对应武器上贴的徽章）。
   - 因此：**`0x0324AD68` 被踩能直接解释武器 `"emblem"` 选项计数异常（如 `GetNumWeaponOptions(2)` / `GetWeaponOptionGroupIndex(..., 2)` 读取到指针大数）**；但「玩家名片显示为 hexed」及「玩家徽章（若指玩家名片旁的个人徽章而非武器徽章）不显示」是由哪一处代码读取 `0x0324AD58..0x0324AD6C`（或被 `cnt_A158` 破坏后的二次越界、抑或其它并发问题）引起的，在本轮静态分析中 **未确认**。

---

## 4. 可行性结论与改造评估

### 4.1 总体结论：**完全可行，无 8 位或固定长度硬卡点**

1. **三张表均可整体搬迁并扩容**（例如搬到 DLL `VirtualAlloc` 的 `[1024]` 或 `[2048]` 数组）：
   - `0x0324A158`（`sharedAmmoCap`）：全局只有 `WeaponDef+0x3D8` (`int32`) 与 `0x0324A158` 自身，无任何 `byte`/`short`/netfield/configstring/demo/playerState 限制。
   - `0x0324A558`（`ammo`）与 `0x0324A958`（`clip`）：不但字段全是 `int32`、无任何 `playerState` / netfield / configstring / demo 瓶颈（`playerState_t` 的 `ammo[15]`/`ammoclip[15]` 实际按持枪槽位 `0..14` 下标），而且这两张表在注册后**从未在运行时被读取**。搬迁它们唯一且决定性的收益是**彻底消除越界踩踏 `0x0324AD58`、`0x0324AD60..0x0324AD74` 乃至 `0x0324ADF0` / `0x0324BDE0` 的风险**。
   - 不存在"只能部分搬"的问题——三张表性质一致，建议**三张表一起搬**（否则仅搬 `clip` 而不搬 `ammo`，一旦 `ammo` 超过 256 依然会顺次踩进 `clip` 甚至旧区域）。
2. **明确边界**：搬迁这 3 张表只能解决 **`clip` / `ammo` / `sharedcap` 先于武器序号爆 256** 的问题（例如当前 `weapons = 222/256` 但 `clip = 262/256`）。它**不会**解除武器主序号 `weaponIdx` 自身的 256 上限（`0x0324CD88[256]`、8-bit 位域、`CS_WEAPONS` 256 槽）。

### 4.2 工程量与补丁清单要点

1. **最小必需立即数/位移重定位点：27 处**（仅搬 3 张表基址，将 3 个计数器留在原地址 `.data` 以保持 `weaplimit` 监视器等外部只读地址兼容）：
   - `0x0324A158`：**9** 处（`0x0CC821`、`0x0CC8F2`、`0x1C1938`、`0x22415B`、`0x224185`、`0x2241A1`、`0x2241DC`、`0x224205`、`0x2BED9A`）
   - `0x0324A558`：**8** 处（`0x087C73`、`0x087CC7`、`0x087CD0`、`0x1E8153`、`0x1E819F`、`0x1E81F5`、`0x1E821A`、`0x2BED8B`）
   - `0x0324A958`：**10** 处（`0x085B63`、`0x085BAF`、`0x085BB8`、`0x1246DA`、`0x1246E3`、`0x12473A`、`0x124743`、`0x12479A`、`0x1247A3`、`0x2BEDA5`）
   *(若连同 3 个计数器 `0x0324A150` ×5、`0x0324A154` ×7、`0x0324AD58` ×4 一并搬迁，总计 **43** 处。)*
2. **强烈建议配套增加的容量上限守卫（5 个写入函数）**：
   - 原版 `0x00486710`、`0x00525260`、`0x005E8D20`、`0x00488820`、`0x00624D20` 均**没有**容量检查。搬到 `[N]`（如 `N = 1024` 或 `2048`）后，应对这 5 个写入函数加 Hook/跳板守卫，当计数器 `>= N` 时拦截写入或 `Com_Error` 报错（避免再次默默写穿新缓冲区）。
   - 特别提示：`0x00525260` 不对 `clipName` 去重且按 `(WeaponVariantDef*, AU*)` 重复占格，即使把武器控制在 256 把内，如果每把枪挂多个带改弹匣配件的变体，`0x0324A150` 仍可能突破 1024，建议新数组容量给足（如 `2048` 或 `4096`，每张表仅 `8~16 KB`）并配合上限守卫。
3. **加载时机校验**：与 `PoolExpand` 相同，DLL 应在 `0x006BF980` / 首次 `0x00699500` 注册之前完成 `VirtualAlloc` + 27 处校验与覆写（可检查 `0x0324A150 == 0` 且 `0x0324A958[0] == 0` 确保表尚未初始化）。

---

## 5. 未确认项汇总

1. 玩家名片显示为 `hexed` 与个人徽章不显示的确切触发链路（`0x0324AD68` 在 `t6mp.exe` 中已实证为武器选项 `"emblem"` 计数，而非 `dat_322c298` 的玩家名片/背景表；两者间是否存在间接联动未确认）。
2. `G_WriteSaveGame` 是否原样序列化 `playerState_t` 字节块及单人模式存档兼容性未展开核查（但即便序列化也是 `heldWeapons[15]`/`ammo[15]`/`ammoclip[15]`，与 `clipIndex`/`ammoIndex` 无关）。
3. `bin4047\plutonium-bootstrapper-win32.exe` 在本轮未重新扫描这 3 张表及计数器的引用（沿用 `REPORT.md` 既有结论）。
