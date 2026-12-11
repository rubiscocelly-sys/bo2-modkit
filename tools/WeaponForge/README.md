# WeaponForge — BO2 武器属性修改与 Mod 合并打包器

> 面向《使命召唤9：黑色行动2》（Plutonium T6 多人模式）的图形化 / 命令行武器属性编辑器与综合 Mod 合并工具。所有改动均以独立 Plutonium mod（`mp_weaponforge`）构建，不修改任何原版游戏文件，不读写游戏内存。

- 详细界面操作说明：[`使用说明.txt`](使用说明.txt)
- 内部构建机制与字段研究笔记：[`DEV_NOTES.md`](DEV_NOTES.md)
- 引擎硬上限与加载规则：[`docs/limits.md`](../../docs/limits.md) · [`docs/loading_rules.md`](../../docs/loading_rules.md) · [`docs/pitfalls.md`](../../docs/pitfalls.md)
- 关联工作流 Skill：[`skills/bo2-mw3-weapon-port/SKILL.md`](../../skills/bo2-mw3-weapon-port/SKILL.md) · [`skills/bo2-weapon-camo/SKILL.md`](../../skills/bo2-weapon-camo/SKILL.md)

---

## 1. 用途

- **武器属性编辑**：解析原版 172 把武器、502 个配件组合（`attachmentunique`）与 48 个配件定义，支持图形界面单枪/批量修改伤害、射程、后坐力、弹匣、换弹、双持同步（右手自动同步左手）以及约 1000 个原始字段。
- **综合 Mod 合并**：BO2 同一时间只能加载 1 个 mod。WeaponForge 可将已构建的自定义人物（`CharForge`）、第一人称武器动作包（`AnimForge`）、外部武器/迷彩/地图 mod、自定义名片与徽章、狙击镜细圆框合并打包为同一个 `mp_weaponforge`，并自动处理 `mp/statstable.csv` 三方合并、`mod.str` 本地化合并、迷彩槽传播，以及将多套武器音效库合并为单个 `mpl_merged.all.sabl`（规避 32 个 soundbank 引擎上限）。
- **玩法微调（可选开关）**：无限冲刺（含可选人机生效）、食腐鸟补下挂榴弹 & 爆炸击杀掉包、扩容+快速弹匣同装、双持手枪+6 种配件同装（需带「副武器枪手」通配符）、握把效果增强等。
- **武器合集构建**：提供 `collection.py`（按武器类型合集打包）与 `build_lite.py`（纯武器轻量化合集 `mp_mw3_weapons_lite`，剥离全自动选择开火与混合瞄具以控制在 256 武器上限内）。

---

## 2. 依赖与环境

前置总配置见 [`SETUP.md`](../../SETUP.md)。本工具所需依赖：

- **Python 3.10+**（Windows 官方版，需包含内置 `tkinter`）
- **Python 第三方库**：`Pillow`（缩略图、名片/徽章、狙击镜贴图处理与无界面 CLI 均需要；`pip install Pillow`）
- **OpenAssetTools 0.34.1+（强制要求）**：
  - 必须在 `tools/config.local.json` 设置 `"oat_341"`（或环境变量 `BO2_OAT_341`），也可直接在 `tools/WeaponForge/config.json` 中留空以自动继承 `tools/paths.py` 的 `OAT_341`。
  - **切勿使用 OAT 0.34.0 构建武器**：0.34.0 会将 `au_*_none` 的 `soundOverrides`/`effectOverrides` 写成 `0`，导致所有消音器等配件的枪声与枪口火光覆盖失效。
- **正版 BO2 安装目录**：通过 `tools/config.local.json` 的 `"game"` 或环境变量 `BO2_GAME` 配置（运行 `python tools/paths.py` 确认 `GAME`、`ZONE_ALL`、`OAT_341` 均为 `ok`）。

---

## 3. 用户自备输入与首次初始化

本仓库**不包含**任何游戏原版解包数据、第三方二进制或作者个人 mod/人物清单。克隆后按以下说明准备本地输入：

| 本地文件 / 目录 | 作用 | 获取方式 |
|---|---|---|
| `tools/WeaponForge/vanilla/` | 原版 BO2 武器/配件/表缓存（约 733 文件） | **自动生成**：首次启动 GUI（或运行 `forge_core.py --selftest`）时自动调用 OAT `Unlinker.exe` 从你的 `<BO2_GAME>\zone\all\common_mp.ff` 与 `patch_mp.ff` 导出（约 1 分钟）。删除该目录可强制重导。 |
| `tools/WeaponForge/profile.json` | 当前修改方案与合并勾选列表 | 仓库附带**空白脱敏模板**（`merge_mods: []`、`characters: []`、`animpacks: []`，名片/徽章/狙击镜默认关闭）。在 GUI 修改或勾选已安装的 mod 后自动保存。 |
| `tools/WeaponForge/collections.json` | MW3 八大武器合集分组清单 | 仓库保留标准 MW3 分类映射（不含私有或人物列表）。使用 `collection.py` / `build_lite.py` 前，须先用 [`tools/MW3Port`](../MW3Port/README.md) 从你自己的正版 MW3 构建对应的单枪 mod。 |
| `tools/WeaponForge/scope/images/*.dds` | 狙击镜细圆框原版底图（7 张） | 仅在开启「狙击镜细圆框」时需要。使用 OAT `Unlinker.exe` 从你的 `<BO2_GAME>\zone\all\patch_mp.ff` 与 `common_mp.ff` 导出 `scope_overlay_{ballista,dsr50,envg_ir,specter,svu,vzoom,xpr50}_1024.dds` 放入该目录。 |
| `tools/WeaponForge/cards/*_src.png` | 自定义名片 / 徽章源图 | 仅在开启「名片 / 徽章」时需要。在 GUI 右侧栏选择你自己的图片（名片建议 4:1，徽章建议透明底 PNG），或将自备源图放入 `tools/CardTest/`。 |

> 导出狙击镜原版底图示例命令（PowerShell）：
> ```powershell
> # 将 <OAT_341> 和 <BO2_GAME> 替换为你的实际路径
> & "<OAT_341>\Unlinker.exe" --image-format DDS --include-assets image -o "<TEMP_DUMP>" "<BO2_GAME>\zone\all\patch_mp.ff" "<BO2_GAME>\zone\all\common_mp.ff"
> # 从 <TEMP_DUMP>\images\ 复制 7 张 scope_overlay_*_1024.dds 到 tools\WeaponForge\scope\images\
> ```

---

## 4. 常用命令

```powershell
# 1. 启动图形界面（或直接双击 tools\WeaponForge\启动修改器.bat）
python tools\WeaponForge\WeaponForge.pyw

# 2. 离线自测（构建但不安装，首次运行会自动导出 vanilla\）
python -I tools\WeaponForge\forge_core.py --selftest

# 3. 无界面按 profile.json 构建并安装到游戏（安装前必须完全关闭游戏与 Plutonium）
python -I -X utf8 tools\WeaponForge\rebuild_cli.py

# 4. 列出 / 构建 MW3 武器合集（需已先通过 MW3Port 构建对应单枪 mod）
python -I tools\WeaponForge\collection.py list
python -I tools\WeaponForge\collection.py build mp_mw3_rifles --install
python -I tools\WeaponForge\collection.py build mp_mw3_rifles --only mp_acr_mw3,mp_m4_mw3 --install

# 5. 构建纯武器轻量化合集 mp_mw3_weapons_lite（仅输出到 build_lite\，不改动 profile.json）
python -I -X utf8 tools\WeaponForge\build_lite.py
```

---

## 5. 输出产物

- **Mod 目录**：`<BO2_GAME>\storage\t6\mods\mp_weaponforge\`
  - `mod.ff`（资产主包）、`mod.iwd`（合并的贴图，仅在含自建贴图时生成）、`mod.json`（描述自动截短至 <120 字符避免撑爆游戏弹窗）
  - `*.sabl`（合并音效库 `mpl_merged.all.sabl` 等，同时复制到 mod 根目录与 `sound\` 子目录）
  - 若合并了自定义地图 mod，额外复制 `<map>.ff` 并记录在 `wf_mapzones.json`
- **按开关写入的全局 GSC 脚本**（`<BO2_GAME>\storage\t6\scripts\mp\`，仅在 `fs_game` 含 `mp_weaponforge` 时生效；取消勾选或移除 mod 时自动删除）：
  - `weaponforge_sprint.gsc`（无限冲刺）
  - `scav_tweak.gsc`（食腐鸟补下挂榴弹 / 爆炸掉包）
  - `weaponforge_dwvariant.gsc`（双持 + 6 配件 `+` 变体重写）
  - `charforge.gsc`（合并人物时由 `CharForge\charpack.py` 生成）
- **Plutonium r5369 同步**：若使用官方 r5369（LAN 模式），每次改动全局脚本后需执行 `python tools/r5369_sync.py` 将脚本推送至 `%LOCALAPPDATA%\Plutonium\storage\t6\raw\`（详见 [`SETUP.md`](../../SETUP.md)）。

---

## 6. 限制与注意事项

1. **武器与弹匣池上限**：BO2 引擎硬上限为 **256 个武器序号**（原版常驻 176，mod 净余约 80）与 **256 项弹匣去重表**。合并大量自定义武器时：
   - 武器序号总数必须控制在 ≤ 256（可用 `build_lite.py` 裁掉全自动选择开火与混合瞄具释放槽位）；
   - 弹匣组合超过 256 项会踩坏相邻迷彩计数，需在**离线 / LAN 模式**下自行从源码编译并加载 [`plugins/PoolExpand`](../../plugins/PoolExpand/r5369_plugin/README.md)。详见 [`docs/limits.md`](../../docs/limits.md)。
2. **安装前必须彻底关闭游戏与 Plutonium**：游戏运行期间替换正在加载的 `mod.ff`，再次载入该 mod 会直接崩溃。
3. **切勿删除整个 mod 文件夹**：游戏把配装与战绩存档保存在 mod 目录（或 r5369 的 `players\mods\<mod>\`）中；卸载时请使用界面「从游戏移除」或只删除 `mod.ff`、`mod.iwd`、`mod.json`、`*.sabl`。
4. **DSR 50 特殊说明**：Plutonium 客户端会在加载时修补原版 DSR 50 的部分数值，界面中的相关改动可能被覆盖。
5. **精简打包 vs 完整打包**：精简模式仅打包武器定义文本（外部合并资产、人物、动作包、名片/狙击镜等自有资产不会改为引用）；若遇模型丢失或贴图异常请切回完整打包。
