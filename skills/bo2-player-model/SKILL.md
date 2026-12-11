---
name: bo2-player-model
description: 把 MMD/PMX（或其他带骨骼的人物模型）做成《黑色行动2》（T6, Plutonium r5369 LAN）多人模式的玩家模型 mod —— 按阵营（SEALS/FBI/ISA/PMC/PLA/Cordis Die）或兵种替换全身第三人称模型 + 第一人称手臂 + 原版受击判定 + 法线/高光贴图 + 面部表情 + 可选的烘焙头发/裙摆物理，可单独打包，也可与 WeaponForge 合并打包，基于本仓库 tools/CharForge 工具链（PMX -> 原版骨架 -> OpenAssetTools mod.ff）。当需要替换玩家模型、排查人物贴图发黑/模型频闪/判定错位/体型比例异常/关节变形/穿模、合并模型与武器 mod，或把 .pmx 人物导入 BO2 时使用本 skill。
---

# BO2 玩家模型替换（CharForge）

本 skill 记录《黑色行动2》（T6, Plutonium）多人模式替换玩家模型的完整工程流程与实测经验。工具位于 `tools/CharForge/`（用法细节见 `tools/CharForge/README.txt`），路径统一由 `tools/paths.py` 解析（通过环境变量 `BO2_*` 或 `tools/config.local.json` 配置 `<BO2_GAME>`、Blender、OAT、素材目录等；执行 `python tools/paths.py` 可检查各路径是否就绪）。Plutonium 加载规则、一次只能加载一个 mod、mod 目录保留玩家数据等背景见仓库根目录 `CLAUDE.md` 与 `SETUP.md`。

## 推荐默认规则（长期实测沉淀）

- **默认不加物理**：新人物不写 `chains`，把骨骼预算留给人物本身（仍守硬上限：主体 + 附件 ≤ 130，含手里武器等 ≤ 160）。仅在明确需要动态头发/裙摆时单独开启。
- **默认骨架折中**：`skeleton: {"shoulder": 0.6, "hip": 0.5, "neck": 1.0, "spine": 1.0}`、`torso_depth: 1.2`、`arm_thick: 1.15`、不写 `legs`。仅在明确要求或原模型体型差异极大（如肩宽约 7.7 英寸的小体型角色）时采用原比例（五项全 1 + `legs: 1`、depth/thick 1.0）。
- **关节类 A/B 测试规范**：如需对比关节蒙皮参数，建议用同一套露肤较多的模型做双阵营对照（例如 SEALS = 实验组：游戏提取 PMX + `joint_fix`，PMC = 对照组：手工绑定 PMX，替换突击/冲锋枪/狙击兵）。
- **进游戏前先在 Blender 检查**：通过 CharPose 面板（步骤 5b）检查多动作穿模与关节变形。**预览渲染统一用 Blender**（`tools/SnowExtract/render_pmx.py` EEVEE）；基于 PIL 的 `pmxsheet.py` / `matsheet.py` 只用于逐材质编号排查。
- **UE 特效部件（lv2 等）默认 `exclude`**：无颜色贴图的自发光特效部件默认排除；需要保留发光特效时再走 `fxbake.py` 静态烘焙（见 `cases/lv2_fx_bake.md`）。
- **热成像采用原版材质引用**：默认指向 `patch_mp` 中的原版 `mtl_c_usa_secserv_sam_head_thermal`（实测定稿）。
- **模型版权与使用条款**：第三方配布 PMX、社区改造 PMX、游戏直接提取模型**一律仅限个人离线自用、严禁二次分发或商用**；处理任何第三方模型前先阅读附带条款。
- **Snowbreak（Snowbreak）模型提取**：如本地存在第三方外观/反和谐 mod pak，先按 `reference/snowbreak_extract.md` 第 4 节检查清单处理。
- **Snowbreak人物默认加面部表情（实测定稿）**：配置写 `face_rig` + `face_anims`，按步骤 3b 走；仅在非兼容面部骨架或骨骼预算不足时省略。

## 文件索引

- 参考手册：`reference/config_keys.md`（配置项全表）、`reference/limits.md`（引擎/工具硬限制）、`reference/snowbreak_extract.md`（Snowbreak提取全流程）、`reference/physics.md`（烘焙物理研究）、`reference/mods_inventory.md`（本地 mod 清单维护建议）。
- 专题研究与案例：`cases/` 下各案例文件（含面部表情 `face_research.md`、关节修复 `joint_fix_research.md`、肩宽比例 `shoulder_research.md`、特效烘焙 `lv2_fx_bake.md`、完整物理 `pmx_physics.md`、首个人物基线 `first_pmx_baseline.md`、多套服装合并 `multi_outfit_pack.md` 及各主题五人包经验）。
- 工具说明：`tools/CharForge/README.txt`、`tools/SnowExtract/README.txt`。

## 链路总览

```text
tools/CharForge/characters/<名>.json（PMX 路径、拆分、阵营、各材质法线/高光）
   │ python -I tools/CharForge/charforge.py build
   ├─ PMX → glTF（套入原版 SEAL 骨架）─Blender 减面─▶ LOD1-3
   ├─ 颜色 DXT1/DXT5 / 法线 BC5 / 高光+光泽 DXT5 → .iwi（OAT ImageConverter）
   ├─ 材质 JSON（克隆原版 mc_sw4_3d_char_cloth 材质）
   ├─ OAT Linker ─▶ mod.ff + mod.iwd ─hitbox.py─▶ 抄原版判定框后重新打包
   └─ tools/CharForge/work/<名>/character.json（“人物包”清单，本地生成）
人物包 ─charforge.py install─▶ <BO2_GAME>/storage/t6/mods/mp_<名>/（独立 mod）
人物包 ─WeaponForge 勾选「人物模型」后安装─▶ mods/mp_weaponforge/（与武器改动合并）
两种安装都会更新 installed.json，并重写唯一的 <BO2_GAME>/storage/t6/scripts/mp/charforge.gsc
```

`charforge.gsc` 使用 `replacefunc` 替换 `maps/mp/teams/_teams::set_player_model`（选兵种、Bot、Wager 均经过它）。脚本先按原版逻辑确定体型与队伍（多队模式 `team7/8` 归 `allies`），再查 `game[team]`（阵营名：`seals`、`fbi`、`isa`、`pmc`、`pla`、`cd`，雪地/雨天变体地图名称一致）：
- 若当前 mod 登记了该阵营（或 `阵营:兵种`）→ `setmodel` 主体、`attach(附件, "", 1)`、`setviewmodel` 第一人称手臂；
- 否则 → 调用原版 `game["set_player_model"][team][bodytype]`。

当前加载的 mod 未登记任何人物时，脚本什么都不做。

## 操作步骤

1. **隔离解压并检查条款**
   将下载的素材解压到临时空目录（视为不可信数据；Python 用 `-I` 运行，脚本放在工具目录、路径作为参数传入）。先读附带使用条款，确认仅自用、不外传后，把 PMX 与贴图放入本地 `tools/CharForge/sources/<名>/`（工作目录不提交仓库）。

2. **预检模型**
   ```powershell
   python -I tools/CharForge/charforge.py info --pmx <模型.pmx>
   ```
   - `required bones missing` 不为空：骨骼命名与标准 MMD 不一致（常见：缺少 `上半身1` 或存在 `上半身3`）。需先调整 `body_explicit_map()` 与 `build_frames()` 映射，否则构建报 `KeyError`。
   - 记录建议的 `--parts` 分组。第 0 组是**主体模型**，唯一参与受击判定，必须覆盖头与四肢（且所有带手部权重的材质必须在第 0 组）。
   - 查看材质列表，确定法线与高光来源（见下文「贴图」一节）。

3. **编写人物配置**
   在本地 `tools/CharForge/characters/<名>.json` 编写配置（可参考 `reference/config_keys.md`）：填写 `pmx`（相对该 JSON 的路径）、`name`（纯 ASCII 资源名）、`label`、`factions`、`classes`、`parts`、`exclude`、`skeleton`、`torso_depth`、`arm_thick`、`materials` 等。批量配置/体检工作可拆分给子代理并行处理后统一复核。

3b. **面部表情（Snowbreak人物默认启用，实测定稿）**
   完整机制与排查记录见 `cases/face_research.md` §6（§6.6 为最终规则）。
   - 配置添加 `"face_rig": {"lid_depth": 1.4}` 和 `"face_anims": true`（可与 `"prune_face": true` 同写，此时仅裁剪用不上的 6 根脸颊/提唇骨）。
   - 检查构建日志 `face bone` 行：眼球 / 眼皮 / 下巴 / 嘴唇都必须有映射；若只有 eyeball / lid，说明嘴部骨骼名未匹配，需扩展 `FACE_RIG_MAP`（已知三套命名见 `cases/face_research.md` §6.5）。若报 `unmapped targets`，检查面部骨骼父骨是否为 `head`。
   - 骨骼预算：面部骨骼会占用主体骨骼数；构建报 > 130 时优先通过 `drop` / 精简附件省骨骼，不要轻易删面部表情。
   - **窄眼检查（Blender 必做）**：在 CharPose 面板 Face 组看 `pf_death`（上眼皮 14°）和眨眼（25°）。目标：死亡脸半闭可见瞳孔，眨眼完全闭合。若 14° 已全闭（例如某些窄眼角色约 10° 即全闭），设置 `"lid_gain"` ≈ 全闭角度 / 25（如 `0.4`），重建复查。
   - 共用表情资源：`tools/CharForge/facetune.py` 生成 `research/face/tuned_pf/`（6 个 `pf_*`）和 `tuned_death/`（23 个去除脸部轨道的原版死亡动画）；`research/face/csc_override/build_csc.py` 编译覆盖版 `_load.csc` / `_callbacks.csc`。`charforge` / `charpack` / WeaponForge 合并时自动打包，无需逐人重复生成。
   - 服务端联动：mod 文件夹名需匹配 `scripts/mp/charface.gsc` 的 `scr_charface_mods` 关键字白名单（或设置 dvar `scr_charface 1`），否则开火 / 近战 / 受伤事件表情不触发（待机眨眼与死亡表情不受影响）。改完脚本跑 `python tools/gsc_check.py`。
   - 实测要点：待机眨眼全闭；开火/受伤幅度自然；各种死法（背后刀杀、爆头、霰弹、空中击杀）尸体均半闭眼且不再变化。

4. **构建人物包**
   不带物理链约 20 秒；带 `chains` 首次烘焙多 1~2 分钟，后续命中缓存。需已配置 Blender（`BO2_BLENDER` 或 `tools/config.local.json`）：
   ```powershell
   python -I tools/CharForge/charforge.py build --config tools/CharForge/characters/<名>.json
   ```
   构建期自动强校验，不满足直接报错，不要绕过：
   - 每个 LOD 顶点数 ≤ 32767；
   - 主体 + 附件骨骼合计 ≤ 130（160 总上限需为武器/配件/装备留余量）；
   - 三角形朝向与法线一致率 ≥ 90%；
   - `hitbox.py` 重新打包前能逐字节复现 Linker 输出。

   查看日志确认每个材质采用的法线贴图、绿通道翻转与高光分类。

5. **静态检查（进游戏前尽可能完成）**
   - Unlinker 回读验证：
     ```powershell
     <BO2_OAT>\Unlinker.exe --load <BO2_GAME>\zone\all\common_mp.ff --model-format GLTF --include-assets xmodel -o tools/CharForge/work/<名>/readback tools/CharForge/work/<名>/zone_out/<名>/mod.ff
     ```
     回读时文件名必须保持 `mod.ff`（Salsa20 IV 由 zone 文件名推导）。
   - 渲染并与原版对照：
     ```powershell
     python -I tools/CharForge/preview.py out.png front|side|vh "主体.gltf+附件1.gltf" tools/CharForge/templates/c_usa_mp_seal6_assault_fb_lod0.gltf --tex tools/CharForge/work/<名>
     ```
     可用 `--pose j_elbow_le=0,0,70` 弯曲骨骼查蒙皮、`--boxes boxes.json` 叠加判定框。
   - 贴图抽检：用 `ImageConverter --t6` 将 `raw/images/*.iwi` 转回 DDS 核对法线与高光通道。
   - 原版阵营参考：`python -I tools/CharForge/faction_sheet.py <各阵营导出目录> <mapstable.csv> <输出目录>`（Blender 渲染 LOD0）。

5b. **Blender 动作演示（强烈建议必做：进游戏前查穿模与关节）**
   使用 CharPose 面板（`tools/CharForge/research/charpanel/`）预览原版骨骼动作：
   ```powershell
   python -I tools/CharForge/research/charpanel/prep.py <名1> [<名2> ...]
   ```
   上述命令会生成本地 `work/<名>/panel.pkl`（LOD0 + PMX 贴图 + 原版 `pb_`/`pt_` 动画）。在 Blender 中执行 `tools/CharForge/research/charpanel/charpanel.py` 并调用 `charpanel_build(['名1', ...])`，即可在 N 面板 → `CharPose` 标签切换聚焦、镜头（Front/Side/Back/3-4/Upper body）、倍速和动作分组（站蹲趴、跑、冲刺、匍匐、状态切换、翻越、死亡、换弹/拔枪上半身叠加、Face 组）。
   - 改配置重建后需重跑 `prep.py` 与 `charpanel_build`（重复执行会自动清理旧 `CP_` 对象）。
   - 重点排查 8 类姿态（站/蹲/蹲跑/冲刺/跑/趴/翻越/换弹）下的裙摆/飘带穿模、膝肘「面条」、刚性挂件戳出和脚底入地/悬空；发现问题调整 `wrap` / `bone_rules` / `drop` / `foot_lift` / `exclude` 后重建复看。
   - 注意：Blender 渲染隐藏对象需同时设置 `hide_render`；面板仅含原版动作，不含物理与武器模型。

6. **安装到游戏（三选一）**
   - 多人合并成独立 mod：
     ```powershell
     python -I tools/CharForge/charforge.py install-merged --mod mp_<PackName> --names char_a,char_b,char_c
     ```
     （工作目录 `work/_merged_<mod>/`；游戏运行中会拒绝安装；mod 名可含大写，`charforge.gsc` 比较 `fs_game` 时自动转小写；文件夹名必须 `mp_` + 纯 ASCII。）
   - 单人物独立 mod：`python -I tools/CharForge/charforge.py install --name <名>`（卸载用 `uninstall --name <名>`）。
   - 合并进 WeaponForge：在 WeaponForge 界面「人物模型」栏勾选后安装。同一阵营同一兵种槽只能选一人（界面与 `charpack.check` 共用 `slots()` 校验）；精简打包也不会把人物资产降级为引用。

   安装后执行 `python tools/gsc_check.py` 校验生成的 `charforge.gsc`。注意：Plutonium 同一时间只能加载一个 mod。

6b. **生成 Blender 人物预览图**
   每个新人物（及改配置重建后）需生成 `work/<名>/preview_blender.png`（WeaponForge 侧边栏优先展示，缺失时回退 PIL 渲染图）：
   ```powershell
   python -I tools/CharForge/blender_preview.py --force --jobs 3 <名1> <名2> ...
   ```
   **注意：`charforge.py build` 每次都会清空 `work/<名>/`，一并删除已有 `preview_blender.png`。** 目前 `build` 末尾会自动调用 `blender_preview_for` 重新生成；批量构建时可设 `CHARFORGE_NO_BLENDER_PREVIEW=1` 跳过，最后统一执行一次上述命令（不加 `--force` 仅补缺失）。CharPose 动作检查图不能替代该预览图。

7. **进游戏实测清单**
   - 正常进图不崩溃；
   - 仅目标阵营（含雪地/雨天变体）替换，对立阵营保持原版；
   - 第一人称手臂仅在处于目标阵营时替换；
   - 正面无穿模、无背面剔除错乱、无 LOD 频闪；
   - 贴图色彩、法线凹凸方向、高光强弱自然；
   - 爆头与部位命中正常，打头发/饰品不掉血（查 mod 目录 `games_mp.log` 的 `MOD_HEAD_SHOT;head`、`torso_mid` 等）；
   - 尸体倒地与（如启用 `face_anims`）面部表情正常；
   - 若为 WeaponForge 合并包，确认武器改动同时生效。

## 核心可调参数速查

| 参数 | 推荐默认值 | 作用 |
|---|---|---|
| `factions` | `["seals"]` | 目标阵营：`seals` `fbi` `isa` `pmc` `pla` `cd` |
| `classes` | `[]`（整阵营） | 限定兵种：`assault`（`default`）、`smg`、`sniper`（`rifle`）、`shotgun`（`spread`）、`lmg`（`mg`）；多队模式一律 `default`；同 mod 同阵营可按兵种分槽 |
| `parts` / `exclude` | `info` 建议 / `[]` | 第 0 组 = 主体（唯一受击判定，含头、四肢及全部带手部权重材质），其余 = 附件；`parts` + `exclude` 须覆盖全部材质 |
| `torso_depth` / `arm_thick` | **1.2 / 1.15** | 躯干前后厚度 / 上臂前臂粗细 |
| `skeleton` | **`{"shoulder":0.6,"hip":0.5,"neck":1.0,"spine":1.0}`** | 关节向 PMX 自身比例靠拢程度；肩只改网格（无左手 IK）；小体型原比例时五项全 1 + `legs: 1`、depth/thick 1.0 |
| `lods` / `tex` | `0.35,0.15,0.06` / `1024` | LOD1-3 减面比例（切勿留空，否则频闪）/ 贴图最大边 |
| `joint_fix` | 游戏提取模型写 `true` | 膝/肘「面条」变形修复，见 `cases/joint_fix_research.md` |
| `prune_face` | 游戏提取模型写 `true` | 裁掉无用原版面部骨骼省预算（与 `face_rig` 共存时仅裁未用上的 6 根） |
| `chains` | 默认不写 | 烘焙进全身动画的二次运动物理，见 `reference/physics.md` |

完整配置项（`long_hair`、`head_bones`、`bone_rules`、`wrap` 列表、`foot_lift`、`push`、`move`、`drop`、`hand_scale`、`thumb_slim`/`thumb_in`/`vh_arm_thick`、`lod_keep`、`two_sided`、`alpha`、`face_rig`/`face_anims`/`face_donor`、热成像模式等）见 `reference/config_keys.md`。

## 贴图（法线 / 高光）

- **法线**：优先按 `materials.<材质>.normal` 读取；未写则在颜色图同目录自动匹配 `<前缀>_*norm*`（Snowbreak `*_n.png` 不会自动命中，需显式填写）；写 `""` 用平坦法线。
- **绿通道方向**：通过旋度检验 `corr(∂nx/∂y, ∂ny/∂x)` 自动判定。原版 SEAL 法线在 `+0.4 ~ +0.8`；负值自动翻绿通道（如部分布料法线 `-0.45` 需翻转，头发 `+0.78` 不翻），也可用 `flip_green` 强制指定。
- **切线**：由 OAT Linker 自行计算，glTF 中的 `TANGENT` 属性不被读取。
- **高光**：DXT5 格式，RGB = 高光强度，A = 光泽度（原版装备约 50/255、25~65）。按材质分类生成：

  | 类型 (`kind`) | 高光强度 | 光泽度 |
  |---|---|---|
  | `skin` | 28 | 36 |
  | `eye` | 80 | 170 |
  | `hair` | `28 + 0.12 × 亮度` | 80 |
  | `cloth`（有 ILM 图） | `22 ~ 60`（取 ILM 的 B 通道褶皱） | `30 ~ 60` |
  | `cloth` 金属饰边（ILM 的 G > 128） | 150 | 150 |

  默认按材质 ASCII 名推断，非标准名或中文名需在配置中用 `kind` 显式指定。

## 已实测的坑（症状 → 原因 → 处理）

每一条均经实测验证，修改工具链时不要破坏对应保护逻辑：

| 症状 | 原因 | 当前处理 |
|---|---|---|
| OAT 报 `Lod exceeds limit of 32767 vertices` | 动画 XModel 单 LOD 顶点数上限 32767 | 按材质拆为主体 + 附件（`parts`），附件经 `attach(model, "", 1)` 蒙皮挂接 |
| 出生时报 `dobj ... has more than 160 bones` | 单角色 DObj 上限 160 骨，附件重名骨骼照算 | 附件仅保留有权重的骨骼及其祖先链路 |
| 构建看似未超 160，但出生仍报 `> 160 bones` | 160 含手持武器（约 8 骨）、配件、防爆盾（10）、哨戒炮（15）、Trophy（17）；带手部权重的材质进附件会额外带出 ~30 根手指骨 | `info` 里 `hands` 列不为 0 的材质一律放第 0 组（主体），将头/躯干材质移至附件；构建强制阈值改为 **主体 + 附件 ≤ 130** |
| 模型全身纯黑 | OAT 生成的 T6 `.iwi` 在 `mod.ff` 内不含像素数据 | zone 写 `>iwd,mod`，`mod.iwd` 必须与 `mod.ff` 同目录存放 |
| 正面看穿模、只见背面 | MMD → glTF 涉及左右手镜像，绕序反转 | 构建自动反转三角形绕序，并校验朝向与法线一致率 ≥ 90%（原版 99.6%） |
| 人物远处/激战中频闪 | 蒙皮顶点缓存溢出强制降 LOD，仅 LOD0 时无处可降 | Blender 自动生成 LOD1-3，切换距离 300/600/900/11033（与原版一致） |
| 打头发掉血 / 无法爆头 | OAT 按模型空间算判定框（且强制包原点），引擎却按骨骼空间读；部位表还用了单人版 | `hitbox.py` 解包 `mod.ff`，按骨骼名抄原版突击兵 20 个判定框与多人部位表，附件清零后重打包 |
| 加载 mod 崩溃（`0xC0000005`） | 重打包块大小写成 `0x8000`（上限 `0x7FC0`）或缺失结束块 | `t6ff.pack` 按 `0x7FC0`、deflate 9 打包；补丁前先强制逐字节复现 Linker 输出 |
| 逐字节复现检查差 64 字节 | fastfile 尾部规则为：补零至 64 字节对齐，再追加一整块 64 字节全零 | 已在 `t6ff.py` 修正，经多组 Linker 输出验证 |
| Unlinker 回读报 `inflate of stream 1 failed` | 更改了 `mod.ff` 文件名导致 Salsa20 IV 错误 | 回读与安装时文件名必须保持 `mod.ff` |
| `info` 报缺 `上半身1` | 部分 PMX 躯干仅有 `上半身` + `上半身2` | `body_point_fn()` 缺失时取两者中点作虚拟骨，`上半身1` 不再强求 |
| 素材包是 FBX/blend 而非 PMX | 骨骼多为 Mixamo 等非 MMD 规范 | CharForge 只面向 PMX，不建议为单一模型写临时 FBX 适配 |
| 不拆分（无附件）时 `parts` 为空串 | `strtok("", " ")` 行为未定义 | `charforge_add` 中仅 `parts != ""` 时执行 `strtok`（已实测正常） |
| 不同中文材质/贴图串图花屏 | 仅取 ASCII 字符导致 `身体1.png` 与 `衣服1.png` 均碰撞为 `1` | `unique_ascii()` / `material_ascii_names()` 碰撞时追加 `_t<序号>` / `_m<序号>` |
| 腰以下僵直在骨盆上、腿不弯 | 腿部权重落在 MMD 半标准 `足D / ひざD / 足首D / 足先EX` 上；`info` 的 `legs` 列全 0 | `body_explicit_map()` 已纳入 D 骨骼；构建前务必确认 `legs` 列非 0 |
| 裙摆随胸腔转动、跑动腿穿裙 | 裙子物理骨（`q_*`、`hb_*` 等）挂在 `上半身` 下 | `map_bones_body()` 自动将回落到 `back_low` 且低于 `上半身` 的骨骼改挂 `pelvis` |
| 手指上莫名多出悬浮道具 | 游戏解包模型自带手持道具材质（`*_prop*`，100% 权重在单根手指） | 配置 `exclude` 剔除该材质序号（第三人称与手臂均不带） |
| 中文材质名高光全按布料算 | `material_kind()` 仅识别英文名，中文退化为 `m<序号>` | 在 `materials` 中显式指定 `kind`（`skin`/`eye`/`hair`/`cloth`） |
| 人物躯干偏扁、手臂偏细 | 动漫比例强套写实士兵骨架时仅沿骨骼拉伸 | 调节 `torso_depth`、`arm_thick` |

调试入口：`<BO2_GAME>/console.log`（或 `%LOCALAPPDATA%/Plutonium/storage/t6/main/console_mp.log`，关注 `COM_ERROR`、`Loading fastfile mod`、`charforge:` 行）、`crashdumps/`、mod 目录下的 `games_mp.log`（受击部位记录）。

## 关键底层事实（修改工具前必读）

- **骨架**：固定使用原版 SEAL 突击兵骨架（102 骨，`tools/CharForge/templates/`）。骨骼朝向严禁改动，否则原版动画扭曲；网格通过逐骨骼「旋转 + 沿骨拉伸」摆入原版绑定姿态，头和脚只平移以保持比例。BO2 全阵营玩家身体共用同一套骨架。
- **蒙皮骨骼分布**：权重须对齐原版辅助骨习惯：`pelvis`、`back_low`、`back_mid`、`j_spine4`、`neck`、`head`，右上臂常用 `shoulder`，上臂/前臂大量权重在 `*twist` 上。物理骨默认归并到最近已映射祖先；颈以下长发默认归并到 `j_spine4`（无 `chains` 时刚性）；配置了 `chains` 的链保留为 `j_sk_*` 真骨骼。
- **受击判定**：原版玩家模型无碰撞网格（`numCollSurfs = 0`），命中全靠 20 个骨骼空间判定框 + 部位表。判定框按原版士兵体型制定，因此瘦小角色四肢外侧少许范围也可被命中（保持原版公平判定范围）。
- **fastfile 容器**：T6 PC 未签名格式 `TAffu100`。Salsa20 加密（PC 密钥见 `tools/CharForge/t6ff.py`），IV 由 zone 文件名初始化并在每块后做 SHA1 链式更新；4 流交错，每块 `0x7FC0` 字节，raw deflate level 9；尾部补零到 64 字节对齐后再追加 64 字节零。`t6ff.py` 采用纯 Python 大整数并行实现（约 20 MB/s，可运行 `python -I tools/CharForge/t6ff.py selftest`）。`hitbox.patch_many` 对多人合并包只解包/重打包一次，原版判定框缓存于 `work/_hitbox_stock_cache.json`（10 人合并约 7 秒）。`t6xmodel.py` 负责在解包 zone 中定位 XModel（248 字节头）、`boneInfo`（44 字节/骨）与部位表。
- **合并打包顺序**：`charpack.zone_lines` 按「贴图 → 材质 → 各人物连续模型（主体、附件、手臂）」排列，判定框补丁依赖该连续布局。
- **按兵种替换**：`charforge.gsc` 槽位键为 `阵营` 或 `阵营:bodytype`（如 `pmc:rifle`），优先匹配带兵种的槽位，再回退整阵营。`charpack.slots()` 与 `check()` 负责槽位生成与冲突拦截。
- **登记表**：`tools/CharForge/installed.json`（本地生成）记录各 mod 安装的人物；已不存在 `mod.ff` 的条目会在下次安装/卸载时自动清理。勿手改 `charforge.gsc`。
- **原版判定数据来源**：`<BO2_GAME>/zone/all/faction_seals_mp.ff` 中的 `c_usa_mp_seal6_assault_fb`。
- **材质与热成像**：克隆 `mc/mtl_c_usa_mp_seal6_ass_vest`（`common_mp` 的 `mc_sw4_3d_char_cloth`）。主材质 `thermalMaterial` 默认外部引用 `patch_mp` 的 `mc/mtl_c_usa_secserv_sam_head_thermal`（不额外打包贴图），效果接近原版；可通过 `CHARFORGE_THERMAL=own|white|char` 切换诊断模式（见 `reference/config_keys.md`）。旧 mod 需重建重装才会带上最新热成像设置。
- **第一人称手臂**：单独生成 viewhands 模型，仅取上臂以下网格，挂接原版 viewhands 骨架（手指 `_0` 为指根，绑定姿态为握拳）。

## 案例与研究索引

- 案例与专题在 `cases/` 目录：
  - 基础与单人验证：`cases/first_pmx_baseline.md`（首个人物端到端闭环）、`cases/pmx_physics.md`（长辫+鬓发+长裙完整物理）、`cases/multi_outfit_pack.md`（多套服装混源合并包）、`cases/lv2_fx_bake.md`（UE 无光照特效静态烘焙与粒子挂接）。
  - 五人阵营主题包：`cases/wedding.md`（婚纱+小体型 `legs`）、`cases/qipao.md`（多层裙两步 `wrap`、`two_sided`、`move`）、`cases/swimsuit01.md`（扭转骨修复、`lod_keep`）、`cases/swimsuit02.md`（CharPose 实战、`drop`）、`cases/onsen.md`（`push` 推离、第一人称手调整）、`cases/seals.md`（混用贴图、`hand_scale`）、`cases/cordisdie.md`（爆衣/非常规形态、`copy_weights`、`viewhands_pmx`）、`cases/chinared.md`（lv2 按原版 UV 改色、宽袖、`foot_lift`）、`cases/daily.md`（两套皮肤上下身缝合、退化脊柱）、`cases/dance.md`（手肘飘带 `drop`、蓬裙下垂脚本、长裙取舍）、`cases/gown.md`（4 节手指掌骨问题、全材质 `UseUV1` 与跨腰线排查）、`cases/lingerie.md`（矮体型降 `scale`、趴姿刚性挂件取舍）。
  - 底层机制研究：`cases/joint_fix_research.md`、`cases/shoulder_research.md`、`cases/face_research.md`。

## 半透明 / 镂空材质（`materials.<名>.alpha`）

- 支持 `"alpha": "blend"`（半透明：薄纱、透明层、眼部阴影）和 `"alpha": "test"`（镂空 `alpha >= 128`：花边、羽毛、透明底贴花）。不写则保持不透明，与旧版构建逐字节一致。
- 实现原理：颜色图另存带 Alpha 通道的 DXT5（后缀 `_ca`，IWI 格式 13；普通颜色为 DXT1 格式 11），材质切换为 `common_mp` 通用模板（所有地图均加载，且均设双面 `cullFace none`）：
  - `blend` → `templates/mtl_alpha_blend_shield_glass.json`（原版 `mtl_t6_wpn_shield_glass`，`mc_lit_sm_b0c0n0s0`，`litTrans`、`sortKey 40`、`srcalpha/invsrcalpha`、不写深度、不投影）；
  - `test` → `templates/mtl_alpha_test_rcbomb.json`（原版 `mtl_t5_veh_rcbomb_allies`，`mc_lit_sm_t0c0n0s0`，`ge128`、写深度、投影）。
- **为什么不用人物着色器**：原版唯一的半透明人物材质仅存在于个别阵营 fastfile（`faction_fbi_mp` / `faction_pla_mp`），跨阵营地图会缺失；且人物着色器无 alpha test 变体。改用通用模型光照会与身体其余部位存在极轻微色差。
- **如何选材质**：运行 `python -I tools/CharForge/research/mat_alpha.py <配置.json>` 按实际用到的 UV 采样 alpha 统计（共图集时整图统计失真）。
  - 建议 `test` 的用 `test`；
  - 建议 `blend` 的仅在“大部分像素确实半透明”时使用；只有边缘柔和过渡的大块服装（或丝袜下方皮肤稀疏的材质）保持不透明，否则失去深度写入易出现排序闪烁或亮斑；
  - 头发半透明前后排序问题严重，暂不做；
  - 原游戏靠着色器参数驱动半透明、贴图 alpha 全为 255 的材质开 `blend` 无效。

## UE 无光照特效部件（lv2 发光服 / 粒子挂件，实测有效）

部分游戏高阶形态（`lv2_fx*`、`lv2_prop*`）及头饰粒子没有普通颜色贴图，而是 UE 无光照 VFX 材质，不做处理会变成纯灰板（默认 `exclude`）。保留做法为：**离线将材质节点算一帧烘焙为 RGBA 贴图，在 BO2 中以无光照自发光材质显示**（完整案例与四轮参数调优见 `cases/lv2_fx_bake.md`）。

**流程**
1. 检查提取目录材质实例 JSON：带 `ColorCurve`（渐变图集如 `e_ColorCurve_*`）即为特效材质。
2. **排查身体网格外的粒子网格**：例如头顶特效耳饰常为 Niagara 网格粒子，不在主 PMX 内。用 `se.py list "(?i)^Game/Content/Effects/Girl/<girlNNN>/.*"` 查 `NiagaraMeshRendererProperties` 获取静态网格与材质，挂点查骨架 JSON 的 `Sockets`（`FX_<骨骼名>`）。变换常量藏在 spawn 脚本 `CachedScriptVM.ScriptLiterals`（四元数模长为 1，左右对称系统取反分量为 Y；若一组常量方向异常，参考同粒子另一子网格变换并用渲染对比）。
3. 挂接静态网格：`python -I tools/SnowExtract/gltf2pmx.py --static "<glb>|<身体节点>|qx,qy,qz,qw|tx,ty,tz(cm)|缩放|<材质名>"`，追加在 PMX 材质末尾（不影响前面材质序号），绕序全反时自动翻法线。
4. 烘焙贴图：`python -I tools/SnowExtract/fxbake.py <提取目录> --white 0.05 --white-mix 0.45 --exposure 0.4`；粒子静态网格另加 `--mesh-fx "<材质实例json>|<glb>|<输出名>|<curve|value|mask>[|nomask]"`。输出 `<目录>/fx/*.png` 与 `sheet.png`。
5. 人物配置：`"<材质>": {"alpha": "unlit", "color": "../fx/<材质>.png", "glow": 8}`；不透明特效（`BlendMode 0`）改用 `"unlit_opaque"`。特效部件放附件组。
6. 预览注意：`render_pmx.py` 把 `glow` 直接当 Blender 发光强度，检查贴图颜色请用 `glow: 1` 的临时配置（`glow: 8` 会过曝冲白）。

**四轮实测经验参数**
- **`glow: 8`**（对齐原版同类材质 `scaleRGB`；1 过暗，4 偏暗）。
- **不透明度**：默认 `--alpha soft`（`曲线 alpha × 顶点色 R × smoothstep(0.02, 0.3, 值)`），核实边软；直接乘噪声值会过暗过薄。
- **UV 扰动**：必须启用两层噪声扰动（`NoiseIntensity_*`）与双线性采样，否则呈现横向条纹。
- **HDR 颜色映射**：`--white-mix 0.45 --exposure 0.4`（纯逐通道压缩过饱和，全偏白则成片死白；调偏白程度改 `--white-mix`，不要只调 `--white`）。
- 实测半透明特效在 BO2 中无闪烁/排序错乱；热成像下不可见。动态流动版（翻页/双层滚动）的引擎调研见 `cases/lv2_fx_bake.md`。

## 烘焙物理（`chains`）

**默认不写 `chains`**；仅在明确要求为单个人物加头发/裙摆动态时开启（完整研究与案例见 `reference/physics.md`、`cases/pmx_physics.md`）。

T6 无原生人物物理，做法是将链骨骼保留为真骨骼 `j_sk_*`，离线模拟后烘焙进全部 734 个原版全身玩家动画（`pb_*`、`p_*`、`mp_mantle_*`）并由 `mod.ff` 同名覆盖：
- **混合规则**：引擎仅在均含该骨骼轨道的动画间插值，缺失轨道会在动作切换时瞬移，因此必须覆盖全部全身动画；`pt_*` 上半身动画无需添加。
- **局限**：本质为“播片”，仅响应动画本身与预设移动速度，不对爆炸击飞、真实移速差异或斜坡地形反应；同一 mod 内所有人物链骨骼总和 **≤ 49**（原版最多 111 轨，总轨道超 160 写溢出崩溃）。

**流程**
1. 用 `pmx.load()` 检查链骨骼、父子关系与权重顶点数（常隔一根才有权重，只选有权重骨）。
2. 配置 `chains` 后构建；日志输出碰撞半径与代表动画摆角（参考自然范围：长辫站立 ~14°、步枪冲刺平均 ~40°/最大 ~60°、跑 ~22°；短鬓发冲刺平均 7°/最大 15°；远超 60° 需调 `sim`）。
3. 离线抽查：`python -I tools/CharForge/research/pose_anim.py tools/CharForge/work/<名>/phys_xanim/pb_sprint <帧> p <lod0副本.gltf>` 后配合 `preview.py ... side` 侧视检查。
4. 进游戏切站/走/跑/冲刺（不同枪种对应 `pb_sprint`、`pb_smg_sprint`、`pb_lmg_sprint` 等）/蹲/趴，检查瞬移、乱甩与穿模。

**模拟与模式要点（`physbake.py`）**
- 绳子模式（默认，头发/辫子/丝带）：重力自然下垂，形状弹簧为 0（非零会拉回斜伸绑定姿态并注入能量乱甩）。胶囊碰撞前后半径分开统计（背 35 百分位、前 80 百分位）。
- 弹簧模式（`sim.spring_hz > 0`，外展裙摆）：每点拉向随父骨移动的建模位置（绳子模式会让裙子站立时塌进腿里）。长裙参考：`{"spring_hz": 1.5, "spring_zeta": 0.45, "rel_damping": 0, "air": 0.3, "max_root": 45, "max_bend": 30, "radius": 0.5}`，短片用 `2 Hz`；链从大腿根起选 4 节左右，腰带留给骨盆。
- 地面约束：`floor`（y=0）+ `floor_gap` 防止蹲下裙摆穿地，末段长度从网格最远顶点实测。
- 缓存：`work/_phys_cache/<名>/` 按 LOD0 glTF、`chains`、734 原版动画及脚本代码 SHA1 缓存；`CHARFORGE_NO_PHYS_CACHE=1` 强制重烘；多人合并时 `physbake.merge` 自动合并轨道并拦截重名链骨骼。

## Snowbreak（Snowbreak）直接提取流程

直接从 UE4 游戏包提取原生网格与贴图（皮肤色彩通常比社区改造 PMX 更自然，均值 RGB 约 192/164/159 vs 230/202/194）。工具在 `tools/SnowExtract/`，**完整提取手册（挂载参数、反和谐、AppearID、脸挂点矩阵、UseUV1/TwoSided/扭转骨/4 节手指检查、爆衣机制、预览脚本陷阱）见 `reference/snowbreak_extract.md`。**

1. **列资源**：通过 `python -I tools/SnowExtract/se.py list "<正则>"`（`se.py` 自动从 `tools/paths.py` 的 `SNOW_PAKS` 读取游戏 Paks 目录，并从本地 `tools/SnowExtract/aes_key.txt` 读取用户自备密钥，不打印密钥）。目录一般为 `Characters/Girl/girlNNNx_MM/`：`*_body01_skm` 为原版，`*_skm_a` 为和谐版（勿用）；脸在同目录或基础目录 `*_face01_skm`。
2. **导出**：`se.py export "<正则>" <输出目录>` 生成 glb + png + 材质 JSON（含 `PM_Diffuse`/`PM_Normals`、`BlendMode`）。导出脸时表情子对象报 `SKIP` 属正常。
3. **计算脸部挂点矩阵**：`se.py json "<身体骨架>_Skeleton\.uasset$" <输出>`，再用 `python -I tools/SnowExtract/face_socket.py <身体.glb> <骨架.json>` 依据 `socket_face01` 计算矩阵（勿靠猜测平移或转置，否则偏高或后仰）。
4. **头部核对**：用 `tools/SnowExtract/render_glb.py`（`FACEM=<矩阵>`，`ZOOM=1`）检查正面双眼在刘海下、侧面下巴接颈无错位。
5. **转 PMX**：`python -I tools/SnowExtract/gltf2pmx.py --out <dir>/x.pmx --texroot <导出根> --mesh 身体.glb --mesh 脸.glb --matrix <矩阵> --parent 頭`（有单独鞋网格加 `--share`，有 `UseUV1=1` 材质加 `--uv1 "<正则>"`）。**必须验证 `左腕` 的 `x > 0`**（左手系镜像），并用 `research/pmxsheet.py` 抽查材质编号。
6. **配置与检查**：`body00` 皮肤、`body01..04` 服装（带 `body` 易被误判为 `skin`，务必手写 `kind`）、`hair01`、`face01`、`eye01`；法线 `*_n.png` 显式写 `normal`；`exclude` 掉 `*_shadow`、`face01_2`、`face01_emo`；启用 `joint_fix: true` 与 `prune_face: true`，按下方检查清单过一遍。

**关节「面条」修复摘要**
游戏提取网格在膝/肘处有约 6~8 英寸宽的权重过渡带，原依赖 UE 姿势驱动修正骨维持体积；BO2 无法驱动导致弯曲瘪陷（截面 0.77~0.85）。配置 `"joint_fix": true` 即按实测校准的 `smoothstep` 曲线（默认半宽 2.0 英寸、无边缘渐变）重算膝/肘权重并修复前臂扭转骨；离线检查脚本见 `tools/CharForge/research/joints/`，详细研究见 `cases/joint_fix_research.md`。

**皮肤色调与和谐贴图处理**
若必须使用社区未和谐 PMX 且希望贴近游戏原版肤色：先用 128×128 灰度相关系数检查 UV 是否同布局（衣服 ≈ 1.0、皮肤 ≈ 0.85）。若游戏版 `body00_d` 本身画了和谐遮挡，**切勿整张直接替换**，而应保留 PMX 皮肤贴图，只采样游戏皮肤中 `R - B > 25` 的肤色像素做逐通道线性色彩拟合（r ≈ 0.96~0.99），法线借用游戏 `*_n.png`。

## 骨架比例微调（`skeleton`）

- **背景**：原版士兵肩宽 15.45 英寸、胯宽 9.7 英寸、肩线到头 6.7 英寸；二次元模型肩宽常仅 7.7~10.5 英寸，直接拉伸会出现宽肩、“双开门”与长脖。
- **引擎位移规则**：实测统计 977 个第三人称动画表明，`骨骼局部位移 = XModel.trans + 动画位移偏移`，旋转用动画绝对值；第一人称手臂 `XModel.trans` 全 0（动画存绝对值）。因此可安全修改身体骨骼长度/位置。
- **核心约束：BO2 站姿/蹲姿第三人称没有左手 IK**（仅趴姿武器有 `usingLeftHandProneIK`）。直接把肩骨向内收窄会导致左手离枪（偏差约等于两侧收窄之和，可用 `research/hand_err.py` 量化）。
- **现行做法**：
  - `shoulder` **只改网格**（收窄锁骨与上臂顶端网格，骨骼维持原版宽度，左手持枪偏差严格 `0.00`）；
  - `neck` 改骨骼（`j_neck`/`j_head` 对齐 PMX，连带抬高锁骨）；
  - `hip` 改骨骼（横向收窄髋骨）；
  - `spine` 改骨骼（腰/胸椎对齐原模型比例，消除拉长腰部，两臂同步移动故左手偏差仍为 0）；
  - `legs` 改骨骼（原比例小体型人物用，下调 `j_mainroot` 对齐脚踝高度）。
- 代价：头部下移约 1.5 英寸，受击判定框随骨骼同步移动。肩骨缩放实验结论见 `cases/shoulder_research.md`。

## 游戏解包模型检查清单（先测量、再改配置）

游戏解包转出的 PMX（常见 `q_*`、`hb_*`、`ts_*`、`Bone_PD_*` 物理骨与中文/数字材质名）和手工 MMD 模型差异极大，构建前逐项核对：

| 检查项 | 查法 | 典型症状 | 处理方式 |
|---|---|---|---|
| D 骨骼腿部权重 | 看 `info` 的 `legs` 列或 `research/mapdump.py` | `legs` 全 0 → 腿僵直在骨盆上 | 映射表已支持 `足D/ひざD/足首D/足先EX`，仍须确认 `legs` 非 0 |
| 挂在躯干骨上的跨腰线裙链 | 统计主骨骼映射到 `back_low`/`back_mid`/`j_spine4` 且 `y < 下半身 - 0.3` 的骨骼 | 裙子缩进胸腔或甩到头顶（自动规则仅覆盖 `上半身` 下腰线以下链） | `bone_rules: [{"prefix"|"match": ..., "skin": "pelvis"}]` |
| 跨腰线长丝带/后摆 | 查链根高度：起点高于腰线、末端垂到腿 | 走路时上下段分属 `back_low` 与 `pelvis` 反向拧弯 | 整条链 `bone_rules` 统一 `skin: "pelvis"`，且不要纳入 `wrap` |
| 手持道具 | `info` 显示某材质 100% 权重在单根手指（名含 `prop`） | 手指挂异物与枪穿模 | `exclude: [材质序号]` |
| 特效材质 | `gltf2pmx` 日志 `diffuse=None blend=2`（`lv2_prop*`、`lv2_fx*`） | 出现一块不透明灰板 | 默认 `exclude`，需要发光则走 `fxbake` |
| 非标准/中文材质名 | 构建日志高光类型全落入 `cloth` 或 `skin` | 脸/眼/发高光错乱 | `materials` 显式写 `kind`（`skin`/`eye`/`hair`/`cloth`） |
| 4 节手指骨架 | 测手腕到各 `指１` 距离（正常 0.9~1.0，异常 < 0.6） | 手掌放大 2.5 倍、手指从掌心弯折 | `gltf2pmx.py` 的 `bip_for()` 检测 `FingerN3` 自动顺移一位；旧 PMX 需重导 |
| `UseUV1=1` / `TwoSided` | 查提取目录全部材质 JSON（不只头发，衣服也可能） | 贴图严重错位 / 丝带单面消失 | 重导加 `--uv1 "<材质正则>"`；不透明双面材质写 `two_sided: true` |
| 腰部拉长 | 对比 PMX `上半身→上半身2` 与原版 `j_spinelower→j_spine4` | 腰长、裙腰与腹部错位 | `"skeleton": {"spine": 1.0}` 配合 `neck` |
| 头纱/长发后翘 | 侧视 `--bones` 见颈以下绑定 `j_spine4` 且后翘 | 胸腔变换带 ~20° 旋转甩开长发/头纱 | 随头转用 `head_bones`；跟胸保持垂坠用 `"long_hair": "head"`；背后长挂件用 `bone_rules` 的 `place: "back_mid"` |
| 裙子硬挂穿腿 | `--pose` 抬腿弯腰或 CharPose 面板 / `research/clip.py` | 腿穿出裙面或内外层不同步 | 单层用 `wrap`；多层裙用两步 `wrap` 列表；同材质含飘带用 `bones` 过滤 |
| 脚尖入地 / 悬空 | CharPose 静止姿势量 `j_ankle`/`j_ball` 主权重顶点最低 `y`（原版 −0.12 英寸） | 高跟入地或脚底悬空 | `foot_lift = -0.12 - 实测值`（可正可负） |
| 骨骼预算 | 构建日志 `dobj bones` | > 130 报错 | 带手部权重材质留第 0 组；头/发/饰品移至附件；启用 `prune_face` |
| 左手持枪偏差 | `python -I tools/CharForge/research/hand_err.py ...` | 左手离枪 | 确认偏差严格 `0.00` |

- 换源或重导 PMX 后材质编号常会变化：`parts`、`materials`、`wrap`、`exclude` 必须按新编号全部核对重写。
- 对比原始 PMX 用 `research/pmxsheet.py`（原比例、保留透明度）；`research/matsheet.py` 渲染的是套骨架后的构建产物，不可混用。

## 已知局限与可扩展方向

- 不同来源 PMX 骨骼命名差异大，导入前务必先跑 `info` 检查。
- 物理链本质为动画烘焙，不响应爆炸冲击、真实移速差异与斜坡地面；`pt_*` 上半身动画未烘焙物理轨道，手臂悬挂长飘带在开枪换弹时仍会刚性随动。
- 皮肤目前沿用布料着色器（`mc_sw4_3d_char_skin` 所需贴图通道尚未逆向完成）。
