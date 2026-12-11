# WeaponLimit — `weapon` / `attachmentunique` / 去重表上限静态逆向

本目录记录对 `games\t6mp.exe` 武器注册管线、256 武器硬上限与三张 `[256]` 武器去重表越界问题的三轮静态逆向报告与复现脚本。基于本结论实现的运行时补丁位于 [`plugins/PoolExpand/`](../../plugins/PoolExpand/README.md)（r5369 推荐 [`poolexpand_wt`](../../plugins/PoolExpand/r5369_plugin/README.md)）。

## 1. 结论总览

| 项 | 结论 | 状态 |
|---|---|---|
| `attachmentunique` | 位于 `pool[30]`，原版上限 **2048**，不是瓶颈（旧文档误将 `pool[48]` `scriptparsetree` 认成它） | 静态确认 |
| 已注册武器序号 | **8 位硬上限（≤ 256）**，深入网络字段、configstring 与位图，不可扩容 | 静态确认；实测 222/256 |
| 3 张去重表（弹匣 / 弹药 / 共享弹药上限） | 原版 `[256]` 无越界检查；多武器合集加载时弹匣表最先溢出（262 > 256）并踩踏相邻选项计数区；由 `PoolExpand` `weaptables` 重定位至 `[4096]` | **已实现并实测通过** |
| 只读监视器 | `PoolExpand` 日志 `weaplimit` 行，每 2 秒记录一次武器与三表计数 | 已实测 |
| 名片 Hexed | 搬迁三表后依然出现，确认与弹匣表越界无关（根因另见 [`tools/CallingCard/README.md`](../CallingCard/README.md)） | 已另行定位并修复 |

## 2. 文档与复现环境

### 报告索引
- [`REPORT.md`](REPORT.md)：第一轮 — 武器注册机制、`[256]` 去重表与 Plutonium 池差异
- [`REPORT_r2a_register.md`](REPORT_r2a_register.md)：第二轮 A — 注册时机与三张去重表详细写入路径
- [`REPORT_r2b_bitwidth.md`](REPORT_r2b_bitwidth.md)：第二轮 B — 8 位位域、netfield、`CS_WEAPONS` 配置串与存档结构
- [`REPORT_r3_relocate.md`](REPORT_r3_relocate.md)：第三轮 — 三张 `[256]` 去重表重定位可行性与全部 27 + 16 处补丁地址清单

### 复现依赖与输入
- **输入二进制**（用户自行从正版 BO2 目录提供）：`<BO2_GAME>\games\t6mp.exe`（通过 `tools/paths.py` 或 `BO2_GAME` 配置）。
- **Python 依赖**：Python 3.10+；基础扫描脚本仅用标准库，部分反汇编验证脚本需 `pefile` 与 `capstone`（`pip install pefile capstone`）。
- **可选反汇编工具**：`r2b/` 与 `r3/` 的部分脚本调用 Kuna CLI（可通过 `BO2_KUNA` 或 `tools/config.local.json` 的 `kuna` 项配置，见 [`SETUP.md`](../../SETUP.md)）。
- **脚本目录**：`analyze_weaplimit.py`、`probes/`、`r2a/`、`r2b/`、`r3/`。

```powershell
# 运行第一轮基础静态扫描（纯 Python 标准库）
python -I tools/WeaponLimit/analyze_weaplimit.py
```

---

## 3. 核心技术结论

1. **`attachmentunique` 不是瓶颈**：位于 `pool[30]`，原版上限 2048；此前误记的 1024 实际是 `pool[48]`（`scriptparsetree`）。
2. **武器主序号 8 位（≤ 256）是硬上限**：
   - `BG_GetWeaponVariantDef`（`0x5C35B0`）与 `BG_GetWeaponDef`（`0x5225F0`）均执行 `and eax, 0xff`；
   - 注册函数 `0x955D60` 唯一调用点为 `0x69956E`，序号截断到 8 位写入 `0x0324CD88[256]`，超 256 会绕回覆盖 0 号槽；
   - Plutonium 将 `weapon` XAsset 池扩到了 512，因此 fastfile 加载阶段不报错，但进图注册仍受 256 限制。
3. **哪些资产占用武器序号**：
   - 开局 `0x51EB90`（服务端 `0x4DB493` / 客户端 `0x5CFE24`）遍历 `statstable` 武器组，将每把枪连同 `altWeapon`（`gl_` / `sf_` / `dualoptic_` 等）全部注册——**写入 `statstable` 的武器无论是否装备都会占位**；
   - GSC `precacheitem` / `giveweapon` 仅在关卡初始化阶段注册；
   - 仅打包进 `.ff` 但既不在 `statstable` 又未被脚本引用的 weapon 资产**不占序号**。
4. **3 张 `[256]` 去重表均无边界检查**：
   - `0x0324A158`（计数器 `0x0324AD58`）：按 `sharedAmmoCapName` 去重；
   - `0x0324A558`（计数器 `0x0324A154`）：按 `ammoName` 去重；
   - `0x0324A958`（计数器 `0x0324A150`）：弹匣表。每把枪按 `clipName` 占一格，且每个修改弹匣的配件组合也会额外占一格；`0x525260` 遍历 63 个配件时三处 `mov [esi*4+0x324A958]` 均无上限检查。
   - 弹匣表越界后依次踩踏 `0x0324AD58`（共享弹药上限计数）、`0x0324AD60..AD74`（迷彩/贴纸/徽章/准星等选项计数）、`0x0324ADF0` 与 `0x0324BDE0`，典型症状是全局迷彩失效。
5. **武器主序号为何无法扩容**：
   - 完整 `Weapon` 网络字段仅 26 位（低 8 位为序号），`offHandWeapon` / `meleeWeapon` / `inventoryWeapon` 整个仅 8 位；
   - `CS_WEAPONS` 配置串仅占 `0x92A..0xA29` 共 256 个槽位，紧邻其他区段，且 `0xA81` 存在 256 位位图；全二进制约 114 处 `and 0xff` 截断。
6. **配装存档**：保存的是 `statstable` 的 `itemIndex`（非运行时武器序号），但 `itemIndex` 自身上限同样为 256（`0x323ED90`）。

---

## 4. 第三轮：三张去重表重定位结论（[`REPORT_r3_relocate.md`](REPORT_r3_relocate.md)）

- **可安全重定位，无硬卡点**：
  - 三个索引（WVD `+0x20C` clip / `+0x204` ammo，AU `+0x158` / `+0x154`，WeaponDef `+0x3D8` sharedcap）全程为 `int32`，不进入网络字段、configstring、demo 或存档。
  - BO2 的 `playerState` 弹药按持枪槽位 `ammo[15]` / `ammoclip[15]` 存储，不以 clip/ammo 序号作下标。
  - `clip` / `ammo` 两表注册完成后不再被读取；`sharedcap` 表运行时仅按 `WeaponDef+0x3D8` 读指针。
- **全部补丁点**（已对 `t6mp.exe` 独立全量扫描核对，无遗漏）：
  - 3 张表基址共 **27 处**：`0x0324A158` ×9、`0x0324A558` ×8、`0x0324A958` ×10；
  - 3 个计数器共 **16 处**：`0x0324A150` ×5、`0x0324A154` ×7、`0x0324AD58` ×4；
  - 全部为精确基址引用，无 `base + offset` 形式。
  - 初始化函数 `0x6BF980`；写入函数 `0x486710`、`0x525260`、`0x488820`、`0x5E8D20`、`0x624D20` 均无上限检查。

---

## 5. 实测数据与重定位验证

- **补丁前**（多武器合并包，两局采样）：
  - `weapons = 221 / 222`、`clip = 261 / 262`（**越界 5–6 格**）、`ammo = 195 / 196`、`sharedcap` 被指针值踩踏（`491337536` / `491343980`）。
- **启用 `weaptables` 重定位后**：
  - `poolexpand` 日志显示 `weaptables status: active (capacity=4096)`；
  - 实测计数 `weapons=222/256`、`clip=262/4096`、`ammo=196/4096`、`sharedcap=18/4096`，越界完全消除，迷彩与准星恢复正常。
- **控制武器序号在 256 以内的实用技巧**：在 `statstable` 中移除不必要的全自动枪选择开火变体（`sf_*`）与双倍镜变体（`dualoptic_*`），可显著释放已注册武器槽位。
