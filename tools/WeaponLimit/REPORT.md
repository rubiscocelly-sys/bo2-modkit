# Black Ops 2 (`t6mp.exe` r4047) Weapon Limit 静态逆向报告（问题 1 / 2 / 5）

> **分析范围与说明**
> - 目标二进制：`games\t6mp.exe`（ImageBase `0x00400000`）与 `bin4047\plutonium-bootstrapper-win32.exe`（ImageBase `0x00400000`，`.main` 区段 `0x13825000..0x13D3D2AC`）。
> - 本报告仅覆盖**问题 1、2、5**；问题 3、4、6 仅在末尾列出已有地址线索。
> - 命名标注约定：文中所用符号名分为 **[字符串证据]**（在 `.rdata`/代码中存在对应函数名或组名字符串）与 **[推测命名]**（二进制已剥离调试符号，根据逻辑与交叉引用反推命名）。
> - 复现脚本：[`analyze_weaplimit.py`](analyze_weaplimit.py)（纯 Python 标准库只读实现，支持 `python -I`）。

---

## 问题 1：Weapon Index 注册函数、计数器与 256 守卫

### 1.1 关键函数与计数器地址

| 实体 | 地址 | 命名性质 | 说明 |
|---|---|---|---|
| `BG_SetupWeaponIndex` | `0x00955D60` | 推测命名 | 分配新 weapon index 并写入主表与哈希表 |
| `BG_FindWeaponIndexForName` | `0x00699500` | 推测命名 | 按名称查哈希表；未命中则加载 `WeaponVariantDef` 并调用 `0x00955D60` |
| `BG_GetWeaponIndexForName` | `0x004C0080` | 推测命名 | 封装 `push 0; push name; call 0x00699500` |
| `BG_GetNumWeapons` | `0x004707B0` | 推测命名 | 返回 `*(int*)0x0324D990 + 1` |
| `BG_GetWeaponVariantDef` | `0x005C35B0` | 推测命名 | 按 `idx & 0xFF` 索引 `0x0324CD88` |
| `BG_GetWeaponDef` | `0x005225F0` | 推测命名 | 按 `idx & 0xFF` 取 `WeaponVariantDef->weapDef` (`+0x08`) |
| `SaveRegisteredWeapons` | `0x005B7F30` | 字符串证据 (`0x00C16AA8`) | 遍历已注册武器写入 configstring (`0x92A..0xA29`) |
| `bg_lastParsedWeaponIndex` | `0x0324D990` | 推测命名 | 全局武器索引计数器（`.text` 共 19 处引用），在 `0x00542E8D` 重置为 `0` |

### 1.2 反汇编证据：无 256 守卫的索引注册与静默回绕

1. **`BG_FindWeaponIndexForName` (`0x00699500`)**
   - `0x00699525: call 0x635030`：在哈希表 `0x0324D188` 中查找；若返回低字节 `bl != 0` 直接返回。
   - `0x00699534: call 0x4d4420`：未命中时加载 `WeaponVariantDef*`（内部引用 `BG_LoadWeaponVariantDef` `0x00950220`），若非空则执行：
     - `0x0069956D: push edi`
     - `0x0069956E: call 0x955d60`（进入 `BG_SetupWeaponIndex`）
     - `0x00699573..0x0069957D: xor eax, ebx; and eax, 0xff; xor eax, ebx`（仅保留低 8 位结果）。

2. **`BG_SetupWeaponIndex` (`0x00955D60`) —— 无 256 上限拦截，且计数器与槽位发生撕裂**
   ```asm
   0x00955D65: mov   eax, dword ptr [0x324d990]   ; 读取当前计数
   0x00955D6A: inc   eax                          ; eax = next_index (可超过 255!)
   0x00955D6B: movzx esi, al                      ; esi = eax & 0xFF (截断到 0..255!)
   0x00955D6E: mov   ebx, esi
   0x00955D70: and   ebx, 0xff                    ; ebx = 0..255
   0x00955D76: mov   dword ptr [0x324d990], eax   ; 写回完整未截断的 eax (>=256)!
   0x00955D7B: mov   eax, dword ptr [esp + 0x10]  ; WeaponVariantDef*
   0x00955D7F: push  ebx
   0x00955D80: lea   ecx, [ebx*8 + 0x324d188]     ; bg_weaponHashTable[idx & 0xFF]
   0x00955D87: mov   dword ptr [ebx*4 + 0x324cd88], eax ; bg_weaponVariantDefs[idx & 0xFF]
   0x00955D8E: call  0x4686b0                     ; 写入 djb2(lower(name)) 与 ebx
   0x00955D93: push  esi
   0x00955D94: mov   byte ptr [0x324d998], 0      ; 标记 hash 表需要重新 qsort
   0x00955D9B: call  0x9559d0                     ; 解析关联武器字段 (+0x1D0)
   0x00955DA1: call  0x955a70                     ; 解析关联武器字段 (+0x67C)
   0x00955DA7: call  0x6e0ca0                     ; 填充 0x0324A158/A558/A958 去重子表!
   0x00955DAE: call  0x955b20                     ; 解析 3 个关联武器字段 (+0x1C4/C8/CC)
   ```
   - **关键结论**：`BG_SetupWeaponIndex` **没有** `cmp ..., 0x100` 守卫。当注册第 256 个武器（`eax = 256`）时，`0x0324D990` 变成 `256`（导致 `BG_GetNumWeapons()` 返回 `257`），但 `esi`/`ebx` 被 `movzx esi, al` / `and ebx, 0xff` 回绕为 `0`，直接覆盖 `0x0324CD88[0]`（`defaultweapon_mp`）及 `0x0324D188[0]`。

3. **Getter 的 `0xFF` 掩码（静默回绕，无越界报错）**
   - `BG_GetWeaponVariantDef` (`0x005C35B0`)：`mov eax, [esp+4]; and eax, 0xff; mov eax, [eax*4 + 0x324cd88]; ret`
   - `BG_GetWeaponDef` (`0x005225F0`)：`mov eax, [esp+4]; and eax, 0xff; mov ecx, [eax*4 + 0x324cd88]; mov eax, [ecx+8]; ret`

4. **实际存在 256 (`0x100`) 守卫的位置**
   - **`SaveRegisteredWeapons` (`0x005B7F30`)**：
     - `0x005B7F60: mov ebx, 0x92a`（`CS_WEAPONS` 起始 configstring 槽位 `2346`）
     - `0x005B7F75: lea edx, [ebx - 0x92a]`
     - `0x005B7F7B: cmp edx, 0x100` / `0x005B7F81: jge 0x5b7fde`
     - `0x005B7FDE: push 0x100; push 0xc16aa8; push 1; call 0x58fc30`（报错 `"SaveRegisteredWeapons: Too many weapon configstrings.  Max is %i.\n"`）
     - 循环末尾 `0x005B7FD0: call 0x4707b0` (`BG_GetNumWeapons`)，当 `0x0324D990` 超过 255 时，`esi` 经由 `xor edi, edx`（`and edx, 0xff`）在 `0..255` 内永远无法达到 `eax >= 257`，最终必然触发 `edx >= 0x100` 报错（若在之前未触发的话，还会无限回绕写入 configstring 直到 `0x100` 触发）。
   - **其他带 `0x100` 守卫的相关函数**：
     - `0x004DA880` (`0x004DA90C: cmp esi, 0x100; jl 0x4da8c0`)：客户端按位图注册武器循环上限。
     - `0x004E3630` (`0x004E3645: cmp ecx, 0x100; jae 0x4e36fa`)：武器索引范围检查 `[1, 255]`。
     - `0x00839EF0` (`0x00839F28: cmp esi, 0x100`)：读入武器名长度字节检查（注意其后 `0x00839F7E: mov [ecx*4 + 0x21ea230], 1` 使用 `and ecx, 0xff` 而无 256 守卫）。
     - `0x00635A30` (`0x00635B3C: cmp edi, 0x100; jge 0x635c74`)：`itemIndex` 守卫（针对 `0x0323ED90`）。

---

## 问题 2：按 Weapon Index（及关联全局）下标的静态数组与迷彩失效越界链

### 2.1 静态数组汇总表

| 地址 | 推测/证据命名 | 命名依据 | 元素大小 | 容量 | `.text` 引用数 / 函数数 | 紧邻下一个全局 | 下标方式与用途说明 |
|---|---|---|---|---|---|---|---|
| `0x0324A158` | `bg_weaponSubTable_A158` | 推测命名 | `4` B | `256` (`0x400` B) | `9` refs / `4` funcs | `0x0324A558` | **计数器 `0x0324AD58`（无 256 守卫）**；由 `0x00624D20` 写入（存 `WeaponVariantDef*` 去重），`0x004CD3F0`/`0x005C2470` 读取 |
| `0x0324A558` | `bg_weaponSubTable_A558` | 推测命名 | `4` B | `256` (`0x400` B) | `8` refs / `3` funcs | `0x0324A958` | **计数器 `0x0324A154`（无 256 守卫）**；由 `0x00488820`/`0x005E8D20` 写入，越界踩 `0x0324A958` |
| `0x0324A958` | `bg_weaponSubTable_A958` | 推测命名 | `4` B | `256` (`0x400` B) | `10` refs / `3` funcs | `0x0324AD58` | **计数器 `0x0324A150`（无 256 守卫）**；由 `0x00486710`/`0x00525260` 写入，**越界直接踩踏 `0x0324AD58`、`0x0324AD60..AD74`、`0x0324ADF0`、`0x0324BDE0`** |
| `0x0324CD88` | `bg_weaponVariantDefs` | 推测命名 | `4` B | `256` (`0x400` B) | `26` refs / `18` funcs | `0x0324D188` | `weaponIndex & 0xFF`；主 `WeaponVariantDef*` 数组 |
| `0x0324D188` | `bg_weaponHashTable` | 推测命名 | `8` B | `256` (`0x800` B) | `4` refs / `3` funcs | `0x0324D988` (紧接 `D98C`, `D990`, `D994`, `D998`) | `weaponIndex & 0xFF`（随后按 hash 排序二分）；结构体 `{u32 djb2_lower_hash, u32 weaponIndex}`，`0x004686B0` 填充、`0x00635030` 查询 |
| `0x021EA230` | `g_weaponRegisteredFlags` | 推测命名 | `4` B | `256` (`0x400` B) | `6` refs / `5` funcs | `0x021EA630` (随后 `0x021EA634`) | `weaponIndex`（`0x006976E0` 清零 `0x400` B 并置 `[0]=1`；`0x00526860` 与 `0x00839DF0` 置 `1`） |
| `0x0113F208` | `cg_weaponSoundHandles` | 推测命名 | `4` B | `256` (`0x400` B) | `3` refs / `2` funcs | `0x0113F610` | `weaponIndex & 0xFF`；`CG_RegisterWeapon`(`0x0054E4FA`) 写入 `WeaponDef+0x3AC`，`0x007AE620` 使用 |
| `0x010A7E28` | `cg_weaponsArrayPtrs` | 推测命名 | `4` B | `1` (指针) | `13` refs / `10` funcs | `0x010A7E2C` (随后 `0x010A7E30`..`E80`) | `localClientNum` 下标的指针；`0x005AD31F` 分配 `0x2400` B（`256 * 0x24`），`0x005D2F17` 清零 `0x2400` B |
| `0x0323ED90` | `bg_itemInfoTable` | 推测命名 | `0x8C` B | `256` (`0x8C00` B) | `80` refs / `77` funcs | `0x03247990` | `itemIndex < 0x100`（来自 `statstable`，非 `BG_SetupWeaponIndex`）；`0x00406D50` 清零 `0xAB74` B，`0x00635B3C` 有 `cmp edi, 0x100` |
| `0x029862A0` | `cl_itemBitmask_29862A0` | 推测命名 | `8` B | 非 256 武器数组 | `85` refs / `9` funcs | `0x029862A8`（同结构内部字段） | **核实非 weaponIndex 数组**：`0x005DE4A0` 与 `0x004BE220` 用 `controller/localClient`（`esi`）以 `*8` 偏移访问，同块内 `0x029862A8`/`2B0` 等有独立交叉引用 |

*(补充核实：`0x0324EEB8` 在 `0x00956350` 中使用计数器 `0x0324EE2C`，上限为 `0x40` = 64，步长 `8` 字节，不属于 256 武器数组。)*

---

### 2.2 重点：`0x0324A958` 越界踩踏 `weaponOption` 结构并导致"迷彩全部失效 + `GetWeaponOptionImage` 返回 `nil`"

#### (1) 越界来源：`0x006E0CA0` -> `0x00486710` / `0x00525260` 写爆 `0x0324A958[256]`
每次 `BG_SetupWeaponIndex` (`0x00955D60`) 在 `0x00955DA7` 调用 `0x006E0CA0`（以及 `0x004A12B8` 调用 `0x006E0CA0`）时，`0x006E0CA0` 会依次调用 5 个子函数填充 3 张独立的 256 槽指针去重表：
- `0x005E8D20` & `0x00488820` -> 写 `0x0324A558[256]`（计数器 `0x0324A154`，**无 256 守卫**）
- `0x00624D20` -> 写 `0x0324A158[256]`（计数器 `0x0324AD58`，**无 256 守卫**）
- **`0x00486710` & `0x00525260` -> 写 `0x0324A958[256]`（计数器 `0x0324A150`，无 256 守卫）**：
  - `0x004867B5: mov dword ptr [edi*4 + 0x324a958], ebp` -> `inc edi` -> `mov dword ptr [0x324a150], edi`
  - `0x00525260`（遍历武器上所有配件/变体槽 `0..0xFC` 步长 `0xC`）在 `0x005252E0` / `0x00525340` / `0x005253A0` 执行：
    `mov dword ptr [esi*4 + 0x324a958], ecx` -> `inc esi` -> `0x005253BE: mov dword ptr [0x324a150], esi`。
  - 因为它按"独立外观/配件变体组合"计数而非单纯按武器数计数，只要自定义武器/配件变体较多，即使尚未装满 256 把武器（或超过 256 后继续注册）也很容易把 `0x0324A150` 推高到 `>= 256`。

#### (2) 紧邻内存布局（从 `0x0324A958` 往后连续踩踏）
`0x0324A958` 容量仅 `256 * 4 = 0x400` 字节，结束于 **`0x0324AD58`**。紧跟其后的全局依次为：

| 越界写入地址 | 相对 `0x0324A958` 下标 | 大小 | 命名与证据 | 实际用途与被踩后果 |
|---|---|---|---|---|
| `0x0324AD58` | `A958[256]` | `4` B | `cnt_A158` [推测命名] | `0x0324A158` 的计数器，被写成指针大整数 |
| `0x0324AD5C` | `A958[257]` | `4` B | 填充/未引用 | — |
| **`0x0324AD60..0x0324AD74`** | **`A958[258..263]`** | `24` B (`6 x 4B`) | **`g_weaponOptionGroupCounts[6]`** [组名有字符串证据 `0x0104B978..8C`] | 6 个 weaponOption 分组计数：按 `0x0104B978` 顺序依次为 `['camo', 'tag', 'emblem', 'reticle', 'lens', 'reticle_color']`（`0x00955520` 初始化，其中 `0x0324AD60` 正是第 0 组 **`camo`** 的数量！） |
| `0x0324AD78` | `A958[264..293]` | `0x78` B (`30 x 4B`) | `g_attachmentHashes[30]` [推测命名] | 30 个 attachment 哈希槽 |
| **`0x0324ADF0`** | **`A958[294..893]`** | `0x960` B (`6 x 100 x 4B`) | **`g_weaponOptionGroupTable[6][100]`** [推测命名] | `(group, subIndex) -> optionIdx` 映射表（`0x009555E7` 清零、`0x00955643` 写入） |
| `0x0324B750..0x0324BDE0` | `A958[894..1313]` | `0x690` B | 配件元数据表（`0x0324B750`, `0x0324B780` 等） | attachment 信息结构 |
| **`0x0324BDE0`** | **`A958[1314..2313]`** | `0xFA0` B (`100 x 0x28B`) | **`g_weaponOptions[100]`** [推测命名] | 每项 40 字节：`+0x00` `word subIndex`，`+0x04` `dword group`，`+0x08` name ptr，**`+0x14` (`0x0324BDF4`) image/material ptr**，`+0x20` hash，`+0x24` (`0x0324BE04`) valid byte |

#### (3) 为什么表现为"迷彩全部失效 + `GetWeaponOptionImage` 返回 `nil`"
1. **分组计数率先被踩（`A958[258..263]` 命中 `0x0324AD60..0x0324AD74`）**：
   - `0x0324AD60` 恰好是 group 0（`"camo"`，字符串证据 `0x0104B978`）的计数。`0x0324A958` 越界仅仅 2 个槽位（index 258）就会用 `WeaponVariantDef*` 指针覆盖 `0x0324AD60`；再往后 5 个槽位依次覆盖其余 5 个组的计数 `0x0324AD64..0x0324AD74`。
   - UI 调用 `GetNumWeaponOptions(0)`（`0x00974180` -> `0x00693F20`: `mov eax, [eax*4 + 0x324ad60]`）读到的是指针级垃圾值，导致前端迷彩列表计数直接错乱。
2. **`GetWeaponOptionImage` 返回 `nil` 的直接代码路径（`0x00D60E0C` -> `0x008BB9D0` -> `0x00514C60`）**：
   - `0x00D60E0C`（UIExpression 表第 207 项 `"GetWeaponOptionImage"`）经 `0x00D625B4` 分派到 `0x008BB9D0`，后者调用 `0x00514C60` 取 image/material 指针并写入 UIExpression 结果结构体（当返回 `0` / `NULL` 时，UI/Lua 侧表现为 `nil`）。
   - 看 **`0x00514C60`** 的边界检查（`0x00508730` 与 `0x00647400` 完全同构）：
     ```asm
     0x00514C68: mov  eax, dword ptr [0x324ad64]
     0x00514C6D: add  eax, dword ptr [0x324ad60]
     0x00514C73: add  eax, dword ptr [0x324ad68]
     0x00514C79: add  eax, dword ptr [0x324ad6c]
     0x00514C7F: add  eax, dword ptr [0x324ad70]
     0x00514C85: add  eax, dword ptr [0x324ad74]
     0x00514C8B: cmp  ecx, eax
     0x00514C8D: jge  0x514ca6        ; 有符号比较!! -> xor eax, eax; ret (返回 NULL/nil)
     ...
     0x00514CA9: mov  eax, dword ptr [eax + 0x324bdf4] ; 读取 g_weaponOptions[ecx].image
     ```
   - 当 `0x0324AD60..0x0324AD74` 中多个 DWORD 被堆/静态指针（如 `0x2xxxxxxx` / `0x3xxxxxxx` / `0x4xxxxxxx` 等）覆盖后，32 位加法总和极其容易溢出变成**有符号负数**（最高位为 1）。由于 `0x00514C8D` 是有符号 `jge`，对任意正常下标 `ecx >= 0`，`ecx >= (负数)` 恒成立，于是 `0x00514C60` **对所有 weaponOption 都直接走 `0x514CA6` 返回 `NULL`**，`0x00508730` 返回 `-1`，`0x00647400` 返回 `6`（无效组），表现为所有迷彩失效且 `GetWeaponOptionImage` 返回 `nil`。
   - （此外，若越界写入继续扩大到 `A958[294..]` / `A958[1314..]`，还会直接覆写 `0x0324ADF0` 映射表与 `0x0324BDE0` 结构体内的 `image` 指针 `0x0324BDF4` 与 `valid` 标志 `0x0324BE04`。）

*(注：若先发生的是 `0x0324A558` 越界，它同样会顺次踩入 `0x0324A958`，而 `0x0324A958` 越界仅差 2 个指针就会踩中 `0x0324AD60`。）*

---

## 问题 5：Plutonium Bootstrapper 对 `pool[25]` / `pool[48]`（及 `pool[30]`）的修改情况

对 `bin4047\plutonium-bootstrapper-win32.exe`（`.main` 区段）静态反汇编核查结果如下：

1. **`pool[25]` (`weapon`，原版大小 `256` / `0x100`，基址 `0x014E1AD0`)：已修改（扩容至 `512`）**
   - 在 Plutonium `.main` 函数 `0x13997250`（XAsset pool 扩容重分配例程）中，通过 `0x129B6A24` (`DB_GetXAssetTypeSize`)、分配器 `0x13BF6FE0`、缓存指针 `0x129B6760` (`g_poolPtrs` -> `0x00D4B390`) 与 `0x129B6764` (`g_poolSizes` -> `0x00D4AFD0`) 扩容了 10 个资源池。
   - 在 `0x139972F0..0x1399732A`：
     - `push 0x19`（pool 索引 `25` = `weapon`）
     - `call eax`（获取单条 `WeaponVariantDef` 大小 `0x2CC`）
     - `shl eax, 9`（容量乘以 `0x200` = **512**）
     - 写入 `pool[25].ptr`（`[ecx + 0x64]`）与 `pool[25].size`（`[eax + 0x64] = 0x200`）。

2. **`pool[48]` (`scriptparsetree`，原版大小 `1024` / `0x400`，基址 `0x016D41F8`)：未修改**
   - `0x13997250` 中修改的 10 个池编号依次为：`20 (font)`, `4 (xanim)`, `33 (fx)`, `25 (weapon)`, `31 (weaponcamo -> 0x100)`, `29 (attachment -> 0x100)`, `5 (xmodel)`, `24 (localize)`, `6 (material)`, `1 (physpreset)`。
   - 不包含 `0x30` (`48`)；且在 Plutonium `.main` 中扫描 `0x00D4B090` (`pool[48].size`)、`0x00D4B450` (`pool[48].ptr`)、`0x016D41F8` (`pool[48].base`) 均无引用。

3. **`pool[30]` (`attachmentunique`，原版大小 `2048` / `0x800`，基址 `0x015779E8`)：未修改**
   - 同上，`0x13997250` 未修改 `0x1E` (`30`)，`.main` 中对 `0x00D4B048` / `0x00D4B408` / `0x015779E8` 均无引用。

4. **对 Weapon 运行时静态表的状态**：
   - Plutonium `.main` 在 `0x139931D5`、`0x13993208` 缓存了 `0x0324D990` 与 `0x0324CD88` 的地址（`0x13A23340` 仅作读取/截断检查），**并未**修改 `BG_SetupWeaponIndex` (`0x00955D60`)、`SaveRegisteredWeapons` (`0x005B7F7B`) 或 `0x0324A158..0x0324D988` 这批 256 容量静态表。也就是说，Plutonium 仅把 `pool[25]` (`weapon` XAsset 池) 扩到了 512，而游戏运行时武器索引逻辑仍是 256 上限。

---

## 待查清单（原问题 3 / 4 / 6，本轮仅列已有地址线索）

- **问题 3（`Weapon` 结构体 / 26-bit 位域与网络同步 Netfields）**
  - 位域拆包/打包函数线索：`0x00405F40`、`0x0068DDE0`、`0x0056B9B0`、`0x004A6D50`、`0x006D2B60`（均见 `and ..., 0xff` + `shr ..., 8/0xe/0x14` + `and ..., 0x3f`）。
  - 掩码常量引用：`0xFC0000FF`、`0xFFFFFF00`、`0xFFFFFF01`（见 [`probes/probe17.py`](probes/probe17.py)）。
  - Netfield 表线索（stride `0x14`）：`0x00D557A4`、`0x00D56400`（含 `stowedWeaponCamo` / `meleeWeaponCamo`）、`0x00D58664`、`0x00D5A0E0`、`0x00D5DB18`（见 [`probes/probe7.py`](probes/probe7.py)）。

- **问题 4（`attachmentunique` / `weaponoptions.csv` / CAC / `statstable` 上限与交互）**
  - `pool[30]` (`attachmentunique`)：`0x015779E8`（size=`2048`，entry size `0x1A8`，初始化函数 `0x007FEE70`）；`WeaponAttachmentUnique` 相关解析线索 `0x00656790`、`0x0065F940`、`0x004746B0`。
  - `weaponoptions.csv` 结构体：`0x01151150`（大小 `0x1208`，加载器 `0x00502340`，入口 `0x00536CC0` / `0x00468020`，运行时查询 `0x00481090` / `0x00437760` / `0x005A65F0` / `0x005DDA40`）。
  - Attachment slot 30 槽表：`0x0104B8E0`、`0x0324B750`、`0x0324AD78`（索引函数 `0x00955CD0` / `0x00955D10`）。
  - `statstable` / `cacLoadouts` 线索：`0x005DE4A0`、`0x00467230`、`0x00590A80`（涉及 `0x0323ED90` 与 `0x01140878`）。

- **问题 6（完整突破 256 武器限制的改造清单与连带限制）**
  - Configstring `CS_WEAPONS` 范围 `0x092A..0x0A29`（`2346..2601`）相关函数：`0x005B7F30` (`SaveRegisteredWeapons`)、`0x005C93E0`、`0x005CFE00`、`0x007D0F60`、`0x0084D8D0`（见 [`probes/probe22.py`](probes/probe22.py)）。
  - 客户端 `cg_weapons` 分配/清零：`0x005AD300`（`push 0x2400` 写入 `0x010A7E28`）与 `0x005D2F00`。
  - 需核查是否还有未发现的 `0xFF` 截断或 `256` 位图（如 `0x004DA880`、`0x004832A0`、`0x00830A40` 等在 [`probes/probe25.py`](probes/probe25.py) 中列出的调用点）。
