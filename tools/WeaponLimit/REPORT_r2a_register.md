# Black Ops 2 (`t6mp.exe` r4047) 静态逆向第二轮 A 报告：武器注册时机与 `0x0324A150` 三子表

> **分析范围与约定**
> - 目标二进制：`games\t6mp.exe`（32 位，ImageBase `0x00400000`）。参考基线报告：[`REPORT.md`](REPORT.md)。
> - 命名标注约定：**[字符串证据]** 表示二进制 `.rdata`/代码中存在直接关联字符串或报错信息；**[推测命名]** 表示二进制已剥离调试符号，基于控制流、结构体字段与交叉引用反推命名。
> - 辅助只读验证脚本：[`verify_r2a.py`](r2a/verify_r2a.py)（纯 Python 标准库，支持 `python -I`）。

---

## 问题 1：武器序号的注册时机（`0x00699500` / `0x00955D60` 全部调用链）

### 1.1 入口与调用拓扑总览

1. **`BG_SetupWeaponIndex` (`0x00955D60`) [推测命名]** 在全二进制仅有 **1 处** 调用点：
   - `0x0069956E`（位于 `BG_FindWeaponIndexForName` `0x00699500` 内）：仅当哈希表 `0x0324D188` 未命中、且 `0x004D4420` 加载 `WeaponVariantDef*` 成功且 `!sub_4f3f70(0x19, name)` 时才会调用 `0x00955D60` 分配新武器序号并递增 `0x0324D990`。
2. **`BG_FindWeaponIndexForName` (`0x00699500`) [推测命名]** 在全二进制共有 **15 处** 直接 `CALL 0x699500` 引用（无函数指针引用），可完全归类为以下调用链源头：

| 源头类别 | 封装/调用点 | 真实触发源头 | 触发条件与行为 |
|---|---|---|---|
| **d) 开局基于 `statstable` (`0x0323ED90`) 批量预注册 + 组合配件变体** | `0x0051EB90` (`0x0051EC85`) [推测命名] | 1. 服务端 `G_InitGame` (`0x004A1620+0xF4` -> `0x004DB460+0x33`)<br>2. 客户端 `CG_Init` (`0x005D2E90+0x783` -> `0x005CFE00+0x24`) | 若 `!sub_533670()`（`g_connectpaths < 2`）且 `0x0324D988 == 0`，先由 `0x004DB460` / `0x005CFE00` 注册 `"defaultweapon_mp"`，再遍历 `statstable` (`0x0323ED90`) 中 `itemGroup ∈ {0,1,2,3,4,5,6,7,8,9,10,15}` 的条目，取武器名拼 `"_mp"`（`0x00BF1A10`）调用 `0x00699500` 注册基础武器，随后调用 **`0x00956140`**（及 `0x00956020`）递归展开该武器挂载合法配件的所有变体名并注册！ |
| **b) GSC / 关卡初始化按需注册（`0x02366BC0 != 0` 门控）** | `0x0043CF60` (`0x0043CF73`) [推测命名] 经由 `0x004A6D50` [推测命名] | 1. `0x00508300`（119 处调用点：含 `precacheitem` `0x00850100 -> 0x0058B5F0`、`giveweapon`/武器查询 `0x0084DAE0..0x00858D00`、炮塔 `0x0060CF90` 等）<br>2. `0x005A6A70`（6 处调用点：`0x00827860`、`addweaponstat` `0x0083FE20`、`GetBaseWeaponItemIndex` `0x00854F50`）<br>3. `0x0041D8A0`（`0x00835E90+0x117F` 注册 `"napalmblob_mp"`） | **关键门控**：`0x0043CF60` 先检查 `0x02366BC0`（关卡 init/precache 阶段标志：在 `0x004A166D` 置 1，init 结束后在 `0x004A1C7C` / `0x004A1D1F` 清 0；`0x00850100` `precacheItem` 亦检查此标志）。**仅当 `0x02366BC0 != 0` 时才调用 `0x00699500(..., 0x526860)` 注册**；对局运行期间（`0x02366BC0 == 0`）仅查哈希表 `0x0324D188`，未命中返回 0（如触发 `"Unknown weapon name ... script may need to call PreCacheItem..."`）。 |
| **c) 客户端收 `CS_WEAPONS` 及配置串同步注册** | `0x004C0080` (`0x004C0087`) [推测命名，`BG_GetWeaponIndexForName`] | 1. `0x005CFE00` (`0x005CFE08`, `0x005CFEBB`)：客户端 `CG_Init` (`0x005D2E90+0x783`)<br>2. `0x00707DE0` (`0x00707E43`)：客户端 `CG_Init` (`0x005D2E90+0x79C`) | `0x005CFE00` 在调用 `0x0051EB90` 后遍历 `CS_WEAPONS`（configstring `0x092A..0x0A29`，共 `0x100` 槽），解析出武器名后调用 `0x004C0080` 验证/按需补注册并校验序号与 `variantCount`；`0x00707DE0` 遍历 configstring `0x0A82..0x0AA1`（32 槽）对其中至多 4 个武器名调用 `0x004C0080`。 |
| **d2) 菜单 / Profile / UIExpression 零星按需触发** | `0x004C0080` (`0x004C0087`) | 1. `0x0067B420` (`0x0067B4E9`) <- `0x00593110` <- `0x004AE410` [推测为配装/Profile 校验]<br>2. `0x009735B0` (`0x009735E7`)：UIExpression 函数表项（`0x004956DA` 附近，`GetDLCNameForItem` 相邻） | 两处均从 `statstable` (`0x0323ED90`) 取武器基名拼接 `"_mp"` 后调 `0x004C0080`（`0x009735B0` 取 `WeaponDef+0x3CC` 压入表达式栈）。注：其余 CAC/UI 逻辑如 `0x00467230`、`0x005DE4A0` 仅读 `0x0323ED90`，不调 `0x00699500`。`0x00614720` (`0x004A6D50(..., 0x4D74C0)`) 使用纯只读查表回调 `0x004D74C0`，从不注册。 |
| **b2) 服务端炮塔生成 & 读档恢复** | 直接调 `0x00699500` | 1. `0x0060CF90` (`0x0060D05A`)（服务端 `0x00477540`、`0x00486140`、`0x00849370`）<br>2. `0x00839EF0` (`0x00839F5A`)（读档恢复 `0x0083C120+0x32`） | `0x0060CF90` 在 `0x00508300` 未命中时直接调 `0x00699500(name, 0x526860)` 注册炮塔武器；`0x00839EF0` 在读档时按序号调用 `0x00699500` 重建武器索引。 |
| **关联武器递归注册** | `0x00955D60` 与 `0x00956140` 内部 | `0x009557D0`、`0x009558E0`、`0x009559D0`、`0x00955A70`、`0x00955B20`、`0x00955DD0`、`0x00955E50` | 当任一把武器注册时，`0x00955D60` 自动递归注册其 `altWeapon` (`+0x10`)、各附件 `altWeapon` / `dualWield`、`WeaponDef+0x678`（双持备用武器，报错 `"could not find alt Dual Wield Weapon..."`）及 `WeaponDef+0x1B8/1BC/1C0`（`standing/crouching/proneWeapdef`）；`0x00956140` / `0x00955F00` 经 `0x00955E50` 递归注册所有组合配件变体。 |

### 1.2 核实：是否存在“加载 zone 后遍历全部 weapon 资产统一注册”？

- **不存在。** `DB_EnumXAssets` (`0x004DCE80` [推测命名]，遍历 `0x014342E0` `g_assetEntryPool` 并按资产类型 `a0` 回调) 全程序仅经由 `0x005EB170` 被 `0x0057CA10` 调用；`0x00699500`、`0x00955D60` 及 `pool[25]` (`0x014E1AD0`) 均没有任何“枚举所有 type `0x19` (`weapon`) 资产并批量注册”的调用链。

### 1.3 核心情景回答

1. **`mod.ff` 里放 300 个 weapon 资产、但一局只用到 200 个，会不会超 256？**
   - **只放进 `mod.ff` 本身不会自动全部注册**；是否超 256 取决于这 300 个资产**在 `mp/statstable.csv` (`0x0323ED90`) 及其配件组合中的存在情况**：
     - 若仅 200 个被 `statstable`（组 `0..10, 15`）+ 本局初始化阶段 `precacheitem`/`giveweapon` + 客户端 `CS_WEAPONS` + 武器自身关联字段（`altWeapon`/`standingWeapdef` 等）引用，其余 100 个只躺在 `mod.ff` 里未被上述路径触及，则**不会超 256**（实际注册 <= 200）。
     - **反之非常容易在开局就超 256**：只要这些武器写进了 `statstable` (`0x0323ED90`) 的 `{0..10, 15}` 组，**即使本局玩家完全没选用它们**，`0x0051EB90` 也会在 `G_InitGame` (`0x004DB460`) 和 `CG_Init` (`0x005CFE00`) 阶段把 `statstable` 中所有这些基础武器以及 `0x00956140` 递归拼出的配件变体武器**全部注册**（而 `BG_SetupWeaponIndex` 又没有 256 守卫，直接回绕覆盖 `0x0324CD88[0]` 并最终在 `SaveRegisteredWeapons` `0x005B7F7B` 触发报错）。
2. **菜单（选枪界面、未进图）阶段注册了多少？**
   - **默认情况下为 0 个（或极少数）**。开局批量注册入口 `0x004DB460` (`G_InitGame`) 与 `0x005D2E90` (`CG_Init`) 在纯主菜单未进图时不执行（若此前退出了上一局，切图/清场函数 `0x00542E70` 与 `0x00526BF0` 会将 `0x0324D990`、`0x0324D988`、`0x0324D98C` 清零）。
   - 菜单 CAC 界面主体（`0x00467230`、`0x005DE4A0` 等）只读取 `0x0323ED90` (`bg_itemInfoTable`)；仅当 UI 实际求值特定表达式 `0x009735B0`（读取 `WeaponDef+0x3CC`）或调用 Profile/配装校验 `0x004AE410 -> 0x00593110 -> 0x0067B420` 时，才会通过 `0x004C0080` **零星按需注册**界面正在查询的那几把武器。

---

## 问题 2：计数器 `0x0324A150` 与三张表 `A158` / `A558` / `A958` 的真实含义

### 2.1 初始化、重建与清零时机

- **统一清零/初始化入口：`0x006BF980` [推测命名]**（全程序唯一调用者 `0x0069FB80+0x27`，而 `0x0069FB80` 仅在服务端 `0x004DB460` 与客户端 `0x005D2E90` 重建武器表时调用）：
  - 调用 `0x0048E450` 获取 `"none"` 武器资产（`WeaponVariantDef*` `v2` 与 `WeaponDef*` `v1 = *(v2+8)`）。
  - 将三张表的第 `[0]` 槽均预置为 `"none"`，并将三个计数器全部初始化为 **`1`**（`"none"` 固定占第 0 格）：
    - `0x0324A158[0] = WeaponDef*("none")`，`0x0324AD58 = 1`
    - `0x0324A558[0] = WeaponVariantDef*("none")`，`0x0324A154 = 1`
    - `0x0324A958[0] = WeaponVariantDef*("none")`，`0x0324A150 = 1`
- **增量填充与重建入口：`0x006E0CA0(weapIdx)` [推测命名]**，共有 **2 处** 调用点：
  1. `0x00955DA7`：每次 `BG_SetupWeaponIndex` (`0x00955D60`) 新注册一把武器时立即调用。
  2. `0x004A12B8`（位于 `0x004A12A0`，被 `0x007FF2C0` 和 `0x0041784A` 在 DB FastFile 同步/重载后调用）：遍历 `1 .. dat_324d990` 为所有已注册武器重新执行 `0x006E0CA0`。

### 2.2 三张表各自统计的对象、去重键与字段证据

通过检查 `t6mp.exe` 内 `cspField_t` 武器字段定义表（`0x0104D8BC..0x0104D928`，注：表中对 `WeaponDef` 字段偏移统一加上了 `sizeof(WeaponVariantDef) = 0x2CC`），可给出三张表的**字符串证据**字段映射：

| 表地址与计数器 | 写入函数 | 存表指针 | 关联字段（含证据性质） | 去重规则与递增时机 | 256 限制的真实对象 |
|---|---|---|---|---|---|
| **`0x0324A158[256]`**<br>计数 `0x0324AD58` | `0x00624D20` | `WeaponDef*` | - `WeaponDef+0x3D4`: **`sharedAmmoCapName`** (`0x0104D8F8` `0x6A0-0x2CC=0x3D4`, **[字符串证据]**)<br>- `WeaponDef+0x3D8`: `sharedAmmoCapIndex` [推测命名]<br>- `WeaponDef+0x3DC`: **`sharedAmmoCap`** (`0x0104D904` `0x6A8-0x2CC=0x3DC`, **[字符串证据]**) | 若 `sharedAmmoCapName` 为空串则写入 `-1` 不入表；否则线性扫描 `0x0324A158[0..cnt-1]` 用 `sub_546400` (`I_stricmp`) 对 `sharedAmmoCapName` **严格去重**。仅未命中时 `INC 0x0324AD58` 并写入新槽（同名但 `sharedAmmoCap` 不等则触发 `0x00BCFBA8` `"Shared ammo cap mismatch..."` 报错）。被 `0x004CD3F0`/`0x005C2470` 用于查共享备弹上限。 | 不同 **`sharedAmmoCapName`** 字符串的个数（含 `"none"`）。 |
| **`0x0324A558[256]`**<br>计数 `0x0324A154` | `0x005E8D20`<br>`0x00488820` | `WeaponVariantDef*` | - `WeaponVariantDef+0x200`: **`ammoName`** (`0x0104D8BC`, **[字符串证据]**)<br>- `WeaponVariantDef+0x204`: `ammoIndex` [推测命名]<br>- `WeaponDef+0x630`: **`sharedAmmo`** (`0x0104D928` `0x8FC-0x2CC=0x630`, **[字符串证据]**)<br>- `AttachmentUnique+0x154`: 配件 `ammoIndex` [推测命名] | - `0x005E8D20`：当 `sub_42A350` 为真（`sharedAmmo != 0` 或挂载某 `WA+0x32 != 0` 的配件）时，按 **`ammoName` (`+0x200`)** 做 `strcmp` 去重；未命中（或未启用 `sharedAmmo`）且当前 `+0x204` 未指向自身（且 `sub_52E780` 分支未成功复用 `WeaponDef+0x678` 的 `+0x204`）时，追加到 `0x0324A558` 并递增 `0x0324A154`。<br>- `0x00488820`：若 `WeaponDef+0x2C != 3`，遍历 63 个配件槽 (`0..0xF8` 步长 4)，当 `AU[i] != NULL` 且 `WeaponAttachment[i]->+0x32 != 0` 时，按 **`ammoName`** 去重；未命中且 `AU[i]+0x154` 未指向当前 `WeaponVariantDef*` 时追加一格并递增 `0x0324A154`。 | 不同 **`ammoName`**（开启 `sharedAmmo` 时去重）+ 未开启 `sharedAmmo` 的独立武器变体/特定 `WA+0x32` 配件所占用的**独立弹药池个数**。 |
| **`0x0324A958[256]`**<br>计数 **`0x0324A150`** | `0x00486710`<br>`0x00525260` | `WeaponVariantDef*` | - `WeaponVariantDef+0x208`: **`clipName`** (`0x0104D8C8`, **[字符串证据]**)<br>- `WeaponVariantDef+0x20C`: `clipIndex` [推测命名]<br>- `WeaponDef+0x3E0`: **`unlimitedAmmo`** (`0x0104D910` `0x6AC-0x2CC=0x3E0`, **[字符串证据]**)<br>- `AttachmentUnique+0x158`: 配件 `clipIndex` [推测命名] | - `0x00486710`：若 `unlimitedAmmo != 0` 则写 `+0x20C = -1` 直接返回；否则若 `sub_42A350` 为真，按 **`clipName` (`+0x208`)** 做 `strcmp` 去重；未命中（或 `sub_42A350` 为假）且 `+0x20C` 未指向自身时，追加 `WeaponVariantDef*` 并递增 `0x0324A150`。<br>- **`0x00525260`（重大发现：完全不做 `clipName` 去重！）**：若 `WeaponDef+0x2C != 3`，遍历 63 个配件槽 (`0..0xF0` 步长 `0xC` 展开 3 路)，只要 `WeaponAttachment[i] != NULL` 且修改了弹匣属性（`WA[i]+0xEC != WA[0]+0xEC` 或 `WA[i]+0xE8 != 1.0f`，`0x00C25A04 == 1.0`）且 `AU[i] != NULL && AU[i] != AU[0]`，**仅检查 `0x0324A958[AU[i]->+0x158] == WeaponVariantDef*`**！只要不相等就**直接追加 `WeaponVariantDef*` 到 `0x0324A958` 并递增 `0x0324A150`**，同时把 `AU[i]+0x158` 覆写为新下标！ | **实际限制的是「不共享/未去重的弹匣槽位总数」**（详见 2.3 节）。 |

### 2.3 为什么 `0x0324A150` 的 256 上限会成为比武器数/AU 池更致命的隐藏上限？

`0x0324A150`（`0x0324A958`）的 256 容量既不是纯武器数量，也不是 `pool[30]` (`attachmentunique`, 容量 2048) 的资产上限，而是以下两项之和：
1. **武器本体部分 (`0x00486710`)**：所有未开启 `unlimitedAmmo` 的已注册 `WeaponVariantDef` 中，开启 `sharedAmmo`（或挂了 `WA+0x32` 配件）的按 **`clipName` (`+0x208`)** 去重后的个数 + **未开启 `sharedAmmo` 的每一把独立 `WeaponVariantDef` 各占 1 格**（注：即便相同 `clipName`，只要 `sharedAmmo == 0` 且无 `WA+0x32` 配件，`sub_42A350` 返回 0，**不去重**，每个 `WeaponVariantDef` 占 1 格！）。
2. **配件变体追加部分 (`0x00525260`)**：只要基础武器或任一 `WeaponVariantDef` 变体上挂载/配置了修改弹匣容量的配件（例如 `extclip` 扩容弹匣等 `WA+0xEC != WA[0]+0xEC` 或 `WA+0xE8 != 1.0f`），由于 `0x00525260` **既不做 `clipName` 字符串去重，又把槽位索引 `AU+0x158` 绑定在具体的 `WeaponVariantDef*` 指针上**，因此：
   - 同一把枪若在 `statstable` 中通过 `0x00956140` 展开出几十个带不同配件的 `WeaponVariantDef`，每个 `WeaponVariantDef` 上若共享同一个 `AU`（比如共享 `extclip` 的 `AttachmentUnique*`），在依次执行 `0x00525260` 时都会因为 `0x0324A958[AU->+0x158] != 当前 WeaponVariantDef*` 而**重复占格、反复递增 `0x0324A150`**！
   - 即使 `pool[30]` (`attachmentunique`) 只有几百个资产（远低于 2048）、已注册武器数也未到 256，`0x0324A150` 仍会迅速突破 256 并越界踩踏 `0x0324AD58` 与 `0x0324AD60..0x0324AD74` (`camo` 等迷彩选项计数)。

---

## 问题 3：三张表的边界检查情况与 `0x0324AD58` 的使用

1. **三张表写入函数均无任何边界检查**：
   已对全部 5 个写入函数的机器码逐条反汇编核查，**无一处包含 `cmp ..., 0x100` 或任何容量上限判断**：
   - **`0x0324A158` (`0x0324AD58`)**：`0x00624D20` 在 `0x00624D7C` 直接执行 `INC dword ptr [0x324ad58]`，并在 `0x00624D82` 执行 `MOV dword ptr [ESI*4 + 0x324a158], EDI`。
   - **`0x0324A558` (`0x0324A154`)**：`0x005E8D20` 在 `0x005E8E17..0x005E8E25` 与 `0x00488820` 在 `0x004888CD..0x004888EE` 直接以计数器值写 `[reg*4 + 0x324a558]` 并 `INC` 写回 `0x0324A154`。
   - **`0x0324A958` (`0x0324A150`)**：`0x00486710` 在 `0x004867B5..0x004867C3` 与 `0x00525260` 在 `0x005252E0`/`0x00525340`/`0x005253A0` + `0x005253BE` 直接以计数器值写 `[reg*4 + 0x324a958]` 并 `INC` 写回 `0x0324A150`。

2. **`0x0324AD58` 的全部用途与越界影响**：
   - `0x0324AD58` 紧邻 `0x0324A958[256]` 末尾（`0x0324A958 + 0x400 = 0x0324AD58`），是 **`0x0324A158`（`sharedAmmoCapName` 表）的条目计数器**（[推测命名] `cnt_A158`）。
   - 在 `.text` 中共有 **5 处** 引用（4 条指令，其中 `INC` 为读写）：
     - `0x00624D4A`（读）：`CMP dword ptr [0x324ad58], ESI` —— `0x00624D20` 判断 `0x0324A158` 是否为空；
     - `0x00624D74`（读）：`CMP ESI, dword ptr [0x324ad58]` —— `0x00624D20` 去重线性搜索的循环上限；
     - `0x00624D7C`（读/写）：`INC dword ptr [0x324ad58]` —— `0x00624D20` 新增条目时递增计数；
     - `0x006BF99E`（写）：`MOV dword ptr [0x324ad58], ECX` —— `0x006BF980` 初始化/重置时清为 `1`。
   - **被踩后果**：一旦 `0x0324A150` 越界仅仅 1 格（`A958[256]`），就会立刻用 `WeaponVariantDef*` 指针覆写 `0x0324AD58`，导致下一次 `0x00624D20` 把指针大整数当成 `0x0324A158` 数组长度进行越界扫描/写入；再越界 1 格（`A958[258]`）即直接踩中 `0x0324AD60`（`"camo"` 分组计数）。

---

## 未完全确定 / 待后续核查事项

1. `WeaponAttachment + 0x32`、`+0xE8`、`+0xEC` 及 `WeaponDef + 0x64F`（用于 `0x0052E780`）在反编译与汇编中的运行时语义已明确（`+0xE8` 为 `float` 弹匣倍率与 `1.0` 比较，`+0xEC` 为整数弹匣/备弹增量，`+0x32` 为布尔标志），但其对应的精确资产字段字符串名未在本次 `cspField_t` 搜索中完整导出，报告中相关字段名按字节偏移标注。
2. `0x004956DA` 附近 UIExpression 表项调用 `0x009735B0` 的具体前端表达式名字符串未逐项展开（紧邻 `"GetDLCNameForItem"`），已确认其通过 `0x004C0080` 读取 `WeaponDef+0x3CC`。
