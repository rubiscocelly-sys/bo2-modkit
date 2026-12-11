# 批量为人物配置补齐面部表情（标准作业清单）

## 背景

- 面向《黑色行动2》（Plutonium T6）离线人物 mod，由 `tools/CharForge/charforge.py` 从人物配置 `characters/<name>.json` 构建。
- 面部表情系统已在多组同骨架 PMX 角色上实测定稿：待机、眨眼、开火 / 受伤、死亡表情均正常。本文记录将 `face_rig` + `face_anims` 批量推广到其他带面部骨骼的人物配置时的标准步骤与校验项（批量任务可按需交由子代理逐个执行）。
- 参考文档：
  1. [`skills/bo2-player-model/SKILL.md`](../../../../skills/bo2-player-model/SKILL.md)（面部表情流程章节）
  2. [`skills/bo2-player-model/reference/config_keys.md`](../../../../skills/bo2-player-model/reference/config_keys.md) 中 `prune_face`、`face_rig`、`face_anims`、`face_donor` 键说明
  3. 通用示例配置 [`examples/charforge/example_character.json`](../../../../examples/charforge/example_character.json)
- 表情动画和客户端脚本是共用的（位于 `research/face/tuned_pf/`、`research/face/tuned_death/`、`research/face/csc_override/build/staging/`），构建时自动打包。

## 适用范围

- 适用于带 UE4 / 标准面部骨骼（`EyeJoint_*`、`*LidMain*`、`JawJoint_M`、`*LipJoint*`、`EyeBrow*` 或同类命名）的人物 PMX 配置。
- 社区重建 PMX（仅有 morph 无面部骨骼）需先配合 `face_donor` 借用同角色游戏提取版的面部权重，再开启 `face_rig` + `face_anims`。
- 跳过不含面部骨骼的模型以及实验/临时测试配置。

## 单人物操作步骤

1. 修改前备份原配置：`characters/<name>.json` → `characters/<name>.json.bak_<MMDD>`。
2. 在配置中加入：
   ```json
   "prune_face": true,
   "face_rig": {"lid_depth": 1.4},
   "face_anims": true
   ```
   （窄眼角色可在 `face_rig` 中补充 `"lid_gain": 0.4`；其他键保持不变。）
3. 在 `tools/CharForge` 目录顺序构建（切勿并行）：
   ```powershell
   python -I charforge.py build --config characters\<name>.json
   ```
4. 逐项核对构建日志：
   - 确认输出 `Finished with 0 warnings, 0 errors` 与 `built ... mod.ff`。
   - 检查 `face bone` 映射日志：眼球（`j_eyeball`）、眼皮（`j_eye_lid`）、下巴（`j_jaw`）、嘴唇（`j_lip`）、眉毛（`j_brow`）均应映射成功（正常角色通常有 13 行以上 `face bone` 映射）。若只映射了部分骨骼，或报 `unmapped targets` / 找不到面部骨骼，则还原配置备份并记录缺失骨骼名。
   - 检查 DObj 骨骼预算（`dobj bones: body + attachments = N`）不得超过 `130`、单 LOD 顶点不得超过 `32767`。超限时还原配置备份并记录，切勿随意删减其他配置项。
5. 全部构建通过后，为每个成功人物生成 Blender 姿态面板预览数据：
   ```powershell
   python -I research\charpanel\prep.py <name1> <name2> ...
   ```
6. 核对 `work\<name>\preview_blender.png` 是否生成（构建会清空 `work\<name>\` 并自动重出；若日志出现 `blender preview FAILED` 或设置了 `CHARFORGE_NO_BLENDER_PREVIEW=1`，运行补齐）：
   ```powershell
   python -I blender_preview.py --jobs 3
   ```

## 安全约束

- 批量验证阶段**不要安装**（不运行 `install` / `install-merged` / `uninstall`，不改动 `<BO2_GAME>\storage\t6\mods\` 与全局脚本），安装前必须完全关闭游戏。
- 单个角色构建失败时还原其配置备份并继续处理下一个，不影响其他角色。
- 完成后汇总记录：角色名 | 结果（成功 / 已还原跳过）| `face bone` 映射行数与覆盖原版骨骼 | `dobj bones` 数值 `N` | 失败原因（如有）。
