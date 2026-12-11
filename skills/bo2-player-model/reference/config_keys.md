# CharForge 人物配置项全表（`tools/CharForge/characters/<名>.json`）

通则：**任何新增配置项在不写时，构建结果必须与旧版本逐字节一致**（改代码后应以已有标准人物做回归对比）。

**推荐默认值**：`skeleton: {"shoulder": 0.6, "hip": 0.5, "neck": 1.0, "spine": 1.0}`、`torso_depth: 1.2`、`arm_thick: 1.15`、不写 `legs`、**默认不写 `chains`**；游戏提取模型写 `joint_fix: true` + `prune_face: true`（Snowbreak人物默认同时加 `face_rig` + `face_anims`）。原比例（`skeleton` 五项全 1 + `legs: 1`、depth/thick 1.0）仅在明确要求或体型差异极大（例如肩宽 ~7.7 英寸的小体型骨架，相对一般二次元模型 9.2~10.5 英寸）时采用。

## 基础

| 键 | 默认值 | 含义 / 何时使用 |
|---|---|---|
| `pmx` | — | PMX 文件路径（相对当前 JSON 文件） |
| `name` | — | 纯 ASCII 资源名；合并安装的多个角色间不能重名 |
| `label` | — | 人类可读说明（显示在工具列表） |
| `factions` | `["seals"]` | 要替换的阵营：`seals` `fbi` `isa` `pmc` `pla` `cd`（对应 `game[team]`，天气变体地图同名） |
| `classes` | `[]`（全兵种） | 限定替换兵种：`assault`（原版 `default`，含主武器为手枪/发射器）、`smg`、`sniper`（`rifle`）、`shotgun`（`spread`）、`lmg`（`mg`）。多队模式一律 `default`。同 mod 同阵营可按兵种放不同人物；整阵营与单兵种同时登记时，单兵种优先 |
| `parts` | `info` 建议值 | 第 0 组 = 主体（唯一参与受击判定，必须含头和四肢，**所有带手部权重的材质必须放第 0 组**），其余组 = 附件；`parts` + `exclude` 必须覆盖全部材质。换源或重导后材质序号会变，须全部核对重写 |
| `exclude` | `[]` | 剔除的材质序号：手持道具（`*_prop*`）、`*_shadow`、`face01_2`、`face01_emo`、装饰道具；未走 `fxbake` 的 lv2 特效材质 |
| `scale` | `3.2` | MMD 单位 → 英寸缩放倍率（矮体型显矮时可降至约 `3.0`，见 `cases/lingerie.md`） |
| `tex` | `1024` | 颜色/法线贴图最大边长（高光图最大 512） |
| `lods` | `0.35,0.15,0.06` | LOD1-3 减面比例；`""` = 不生成 LOD（游戏内会频闪，勿用） |
| `lod_keep` | 无 | `{"材质名": [lod1, lod2, lod3]}`：对特定材质单独指定减面比例（≥ 1 不减；传给 `blender_lod.py` 第 4 参数）。用于防止统一 collapse 把细发片或五官减空（例如 `hair01`/`hair01_2` 用 `[1.0, 0.7, 0.5]`，`face01` 用 `[1, 0.75, 0.5]`，`eye01` 用 `[1, 1, 0.8]`） |
| `torso_depth` | `1.2` | 胯到胸口的前后厚度系数（嫌躯干扁就调大，胸部会一并增厚） |
| `arm_thick` | `1.15` | 上臂/前臂粗细系数，同时作用于第三人称与第一人称 |
| `materials.<名>` | — | 键名**必须小写**（与 `ascii_name` 一致）。字段：`normal`（路径或 `""`）、`flip_green`（bool）、`ilm`（路径）、`kind`（`skin`\|`eye`\|`hair`\|`cloth`）、`alpha`、`two_sided`（bool）、`color`（路径）、`glow`（数值）。中文名或 `body01` 类命名容易被 `material_kind()` 误判，务必显式写 `kind`；自动找法线只匹配 `*norm*`，`*_n.png` 需显式写 `normal` |

## 骨架与比例

| 键 | 含义 |
|---|---|
| `skeleton`（总述） | `{"shoulder": 0.6, "hip": 0.5, "neck": 1.0, "spine": 1.0, "legs": ...}`：各分项 `0..1` 表示向 PMX 自身比例靠拢的程度（0 = 原版，1 = 原模型比例）；只影响第三人称主体与附件，不改第一人称手臂；不写则完全维持原版骨架 |
| `skeleton.shoulder` | `0..1`，**只改网格**（收窄锁骨与上臂顶端网格，骨骼保持原版宽度）。**原因：BO2 站姿/蹲姿第三人称无左手 IK，改骨骼会让左手离枪** |
| `skeleton.hip` | 髋关节横向收窄（改骨骼） |
| `skeleton.neck` | `j_neck`/`j_head` 高度对齐 PMX，两侧锁骨随之上移 |
| `skeleton.spine` | `0..1`，腰椎/胸椎节点按原模型比例定位（自髋关节量起），让裙腰与腹部对齐；需与 `neck` 配合。用于修复腰被拉长（如原模型 6.2 英寸被拉成原版 9.3 英寸）；用前先检查 PMX 脊柱节点间距，避免个别皮肤异常摆放 |
| `skeleton.legs` | `0..1`，大腿/小腿/脚掌骨长按原模型比例，同时下移 `j_mainroot` 让脚踝落回模型高度（原版动画对 `mainroot` 位移为相对偏移：站 −4、蹲 −19 英寸）。原比例小体型人物使用；手臂骨长仍维持原版 |
| `skeleton.shoulder_bone` | 英寸，缩短 `j_shoulder` 局部平移（每侧 `Δ/2`，**改骨骼**）。仅作实验项（`Δ=2.5` 勉强可接受，`Δ=4.5` 手穿枪右侧不可用，见 `cases/shoulder_research.md`），不建议默认启用 |
| `skeleton.arm_bone` | 系数 `k` 或 `{"le", "ri"}`，缩放 `j_elbow`/`j_wrist` 骨长（同为实验项；`k < 1` 在换弹与匍匐动作中会明显抓空） |
| `long_hair` | `"chest"`（旧行为）或 `"head"`：颈部以下的长发/头纱按头部变换摆放，保持自然垂坠而不受胸腔 ~20° 旋转影响（长发与Snowbreak人物推荐 `"head"`） |
| `head_bones` | 骨骼名前缀列表，整条链刚性绑到 `head`（如头纱 `["ts_"]`）；等价于 `bone_rules` 的 `skin: "head"` 简写 |
| `bone_rules` | 按骨骼名处理整条链：`{"prefix"\|"match": 正则整名匹配, "skin": "pelvis"\|"back_low"\|"back_mid"\|"head"\|"j_knee_bulge"..., "place": "back_mid"\|"pelvis"...}`。`skin` 更改蒙皮目标骨；`place` 不改蒙皮、仅按指定骨变换摆放（背后长挂件常用 `place: "back_mid"` 避免被胸腔甩开）。`match` 示例：后裙部分链 `qz_\d+_(0\|1\|2\|3\|16\|17\|18)` → `back_mid`。**跨腰线的长挂件应整条链统一挂同一骨骼** |

## 蒙皮与几何修正

| 键 | 含义 |
|---|---|
| `joint_fix` | `true` 或 `{"knee": h, "elbow": h}`（0 = 不动该关节）。**游戏直接提取的模型一律写 `true`**。对关节附近仅绑在上下两段的顶点，下段权重按 `smoothstep(0.25-h, 0.25+h, s)` 重算，`h` 默认 `2.0` 英寸，覆盖两段骨长 75% 且无边缘渐变；肘下 3 英寸内渐入手腕扭转骨份额。详解见 `cases/joint_fix_research.md` |
| `wrap` | 裙摆/披肩/浴巾权重转移：`{"cloth": [材质], "body": [身体材质], "near": 0.75, "far": 3.0, "keep": [骨骼], "bones": "正则"}`。**支持列表形式按顺序执行**（单对象时保持向后兼容）。**多层裙必须用两步列表**：先让外层贴大腿（`near 1.5, far 3.5`），再让内层同时抄外层与皮肤权重（`near 2.0, far 4.0`，`body` 含外层材质），否则内外层异步穿模。`keep` 保护主权重在指定骨骼上的布料不被拉回臀腿；`bones`（PMX 骨骼名整名正则）限定只转移过半权重在匹配骨骼上的顶点（用于同材质里只包侧摆、不包长飘带）。**切勿把长丝带/长飘带包进 `wrap`** |
| `foot_lift` | 英寸（可正可负）。膝盖以下顶点按 0（膝）→ 1（踝及以下）线性竖直偏移，骨骼不动。用于修复高跟入地或脚底悬空：在 CharPose 静止姿测量主权重在 `j_ankle`/`j_ball` 的最低顶点 `y`（原版 `−0.12`），设 `foot_lift = -0.12 - 实测值` |
| `push` | 贴身布料（如浴巾）穿皮肤修正：将静止姿态下被转换压入皮肤的布料顶点沿皮肤法线推出，`{"margin": 英寸}`（常见 `0.15 ~ 0.35`）。“皮肤内顶点数”易受布料内表面干扰，应以近景渲染图为准 |
| `move` | 按骨骼正则选定网格块，绕指定 PMX 骨骼旋转 `[y, x, z]`°、平移，再按高度分段重设权重：`{"bones": 正则, "pivot": 骨骼, "rotate": [...], "translate": [...], "skin": [[高度, 骨骼], ...], "taper": [...]}`；支持列表形式（用于将上臂挂件移至肩背、微调发片/饰品） |
| `drop` | 按 PMX 坐标框删除三角面：`{"material": 序号, "box": [x0, x1, y0, y1, z0, z1], "abs_x": bool}`（用于剔除无法绑定的手臂长丝带等穿模部件） |
| `hand_scale` | 以手腕为中心缩放手部网格，并做平滑权重过渡 |
| `thumb_slim` / `thumb_in` / `vh_arm_thick` | **第一人称手部微调**：`thumb_slim`（拇指根向拇指轴收细，常用 `0.3`）、`thumb_in`（拇指向掌心内移，常用 `0.4` 英寸）、`vh_arm_thick`（小臂/手腕径向加粗，常用 `1.35`，手指不变） |
| `copy_weights` / `viewhands_pmx` / `viewhands_use` / `viewhands_materials` | 从另一 PMX 复制指定材质权重 / 指定第一人称手臂改用另一套 PMX（适用于本体带泡沫、重甲等特殊变体的模型） |
| `prune_face` | 裁剪原版 21 根无用面部叶子骨骼（保留 `j_head_end`，因它是 `j_helmet` 父骨）以省预算，实测无副作用。与 `face_rig` 同开时仅裁掉未映射的 6 根脸颊/提唇骨 |
| `face_rig` | **Snowbreak人物默认开启（实测定稿）**：`{"lid_depth": 1.4}`。将Snowbreak面部骨骼权重转到原版 15 根面部骨骼，枢轴移到人物自身位置、绑定旋转照抄原版。`lid_depth` 为眼睑枢轴后移距离（英寸，`true` 等价 `1.4`，解决二次元扁平眼闭不严）；`lid_gain`（默认 `1.0`）将指定比例权重留在眼皮骨、其余归 `head`，用于窄眼角色（≈ 全闭角 / 25，如 `0.4`）。单独开启时脸静止，需配 `face_anims`。见 `cases/face_research.md` §6 |
| `face_anims` | **Snowbreak人物默认开启（实测定稿）**：依赖 `face_rig`。自动将共用的 6 个调优 `pf_*`（`research/face/tuned_pf/`）、23 个去脸轨死亡动画（`tuned_death/`）与覆盖版 `clientscripts/mp/_load.csc` / `_callbacks.csc` 打入 `mod.ff`。CSC 覆盖全局生效；事件表情依赖 `scripts/mp/charface.gsc`（mod 名需匹配 `scr_charface_mods` 或设 `scr_charface 1`）。见 `cases/face_research.md` §6.3-6.6 |
| `face_donor` | `{"pmx": 同角色游戏提取版 PMX, "tol": 0.25, "dst_materials": [...]}`（实测定稿）。针对仅有 morph、缺少面部骨骼的社区重建 PMX：对齐双眼材质后，将脸部材质顶点就近借用游戏提取版的面部骨骼权重，其余权重保留；随后可照常开启 `face_rig` + `face_anims`（会增加面部骨骼数，注意预算） |

## 材质

| 键 | 含义 |
|---|---|
| `alpha` | `"blend"`（半透明：薄纱、透明层）/ `"test"`（镂空 `alpha >= 128`：花边、羽毛）。颜色图另存 DXT5（`_ca`），切换 `common_mp` 双面模板 `mc_lit_sm_b0c0n0s0` / `mc_lit_sm_t0c0n0s0`。选材用 `tools/CharForge/research/mat_alpha.py`；贴图 alpha 全 255 时无效；仅边缘柔和的大块衣物保持不透明 |
| `alpha: "unlit"` / `"unlit_opaque"` | 无光照自发光特效材质（`mc_unlit_blend` / `mc_unlit_replace`），配合 `color`（相对 PMX 目录的烘焙图）与 `glow`（`scaleRGB`，默认 1，实测推荐 8）。默认双面，不生成法线/高光/热成像图。见 `cases/lv2_fx_bake.md` |
| `two_sided` | 材质双面渲染（布料与热成像均设 `cullFace none`）。**UE 材质 JSON 中 `TwoSided: true` 的不透明材质必须开启**，否则背面剔除消失 |
| `kind` / `normal` / `flip_green` / `ilm` | 见 `SKILL.md`「贴图（法线 / 高光）」一节 |

## 热成像（`CHARFORGE_THERMAL` 环境变量）

默认方案（实测定稿）：所有不透明材质的 `thermalMaterial` 外部引用 `patch_mp` 中的原版 `mc/mtl_c_usa_secserv_sam_head_thermal`（不打包热成像贴图，由 `charforge.py thermal_mode()` 控制），显示效果接近原版人物。可通过环境变量 `CHARFORGE_THERMAL=own|white|char` 切回诊断方案：
- `white`：全白热图（高亮诊断）；
- `own`：自建 `_thermal` 材质与热图；
- `char`：人物 techset 变体（衣物头发低温、但眼镜不亮）。

半透明与 `unlit` 材质无热成像版本。Linker 构建时需加载 `patch_mp.ff`。旧 mod 需重建重装才能带入热成像配置。

## 物理

| 键 | 含义 |
|---|---|
| `chains` | `[{"name": "charbraid", "parent": "j_spine4", "bones": ["MidHairBackA7", ...], "place"?, "sim"?: {...}}]`。**默认不写**。列出的 PMX 骨骼保留为真骨骼 `j_sk_<name>_<k>`（未列出的下级子骨归并到对应链骨），构建时 `physbake.py` 模拟并写入全部 734 个原版全身动画，安装/合并自动带上（精简打包不降级）。`name` 仅限 `[a-z0-9]`，**同 mod 合并的所有角色间不可重名**。只选有权重骨（常隔一根），至少 2 根，每根占 1 骨预算。`parent`：颈以下长发挂 `j_spine4`，胸前鬓发挂 `head`（长发挂 `head` 会剧烈乱甩）。`sim` 覆盖 `physbake.DEFAULTS`（裙摆用弹簧模式 `spring_hz > 0`）。`hitbox.py` 自动给 `j_sk_*` 设零判定框。同 mod 链骨骼合计 **≤ 49**。详见 `reference/physics.md` |

## 构建环境变量

- `CHARFORGE_THERMAL`：热成像模式（默认 `stock`，可选 `own` / `white` / `char`）。
- `CHARFORGE_NO_PHYS_CACHE=1`：忽略物理烘焙缓存强制重烘。
- `CHARFORGE_NO_BLENDER_PREVIEW=1`：跳过 `build` 末尾自动生成 `preview_blender.png`（适合批量构建后统一执行 `blender_preview.py`）。
