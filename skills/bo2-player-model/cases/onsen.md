# 案例：浴巾/温泉装五人主题包（替换 ISA，宿舍 `suit60`）

**状态：已定稿（Blender 预览确认后进游戏实测正常）**。五套模型均来自宿舍浴巾换装（`suit60`，经 `tools/SnowExtract/dorm_suits.py` 提取，身体 + 独立鞋网格 `--share` + 脸），按 5 兵种替换 `isa`。

## 本案例引入的 4 项核心能力
1. **贴身浴巾穿皮肤修复（`push`）**：
   - 先用 `wrap` 把浴巾权重转移到身体皮肤，再用新增的 **`push`**（`charforge.py cloth_push`）将静止姿态下被骨架转换压入皮肤内部的布料顶点沿皮肤法线推出 `margin` 英寸（常规角色 `0.15"`，胸围/曲线差异较大者 `0.35"`）。
   - **检验注意**：脚本统计的“位于皮肤内的顶点数”不可靠（大量命中来自浴巾内表面），**应以 Blender 近景渲染图目视结果为准**。
2. **头发 `UseUV1 = 1` 错位修复**：
   - 两名角色在游戏材质 JSON 中设了 `UseUV1 = 1`（采样 `TEXCOORD_1`），导致导出后头发贴图严重错位。
   - 解法：导出 PMX 时加 `--uv1 "hair01_inst(_2)?$"` 重导。由此确立常规检查项：**提取任何Snowbreak模型前先查材质 JSON 的 `UseUV1`**。
3. **小体型头部细部防减空（`lod_keep`）**：
   - 对五官与细发片易被统一减面破坏的角色配置 `lod_keep`：`face01: [1, 0.75, 0.5]`、`eye01: [1, 1, 0.8]`、`hair01`/`hair01_2: [1, 0.7, 0.5]`。
4. **第一人称手臂/拇指比例修正**：
   - 新增三项 viewhands 参数并成为后续常用默认配置：
     - `thumb_slim: 0.3`（拇指根部顶点向拇指轴收细）；
     - `thumb_in: 0.4`（拇指向掌心平移 0.4 英寸）；
     - `vh_arm_thick: 1.35`（小臂/手腕径向放大 1.35 倍，手指不变）。

## Blender 预览工具演进注记
- 本案例是早期引入 Blender 预检（进游戏前先在 Blender 查穿模）的起点：早期使用 `research/joints/pose.py` 导单帧 OBJ，或逐帧导出 `.pc2` + `MESH_CACHE` 修改器预览 `pb_combatrun_forward_loop`（50 帧，原版无独立步枪 walk）与 `viewmodel_hk416_first_raise`（59 帧，相机骨 `tag_camera` 朝 `+X`）。
- 现已由完整的真骨架 **CharPose 面板**（`tools/CharForge/research/charpanel/`，见 `SKILL.md` 步骤 5b）取代。
