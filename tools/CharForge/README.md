# CharForge — PMX 角色模型转 BO2 多人玩家模型工具链

> 将 MMD（`.pmx`）角色模型转换为《使命召唤9：黑色行动2》（Plutonium T6 多人模式）的第三人称玩家模型与第一人称手臂模型，自动完成骨架映射、绑定姿势重摆、Blender LOD0–3 减面、法线/高光/热成像材质生成、受击判定框修补（`hitbox.py` + `t6ff.py`），并可选启用面部表情与烘焙物理链。

- 完整制作流程与踩坑指南：[`skills/bo2-player-model/SKILL.md`](../../skills/bo2-player-model/SKILL.md)
- 全配置项参考手册：[`skills/bo2-player-model/reference/config_keys.md`](../../skills/bo2-player-model/reference/config_keys.md)
- 引擎硬上限说明：[`docs/limits.md`](../../docs/limits.md) · [`skills/bo2-player-model/reference/limits.md`](../../skills/bo2-player-model/reference/limits.md)
- 通用人物配置示例（长发 PMX 模型）：[`examples/charforge/example_character.json`](../../examples/charforge/example_character.json) · [`examples/README.md`](../../examples/README.md)
- 原始英文速查笔记：[`README.txt`](README.txt)

---

## 1. 用途

- **单人 / 多人合并构建**：按阵营（`seals` / `fbi` / `isa` / `pmc` / `pla` / `cd`）和兵种（`assault` / `smg` / `sniper` / `shotgun` / `lmg`）替换原版玩家模型，输出可独立加载的 `mp_<name>`、多人合集 `mp_<pack>`，或在 [`WeaponForge`](../WeaponForge/README.md) 中勾选合并进 `mp_weaponforge`。
- **引擎级修复**：
  - **受击框修补（`hitbox.py` + `t6ff.py`）**：直接解包/重打包 `mod.ff`（TAffu100 Salsa20），把原版 SEAL 的 20 个骨骼空间受击框与多人 `partClassification` 写回主身体、并将附件受击框清零，彻底解决头发挨打与无法爆头的问题。
  - **LOD1–3 自动减面（`blender_lod.py`）**：避免单 LOD 触发引擎蒙皮顶点缓存溢出（`r_skinnedCacheOverflowLod*`）导致的模型闪烁。
  - **面部表情系统（`face_rig` / `face_donor` / `face_anims`）**：将角色面部骨骼映射到 BO2 原版 15 根面部骨，配合 `research/face/csc_override/` 与全局脚本 `scripts/mp/charface.gsc` 在多人模式启用待机眨眼、开火/受伤/死亡表情。

---

## 2. 依赖与环境

前置总配置见 [`SETUP.md`](../../SETUP.md)。本工具所需依赖：

- **Python 3.10+**
- **Python 第三方库**：`Pillow`、`numpy`（`pip install Pillow numpy`；部分网格拼接分析脚本可选 `scipy`）
- **Blender**（推荐 4.x / 5.x，配置到 `tools/config.local.json` 的 `"blender"` 或 `PATH`）：`blender_lod.py` 自动减面与 `blender_preview.py` 预览必需
- **OpenAssetTools 0.34.0**（配置 `BO2_OAT` / `"oat"`）：`Linker.exe`、`Unlinker.exe`、`ImageConverter.exe`
- **gsc-tool 1.6.2**（配置 `BO2_GSC_TOOL` / `"gsc_tool"`）：仅重新编译 `research/face/csc_override/` 客户端表情脚本时需要
- **同级工具**：`physbake.py` / `facetune.py` 会导入同级 `tools/AnimForge/xanim.py`；`blender_preview.py` 会调用 `tools/SnowExtract/render_pmx.py`。

---

## 3. 用户自备输入与原版模板解包

本仓库**不包含** BO2 原版模型/动画，也**不包含**任何第三方角色 PMX 模型或个人 `characters/*.json`。首次使用前需从你自己的正版 BO2 解包模板：

| 本地路径 | 内容说明 | 获取方式 |
|---|---|---|
| `tools/CharForge/templates/` | `c_usa_mp_seal6_assault_fb_lod0.gltf`（102 骨原版身体模板）、`c_usa_mp_seal6_longsleeve_viewhands_lod0.gltf`（第一人称手臂模板）、`mtl_c_usa_mp_seal6_ass_vest.json`（基准布料材质） | 用 OAT `Unlinker.exe` 从你的 `<BO2_GAME>\zone\all\faction_seals_mp.ff` 与 `common_mp.ff` 导出（见下方命令） |
| `<OAT>\raw\t6\...` | OAT 自带的 T6 `partClassification` CSV | 随 OpenAssetTools 安装包附带，确保 `tools/paths.py` 的 `OAT` 指向有效目录 |
| `tools/CharForge/work/_stock_xanim/player/` | 原版第三人称全身动画（仅 `physbake.py` 烘焙物理链或 `research/shoulderB/` 离线评估需要） | 用 OAT `Unlinker.exe --include-assets xanim` 从 `common_mp.ff` 导出 |
| `tools/CharForge/research/face/stock_pf_xanim/` | 原版 6 个 `pf_*` 面部动画（仅重新运行 `facetune.py` 时需要） | 用 OAT `Unlinker.exe --include-assets xanim` 从 `common_mp.ff` 导出 |
| 角色源模型与配置 JSON | 用户自备 `.pmx` + 贴图，以及参考 [`examples/charforge/example_character.json`](../../examples/charforge/example_character.json) 编写的配置 | 放入自定义目录，通过 `--config <your_char.json>` 传入 |

解包原版模板示例命令（PowerShell）：

```powershell
# 1. 从 faction_seals_mp.ff 导出原版 SEAL 身体 glTF（102 骨）
& "<OAT>\Unlinker.exe" --model-format GLTF --include-assets xmodel -o "<TEMP_SEALS>" "<BO2_GAME>\zone\all\faction_seals_mp.ff"
# 复制 <TEMP_SEALS>\model_export\c_usa_mp_seal6_assault_fb_lod0.gltf -> tools\CharForge\templates\

# 2. 从 common_mp.ff 导出长袖第一人称手臂 glTF 与基准材质 json
& "<OAT>\Unlinker.exe" --model-format GLTF --include-assets xmodel,material -o "<TEMP_COMMON>" "<BO2_GAME>\zone\all\common_mp.ff"
# 复制 c_usa_mp_seal6_longsleeve_viewhands_lod0.gltf 与 mtl_c_usa_mp_seal6_ass_vest.json -> tools\CharForge\templates\
```

> `hitbox.py` 在构建时会自动读取 `<BO2_GAME>\zone\all\faction_seals_mp.ff` 并缓存原版受击框到 `work/_hitbox_stock_cache.json`，无需手动导出。

---

## 4. 常用命令

```powershell
# 1. 检查 PMX 必备骨骼、各材质顶点数，并给出建议的 --parts 拆分
python -I tools\CharForge\charforge.py info --pmx <path\to\model.pmx>

# 2. 按配置文件构建人物包（产出到 tools\CharForge\work\<name>\）
python -I tools\CharForge\charforge.py build --config examples\charforge\example_character.json

# 3. 单独安装为 mp_<name>（安装前必须完全关闭游戏与 Plutonium）
python -I tools\CharForge\charforge.py install --name <name>

# 4. 卸载单独 mod（仅删 mod.ff / mod.iwd / mod.json，保留玩家存档）
python -I tools\CharForge\charforge.py uninstall --name <name>

# 5. 将多个已构建人物打包进同一个合集 mod
python -I tools\CharForge\charforge.py install-merged --mod mp_<pack_name> --names char_a,char_b,char_c

# 6. 离线预览构建产出的 glTF（软件渲染 / Blender EEVEE）
python -I tools\CharForge\preview.py out.png front "a.gltf+b.gltf" --tex tools\CharForge\work\<name>
python -I tools\CharForge\blender_preview.py --jobs 3

# 7. Fastfile 加解密引擎自测
python -I tools\CharForge\t6ff.py selftest
```

### 子工具速查索引

| 脚本 / 目录 | 用途 |
|---|---|
| `faction_sheet.py` + `blender_render.py` | 渲染 BO2 原版各阵营角色联系表（Blender Workbench，LOD0） |
| `facetune.py` | 调整原版 `pf_*` 面部动画幅度与闭合角度，输出 `research/face/tuned_pf/` |
| `research/face/csc_override/build_csc.py` | 编译并修正内嵌脚本名的客户端表情覆盖脚本（`_load.csc` / `_callbacks.csc`） |
| `research/charpanel/prep.py` + `charpanel.py` | 生成 Blender 姿态预览面板（CharPose），用于检查姿势穿模 |
| `research/joints/` | 肘/膝关节蒙皮修正（`joint_fix`）评估工具 |
| `research/skelcmp/skel_compare.py` | 对比 PMX 与原版 SEAL 18 项骨架比例 |
| `research/mat_alpha.py` / `pmxsheet.py` / `matsheet.py` / `hand_err.py` | 半透明通道检查、源材质表、产物材质表、左手握枪偏差检查（目标 `0.00`） |

---

## 5. 输出产物

- `tools/CharForge/work/<name>/`：构建中间文件与包清单 `character.json`、编译产物、`preview.png` / `preview_blender.png`（删除可重建）。
- `<BO2_GAME>\storage\t6\mods\mp_<name>\`：`mod.ff`（含已修补受击框）+ `mod.iwd`（必须与 `mod.ff` 同目录，否则所有贴图发黑）+ `mod.json`。
- `tools/CharForge/installed.json`：已安装人物与阵营注册表。
- `<BO2_GAME>\storage\t6\scripts\mp\charforge.gsc`：按当前已装人物自动生成的换模脚本（切勿手改；Plutonium r5369 用户每次安装/卸载后运行 `python tools/r5369_sync.py` 同步到 `raw/`）。

---

## 6. 限制与面部表情快速上手

### 硬限制（完整清单见 [`docs/limits.md`](../../docs/limits.md)）
- **单 LOD 顶点 ≤ 32767**：超过须在 `parts` 中拆分为「主体（第 0 组）+ 附件（其余组）」；主体是唯一参与受击判定的模型，且**所有带手部权重的材质必须放进第 0 组**。
- **实体 DObj 骨骼 ≤ 160**：含主体、所有附件（重复骨骼也计入）、手持武器（~8+）、背负防爆盾（10）与手提机枪塔（15）。构建脚本强制要求**主体 + 附件 ≤ 130**，因此附件采用裁剪骨架；游戏提取模型建议默认开启 `"prune_face": true` 省下 21 根无用面骨。
- **肩宽不可改骨骼**：BO2 第三人称站立/蹲姿没有左手 IK，缩短肩骨会导致左手明显离枪；`skeleton.shoulder` 仅修改网格（骨骼保持原版宽度）。
- **必须生成 LOD1–3**：默认 `"lods": "0.35,0.15,0.06"`，切勿留空，否则多人场景中触发蒙皮缓存溢出导致模型频繁闪烁。
- **物理链上限**：同一 mod 内所有人物的烘焙物理链骨骼合计 **≤ 49**（默认不启用 `chains`）。

### 面部表情快速上手
1. 模型自带面部骨骼（如 UE4 角色面骨）：在人物配置中添加 `"prune_face": true`、`"face_rig": {"lid_depth": 1.4}`、`"face_anims": true`（窄眼角色可调 `"lid_gain": 0.4`）。
2. 社区重建 PMX 无面部骨骼但有同角色游戏提取版 PMX：额外配置 `"face_donor": {"pmx": "<donor.pmx>", "tol": 0.25}` 借用面部权重。
3. 启用局内开火/近战/受伤/死亡表情触发：部署全局脚本 [`scripts/mp/charface.gsc`](../../scripts/mp/charface.gsc)（并确保 mod 名匹配 `scr_charface_mods` 或控制台设置 `scr_charface 1`）。详见 [`research/face/csc_override/NOTES.md`](research/face/csc_override/NOTES.md)。
