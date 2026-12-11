# 案例：Cordis Die 非常规形态五人包（替换 `cd`，按兵种）

**状态：已构建打包，当前最终版本无完整游戏内实测记录**（早期版本进图验证过基础加载，后续微调了个别配置，使用或复现时请重点做进图实测）。本案例汇总了高阶形态（lv2）、爆衣换装网格与宿舍特殊变体在同一阵营包内的处理技巧。

全部素材为游戏提取（仅自用），配置均启用 `joint_fix: true`、`prune_face: true`、`long_hair: "head"`，除小体型例外均采用默认折中骨架（`0.6/0.5/1/1`、`torso_depth: 1.2`、`arm_thick: 1.15`）。

## 五类槽位的技术要点

| 兵种槽 | 形态类型 | 关键配置与经验 |
|---|---|---|
| 突击（`cd:default`） | 成年 lv2 形态 | `exclude` 掉无贴图 `lv2_prop*` 特效；用两条 `move` 规则把错位的发片与挂件旋转平移并按高度重设权重；半透明层 `lv2_body02` 设 `alpha: "blend"` |
| 狙击（`cd:rifle`） | Titan 目录爆衣网格 | 服装镂空部分 `body01` 设 `alpha: "test"` |
| 霰弹（`cd:spread`） | 宿舍特殊泡沫变体（`body02_skm`） | 用 `copy_weights` 从同角色常规宿舍 PMX 材质 0 复制蒙皮权重；第一人称手臂通过 `viewhands_pmx` / `viewhands_use` / `viewhands_materials` 改用常规宿舍 PMX（避免第一人称带泡沫）；泡沫材质指定纯白贴图 |
| 冲锋枪（`cd:smg`） | 小体型角色爆衣网格 | **原比例例外**：该角色属小体型骨架组（肩宽 ~7.7"，一般少女 9.2~10.5"），改用 `skeleton` 五项全 `1` + `legs: 1`、`torso_depth`/`arm_thick` 为 `1.0` |
| 机枪（`cd:mg`） | `Props/Girl/` 路径爆衣网格 | 爆衣网格并不全在 `Characters/Titan/`，须按 `DT_MeshReplaceConfig` 定位（详见 `reference/snowbreak_extract.md` 第 6 节） |

## 实测待确认要点
- 各兵种在 `cd` 阵营出场的地图（可查 `mapstable.csv`）是否正确切换；
- 泡沫变体第三人称外观与第一人称替换手臂是否衔接自然；
- 爆衣服装的镂空/半透明边缘效果；
- 小体型原比例角色与其余默认折中角色同场时的视觉比例。
