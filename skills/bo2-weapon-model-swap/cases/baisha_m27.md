# 案例：外部步枪皮肤 → M27 外观（`BaishaM27`），及独立新武器 `BaiShaZouMing_mp`

素材来源：Snowbreak 某突击步枪武器皮肤（由用户本地自行提取准备，仅限个人离线自用）。工具目录：`tools/BaishaM27/`（外观覆盖）与 `tools/BaiShaZouMing/`（独立新武器）。

## A. 外观覆盖：`mp_bszm_m27` / `mp_bszm_m27_rds`（已定稿，实测通过）

工具位于 `tools/BaishaM27/`（`build.py [--variant rds] [--install]`、`export_geom.py`、`tools/`、`README.txt`）。实测验证：同名 `xmodel` / `xanim` / UI 图标 `image` 覆盖全部生效；`attachmentunique` 可单独打进 `mod.ff` 覆盖原版；原版红点镜几何并入枪模挂 `tag_sights` 可作为内置机瞄使用。

- **覆盖资产**：`t6_wpn_ar_hk416_view/_world`、`t6_attach_mag_hk416_view/_world`（骨架照抄原版，只改 `tag_flash`）；快速弹匣 `t6_attach_fastmag_hk416_*` = 原版几何换色；`bszm_extmag_view/_world`（原版普通弹匣几何换色，用于扩容弹匣）；8 个 `au_hk416_*`：`grip`、`acog+grip`、`dualclip+grip`、`holo+grip`、`rangefinder+grip`、`grip+sf`（无握把版）、`extclip`（显示 `bszm_extmag_*` 且 `disableBaseWeaponClip=1`）、`silencer`（偏移随加长 4.87 in 的枪管前移）。原版武器文件 `hk416_mp` / `sf_` / `gl_` / `dualoptic_` 不动。
- **材质**：`mtl_bszm_body/mag/scope`（原版武器材质模板 + 外部枪颜色/法线/高光，双面）、`mtl_bszm_fm_a/fm_b`（原版材质只换染色后颜色图）。
- **对位**：1:1 不缩放，平移 `(-6.707, 0, 1.154)` in：枪膛轴线 `z 2.43` 与原版重合，弹匣插槽落在原版偏移 `(3.389, -0.383)`，握把/扳机/弹匣井/顶部导轨（`z 3.75` = 原版瞄具挂点高度）自然对齐；瞄具/镭射偏移无需修改。世界模型 = 第一人称坐标 + `(-9.81, 0, -3.0)`。拉机柄部件挂 `j_handle`。
- **自带前握把改形**：以后端 `x 5.43` 为基准沿枪管拉长 1.36 倍、加宽 1.6 倍、手掌区底面压平到 `z 1.12`、钩环前移 `2.52` 至食指前，使原版待机左手刚好包住。
- **标准版（自带瞄具）**：瞄具保持原高度（轴线水平 `z 5.25`）；开镜动作由 `tools/BaishaM27/tools/make_ads.py` 重做（算法见 `SKILL.md`）。第一人称删掉两片遮挡镜片并在筒内加红点（引用原版氚光材质 `mtl_t6_attach_tritium_red_glo`），挂 `tag_sights`。
- **rds 版（内置红点机瞄）**：去掉自带瞄具，将原版红点镜几何并入枪模（底座与镜框重新配色，镜片/准星引用原版材质；底座含原 `_camo1`/`_camo2` 材质 + 镜框 `z<0.75` 的夹具扳手）；开镜用原版红点镜动画改名覆盖。
- **UI 图标**：`tools/BaishaM27/tools/make_icons.py` 将输入图镜像成枪口朝左，裁切为 `menu_mp_weapons_hk416`（256×128 DXT5）与 `_big`（512×256 DXT1）。
- **已知局限**：迷彩对新枪身无效；无战队标签/徽章面；下挂 M320 与自带前握把穿模；`j_bolt` 未挂顶点；镭射盒沿用右侧原偏移；源贴图分辨率为 512（枪身）/ 256。

## B. 独立新武器：`BaiShaZouMing_mp`（`mp_BaiShaZouMing`，离线回读通过，未实测）

目标：将 `BaishaM27` 红点版模型 + MWII M16 动作包 + M27 数值做成独立新武器（不覆盖原版 M27）。工具位于 `tools/BaiShaZouMing/`（`build.py` 复用 `tools/BaishaM27/build.py` 的 rds 管线；另有 `make_dual.py`、`demo_export.py`、`blender_demo.py`、`README.txt`）。

- **武器与表格**：`BaiShaZouMing_mp` / `sf_` / `dualoptic_` 逐字段复制原版 `hk416` 三个文件，仅改名、模型、图标、M16 动作与换弹/冲刺循环时间；18 个 `au_BaiShaZouMing_*`（去掉榴弹）= 原版 + `BaishaM27` 握把/扩容弹匣/消音器改动 + M16 包 au 覆盖；`statstable` 选用原版空行（示例 **key 12**，与其他新武器合集并存时需错开 key）。`ammoName` / `clipName` / `parentWeaponName` / `camo` 保持 `hk416`。
- **资产命名**：weapon `BaiShaZouMing_mp` / `sf_…` / `dualoptic_…`；au `au_BaiShaZouMing_*`；xmodel `t6_wpn_ar_BaiShaZouMing_view/_world`、`t6_attach_mag_/fastmag_/extmag_BaiShaZouMing_*`；xanim `viewmodel_BaiShaZouMing_*`（20 个）；图标 `menu_mp_weapons_BaiShaZouMing`（+ `_big`）。
- **动作**：MWII M16 包（`tools/AnimForge/packs/m16_hk416.json`，18 个）+ rds ADS in/out；待机 / 匍匐 / 鱼跃 / 瞄具开镜保留原版 hk416 动画；快速弹匣 = M16 快速换弹。
- **大小写风险提示**：大小写混合资产名在 OAT 回读正常，若实机遇到无法获取武器或配装菜单不显示，优先改为全小写排查。
- **双弹匣机制（离线验证通过）**：
  - 运行 `python -I tools/BaiShaZouMing/make_dual.py --check`（校验不带 `dual_mag` 的 4 个换弹与原动作包逐字节一致）；`build.py` 给枪模增加骨骼 `tag_clip_full` + 一份弹匣网格。
  - 每帧规则：插在弹匣井里的源弹匣走 `tag_clip`，其余可见弹匣走 `tag_clip_full`（网格相同，切换骨骼无视觉跳变）。
  - MWII M16 源中**仅战术换弹真正有两个弹匣**（新弹匣 `j_mag2` 第 15 帧拿出、39 帧插入；旧 `j_mag1` 第 27–54 帧拔出收起），第二弹匣在第 17–48 帧出现；空仓/快速换弹保持单弹匣。插弹匣时刻 `66 → 39`（`reloadAddTime = 1.3`）。
  - 扩容弹匣 au 使用单弹匣换弹 `viewmodel_BaiShaZouMing_reload_single` + `hideTags tag_clip_full`。
  - 核查全部 48 个动画，停放的第二弹匣均处于画面之外。
  - **坑**：`tools/AnimForge/retarget.py` 的 `run` 会清掉模板动画里没有的骨骼轨道（`driven` 集合），新增的 `tag_clip_full` 必须加进 `driven`。
- **瞄具核对（Blender 离线）**：开镜末帧 7 个瞄准点（含 Hybrid 上下两镜）均在屏幕中心；Reflex 底座贴合（`-0.005`），ACOG / EOTech / Target Finder / MMS 离机匣顶 `0~0.05 in`；Hybrid（`dualoptic`）前夹座伸到护木略陷进 `0.24 in`（护木顶 `z 3.89`，机匣顶 `3.75`），侧夹座因机匣宽于 Picatinny 导轨略陷进约 `0.1 in`（177 顶点），保持现状。
- **Blender 演示**：运行 `tools/BaiShaZouMing/demo_export.py` 生成本地 `work/blender_demo.json`，在 Blender 中执行 `exec(open("tools/BaiShaZouMing/blender_demo.py", encoding="utf-8").read()); bszm_build()`，N 面板「BaiShaZouMing」支持逐动作播放、1x/0.5x/0.25x 调速、第一人称/侧视切换及高亮显示 `tag_clip_full` 第二弹匣。注：Blender 5.3 使用分层动作（slot + channelbag）；开镜动画只有 `tag_torso` 轨道，其余骨骼需取待机姿势。
- **待实测项**：进图与配装可选、模型与图标、M16 动作、战术换弹双弹匣、各瞄具、第三人称。
