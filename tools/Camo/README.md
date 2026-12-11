# Camo — BO2 自定义双层材质迷彩构建工具集

> 为《使命召唤9：黑色行动2》（Plutonium T6 多人模式）生成与编译高质量双层（A 层主材质 + B 层金属/次材质）武器迷彩 mod，覆盖原版全部 48 个武器与瞄具迷彩资产，并提供程序化大理石石纹生成、纯 Python DDS/DXT 编码（`shared/dxt.py`）与 Blender EEVEE 验收渲染脚本。

- 双层自定义迷彩完整工作流与分区库：[`skills/bo2-custom-camo/SKILL.md`](../../skills/bo2-custom-camo/SKILL.md) · [`skills/bo2-custom-camo/partitions.json`](../../skills/bo2-custom-camo/partitions.json)
- 武器迷彩与菜单项研究：[`skills/bo2-weapon-camo/SKILL.md`](../../skills/bo2-weapon-camo/SKILL.md)
- 引擎硬上限说明：[`docs/limits.md`](../../docs/limits.md)
- 共享输入清单：[`shared/README.txt`](shared/README.txt)

---

## 1. 用途与内置 4 套迷彩方案

BO2 标准迷彩页固定 18 槽、选项表上限 47 项，因此本工具集将 DLC 页中原本无分区的「图案型」迷彩重定向到 MP 未使用的僵尸侧「材质型」迷彩槽位（`camoMaterials[4 / 9 / 13]`），实现真正可分区的双层 PBR 质感：

| 子目录 | 替换的 DLC 迷彩 | 目标材质槽位 | 视觉方案与变种 | 详细说明 |
|---|---|---|---|---|
| `blackgold/` | Jungle Warfare (`camo_mango`) | `camoMaterials[4]` | A 层抛光黑大理石 + B 层暗金；支持 4 变种（`marquina` / `inkjade` / `granite` / `portoro`，已实测） | [`blackgold/README.txt`](blackgold/README.txt) |
| `bluewhite/` | Elite Member (`camo_elite1`) | `camoMaterials[9]` | A 层白色喷漆 + B 层深海军蓝拉丝金属（已实测） | [`bluewhite/README.txt`](bluewhite/README.txt) |
| `redwhite/` | CE Digital (`camo_collectors`) | `camoMaterials[13]` | A 层喷漆纯白 + B 层烤红金属（v1.3 已修 FN57 `useColorMap`） | [`redwhite/README.txt`](redwhite/README.txt) |
| `whitegold/` | Benjamins (`camo_benjamins`) | `camoMaterials[9]` | A 层抛光白大理石 + B 层暗金；支持 4 变种（`snow` / `sand` / `pearl` / `calacatta`） | [`whitegold/README.txt`](whitegold/README.txt) |
| `shared/` | 共用库 | — | 纯 Python `dxt.py`（DXT1/DXT5/BC5 + mip 链）+ 用户本地解包的原版迷彩参考 | [`shared/README.txt`](shared/README.txt) |

---

## 2. 依赖与环境

前置总配置见 [`SETUP.md`](../../SETUP.md)。本工具所需依赖：

- **Python 3.10+** + `Pillow` + `numpy`（`pip install Pillow numpy`；`blackgold/tools/marble.py` 与 `whitegold/tools/marble_white.py` 程序化生成石纹需要 `numpy`）
- **OpenAssetTools 0.34.0**（配置 `tools/config.local.json` 的 `"oat"` / 环境变量 `BO2_OAT`）：`Linker.exe`、`Unlinker.exe`、`ImageConverter.exe`
- **Blender**（推荐 4.x / 5.x，可选）：仅运行各迷彩 `tools/*.py` 预览/多枪渲染脚本时需要（在 Blender 内通过 `exec` 运行时请设置环境变量 `BO2_GAME` 以便解析 `tools/paths.py`）

---

## 3. 用户自备输入与 `shared/` 原版资产解包

仓库已包含 `tools/Camo/shared/dxt.py`，但**不包含** BO2 原版迷彩 JSON、贴图、CSV 表和武器 `.glb` 模型。构建任何迷彩前，必须先用 OAT `Unlinker.exe` 从你自己的正版 `<BO2_GAME>\zone\all\` 解包并放置以下文件：

| 本地目标路径 | 所需原版文件 | 来源 Fastfile |
|---|---|---|
| `tools/Camo/shared/stock/patch_camo_assets/camo/` | 48 个原版 `camo_<gun>.json` | `<BO2_GAME>\zone\all\common_patch_mp.ff` |
| `tools/Camo/shared/stock/common_mp_mtl/materials/mc/` | `mtl_weapon_camo_gold.json`（所有新迷彩材质模板） | `<BO2_GAME>\zone\all\common_mp.ff` |
| `tools/Camo/shared/stock/common_mp_img/images/` | `camo_gold_nml.dds` | `<BO2_GAME>\zone\all\common_mp.ff` |
| `tools/Camo/shared/stock/patch_mp_img/images/` | `camo_etching_nml.dds` | `<BO2_GAME>\zone\all\patch_mp.ff` |
| `tools/Camo/shared/stock/shared_dds/` | `camo_code_nml.dds`、`~-gcamo_code_spc.dds`（构建时会原地转 `.iwi` 并打进 `mod.iwd`） | `common_mp.ff` / `patch_mp.ff` |
| `tools/Camo/shared/tables/mp/` | `weaponoptions.csv`、`attachmenttable.csv`（及可选 `emblemsorbackings.csv`） | `<BO2_GAME>\zone\all\patch_mp.ff` |
| `tools/Camo/shared/gun_models/` *(可选，仅 Blender 预览)* | 原版武器 `.glb` 模型（`dump_xmodel/model_export/*.glb`） | `<BO2_GAME>\zone\all\common_mp.ff` |

解包示例命令（PowerShell）：

```powershell
# 1. 解包 48 个原版 camo json
& "<OAT>\Unlinker.exe" --include-assets camo -o "tools\Camo\shared\stock\patch_camo_assets" "<BO2_GAME>\zone\all\common_patch_mp.ff"

# 2. 解包黄金材质模板与常用贴图（可导出到临时目录后按上表挑选所需文件）
& "<OAT>\Unlinker.exe" --include-assets material -o "<TEMP_CM>" "<BO2_GAME>\zone\all\common_mp.ff"
& "<OAT>\Unlinker.exe" --image-format DDS --include-assets image -o "<TEMP_IMG>" "<BO2_GAME>\zone\all\common_mp.ff" "<BO2_GAME>\zone\all\patch_mp.ff"

# 3. 解包 patch_mp 表格（mp\weaponoptions.csv, mp\attachmenttable.csv）
& "<OAT>\Unlinker.exe" --include-assets stringtable -o "tools\Camo\shared\tables" "<BO2_GAME>\zone\all\patch_mp.ff"

# 4. （可选）解包武器 .glb 用于 Blender 预览
& "<OAT>\Unlinker.exe" --include-assets xmodel --model-format GLB -o "tools\Camo\shared\gun_models\dump_xmodel" "<BO2_GAME>\zone\all\common_mp.ff"
```

> 若要运行 `whitegold/tools/render_*.py` 预览 MW3 移植枪械的迷彩效果，还需配置 `tools/config.local.json` 中的 `"iw5"`（`BO2_IW5`）。

---

## 4. 常用命令

```powershell
# 1. 黑金迷彩（可选先生成石纹贴图 cand_tex\，再构建指定变种；加 --install 装入游戏）
python -I tools\Camo\blackgold\tools\marble.py tools\Camo\blackgold\cand_tex 512
python -I tools\Camo\blackgold\build.py --variant=marquina --install

# 2. 蓝白迷彩
python -I tools\Camo\bluewhite\build.py --install

# 3. 红白迷彩
python -I tools\Camo\redwhite\build.py --install

# 4. 白金迷彩（可选先生成白大理石纹路，再构建指定变种）
python -I tools\Camo\whitegold\tools\marble_white.py tools\Camo\whitegold\cand_tex 512
python -I tools\Camo\whitegold\build.py --variant=snow --install
```

---

## 5. 输出产物

- 各迷彩目录下的 `build/`（或 `build_<variant>/`）：生成的 `.dds` / `.iwi`、48 个重写后的 `camo_*.json`、修改后的 `weaponoptions.csv` & `attachmenttable.csv` 与 `zone_out/`。
- 加 `--install` 时写入 `<BO2_GAME>\storage\t6\mods\mp_<camo>\`（`mod.ff` + `mod.iwd` + `mod.json`）；游戏运行时若目标已存在 `mod.ff` 会自动拒绝覆盖。
- 合并多款迷彩或其他 mod：使用 [`WeaponForge`](../WeaponForge/README.md) 勾选资产合并（`modpack.py` 会自动同步迷彩槽到合并进来的 MW3 自定义武器）。

---

## 6. 限制与经验总结

1. **槽位复用与互斥**：BO2 选项表上限 47、标准页 18 槽。本套方案复用 DLC 槽位并指向 `camoMaterials[4 / 9 / 13]`：
   - 同一迷彩的多个变种（例如 `mp_blackgold` 与 `mp_blackgold_jade`）替换同一 DLC 槽，彼此互斥；
   - `bluewhite` 与 `whitegold` 共用 `camoMaterials[9]`（但替换不同 DLC 槽位），单独加载互不干扰，合并到同一个 mod 时需注意槽位规划（WeaponForge 合并器有对应映射处理）。
2. **材质级分区硬限制**：BO2 迷彩只能按枪模自带材质槽（`camo1/2/3/4`）着色，同属一个材质的零件无法拆开单独上色。
3. **`useColorMap` 坑（FN57）**：原版 FN57 黄金槽第 2 层 `useColorMap = true`（绘制武器原贴图而非迷彩贴图），所有构建脚本现已强制将每层 `useColorMap` 设为 `false`。
4. **白色/浅色过曝**：游戏光照下高光叠加在浅底色上容易泛白溢出；实测通过的白色石材安全口径为底色均值约 `213/255`、`spc (52,52,54)`、光泽 `236`（详见 [`whitegold/README.txt`](whitegold/README.txt)）。
