# 案例：SEALS 阵营五人主题包（替换 SEALS，按兵种）

**状态：已定稿（进游戏实测正常）**。4 名角色为游戏直接提取模型（含两套 lv2 形态），1 名为社区改造 PMX + 游戏原版肤色贴图混用，按 5 兵种替换 `seals`。

## 五类槽位技术要点
- **机枪槽**：常规游戏提取标准配置（`joint_fix` + `prune_face`）。
- **霰弹槽**：使用 `wrap` 解决左腿抬起穿出短裙片的问题。
- **狙击槽（lv2 形态）**：`exclude` 无贴图 `lv2_prop01` 特效；将裙链（`QZ_Bone_lod0_*`）用 `bone_rules` 绑 `pelvis` 并加 `wrap`，避免身体前倾时整条裙子向上飞起。
- **冲锋枪槽（lv2 形态）**：`exclude` 无贴图 `lv2_fx01` 翅膀特效。
- **突击槽（社区 PMX + 游戏肤色混用）**：采用社区 PMX（条款仅自用、禁止二次配布/拆件），同时替换为游戏提取（反和谐版）的 `body00_d` / `face01_d` 颜色贴图与 `body00_n` 法线贴图（事先验证两者 UV 完全同布局）。
  - *注：该角色当时未直接用游戏提取网格，主要是因为游戏版“手指弯曲鼓成一团”且爪手套偏厚；后续在 `cases/gown.md` 中查明手指鼓包实为 **4 节手指骨架掌骨未顺移**（已在 `gltf2pmx.py` 修复）。*

## 本案例引入的配置项（不写时与旧构建逐字节一致）
- `drop`：按 PMX 坐标框删除指定材质的三角面（`{"material", "box": [x0, x1, y0, y1, z0, z1], "abs_x"}`）。
- `hand_scale`：以手腕为中心缩放手部网格并做平滑权重过渡。
- 参数详情见 `reference/config_keys.md`。

## Blender 离线静帧坐标备注
若用 `tools/CharForge/research/joints/pose.py` 导出 `pb_stand_alert` 第 0 帧 OBJ 在 Blender 中预览：单位为英寸（需 `× 0.0254` 转米）、Y 轴向上、导入后朝 `+X`（绕 Z 转 `−90°` 面向 `−Y`）。现已统一由 CharPose 面板（`SKILL.md` 步骤 5b）替代。
