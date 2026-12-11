# 示例配置说明（`examples/`）

本目录提供不依赖任何第三方版权素材或私人路径的**脱敏配置模板**，帮助首次使用本工具链的开发者快速上手。

---

## 目录清单

| 文件 | 适用工具 | 说明 |
|---|---|---|
| [`charforge/example_character.json`](charforge/example_character.json) | [`tools/CharForge`](../tools/CharForge/README.md) | 适用于「带长发与多层裙摆的 PMX 模型」的完整人物配置模板（纯合法 JSON，可直接作为新角色配置的起点） |

---

## `charforge/example_character.json` 逐字段详解

> 完整配置键与默认值见 [`skills/bo2-player-model/reference/config_keys.md`](../skills/bo2-player-model/reference/config_keys.md)；引擎硬上限见 [`docs/limits.md`](../docs/limits.md)。
>
> 制作新角色前，请先对你的 `.pmx` 运行一次探测命令，查看材质序号、顶点数和带手部权重的材质：
> ```powershell
> python -I tools\CharForge\charforge.py info --pmx <your_model.pmx>
> ```

### 1. 基础标识与拆分
- **`pmx`**：源 `.pmx` 文件路径，相对本 JSON 文件所在目录解析。
- **`name`**：纯 ASCII 英文资源名（只能用字母、数字、下划线）；多个合并安装的人物之间不得重名。
- **`label`**：在 WeaponForge 界面显示的中文说明名称。
- **`factions`**：要替换的 BO2 阵营列表，可选 `seals`、`fbi`、`isa`、`pmc`、`pla`、`cd`（按 `game[team]` 匹配，自动覆盖天气变体）。
- **`classes`**：限定替换的兵种列表，可选 `assault`、`smg`、`sniper`、`shotgun`、`lmg`；留空 `[]` 表示替换该阵营全部兵种。同一阵营下不同兵种可分配不同人物。
- **`parts`**：按材质序号拆分模型，分号 `;` 分隔各个模型：
  - 第 0 组（示例 `"0,1,2,3"`）为**主体模型**（唯一参与受击判定，必须包含头部、四肢以及**所有带手部权重的材质**）；
  - 其余组（示例 `"4,5"`）为**附件模型**（例如头发、外裙，经 `attach()` 蒙皮挂载，采用裁剪骨架）。
  - 单组 LOD0 顶点必须 ≤ `32767`，且主体 + 所有附件的骨骼总数必须 ≤ `130`（BO2 实体 DObj 硬上限 `160`）。
- **`exclude`**：构建时忽略的材质序号列表（例如手持道具 `*_prop*`、地面阴影片 `*_shadow`、表情叠加片等）。`parts` 与 `exclude` 合起来必须覆盖 PMX 中的全部材质。

### 2. 缩放、贴图与 LOD
- **`scale`**：MMD 单位转 BO2 英寸的倍率，默认 `3.2`。
- **`tex`**：贴图最大边长（默认 `1024`；高光图自动限制最大 `512`）。
- **`lods`**：Blender 无界面减面比例（默认 `"0.35,0.15,0.06"`）。**切勿设为空字符串**，单 LOD 会触发 BO2 蒙皮缓存溢出导致模型闪烁。
- **`lod_keep`**：按材质名单独覆盖 LOD1–3 减面比例（`>= 1.0` 表示不减面）。长发细发片或眼睛在全局 0.06 减面下容易消失或破面，可用此项保护（示例保留 `hair01` 与 `eye01`）。

### 3. 体型与骨架比例（推荐默认值）
- **`torso_depth`**（默认 `1.2`）：骨盆至胸口的前后厚度倍率。
- **`arm_thick`**（默认 `1.15`）：上臂与前臂的径向粗细倍率（同时作用于第三人称与第一人称手臂）。
- **`skeleton`**：各部位向 PMX 原始比例靠拢的权重（`0.0` = BO2 原版骨架，`1.0` = PMX 比例），仅影响第三人称主体与附件，不改变第一人称手臂：
  - `"shoulder": 0.6`：**只修改网格、不修改肩骨位置**（BO2 第三人称站/蹲无左手 IK，改肩骨会导致左手明显离枪）；
  - `"hip": 0.5`：适度收窄髋关节横向间距；
  - `"neck": 1.0`、`spine: 1.0`：按 PMX 对齐头颈高度与脊柱腰/胸分段，不改手臂相对位置，左手握枪偏差保持 `0.00`。

### 4. 长发、挂件与蒙皮修正
- **`long_hair`**：设为 `"head"` 时，颈部以下垂落的长发按头部变换摆放，保持自然垂坠形状（旧默认 `"chest"` 会随胸腔前倾偏移）。
- **`head_bones`**：骨骼名前缀列表，整条链刚性绑定到头部（示例中 `"hair_acc_"` 对应发饰/头纱等）。
- **`bone_rules`**：按精确正则（`match`）或前缀（`prefix`）重写特定骨骼链的蒙皮目标（`skin`）与摆放参考框（`place`）。跨腰线的背后长丝带/挂件建议整条挂在 `"back_mid"`，防止随胸腔旋转 20° 而被甩开。
- **`joint_fix`**：设为 `true`（或 `{"knee": 2.0, "elbow": 2.0}`），平滑肘/膝关节附近顶点权重分布，避免直接提取的游戏模型在蹲姿/弯曲时关节塌陷。
- **`prune_face`**：设为 `true` 裁掉主体上未使用的原版面部叶子骨骼（最多省 21 根骨骼预算；同时开启 `face_rig` 时仅裁掉未映射的 6 根）。
- **`face_rig` 与 `face_anims`**：
  - 仅在 PMX 含有对应面部骨骼（如 `EyeJoint_*`、`*LidMain*`、`JawJoint_M`、`*LipJoint*`、`EyeBrow*`）时启用；若普通 MMD 模型没有面部骨骼，请将这两项改为 `false`（或另配 `face_donor` 从同角色带面骨 PMX 借权重）。
  - `lid_depth: 1.4` 把眼睑枢轴后移 1.4 英寸，使偏平的二次元眼皮能在原版 25° 眨眼角度下闭严；窄眼角色可调低 `lid_gain`（如 `0.4`）。
- **`wrap`**：裙摆/布料权重转移，支持列表按顺序执行：
  - 第 1 步把外层裙摆（`skirt_outer`）按到身体（`body01`）的距离混合大腿权重，并用 `keep: ["back_mid"]` 保护后片不被拉回臀腿；
  - 第 2 步让内层衬裙（`skirt_inner`）同时抄身体与外层裙摆的权重，避免动作时内外层穿模。
  - **注意**：不要把长丝带或飘带包含进 `wrap`，否则会沾上大腿权重导致拉扯变形。
- **`foot_lift`**：高跟鞋角色若脚尖陷入地面，可设为正值（单位英寸，例如 `1.0`）抬高膝盖以下网格（骨骼不动）；平底鞋保持 `0.0`。

### 5. 材质配置（`materials`）
键名为 PMX 材质的 ASCII 名称（非 ASCII 或 `body01` 等通用名容易被自动分类误判，建议全部显式写 `kind`）：
- **`kind`**：`skin`（皮肤）、`eye`（眼球）、`hair`（头发）、`cloth`（布料），决定自动生成的高光与光泽度范围。
- **`normal`**：法线贴图路径（相对 PMX 目录；设为 `""` 生成平法线；绿通道朝向由旋度检测自动判断，必要时可手写 `"flip_green": true/false`）。
- **`ilm`**：卡通渲染 ILM 贴图（B 通道褶皱细节、G>128 金属边），用于生成布料高光贴图。
- **`two_sided`**：设为 `true` 关闭背面剔除（单面发片、丝带、裙摆强烈建议开启）。
- **`alpha`**：`"blend"`（半透明纱/薄层，DXT5）或 `"test"`（镂空花边 alpha≥128）；不透明材质省略此键。

### 6. 烘焙物理链（`chains`）
- 示例默认留空 `[]`（推荐默认关闭，稳定且不消耗骨骼预算）。
- 如需为长发辫子启用离线烘焙物理（播放原版动画时摆动），可改为：
  ```json
  "chains": [
    {
      "name": "examplehair",
      "parent": "j_spine4",
      "bones": ["HairBack_01", "HairBack_03", "HairBack_05"]
    }
  ]
  ```
  注意：`name` 仅限 `[a-z0-9]` 且同 mod 内所有人物不得重名；长发挂 `j_spine4`、短鬓发挂 `head`；同一 mod 所有链骨骼总数上限 **49**。详见 [`skills/bo2-player-model/reference/physics.md`](../skills/bo2-player-model/reference/physics.md)。

---

## 构建与验证命令

将模板复制为你自己的配置（如 `tools/CharForge/characters/my_char.json`）并修改 `pmx`、`name`、`parts` 与 `materials` 后运行：

```powershell
# 1. 构建人物包
python -I tools\CharForge\charforge.py build --config tools\CharForge\characters\my_char.json

# 2. 关闭游戏后单独安装测试
python -I tools\CharForge\charforge.py install --name my_char
```
