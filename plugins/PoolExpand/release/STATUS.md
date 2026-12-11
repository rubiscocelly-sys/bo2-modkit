# PoolExpand 最终结论（2026-11-13，实机验证通过）

## 1. 一句话结论

**`mp_weaponforge`（多人物合集）现在能正常进 `mp_village`，能看见人物。
真因有两个，缺一不可：**
1. **material 池 4992 装不下 5194 个材质**（image 池 5376 也装不下 6020）—— 池要扩；
2. **引擎里还有一个「材质指针表 `Material* g_materialTable[4992]`」**（`0x35A9380`），
   以材质序号做下标。只扩池不扩这张表，第 4993 个以后的材质会**越界写穿**后面的全局变量，
   之后某处读到垃圾当材质指针 —— 这就是 `0x0073FA03` 崩溃的真正原因。

**只做第 1 步会崩（实测 4 次）；两步都做，进图正常（实测通过）。**

---

## 2. 最终生效的补丁集（P0–P6）

| # | 目标 | 内容 |
|---|---|---|
| P0 | `0xD4AFF0` / `0xD4AFE8` | 池大小表：image 5376→10752、material 4992→9984 |
| P1 | `0xD4B3B0` / `0xD4B3A8` | 池指针表：指向 `VirtualAlloc` 的新内存 |
| P2 | `0x4DEC10` | image 条目 getter（写死 `0x150E9E4+i*0x50`）→ 原地 16 字节改写 |
| P3 | `0x5F2390` | image 容量 getter（`mov eax,0x1500`）→ `mov eax,[0xD4AFF0]` |
| P4 | `0x65AB90` | image 字段 getter（写死 `0x150EA08+i*0x50`）→ 原地改写 |
| P5 | `0x734B6E` | material 守卫立即数 4992 → 9984 |
| **P6** | **`0x35A9380` 表 + 11 处引用 + `0x712871` 容量** | **材质指针表搬到 `VirtualAlloc` 的新内存，容量同步 4992→9984** |

P6 的 11 个引用点（逐个改写成新地址，写前校验原值必须等于 `0x035A9380`）：

```
0x712876  0x712883  0x72E6C1  0x7349B6  0x734B53  0x7375C9
0x7434A1  0x74B465  0x77EC6F  0x77ED22  0x77EF83
容量常量：0x712871  push 0x1380  ->  push 9984
```

---

## 3. 排障过程（按时间顺序，含关键证据）

1. **写入路径**：r4047 没有可用的插件系统（`0x138DE8C0` 全二进制 0 引用、无 `fs_plugins`、
   控制台无 `loadplugin`、`console.log` 从无 `scanning "…" for plugins...`）。
   引擎不是独立进程，是被手工映射进 `bin4047\plutonium-bootstrapper-win32.exe`，
   所以改用 **`faultrep.dll` 代理**，放在 **`bin4047\`**（宿主 exe 目录）。
2. **时机**：代理被加载时 `DB_Init` 还没跑（日志 `state: fresh (not initialized yet)`），
   正是想要的时刻。
3. **扩池生效**：`mp_castaway` 正常、无缺图。
4. **但 village 仍崩**：崩溃时 image 还剩 4732、material 还剩 4790 → **不是容量问题**。
5. **分流实验**：原版 `mp_village` 不崩 → 与 mod 相关。
6. **崩溃现场**：`eip 0x0073FA03`、`edi = ebx = 0x13D8`（小整数当指针）。
   把 `edi` 当索引去 5 个池里查名字 → `material[5080] = "mc/mtl_c_usa_mp_seal6_lmg_upper_thermal"`。
7. **定位结构**：`0x73FDE0` 用比较器 `0x73FB10` 对 `0x35A9380` 的数组排序；
   该数组是**按材质序号索引的材质指针表**，容量 4992，计数在 `0x35AE184`。
8. **证实越界**：崩溃时该数组的计数 = **5080 > 4992** → 越界 88 个 dword，
   踩坏后面的全局变量（其中一个被当成指针读到 0x13D8）。
9. **修复**：P6 把表搬走并扩容 → 进图正常。

---

## 4. 为什么之前「只扩池」会崩

原版代码用 `0x734B6C: cmp eax,4992 ; jne ok ; Com_Error("Too many unique materials (%i or more)")`
在越界**之前**报错退出。P5 把这句话改成 9984 之后，守卫不再拦 4992，
于是 `0x734B53: mov [eax*4+0x35A9380], ebx` 直接写穿静态数组 —— **静默内存破坏**。

教训（值得写进项目笔记）：**扩容某个池之前，除了查「有没有代码写死旧容量」，
还要查「有没有以池序号为下标的静态数组」。**

---

## 5. 实机验证记录

| 场景 | 结果 |
|---|---|
| 原版 `mp_castaway` | 正常 |
| 原版 `mp_village` | 正常 |
| weaponforge + `mp_castaway` | 正常 |
| weaponforge + `mp_village`（**原崩溃点**） | **正常，能看见人物**（2026-11-13 23:43） |

崩溃时各池占用（修复前采样，说明余量充足）：

| 池 | 容量 | 已用 |
|---|---|---|
| image | 10752 | 6020 |
| material | 9984 | 5194 |
| xanim | 10400（Plutonium 自己扩的） | 4372 |
| xmodel | 2800（Plutonium 自己扩的） | 1156 |

---

## 6. 后续验证（2026-11-14 用户实测，全部完成）

- 其余大图 `mp_vertigo` / `mp_frostbite` / `mp_takeoff` / `mp_nightclub` / `mp_slums` / `mp_raid`：全部正常，`console.log` 无 Exceeded / 崩溃，×2 够用。
- 多队模式（TDM，最多 6 队，`faction_multiteam_*`）和整局打完 + 换图 + 重开：正常。
- 材质超过 9984 时 P5 守卫会**干净地** Com_Error，不再崩。
- 2026-11-21 换回纯 PoolExpand 版后尚未复测（见第 7 节）。

---

## 7. 部署与还原

```
<BO2_GAME>\bin4047\faultrep.dll    代理 + 全部补丁 + 崩溃记录器（md5 ddd2ff44691148e244a9f05f1fe8fad4，与 release\faultrep.dll 相同）
<BO2_GAME>\bin4047\poolexpand.ini  image×2 material×2, dry_run=0
```

- **只能放在 `bin4047\`**（宿主 exe 目录）。放 `games\`、`Plugins\`、`storage\t6\plugins\`、`%LOCALAPPDATA%\Plutonium\plugins` 都无效（实测）；
  早期曾在 `games\` 放过「保险副本」，2026-11-13 已全部清掉，`games\faultrep.dll` 现在不存在，不要再放。
- **exe 文件一个字节都没改**；还原 = 删掉 `bin4047\faultrep.dll`（`poolexpand.ini`、`poolexpand.log` 可一起删）。
- 日志：`bin4047\poolexpand.log`（每次启动覆盖，上一次留 `.log.1`）。
- 只想验证不写内存：`poolexpand.ini` 里 `dry_run=1`。
- **2026-11-21**：`bin4047\faultrep.dll` 曾被换成 PhysForge（运行时物理实验）版本；PhysForge 已作为失败的研究存档
  （历史归档），现已换回本目录 `release\faultrep.dll` 的纯 PoolExpand 版。换回后还没进游戏确认过
  （下次开游戏看 `poolexpand.log` 里补丁是否全部写入、进 `mp_village` 是否正常）。
- 这是改内存的补丁，只靠 Plutonium 离线用（r4047 带 VibeCheck 反作弊，**不要联网**）；建议在系统防火墙对 `bin4047` 与 `games\t6mp.exe` 添加出站阻止规则，确保严格离线。

---

## 8. 已知的实现坑（下次别踩）

1. `find_pool()` 在 MSVC 优化下不可靠（返回 NULL / 野值），补丁逻辑一律用数组遍历。
2. 日志里的 `%u` 曾读到错栈槽，改为「写入后立即回读十六进制」，日志即内存真值。
3. `material` 守卫的立即数在 `0x734B6C+1`（`3D` 是 1 字节操作码），不是 `+2`。
4. 64 位 PowerShell 看不到 32 位进程的模块，自带 `build\modlist.exe` 查。
5. 静态数组的 dword 引用（`push imm32` / `mov reg,[reg*4+disp]`）改写 displacement 不会破坏指令长度。

---

## 9. 2026-11-23 补充：`weapon` (256) / `attachmentunique` (1024) 同类静态上限

- **现象**：49 个 mod 全量合并进 `mp_weaponforge` 后，`weapon` 达 `258 / 256`、`attachmentunique` 达 `1036 / 1024`（原版 MP 基线 176 / 520；`t6mp.exe` 池表 `0x00D4AFD0` 中 `pool[25]=256`、`pool[48]=1024`）。
- **机制（与 `g_materialTable` 同源）**：Plutonium 扩过 XAsset 池分配，加载时不报 `Exceeded limit`，但游戏内按原版 256 / 1024 写死的静态数组发生静默越界，踩穿相邻 `weaponOptions` 内存，表现为 `GetWeaponOptionImage(nil, 45/47)` 返回 `nil`（`classpreview.lua:175` 报 `LUI_ERROR` / 预览棋盘格）且全局所有枪（原版 + mod）局内迷彩全部失效。
- **决策**：`weapon` / `attachmentunique` 索引深入引擎网络与位域结构，**不做 PoolExpand 内存补丁**；改为构建纯武器轻量化合集 `mp_mw3_weapons_lite`（去全自动 `sf_*` 与全部 `dualoptic_*`，压至 `228/256` 与 `992/1024`），**2026-11-24 用户实测通过**。详情见 `tools/WeaponForge/DEV_NOTES.md` §5。

---

## 10. 2026-11-24：XAssetEntry 全局条目池（XASSET_ENTRY_POOL_SIZE）38400 -> 65536（已实测）

- 起因：合并后的 `mp_weaponforge`（约 6600 资产）进 `mp_overflow` 报 `Could not allocate asset - increase XASSET_ENTRY_POOL_SIZE`。
- 结构：条目数组 `0x14342E0`，16 B/条；`nextHash +0xA`、`nextOverride +0xC`、`db_hashTable 0x131D740`（38400 桶）都是 **u16 下标，0 = 空** → 硬上限 65536 槽（65535 可用）。哈希表不动。
- 补丁：33 处 `.text` 引用（31 处基址 + init 循环终点 `0x95FF0` + 末项 `0x14CA2D0`），清单见 `patchlist.md` §9，逆向报告 `..\entrypool\REPORT.md`（脚本 `analyze_entrypool.py` 可复现）。`0x14342DC` 是另一个全局变量，不要改。
- 校验失败时只跳过 entrypool，image/material 照常扩（独立容错逻辑）。
- Plutonium bootstrapper 里只有 `listassetpool` 控制台命令缓存了旧基址 → 扩容后该命令可能显示空，正常游戏不受影响。
- ini：`[entrypool] size=65536`；`size=0` + `multiplier=1` 即关闭。**注意代码里 size 的默认值也是 65536，旧 ini 没有该段时同样会启用。**
- 构建：`release\build\faultrep.dll`（源码位于 `release/src/`）；`release\faultrep.dll` 仍是旧版 ddd2ff44…，实测通过后再替换。
- 2026-11-24 已部署：`bin4047\faultrep.dll` = build 版（md5 b77353ba2deb94990b77dc3e4d75b51b），`bin4047\poolexpand.ini` 加了 [entrypool]。还原：拷回 `release\faultrep.dll` + `release\poolexpand.ini.bak_1124`。
- 2026-11-24 第一次实测：仍报 XASSET_ENTRY_POOL_SIZE。log 里 `entrypool verification: ok` 但没有任何 entrypool 写入行 → 补丁根本没执行。根因是**原版 PoolExpand 就有的老 bug**：`init_fn_t` 声明成 `__stdcall`，而游戏的池 initFn（`0x7FEBB0`/`0x7FEC30`）是 cdecl（裸 `ret`），每调一次栈上多留 8 字节；`apply_patches` 用 ebp 帧所以能正常返回，但之后所有 esp 相对的局部变量都错位 16 字节 —— 这就是 §8 第 1 条「find_pool 不可靠」、log 里 `img=00000000 mat=00000001` 的真相，`entry_want` 也读成了 0。image/material 补丁靠全局 `g_pools` 驱动才幸免。已改成 `__cdecl`，回读确认调用后有 `add esp,0x1c`。新构建 md5 5120a9deeedf918bc5265596d55c1ee1，已部署到 bin4047，**2026-11-24 用户实测通过**（mp_weaponforge + mp_overflow 正常，log `entrypool: 38400 -> 65536`）。`release\faultrep.dll` 已换成此版，旧版与 .bak_1124 归档留存。

---

## 11. 2026-11-25：只读武器计数监视器 weaplimit（已部署，2026-11-25 实测工作正常）

- 新增后台线程，每 2 s 读 `0x0324D990`(+1=武器数) / `0x0324A150`(弹匣表) / `0x0324A154`(弹药表) / `0x0324AD58`(共享弹药上限表)，变化时写 `weaplimit ...` 行，≥240 标 WARN、>256 标 OVERFLOW、`0x0324AD58`>0x10000 标 STOMPED；新一局重置时打上一局 peak。严格只读（反汇编确认只有 4 条 `mov reg,[addr]`）。ini `[weaplimit] monitor=1 interval_ms=2000`，缺段默认开启。背景见 `tools/WeaponLimit/README.md`，说明见 `patchlist.md` §10。
- 部署：`bin4047\faultrep.dll` = `release\build\faultrep.dll`（md5 a708840c50ec817be86bea2c9e5e8057）。还原：拷回 `release\faultrep.dll`（5120a9de…，上一个实测版）。实测通过后再把 build 版替换进 `release\`。
- 实测（两局）：weapons 221/222，clip **261/262（越界）**，ammo 195/196，sharedcap 被踩。详见 `tools/WeaponLimit/README.md`「实测计数」。

## 12. weaptables：三张 [256] 武器去重表搬迁（2026-11-25，已编译，未部署、未实测）

- 补丁内容：`apply_weaptables()` 在 DllMain 里、`apply_patches()` 之后执行，和其它补丁互不影响。它把 `0x0324A158` / `A558` / `A958` 三张表搬到 `VirtualAlloc` 分配的 `[capacity]` 数组，共改 27 处 disp32；3 个计数器留在原地址。详见 `patchlist.md` §11 和 `tools/WeaponLimit/REPORT_r3_relocate.md`。
- 核对与安全：已对 `t6mp.exe` 逐个核对全部 27 个 VA 均等于旧基址且无遗漏引用，并实现「写到一半失败即整体回滚」。
- 安全条件：任何一处校验不过、计数器或表[0] 不是 0（表已初始化）、`dry_run=1`，都会整体跳过，日志里记 `weaptables: SKIPPED (...)`。
- ini 开关：`[weaptables] relocate=1`、`capacity=4096`（夹在 512..16384）。监视器会按 capacity 显示上限。
- 产物：`build\faultrep.dll`，md5 b6264e3b7669160802bd473d85595f61。
- 还原：在 ini 里写 `relocate=0`，或换回监视器版 DLL（a708840c…）。
- 后续：5 个写入函数还没有上限守卫。
- **2026-11-25 已部署**：`bin4047\faultrep.dll` 换成 b6264e3b…（weaptables + 监视器版），游戏内还没实测。`release\faultrep.dll` 换成实测过的监视器版 a708840c…，旧的稳定版 5120a9de… 归档留存。还原：把 `release\faultrep.dll` 拷回 bin4047。
- **2026-11-25 实测（1 局）**：weaptables active，clip=262/4096、sharedcap=18（恢复正常）；迷彩、准星正常；名片仍不正常（另有原因）。
