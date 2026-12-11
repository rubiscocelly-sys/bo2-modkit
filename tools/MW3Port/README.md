# MW3Port — MW3（IW5）武器移植到 BO2（T6）全流程工具链

> 将正版《使命召唤8：现代战争3》（IW5）多人模式武器（突击步枪、冲锋枪、轻机枪、狙击枪、霰弹枪、自动手枪、手枪与发射器）的第一人称/第三人称模型、原生动作、音效库（`.sabl`）、配件（含消音器与瞄具）、HUD 图标与数值完整移植为 BO2（T6）多人模式独立武器 mod。

- 完整工作流与避坑清单：[`skills/bo2-mw3-weapon-port/SKILL.md`](../../skills/bo2-mw3-weapon-port/SKILL.md)
- MW3 多人武器资产清点表：[`MW3_MP_WEAPONS.md`](MW3_MP_WEAPONS.md)
- 原始英文管线速查：[`README.txt`](README.txt) · 消音器规则：[`research/silencer_1202/SILENCER_TABLE.md`](research/silencer_1202/SILENCER_TABLE.md)
- 引擎硬上限与多武器注意事项：[`docs/limits.md`](../../docs/limits.md) · [`docs/pitfalls.md`](../../docs/pitfalls.md)

---

## 1. 用途

- 利用 MW3 与 BO2 第一人称手臂骨架（`viewmodel_base_viewhands`）同源同偏移的特性，**直接无损搬运 MW3 原生武器动画**（仅处理腰射 `tag_torso` 偏移折叠与开镜 `tag_ads → tag_torso` 转换），并自动补齐 BO2 专属的匍匐、快拔/快收、瞄具 ADS、选择开火与双瞄具动画。
- 端到端产出可直接加载的单枪 mod（`mp_<gun>_mw3`），并配合 [`tools/WeaponForge`](../WeaponForge/README.md) 的 `collection.py` 与 `build_lite.py` 合并为按枪种分类的合集或纯武器轻量化合集（`mp_mw3_weapons_lite`）。
- 架构说明：核心管线位于本目录顶层（`make_scene.py`、`bo2_only.py`、`attach_anims.py`、`pack_anims.py`、`verify_pack.py`、`build_mod.py`、`sounds.py`、`attachments.py`）；后续扩充的 44 把武器配置与音效定义位于 `smg_drafts/<gun>_build.py` 与 `smg_drafts/<gun>_sounds.py`，由 `smg_guns.py` 自动加载并注册到核心字典中。

---

## 2. 依赖与环境

前置总配置见 [`SETUP.md`](../../SETUP.md)。本工具所需依赖：

- **Python 3.10+** + `Pillow` + `numpy`（`pip install Pillow numpy`）
- **OpenAssetTools 0.34.1+（强制要求）**：配置于 `tools/config.local.json` 的 `"oat_341"` / 环境变量 `BO2_OAT_341`（0.34.0 会破坏消音器 `soundOverrides` / `effectOverrides`）
- **GrayWolf 0.13.0**（配置 `"graywolf"` / `BO2_GRAYWOLF`）：仅运行 `extract_fx.py --export` 导出 MW3 特效 JSON 时需要（OAT 不支持导出 IW5 `FxEffectDef`）
- **Blender**（推荐 4.x / 5.x）：在 `blender_build.py` / `blender_panel.py` / `blender_attach.py` / `blender_export.py` 中预览或微调第一人称动作与开镜准星对齐
- **同级仓库工具**：依赖同级 `tools/CharForge`（`t6ff`、`charpack`、DDS 编码）、`tools/AnimForge`（`qmath`、`xanim`、`vmpreview`）、`tools/Camo/shared/dxt.py` 与 `tools/WeaponForge`（`vanilla/` 与 `collections.json`）。

---

## 3. 用户自备输入与正版资产解包

本仓库**不包含**任何 MW3 或 BO2 原始游戏资产、参考解包文件（`ref/`）、衍生 CSV（`mw3_mp_weapons.csv`、`bo2_alias_templates.csv`）或音频文件。首次使用前需从你的正版游戏安装目录准备以下本地数据：

| 本地路径 / 配置项 | 内容说明 | 获取方法 |
|---|---|---|
| `<MW3_GAME>`（`config.local.json` `"mw3_game"`） | 正版 Steam MW3（IW5）安装目录 | 用于 `extract_fx.py` 与 `mw3_aliases.py` 读取 `zone\<lang>\common*.ff` 与 `main\iw_*.iwd` |
| `<IW5_DIR>`（`config.local.json` `"iw5"`） | 解包后的 MW3 资产库（`weapons/`、`xanim/`、`xmodel/`、`model_export/`、`images/`、`sound/`、`fx/`、`zone_source/`） | 1. 用 OAT `Unlinker.exe` 解包 `<MW3_GAME>\zone\<lang>\common_mp.ff` 与 `localized_common_mp.ff`（导出 weapons/xanim/xmodel/images/zone_source）；<br>2. 用 `python -I tools/MW3Port/extract_fx.py --export`（GrayWolf）导出 498 个 MW3 `fx/` JSON；<br>3. 从 MW3 `zone\<lang>\common.ff` / `localized_common_mp.ff` 与 `main\iw_*.iwd` 提取音频 `.wav` 至 `<IW5_DIR>\sound\`（可用 `mw3_aliases.py` 查询别名映射） |
| `tools/MW3Port/ref/` | BO2 参照枪材质/xmodel/glTF 模板（`acr_model_swap/`）与 MW3 统计 JSON（见 [`ref/README.txt`](ref/README.txt)） | 用 OAT `Unlinker.exe --model-format GLTF` 从 `<BO2_GAME>\zone\all\common_mp.ff` 导出 `hk416` / `usrpg` / `smaw` 材质、xmodel 与配件 glTF |
| `tools/MW3Port/bo2_alias_templates.csv` | BO2 原版武器音效别名行模板（供 `sounds.py` 与 `smg_drafts/*_sounds.py` 克隆参数） | 用 OAT `Unlinker.exe --include-assets soundbank` 从 `<BO2_GAME>\zone\all\common_mp.ff` 解包 `mpl_common.all.aliases.csv`，提取 `wpn_hk416_*` / `fly_hk416_*` 行保存为 `bo2_alias_templates.csv` |
| `tools/MW3Port/mw3_mp_weapons.csv` | MW3 多人武器清单 CSV | 准备好 `<IW5_DIR>` 后运行 `python -I tools/MW3Port/build_weapon_list.py` 自动生成 |
| 同级工具原版缓存 | `tools/WeaponForge/vanilla/`、`tools/AnimForge/stock/`、`tools/CharForge/templates/` | 分别按对应工具的 `README.md` 从你的正版 BO2 `common_mp.ff` / `patch_mp.ff` 导出 |

> 解包 MW3 `common_mp.ff` 示例命令（PowerShell）：
> ```powershell
> & "<OAT_341>\Unlinker.exe" -o "<IW5_DIR>" "<MW3_GAME>\zone\english\common_mp.ff"
> python -I tools\MW3Port\extract_fx.py --export
> python -I tools\MW3Port\build_weapon_list.py --check
> ```

---

## 4. 常用命令

### 单把武器完整构建流程（以 `acr` 为例）

```powershell
# 1. 可选：分析单枪 FX 映射
python -I tools\MW3Port\extract_fx.py --gun acr

# 2. 生成第一人称基础动作场景、BO2 专属动作与配件动画
python -I tools\MW3Port\make_scene.py --gun acr
python -I tools\MW3Port\bo2_only.py --gun acr
python -I tools\MW3Port\attach_anims.py --gun acr
python -I tools\MW3Port\attach_preview.py --gun acr

# 3. （可选）在 Blender 中预览或微调后导出 work\acr\edited.json：
#    SCENE_JSON = r'...\work\acr\scene.json' -> exec blender_build.py（N 面板 "MW3Port" 演示面板）
#    ADD_JSON   = r'...\work\acr\bo2_only.json' / attach.json -> exec blender_build.py
#    OUT_JSON   = r'...\work\acr\edited.json' -> exec blender_export.py

# 4. 打包 T6 v19 xanim 并校验正运动学误差（必须输出 ALL OK）
python -I tools\MW3Port\pack_anims.py --gun acr
python -I tools\MW3Port\verify_pack.py --gun acr

# 5. 构建并安装单枪 mod（安装前必须完全关闭游戏；--fx-shell 可选替换步枪弹壳模型）
python -I tools\MW3Port\build_mod.py --gun acr --install
```

### 批量工具与辅助脚本

```powershell
# 批量安装所有已配置的 MW3 单枪并自动触发合集构建（需先关闭游戏）
python -I tools\MW3Port\install_all.py

# 批量应用开镜准星高度修正
python -I tools\MW3Port\apply_ads_fix.py

# 查询 MW3 音效别名 -> wav / volume / pitch 映射
python -I tools\MW3Port\mw3_aliases.py "weap_acr.*"

# 生成 HUD 武器小图与 CaC 大图
python -I tools\MW3Port\hud_icons.py

# 使用 WeaponForge 将单枪合成八大武器合集（例如步枪合集）
python -I tools\WeaponForge\collection.py build mp_mw3_rifles --install
```

---

## 5. 输出产物

- `tools/MW3Port/work/<gun>/`：中间场景 JSON、`xanim/`、图标与基础武器文本。
- `tools/MW3Port/build/<gun>/zone_out/<mod>/`：`mod.ff`、`mod.iwd`、`mpl_<gun>_mw3.all.sabl`（同时提供 Unlinker 回读校验）。
- 运行 `--install` 时：
  - 若 `<mod>` 登记在 `tools/WeaponForge/collections.json` 中，默认安装到 `tools/WeaponForge/weapon_mods/<mod>/` 供合集打包使用；
  - 否则安装到 `<BO2_GAME>\storage\t6\mods\<mod>\`（不会删除玩家存档目录，只替换构建文件）。

---

## 6. 限制与注意事项

- **256 武器序号 / 256 弹匣去重表硬上限**：BO2 原版 MP 常驻 176 把武器，净余约 80 个槽位。安装多枪合集或 49 枪全集时：
  - 请使用 `tools/WeaponForge/build_lite.py`（剔除全自动选择开火 `sf_*` 与混合瞄具 `dualoptic_*`）把武器序号压在 256 以内；
  - 弹匣组合超 256 项会踩穿内存导致迷彩失效，离线/LAN 游玩需自行编译加载 [`plugins/PoolExpand`](../../plugins/PoolExpand/r5369_plugin/README.md)。详见 [`docs/limits.md`](../../docs/limits.md)。
- **32 soundbank 池上限**：多把单枪合并时请务必通过 `WeaponForge/collection.py` 或 `WeaponForge` 界面合并，其会自动把多套音效库合并为单个 `mpl_merged.all.sabl`。
- **切勿复用原版参照枪资产名**：动画前缀、武器名、`au_*`、`sf_*` 与模型名必须带 `mw3` 区分，同名资产会覆盖原版枪。
- **FX 限制**：OAT 与 GrayWolf 均不支持编译 T6 `fx` / `fximpacttable`，因此开火枪口火光与爆炸特效沿用 BO2 原版对应特效。
- **白金迷彩细分区注入**：部分 `smg_drafts/*_build.py`（如 `mp5_build.py`）引用 `tools/Camo/whitegold/build/raw`；若尚未构建 [`tools/Camo/whitegold`](../Camo/README.md)，需先构建白金迷彩或在对应配置中移除该可选字段。
- **发射器弹道与电视制导研究**：详尽的 IW5 vs T6 发射器弹药、弹道、声音与电视制导（[`scripts/mp/tvjavelin.gsc`](../../scripts/mp/tvjavelin.gsc)）调研记录位于 `research/launchers/` 目录。
