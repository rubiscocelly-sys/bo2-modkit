# 归档研究：mod 新增武器装消音器时，枪声 / 枪口火光不生效（BO2 T6）

> **已解决**：根本原因是 **OAT 0.34.0** 把 `au_*_none` 的 `soundOverrides` / `effectOverrides` 位掩码写成 `0`，而 T6 引擎只检查 `attachmentUniques[0]`（`au_*_none`）上的这两个字段（对应 OAT PR #1090）。使用 **OAT 0.34.1+** 重新打包即可完全修复（已实测通过）。下文为当时的排查记录与初始假设（H1–H5 均已证伪），仅作问题排查与对照实验范式留档。

背景案例见 `cases/mp7.md`、`cases/acr.md`。

## 1. 现象描述

在《黑色行动2》多人（Plutonium T6，离线/LAN）里，用 `mod.ff` 新增的武器（如移植的 MW3 武器 `mp7mw3_mp`、`mw3_acr_mp`）装上消音器后：
- **生效**：消音器模型、挂载位置、au 里的动画名；
- **不生效**：消音枪声（au 里的 `fireSound` / `fireSoundPlayer`）、消音枪口火光（au 里的 `viewFlashEffect` / `worldFlashEffect`）—— 仍是未装配件时的普通枪声和枪本体的火光。

同样的配件，**BO2 原版武器**（如原版 `mp7_mp`）装消音器是正常的：消音枪声 + 只有黑烟没有火光（特效 `weapon/muzzleflashes/fx_muz_silencer_md`）。

## 2. 实验环境与约束

- 游戏：Plutonium T6 客户端，引擎二进制位于 `<BO2_GAME>`，mod 位于 `%LOCALAPPDATA%\Plutonium\storage\t6\mods\mp_<名>\`（`mod.ff`、`mod.iwd`、`mod.json`），主菜单 MODS 加载，同时只能加载 1 个 mod。
- 游戏运行期间不要替换正在使用的 `mod.ff`（再次载入会崩溃）；修改后关闭游戏再重新安装测试。
- 优先从数据层（`mod.ff` 资产/OAT 打包格式）与脚本层（GSC）定位，仅在必要时做静态二进制分析。

## 3. 已确认的实测与回读事实

### 3.1 受影响的资产
- 武器文件 `mp7mw3_mp`（1027 字段，整份复制 BO2 `mp7_mp` 后修改名称 / 图标 / 模型 / 动画 / 时间 / 数值 / 声音别名）。
- 配件文件 `attachmentunique`（简称 au）`au_mp7mw3_*`，共 15 个，列在武器的 `attachmentUniques` 字段里（顺序同原版 `au_mp7_*`）。BO2 原版 MP7 的**每个** au 都重复写了 `fireSound` / `fireSoundPlayer` / `viewFlashEffect` / `worldFlashEffect`（普通 au 写普通值，silencer au 写消音值）；ACR 参照的 hk416 的非消音 au 这些字段是空的。
- 原版 `au_mp7_silencer` 与 `au_mp7mw3_silencer` 逐字段对比：只有动画名、`fireSound(Player)` 别名、`worldModelOffset` 不同，**火光字段完全一致**（`viewFlashEffect = weapon/muzzleflashes/fx_muz_silencer_md`，`worldFlashEffect = ..._3p`）。
- 用 OAT `Unlinker` 从 `mod.ff` 读回 `au_mp7mw3_silencer`：文本字段值正确。
- 声音库：mod 自带 `mpl_mp7_mw3.all`（`.sabl`），控制台日志有 `Adding prioritized sound bank "mpl_mp7_mw3.all" from zone "mod"`，普通开火别名能正常播放，说明声音库本身被正确加载。

### 3.2 对照实验
1. **红点镜替换实验**：把 `au_mp7mw3_silencer` 的 `viewModel` / `worldModel` 临时改成 `t6_attach_optic_reflex_view/_world`，装消音器 → **枪上出现红点镜**。⇒ 该 au 确实被引擎选中并应用了模型和偏移。
2. **原版配件实验**：把武器 `attachmentUniques` 里的 `au_mp7mw3_silencer` 换成**原版** `au_mp7_silencer`（引用，不打包），装消音器 → **仍是普通枪声 + 枪本体的原火光**。⇒ 当时据此怀疑与单个 silencer au 内容无关（实际根因在 `au_*_none` 槽的位掩码被 OAT 0.34.0 清零）。
3. 补充观察：原版 MP7 正常开火有「火光 + 黑烟」，装消音器后只有黑烟；新武器装消音器后仍是原火光。
4. 同样现象在 ACR 移植武器上复现。

### 3.3 最终定位与验证方法
- **真因**：T6 引擎读取配件声光覆盖前，会先检查武器 `attachmentUniques[0]`（即 `au_*_none`）结构体内偏移 `+0xFC`（`soundOverrides`）和 `+0x138`（`effectOverrides`）的汇总位掩码。OAT 0.34.0 打包时把这两个字段写为 `0`，导致引擎直接跳过所有兄弟 au 的声音与特效覆盖。
- **修复**：升级到 **OAT 0.34.1+** 重新打包（`tools/MW3Port/build_mod.py` 与 WeaponForge 已默认适配）。
- **验证**：解包检查 `au_*_none` 二进制结构中 `+0xFC` / `+0x138` 是否已包含所有兄弟 au 对应的标志位。

## 4. 曾排查的旧假设（已证伪，供参考）

- **H1（已证伪）**：怀疑引擎只在启动时合并原版武器的 `WeaponVariantDef` 缓存，对 mod 新增武器跳过合并。
- **H2（已证伪）**：怀疑 au 与武器不在同一个 zone 导致未合并。
- **H3（已证伪）**：怀疑枪声按武器名规则动态派生而非读取 au 字段。
- **H4（已证伪）**：怀疑 `silenced` 标志触发按武器名白名单。
- **H5（已证伪）**：怀疑 GSC / CSC 层按武器名特殊处理消音器。

## 5. 相关工具路径

- 构建脚本与配件生成：`tools/MW3Port/build_mod.py`、`tools/MW3Port/attachments.py`、`tools/MW3Port/sounds.py`
- 消音器全武器模型与音效研究：`tools/MW3Port/research/silencer_1202/`
- GSC 语法检查：`tools/gsc_check.py`（配合 `gsc-tool`）
- 内存补丁参考（仅离线/LAN 极端场景，非本问题所需）：`plugins/PoolExpand/`
