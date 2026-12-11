# 案例：外部加特林皮肤 → 死亡机器外观 `mp_qxsq_dm`（已定稿，实测通过）

工具位于 `tools/QxsqDM/`（`build.py [--install]`、`export_geom.py`、`icons/make_icons.py`、`README.txt`）。目标：保留 BO2 死亡机器（`minigun_mp`）全部第一人称动作与数值，仅替换外观与连杀图标。

## 素材来源与组装

- 源模型：Snowbreak 某加特林武器皮肤网格（主体 SkeletalMesh + 握把/弹匣两个 StaticMesh `_sm` 部件；用户需自行从合法来源准备，仅限个人离线自用）。
- `_sm` 部件通过 `tools/SnowExtract/se.py json` 导出的 `wp_magazine` / `wp_grip` 插槽按公式组装（见 `SKILL.md`）：握把件为枪尾钩形托臂（`wp_grip` 仅含旋转），弹匣为机匣下方筒形弹匣。

## BO2 侧资产

`minigun_mp`（`common_mp.ff`），`t6_wpn_minigun_view` / `_world`（glTF，rigid，节点含 `j_barrel`、`j_bullet1..12`、`j_handle1/2` 等），`viewmodel_minigun_t6_*`（`ads_up/down` 为空），`spinUp 0.1`、`spinDown 0.4`、`spinRate 55`；`minigun_drop_mp` 为补给箱掉落物。

## 模型改造要点（Blender 内，均已定稿）

- **侧握把 `dm_side_handle`**：从原版死亡机器复制权重在 `j_handle1/j_handle2` 的面（889 顶点，保留顶点组），按「枪管轴线重合、枪口对齐」平移 `(0.132, −1.041, −0.009)` m（记入对象属性 `bo2_to_snow_offset`，反向平移即把外部枪放进 BO2 `j_gun` 坐标系）。配色分 `qxsq_handle_white`（`j_handle2` 握框）/ `qxsq_handle_blue`（`j_handle1` 底座），取外部皮肤贴图中位色乘原 BO2 贴图明暗 + 保留原法线。
- **侧握把是铰链摆臂**：`j_handle1` 只绕自身 Z 轴（竖直）转、无平移：静止 `0°`、掏枪前 `15°`、正常持枪（待机/开火/冲刺/拔枪后）**`67°`**，换弹中途回到 `15°`；`j_handle2` 另有相对转动。按静止姿势加长支架会在 `67°` 时脱离枪体 → 不加长，另建固定铰链座 `dm_hinge_mount`（白横撑 + 蓝铰链销，`j_gun` 权重）从枪身（`y −0.535`）连到铰链（外部坐标 `(−0.020, −0.429, −0.0685)`）；288 帧摆臂全程不穿枪身/弹匣。
- 删除源皮肤顶部提把小件，避免遮挡视野。
- **后提把上下翻转**：把后提把网格与枪身尾部钩尖/底部刀片连通块（`x < −0.44` 且 `z <= 0.0065`，507 顶点）绕「过 `(y −0.55, z 0.023)`、平行枪管」的轴旋转 `180°`（纯旋转不镜像），使钩子朝上。第三人称右手掌心到提把距离从 `10 cm` 降为 `1.1 cm`，6 个姿势全部握实。
- **转动枪管与枪口焰**：转动枪管簇（3482 顶点，转轴与 `j_barrel` 重合）全部绑定 `j_barrel`（原版枪管旋转由引擎/动画驱动，无需额外动画）。新 `tag_flash`：第一人称 `j_gun` 空间 `(26.22, 0, 2.83)` in（原版 `(26.2, 0, 4.11)`）；第三人称 `tag_weapon` 空间 `(34.40, −0.008, −6.92)`（原版 `z −5.60`）。
- **第三人称**：世界模型根 = `tag_weapon`，全长 `47.8 in`（第一人称 `37.2 in`），1:1 不缩放，枪口对齐 `tag_flash x 34.40`，枪管轴对齐 `j_barrel (y −0.008, z −6.92)`。左手握世界模型竖直短握把（`x 9–14`、`y 6–12.5 in`）→ 复制为 `dm3p_side_handle` + 横撑 `dm3p_mount`（`y −0.3~6.4 in`）。穿模统计：5 个姿势仅 0~1 顶点（原版 27~40），换弹姿势 174 顶点（原版 86）。右手位于枪尾 `(−14.6, −0.7, −2.2)` in。仅出 1 档 LOD（距离 2500）。

## 动画预览结论

用 `bo2rig` FK 烘焙 10 个 `viewmodel_minigun_t6_*` 第一人称动作（288 帧）与 6 个 `pb_minigun_*` + `pt_minigun_*` 第三人称姿势，相机挂 `tag_camera`（垂直 FOV `51.1°` = 4:3 下 `cg_fov 65`）：
- 死亡机器第一人称**只看得到左手**（右肩在动画中位于相机后方约 22 in，属正常设计）；左手全程握实侧握把，仅换弹末段（第 224 帧）轻擦枪身 2 个采样点；
- 新枪尾部比原版长 10 in，画面右下机匣离镜头更近（待机 `3.6 in` vs 原版 `5.0 in`；冲刺 `1.8 in` vs 原版 `2.8 in`），实机观感可接受，无需缩放。

## 构建与材质坑

- 输入由 `tools/QxsqDM/export_geom.py` 导出的本地 `work/geom_view.json` / `geom_world.json`，`build.py` 同名覆盖 `t6_wpn_minigun_view/_world`。
- 顶点单骨骼：枪身/弹匣/后提把 → `j_gun` / `tag_weapon`，枪管簇 → `j_barrel`，第一人称侧握把保留 `j_handle1/2`。
- 6 个材质：`qxsq_body/mag/grip` = 原版 `mtl_t6_wpn_minigun` 模板 + 外部颜色/法线（旋度为正不翻转）/高光 + 白 AO，双面；`qxsq_body_glass`（枪口段 1514 面，源 UE 标记为 `BLEND_Translucent`）第一轮曾套用防暴盾玻璃模板，实机出现透明/背面穿透 → **改用不透明双面枪身材质后实测修复**；`qxsq_hwhite/hblue` = 原版材质仅替换染色颜色图（原版法线/高光/AO 走引用）。
- 产物参考尺寸：`mod.ff` 约 0.6 MB + `mod.iwd` 约 1.0 MB。
- 与 WeaponForge 资产合并（`merge_mods`，`tools/WeaponForge/modpack.py`）离线校验通过：合并后 `mod.ff` 内 xmodel 76,398 / 72,420 顶点，16 张贴图与原 `mod.iwd` 逐字节一致。

## 连续得分奖励图标（实测通过）

死亡机器相关 2D 图共 9 张核心资产（`hud_minigun` / `hud_obit_minigun` / `ks_menu_minigun_64` / `dmachine_drop` 在 `common_mp`；`ks_menu_minigun_256` / 两张奖章 / `emblem_bg_streak_deathmachine` 在 `code_post_gfx_mp`；`ks_menu_minigun_menu` 在 `ui_mp`）。已替换 4 张：
- `ks_menu_minigun_256`（材质 `hud_ks_minigun_big`，获得弹窗，带激光扫描特效，`noise_2d` / `f35_wireframe` 走引用；配套 `hud_ks_minigun_256`）
- `ks_menu_minigun_menu`（`hud_ks_minigun_menu`，选连杀菜单）
- `ks_menu_minigun_64`（`hud_ks_minigun`，局内连杀图标；注意原版左右镜像）
- `dmachine_drop`（`hud_ks_minigun_drop`，补给箱标记：保留原版灰底板 + 橙色尖角，仅替换枪身）

做法：同名 `image`（单级 DXT5，尺寸与原版一致）+ 原版材质 JSON 原样复制。在 Blender 用 50mm 相机从右前上方渲染（枪口朝右上 35°），再由 `tools/QxsqDM/icons/make_icons.py` 按原图内容框裁切缩放。未替换 `hud_minigun`、`hud_obit_minigun`、奖章与名片背景。
