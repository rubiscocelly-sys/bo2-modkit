# 补丁清单（阶段 1 结果）

工具：`python -I` + `pefile` + `capstone`，全部只读分析 `games\t6mp.exe`（13,263,640 字节，映像基址 0x400000）。
脚本：`re_lib.py`（PE/反汇编封装）、`s1_tables.py`、`s1_pools.py`、`s1_disasm.py`、`s1_imm.py`（全 .text 线性扫描，`skipdata` 模式）、`s1_callers.py`、`s1_ipak.py`、`s1_boot*.py`。

约定：表中「原字节」是 exe 文件里的真实字节；`<imm32>` 表示**运行时**由插件按 `poolexpand.ini` 算出来的值。

---

## 1. 池表（已核实，与任务书给的值一致）

| 表 | VA | 内容 |
|---|---|---|
| 池大小表 | `0xD4AFD0` | 每项 4 字节，按资源类型号索引 |
| 初始化函数表 | `0xD4B0C0` | `initFn(pool, size)` |
| 分配函数表 | `0xD4B1B0` | `alloc(pool)`：从空闲链表头弹出一个条目 |
| 释放函数表 | `0xD4B2A0` | `free(pool, entry)`：把条目推回链表 |
| 池指针表 | `0xD4B390` | 池基址 |
| 类型名表 | `0xD4A8F0` | `"image"`、`"material"` …（报错信息用） |

实测值（`0xD4AFD0` 直接读）：

```
[4] 5200   0x0135A5A0  init 0x007FEB30   xanim
[5] 1400   0x013DE628  init 0x007FEB60   xmodel
[6] 4992   0x0164B9F0  init 0x007FEBB0   material
[7] 2048   0x017AE490  init 0x007FEBE0   techniqueset
[8] 5376   0x0150E9E0  init 0x007FEC30   image
```

**池内部布局**（由 `initFn` 反汇编直接读出）：`pool[0]` = 空闲链表头；第 i 个条目在 `pool + off + i*stride`：

| 类型 | off | stride | 依据 |
|---|---|---|---|
| image | 4 | 0x50 | `0x7FEC3D: lea eax,[esi+4]`、`0x7FEC49: lea ecx,[eax+0x50]` |
| material | 8 | 0x70 | `0x7FEBB6: lea eax,[edi+8]`、`0x7FEBC9: lea ecx,[eax+0x70]` |
| xanim | 4 | 0x68 | `0x7FEB3D` / `0x7FEB49` |
| xmodel | 4 | 0xF8 | `0x7FEB6D` / `0x7FEB81` |
| techset | 4 | 0x98 | `0x7FEC01` |

初始化循环（`0x7FD3D0`，仅被 `0x4174CA` 调用一次）：

```
0x7FD441  5F                   pop edi
0x7FD442  8B 86 90 B3 D4 00    mov eax, dword ptr [esi + 0xd4b390]   ; 池指针
0x7FD448  85 C0                test eax, eax
0x7FD44A  74 13                je 0x7fd45f
0x7FD44C  8B 8E D0 AF D4 00    mov ecx, dword ptr [esi + 0xd4afd0]   ; 池大小
0x7FD452  8B 96 C0 B0 D4 00    mov edx, dword ptr [esi + 0xd4b0c0]   ; initFn
0x7FD458  51                   push ecx
0x7FD459  50                   push eax
0x7FD45A  FF D2                call edx
0x7FD45C  83 C4 08             add esp, 8
0x7FD45F  83 C6 04             add esi, 4
0x7FD462  81 FE F0 00 00 00    cmp esi, 0xf0                          ; 60 个类型
0x7FD468  7C D8                jl 0x7fd442
```

→ **结论**：只要改「大小表 + 指针表」，再自己调用一次 `initFn(新池, 新大小)`，池的建立方式与原版完全一致。

池满报错路径（`0x7FD360`，`DB_AddXAssetToPool`）：

```
0x7FD365  8B 0C 85 90 B3 D4 00 mov ecx, dword ptr [eax*4 + 0xd4b390]   ; 池指针
0x7FD36C  8B 14 85 B0 B1 D4 00 mov edx, dword ptr [eax*4 + 0xd4b1b0]   ; allocFn
0x7FD375  FF D2                call edx
0x7FD37C  85 F6                test esi, esi
0x7FD37E  75 45                jne 0x7fd3c5
0x7FD3A4  8B 0C 85 F0 A8 D4 00 mov ecx, dword ptr [eax*4 + 0xd4a8f0]   ; 类型名
0x7FD3AB  8B 14 85 D0 AF D4 00 mov edx, dword ptr [eax*4 + 0xd4afd0]   ; 池大小
0x7FD3B4  68 C0 8B C3 00       push 0xc38bc0                        ; "Exceeded limit of %d '%s' assets.\n"
0x7FD3BB  E8 70 28 D9 FF       call 0x58fc30                        ; Com_Error(1, fmt, size, name)
```

→ 池空时走 `Com_Error`（**不是崩溃**），并把大小表里的数字打出来。池一扩容，这条信息也会显示新数字。

---

## 2. 12 处 `0x1500` 的判定（任务书要求逐处说明）

`0x1500` = 5376。用 capstone 全 `.text` 线性扫描（`s1_imm.py`，含 `skipdata`）后，**整个 .text 里立即数等于 5376 的只有 1 处**：`0x5F2390`。

| 地址 | 真实指令 | 与 image 池有关？ | 要改？ |
|---|---|---|---|
| `0x5A6EF8` | `C7 87 E4 66 00 00 15 00 00 00` = `mov dword [edi+0x66E4], 0x15` | 否（结构体字段=21） | 不改 |
| `0x5F2391` | `B8 00 15 00 00 C3` = `mov eax, 0x1500; ret` | **是**：返回 image 池容量 | **改**（P3） |
| `0x70A44C` | `E8 00 15 00 00` = `call 0x70B950` 的 rel32 操作数 | 否（恰好等于 0x1500 的调用位移） | 不改 |
| `0x76F0EF` | `F3 0F 11 83 00 15 00 00` = `movss [ebx+0x1500], xmm0` | 否（矩阵/向量结构偏移） | 不改 |
| `0x76F243` | 落在 `D9 9E 00 15 00 00` = `fstp dword [esi+0x1500]` 的操作数里 | 否 | 不改 |
| `0x7DE2BB` | `C7 83 B4 00 00 00 15 00 00 00` = `mov dword [ebx+0xB4], 0x15` | 否（=21） | 不改 |
| `0x8A174A` | `89 BC CE 00 15 00 00` = `mov [esi+ecx*8+0x1500], edi` | 否（结构体偏移） | 不改 |
| `0x9533AE` | 落在 `mov dword [esi+0x1D0], 0x15` 的操作数里 | 否 | 不改 |
| `0x9533C6` | `C7 86 D4 01 00 00 15 00 00 00` = `mov dword [esi+0x1D4], 0x15` | 否 | 不改 |
| `0x9A794D` | `89 86 00 15 00 00` = `mov [esi+0x1500], eax` | 否（结构体偏移） | 不改 |
| `0x9AF5E6` | 落在 `2B 8C 24 00 15 00 00` = `sub ecx,[esp+0x1500]` 里 | 否（栈偏移） | 不改 |
| `0xAF08C3` | 落在 `mov dword [edi+0x128], 0x15` 的操作数里 | 否 | 不改 |

**关键**：这 12 处里有 6 处只是「字节序列恰好是 00 15 00 00」，把指令边界对齐后根本不是立即数 5376。任务书给的地址是按字节搜出来的候选，不是判定结果。

---

## 3. 补丁清单

### P0 — 池大小表（数据，2 处）

| 地址 | 原字节 | 新字节 | 作用 |
|---|---|---|---|
| `0xD4AFF0` | `00 15 00 00` (5376) | `<imm32>` = 5376 × image 倍数 | image 池容量 |
| `0xD4AFE8` | `80 13 00 00` (4992) | `<imm32>` = 4992 × material 倍数 | material 池容量 |

证据：§1 的初始化循环直接读这两项；`0x7FD3A7` 的报错路径也读它们。整个 .text 里读 `0xD4AFD0` 的代码只有这两处（`0x7FD3AE`、`0x7FD44E`）。

### P1 — 池指针表（数据，2 处）

| 地址 | 原字节 | 新字节 | 作用 |
|---|---|---|---|
| `0xD4B3B0` | `E0 E9 50 01` (0x0150E9E0) | `<新池基址>` | image 池指向 `VirtualAlloc` 的新内存 |
| `0xD4B3A8` | `F0 B9 64 01` (0x0164B9F0) | `<新池基址>` | material 池同上 |

证据：初始化循环 `0x7FD442`、分配 `0x7FD365`、释放表 `0x7FD...`、报错路径 `0x7FD3A4` 全部按类型号读这张表；旧池地址 `0x0150E9E0` 在整个 .text 里**没有任何硬编码引用**（`find_dword` 0 命中）。

### P2 — image 条目 getter `0x4DEC10`（代码，16 字节原地替换）

原函数（被 `0x935E42`、`0x935E4A` 两处调用，即 `IPak_CompareImageOffsets`）：

```
0x4DEC10  8B 44 24 04    mov eax, dword ptr [esp + 4]
0x4DEC14  8D 04 80       lea eax, [eax + eax*4]
0x4DEC17  C1 E0 04       shl eax, 4
0x4DEC1A  05 E4 E9 50 01 add eax, 0x150e9e4          ; <- 写死旧池 + 4
0x4DEC1F  C3             ret
```

替换为（同样 16 字节，无蹦床、不改调用方）：

```
8B 44 24 04        mov  eax, dword ptr [esp + 4]
69 C0 50 00 00 00  imul eax, eax, 0x50
05 <imm32>         add  eax, <新池基址 + 4>
C3                 ret
```

### P3 — image 容量 getter `0x5F2390`（代码，6 字节原地替换）

原：`B8 00 15 00 00 C3` = `mov eax,0x1500; ret`（被 `0x6A515C`、`0x6A519D` 调用，即 `IPak_InvalidateImages` 的循环上界）。

新：`A1 F0 AF D4 00 C3` = `mov eax, dword ptr [0xD4AFF0]; ret` —— 直接读大小表，跟着 P0 自动变，不需要第二个立即数。

### P4 — image 条目字段 getter `0x65AB90`（代码，16 字节原地替换）

原函数（被 `0x6A5166`、`0x935EA9`、`0x935EB8` 调用，即 `IPak_CompareImagePartHashes` 与 `0x6A5130` 的清理循环）：

```
0x65AB90  8B 44 24 04    mov eax, dword ptr [esp + 4]
0x65AB94  8D 04 80       lea eax, [eax + eax*4]
0x65AB97  C1 E0 04       shl eax, 4
0x65AB9A  05 08 EA 50 01 add eax, 0x150ea08          ; <- 写死旧池 + 0x28
0x65AB9F  C3             ret
```

替换为同样的 16 字节形式，`add eax, <新池基址 + 0x28>`。

### P5 — material 数量守卫 `0x734B6C`（代码，只改立即数）

```
0x734B6C  3D 80 13 00 00    cmp eax, 0x1380          ; 4992
0x734B71  75 10             jne 0x734b83
0x734B73  50                push eax
0x734B74  68 28 EA D2 00    push 0xd2ea28            ; "Too many unique materials (%i or more)\n"
0x734B7B  E8 B0 B0 E5 FF    call 0x58fc30            ; Com_Error
```

只把 `0x734B6E` 的 4 字节立即数改成 `<imm32>` = 新 material 容量。整段 .text 里 `4992` 只出现两处，另一处（`0x712870: push 0x1380`）是 `call 0x60CBE0(6, 0x35A9380, 0x1380)` 的读文件长度，与方块池无关，不改。

### 补丁后必须做的一步（不是「改字节」，但同样关键）

对每个被扩的池调用一次原版 `initFn(新池基址, 新容量)`（函数地址从 `0xD4B0C0+4*类型号` 读，image = `0x007FEC30`，material = `0x007FEBB0`）。这样新内存里的空闲链表和原版一模一样。

---

## 4. 为什么换池是安全的（查过、没问题的清单）

| 检查项 | 结论 | 证据 |
|---|---|---|
| 有没有代码硬编码旧 image 池基址 `0x150E9E0` | **只有 P2、P4 两个 getter**，它们用的是 `0x150E9E4` / `0x150EA08` | 全 .text `find_dword(0x150E9E0)` = 0 命中；`0x150E9E4` 命中 `0x4DEC1B`，`0x150EA08` 命中 `0x65AB9B` |
| 有没有代码硬编码旧 material 池基址 `0x164B9F0` | 没有 | `find_dword` 0 命中 |
| 有没有别的写死 5376 | 没有 | 全 .text 立即数扫描，只 `0x5F2390` |
| 有没有别的写死 4992 | 只有 P5 那条守卫 | 见 §3 P5 |
| 池满了怎么办 | `Com_Error`，不是崩溃 | §1 末 |
| Plutonium 自己会不会绕过池表 | 不会：它把**池表的地址**（`0xD4AFD0`/`0xD4B390`）解析后存进自己的槽位（`0x129B6764` / `0x129B6760`），用的时候解引用；它调用的正是 P2/P3/P4 这三个函数（`call dword ptr [0x129B6A3C]` / `[0x129B6A40]`） | `bin4047\plutonium-bootstrapper-win32.exe` `.main` 段 `0x13992E30` 起的 `cmovne` 解析序列；`0x13A1A82A`、`0x13A1A840` 是它的循环 |
| IPak 邻接表会不会因池翻倍溢出 | **不会** | Plutonium 的邻接表实现在 `0x13A1A800`：`memset(buf, 0, 0x25420)`，从 `buf+0x10` 起按 **int16** 顺序写「有 mip 的 image 序号」，容量 (0x25420−0x10)/2 = **76,296** 项；池扩到 10752 后序号仍 < 32767，int16 装得下，76,296 项也远没满 |
| 引擎侧的 IPak 比较器是否用 int16 序号 | 是（`movzx eax, word ptr [eax]`），但 10752 < 65535，安全 | `0x935E34`、`0x935E3D`、`0x935EA4`、`0x935EB4` |

---

## 5. 不确定 / 没证据的地方（不要当成已确认）

1. **崩溃根因没有确认。** `0x73FA03`（`mov ecx, dword ptr [edi + 0x5c]`，`edi` 为空/坏）这个函数只被 `0x73FB37` 调用一次，没能定位到调用者和 `edi` 的来源；`crashdumps\` 里的 dmp 按任务书要求没有读。因此「崩溃 = 池溢出」仍是**推断**：预算表证明 mp_village 装 mod 后 image 超限 644 个，但那本该走 `Com_Error`（§1），而不是空指针崩溃。也可能是池满后某条路径没有检查返回值。
2. **插件加载时机**没确认（见 `plugin_abi.md` §6）。如果 `on_initialize` 晚于第一次 zone 加载，换池会丢掉已登记资产 → 插件在这种情况下**主动放弃**（见 §6）。
3. `0x7FF260`（image 分配函数）开头有一句 `call 0x50A290`，没去追它的作用（疑似统计/断言）。
4. P2/P4 的替换**依赖条目尺寸 0x50 不变**；如果哪天换 exe 版本，字节校验会失败并整体放弃。
5. `xmodel` / `xanim` / `techset` 默认不扩；预算表显示 xanim 余量只剩约 850（常驻 4322/5200），如果以后加大型动作包会先撞 xanim，届时同样只需改 P0/P1，不需要新代码补丁（没找到写死的 5200/1400/2048 引用）。

## 6. 池已被占用时的处理（写进插件，不是补丁）

补丁前先走一遍空闲链表：从 `pool[0]` 开始，按 stride 跳，最多走 `size` 步，每步校验「指针在池范围内且按 stride 对齐」。走满 `size` 步 = 池还是空的（没有资产被登记）→ 安全换池；走不满 = 已经有资产在用 → **不换池、只写日志放弃**（除非 ini 里 `force=1`）。

---

## 7. 实机验证结果（2026-11-13）

补丁通过 `faultrep.dll` 代理注入 `bin4047` 宿主进程，在 `DB_Init` 之前执行。日志回读原文：

```
readback getter A : 8B 44 24 04 69 C0 50 00 00 00 05 04 00 5B 1D C3
readback getter B : 8B 44 24 04 69 C0 50 00 00 00 05 28 00 5B 1D C3
readback size get : A1 F0 AF D4 00 C3
readback matguard : 3D 00 27 00 00  (imm 9984)
readback tables   : image size 10752 ptr 0x1D5E0000 | material size 9984 ptr 0x1D4C0000
readback frelist  : image head 0x1D5E0004, material head 0x1D4C0008
```

P0–P5 六条全部落位；`mp_castaway` 进图正常、无缺图无花屏（用户实测）。

崩溃时（`mp_village` + `mp_weaponforge`）各池实际占用：

```
type 4  xanim    size 10400 free 6028 used 4372   (Plutonium 自己扩的)
type 5  xmodel   size  2800 free 1644 used 1156   (Plutonium 自己扩的)
type 6  material size  9984 free 4790 used 5194   (我们扩的；原版 4992 装不下)
type 7  techset  size  2048 free 1559 used  489
type 8  image    size 10752 free 4732 used 6020   (我们扩的；原版 5376 装不下)
```

结论：

- 扩容本身**完全成功**，并且 `material 已用 5194 > 原版 4992` 证明扩池是必要的（原版必然溢出）；
- 但 `0x0073FA03` 崩溃在扩容后依旧存在，崩溃时池子还剩近一半 → **该崩溃不是池容量问题**；
- 详见 `STATUS.md`。

---

## 8. P6：材质指针表（崩溃的真正病灶）

`0x35A9380` 是一张 **以材质序号为下标的 `Material*` 静态数组**，容量 4992（等于原版 material 池容量），
元素计数在 `0x35AE184`（紧跟数组之后）。注册时按下标写入：

```
0x734B53  89 04 85 80 93 5A 03   mov dword ptr [eax*4 + 0x35a9380], ebx
0x7349B6  8B 14 B5 80 93 5A 03   mov edx, dword ptr [esi*4 + 0x35a9380]
0x7349E0  8B 42 5C               mov eax, dword ptr [edx + 0x5c]      ; 崩溃点同型
```

原版靠 P5 那句 `cmp eax,4992 → Com_Error("Too many unique materials")` 在越界前退出；
**P5 把守卫改成 9984 后，4993 及以后的写入直接写穿这张表**，破坏其后的全局变量。
实测崩溃时该表计数 = **5080**（> 4992），越界 88 个 dword。
之后某处读到被踩坏的值（`0x13D8` = 5080，一个小整数）当作材质指针 → `0x0073FA03` 访问 `[edi+0x5C]`。

### 补丁内容

| 项 | 地址 | 处理 |
|---|---|---|
| 表基址引用 ×11 | `0x712876` `0x712883` `0x72E6C1` `0x7349B6` `0x734B53` `0x7375C9` `0x7434A1` `0x74B465` `0x77EC6F` `0x77ED22` `0x77EF83` | dword displacement `0x035A9380` → `VirtualAlloc` 的新地址 |
| 容量常量 | `0x712871`（`push 0x1380`） | 立即数 4992 → 新容量 9984（`68 <imm32>`，指令长度不变） |
| 一致性 | `0x734B6E` | P5 的守卫值已经等于新容量，无需额外改动 |

写前逐处校验「原 dword == 0x035A9380」「原立即数 == 4992」，任何一处不符即整体放弃。

### 实机验证（2026-11-13 23:43）

```
material table relocated: 0x035A9380 -> 0x16EF0000, 11 refs, capacity 9984
readback tables   : image size 10752 ptr 0x1D5E0000 | material size 9984 ptr 0x1D4C0000
RESULT: ok
```

`mp_weaponforge` + `mp_village` 进图正常、能看到人物，日志中**没有任何 `!!` 异常行**。

### 教训

扩池之前除了查「写死旧容量的代码」，还要查**「以池序号为下标的静态数组」** —— 这类结构不会因为池扩容而自动变大。

---

## 9. `entrypool`：`XAssetEntry` 全局条目池扩容（`38400 -> 65536`）

详细静态逆向报告见 [entrypool/REPORT.md](../entrypool/REPORT.md)。

- **结构与容量上限**：`XAssetEntry`（`0x014342E0`，每项 16 字节，原版 38400 槽位）中的 `nextHash`（`+0x0A`）、`nextOverride`（`+0x0C`）及哈希表 `db_hashTable`（`0x0131D740`，38400 项）均为 **16 位无符号下标（`uint16_t`）**，且 `0` 保留作空值（`entry[0]` 不进入空闲链表）。因此数组槽位硬上限为 **`65536`**（可用下标 `1..65535`，共 `65535` 个可用条目）。
- **无伴随静态数组**：全 `.text` 仅 4 处 `(ptr - base) >> 4`（`0x7FD6D5`、`0x7FD9EB`、`0x7FDB52`、`0x7FDC1B`），全部写入 `db_hashTable` 或 `nextOverride`；`db_hashTable` 保持在 `0x0131D740`（38400 桶）不变。
- **重定位与扩容**：`VirtualAlloc(NULL, N * 16, ...)` 分配新数组 `new_base`，写前校验以下 **33 处** `.text` 引用原值，全部通过后再写入新值并回读日志；若在 `DB_InitPools`（`0x7FD3D0`）之后加载且池尚空，则按原逻辑在 `new_base` 重建空闲链表并更新 `[0x012EAB34] = new_base + 0x10`。

| # | 补丁 VA | 指令 VA | 原 4 字节值 | 新内容（运行期计算） | 所属函数 |
|---|---|---|---|---|---|
| 1 | `0x00479C85` | `0x00479C83` | `E0 42 43 01` (`0x014342E0`) | `new_base` | `DB_FindXAssetHeader` |
| 2 | `0x00479CC8` | `0x00479CC6` | `E0 42 43 01` (`0x014342E0`) | `new_base` | `DB_FindXAssetHeader` |
| 3 | `0x004DCEC4` | `0x004DCEC3` | `E0 42 43 01` (`0x014342E0`) | `new_base` | `DB_EnumXAssets_WithTimeout` |
| 4 | `0x004DCF05` | `0x004DCF03` | `E0 42 43 01` (`0x014342E0`) | `new_base` | `DB_EnumXAssets_WithTimeout` |
| 5 | `0x004F3FB4` | `0x004F3FB3` | `E0 42 43 01` (`0x014342E0`) | `new_base` | `DB_IsXAssetDefault` |
| 6 | `0x005BC584` | `0x005BC583` | `E0 42 43 01` (`0x014342E0`) | `new_base` | `DB_EnumXAssets_FastFile` |
| 7 | `0x005BC5A6` | `0x005BC5A3` | `EC 42 43 01` (`0x014342EC`) | `new_base + 0x0C` | `DB_EnumXAssets_FastFile` |
| 8 | `0x005CE194` | `0x005CE193` | `E0 42 43 01` (`0x014342E0`) | `new_base` | `DB_ClearAssetInUseFlags` |
| 9 | `0x005EB5B4` | `0x005EB5B3` | `E0 42 43 01` (`0x014342E0`) | `new_base` | `DB_EnumXAssets` |
| 10 | `0x005EB5E5` | `0x005EB5E3` | `E0 42 43 01` (`0x014342E0`) | `new_base` | `DB_EnumXAssets` |
| 11 | `0x0068BAB4` | `0x0068BAB3` | `E0 42 43 01` (`0x014342E0`) | `new_base` | `DB_GetAllXAssetOfType` |
| 12 | `0x007FD470` | `0x007FD46A` | `F0 42 43 01` (`0x014342F0`) | `new_base + 0x10` | `DB_InitPools` |
| 13 | `0x007FD482` | `0x007FD480` | `F0 42 43 01` (`0x014342F0`) | `new_base + 0x10` | `DB_InitPools` |
| 14 | `0x007FD488` | `0x007FD486` | `E0 42 43 01` (`0x014342E0`) | `new_base` | `DB_InitPools` |
| 15 | `0x007FD490` | `0x007FD48F` | `F0 5F 09 00` (`0x00095FF0`) | `(N - 1) * 16` | `DB_InitPools` |
| 16 | `0x007FD498` | `0x007FD496` | `D0 A2 4C 01` (`0x014CA2D0`) | `new_base + (N - 1) * 16` | `DB_InitPools` |
| 17 | `0x007FD5E4` | `0x007FD5E3` | `E0 42 43 01` (`0x014342E0`) | `new_base` | `DB_FindXAssetEntry` |
| 18 | `0x007FD6D1` | `0x007FD6CF` | `E0 42 43 01` (`0x014342E0`) | `new_base` | `DB_CreateDefaultEntry` |
| 19 | `0x007FD734` | `0x007FD733` | `E0 42 43 01` (`0x014342E0`) | `new_base` | `DB_ReleaseXAssets` |
| 20 | `0x007FD794` | `0x007FD793` | `E0 42 43 01` (`0x014342E0`) | `new_base` | `DB_UnloadXAssetsMemoryForZone` |
| 21 | `0x007FD7BA` | `0x007FD7B8` | `E0 42 43 01` (`0x014342E0`) | `new_base` | `DB_UnloadXAssetsMemoryForZone` |
| 22 | `0x007FD92C` | `0x007FD92A` | `E0 42 43 01` (`0x014342E0`) | `new_base` | `DB_LinkXAssetEntry` |
| 23 | `0x007FD9E3` | `0x007FD9E1` | `E0 42 43 01` (`0x014342E0`) | `new_base` | `DB_LinkXAssetEntry` |
| 24 | `0x007FDB18` | `0x007FDB16` | `E0 42 43 01` (`0x014342E0`) | `new_base` | `DB_LinkXAssetEntry` |
| 25 | `0x007FDB4E` | `0x007FDB4C` | `E0 42 43 01` (`0x014342E0`) | `new_base` | `DB_LinkXAssetEntry` |
| 26 | `0x007FDC17` | `0x007FDC15` | `E0 42 43 01` (`0x014342E0`) | `new_base` | `DB_LinkXAssetEntry` |
| 27 | `0x007FDD85` | `0x007FDD84` | `E0 42 43 01` (`0x014342E0`) | `new_base` | `DB_TouchXAsset` |
| 28 | `0x007FE529` | `0x007FE527` | `E0 42 43 01` (`0x014342E0`) | `new_base` | `DB_UnloadXZone` |
| 29 | `0x007FE674` | `0x007FE672` | `E0 42 43 01` (`0x014342E0`) | `new_base` | `DB_UnloadXZone` |
| 30 | `0x007FE6F9` | `0x007FE6F7` | `E0 42 43 01` (`0x014342E0`) | `new_base` | `DB_UnloadXZone` |
| 31 | `0x007FE7BB` | `0x007FE7B9` | `E0 42 43 01` (`0x014342E0`) | `new_base` | `DB_FreeAllXAssetEntries` |
| 32 | `0x007FE964` | `0x007FE963` | `E0 42 43 01` (`0x014342E0`) | `new_base` | `DB_FreeUnusedXAssets` |
| 33 | `0x007FE9C8` | `0x007FE9C6` | `E0 42 43 01` (`0x014342E0`) | `new_base` | `DB_FreeUnusedXAssets` |

---

## 10. `weaplimit`：只读武器计数监视器（不改游戏内存）

在 `faultrep.dll` 代理版（`POOLEXPAND_SHIM`）中于 `apply_patches()` 之后启动后台线程 `weaplimit_monitor_thread`，按周期读取 4 个容量为 256 的静态表计数器并写入 `poolexpand.log`（**严格只读**：不写游戏内存、不调用 `VirtualProtect`、不安装 hook，`dry_run=1` 时照常运行）。

- **监控地址**：
  - `0x0324D990`：武器序号计数（`BG_GetNumWeapons` 返回 `[0x0324D990] + 1`，日志按 `+1` 显示，表 `0x0324CD88[256]`）
  - `0x0324A150`：弹匣去重表 `0x0324A958[256]` 计数（原值，初值 1）
  - `0x0324A154`：弹药去重表 `0x0324A558[256]` 计数（原值）
  - `0x0324AD58`：共享弹药上限表 `0x0324A158[256]` 计数（原值；若 `> 0x10000` 标记 `STOMPED(sharedcap)`）
- **ini 开关（`poolexpand.ini` `[weaplimit]`）**：`monitor=1`（`0` 关闭，默认 `1`）、`interval_ms=2000`（轮询间隔毫秒数，钳位到 `250..60000`）。

---

## 11. `weaptables`：三张 `[256]` 武器去重表重定位（`0x0324A158` / `0x0324A558` / `0x0324A958`）

详见静态逆向报告 [`REPORT_r3_relocate.md`](../../../tools/WeaponLimit/REPORT_r3_relocate.md)。由于 `t6mp.exe` 的弹匣表 `0x0324A958[256]` 在武器数未满 256 时即可溢出并踩踏 `0x0324AD58..0x0324AD74`，`apply_weaptables()` 在 `DllMain`（`POOLEXPAND_SHIM`）中独立于 `apply_patches()` 执行：在 `apply_patches()` 之后、启动 `weaplimit_monitor_thread` 之前将三张表整体搬迁至 `VirtualAlloc(NULL, capacity * 4, ...)` 零初始化内存。**三个计数器（`0x0324A150`、`0x0324A154`、`0x0324AD58`）保留在原 `.data` 地址不动**，以保持监视器与外部只读工具兼容。

### 补丁地址清单（共 27 处 `disp32`，`.text` VA = 文件偏移 + `0x00400C00`）

#### (1) `0x0324A158`（`sharedAmmoCap` 表，`WeaponDef*`，9 处）

| # | disp32 VA | 指令 VA | 文件偏移 | 原 4 字节 | 所属函数 |
|---|---|---|---|---|---|
| 1 | `0x004CD421` | `0x004CD41E` | `0x0CC821` | `58 A1 24 03` | `0x004CD3F0` |
| 2 | `0x004CD4F2` | `0x004CD4EF` | `0x0CC8F2` | `58 A1 24 03` | `0x004CD3F0` |
| 3 | `0x005C2538` | `0x005C2535` | `0x1C1938` | `58 A1 24 03` | `0x005C2470` |
| 4 | `0x00624D5B` | `0x00624D58` | `0x22415B` | `58 A1 24 03` | `0x00624D20` |
| 5 | `0x00624D85` | `0x00624D82` | `0x224185` | `58 A1 24 03` | `0x00624D20` |
| 6 | `0x00624DA1` | `0x00624D9E` | `0x2241A1` | `58 A1 24 03` | `0x00624D20` |
| 7 | `0x00624DDC` | `0x00624DD9` | `0x2241DC` | `58 A1 24 03` | `0x00624D20` |
| 8 | `0x00624E05` | `0x00624E02` | `0x224205` | `58 A1 24 03` | `0x00624D20` |
| 9 | `0x006BF99A` | `0x006BF998` | `0x2BED9A` | `58 A1 24 03` | `0x006BF980` |

#### (2) `0x0324A558`（`ammo` 表，`WeaponVariantDef*`，8 处）

| # | disp32 VA | 指令 VA | 文件偏移 | 原 4 字节 | 所属函数 |
|---|---|---|---|---|---|
| 1 | `0x00488873` | `0x00488870` | `0x087C73` | `58 A5 24 03` | `0x00488820` |
| 2 | `0x004888C7` | `0x004888C4` | `0x087CC7` | `58 A5 24 03` | `0x00488820` |
| 3 | `0x004888D0` | `0x004888CD` | `0x087CD0` | `58 A5 24 03` | `0x00488820` |
| 4 | `0x005E8D53` | `0x005E8D50` | `0x1E8153` | `58 A5 24 03` | `0x005E8D20` |
| 5 | `0x005E8D9F` | `0x005E8D9C` | `0x1E819F` | `58 A5 24 03` | `0x005E8D20` |
| 6 | `0x005E8DF5` | `0x005E8DF2` | `0x1E81F5` | `58 A5 24 03` | `0x005E8D20` |
| 7 | `0x005E8E1A` | `0x005E8E17` | `0x1E821A` | `58 A5 24 03` | `0x005E8D20` |
| 8 | `0x006BF98B` | `0x006BF98A` | `0x2BED8B` | `58 A5 24 03` | `0x006BF980` |

#### (3) `0x0324A958`（`clip` 表，`WeaponVariantDef*`，10 处）

| # | disp32 VA | 指令 VA | 文件偏移 | 原 4 字节 | 所属函数 |
|---|---|---|---|---|---|
| 1 | `0x00486763` | `0x00486760` | `0x085B63` | `58 A9 24 03` | `0x00486710` |
| 2 | `0x004867AF` | `0x004867AC` | `0x085BAF` | `58 A9 24 03` | `0x00486710` |
| 3 | `0x004867B8` | `0x004867B5` | `0x085BB8` | `58 A9 24 03` | `0x00486710` |
| 4 | `0x005252DA` | `0x005252D7` | `0x1246DA` | `58 A9 24 03` | `0x00525260` |
| 5 | `0x005252E3` | `0x005252E0` | `0x1246E3` | `58 A9 24 03` | `0x00525260` |
| 6 | `0x0052533A` | `0x00525337` | `0x12473A` | `58 A9 24 03` | `0x00525260` |
| 7 | `0x00525343` | `0x00525340` | `0x124743` | `58 A9 24 03` | `0x00525260` |
| 8 | `0x0052539A` | `0x00525397` | `0x12479A` | `58 A9 24 03` | `0x00525260` |
| 9 | `0x005253A3` | `0x005253A0` | `0x1247A3` | `58 A9 24 03` | `0x00525260` |
| 10 | `0x006BF9A5` | `0x006BF9A4` | `0x2BEDA5` | `58 A9 24 03` | `0x006BF980` |

### 校验条件（任一不通过则记 `weaptables: SKIPPED (...)` 并整体放弃，不写任何字节）

1. `[weaptables] relocate != 0` 且 `[general] dry_run == 0`（`dry_run=1` 时仅执行完整校验，不写入）。
2. 全部 27 处 `disp32` 所在 4 字节可读且 `rd32(VA)` 等于各自对应的旧表基址（`0x0324A158` / `0x0324A558` / `0x0324A958`）。
3. 三张表尚未初始化：计数器 `0x0324A150`、`0x0324A154`、`0x0324AD58` 均为 `0`，且首元素 `0x0324A158[0]`、`0x0324A558[0]`、`0x0324A958[0]` 均为 `0`。
4. 3 次 `VirtualAlloc(NULL, capacity * 4, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE)` 全部成功（任一失败则释放已分配块并放弃）；写入 27 处后逐处 `rd32` 回读确认等于新基址。

### ini 配置与监视器联动

- **`poolexpand.ini` `[weaptables]`**：`relocate=1`（默认 `1`，`0` 关闭）、`capacity=4096`（钳位 `512..16384`）。
- **监视器联动**：`weaptables` 生效时，`poolexpand.log` 开头记录 `weaptables status: active (capacity=...)`，随后 `clip` / `ammo` / `sharedcap` 上限显示为 `capacity`（如 `clip=262/4096`），`WARN` 阈值为 `capacity * 9 / 10`（90%），`OVERFLOW` 为 `> capacity`；`weapons` 仍保持 `/256`。补丁未生效时保持原 `/256` 行为。

### 还原方法与后续项

- **还原方法**：在 `poolexpand.ini` 中将 `[weaptables]` 的 `relocate=0`，或换回旧版 `faultrep.dll`。
- **后续项（本轮未做）**：为 5 个写入函数（`0x00486710`、`0x00525260`、`0x005E8D20`、`0x00488820`、`0x00624D20`）安装 trampoline 容量上限守卫，防止超过 `capacity` 时再次写穿新缓冲区。
