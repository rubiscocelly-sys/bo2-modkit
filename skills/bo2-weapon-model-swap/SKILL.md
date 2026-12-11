---
name: bo2-weapon-model-swap
description: 将外部枪模（例如 Snowbreak 导出的武器皮肤网格，示例工具位于 tools/QxsqDM、tools/BaishaM27、tools/BaiShaZouMing）换进《黑色行动2》（T6，Plutonium）多人模式的现有武器外观，或打包为独立新武器：涵盖同名 xmodel 覆盖、骨架照抄原版 glTF、StaticMesh 插槽组装、刚性模型根骨骼、开镜镜头位置算法、配件挂点、双弹匣、UI/连杀图标替换与打包避坑。适用于武器换模、枪械外观 mod、自定义新武器模型对位；换动作请用 bo2-weapon-anim，整把移植 MW3 武器请用 bo2-mw3-weapon-port，迷彩贴图请用 bo2-weapon-camo。
---

# 外部枪模 → BO2 武器外观（同名 xmodel 覆盖 / 独立新武器）

两个已完整跑通的参考示例（完整尺寸、数值、步骤与坑见 `cases/`）：
- `cases/qxsq_deathmachine.md`：加特林武器皮肤 → BO2 死亡机器外观替换（`mp_qxsq_dm`，实测通过），工具 `tools/QxsqDM/`。
- `cases/baisha_m27.md`：步枪武器皮肤 → BO2 M27 外观替换（`mp_bszm_m27` / `mp_bszm_m27_rds`，实测通过）及独立新武器 `BaiShaZouMing_mp`（`mp_BaiShaZouMing`，离线构建回读通过，未实测），工具 `tools/BaishaM27/`、`tools/BaiShaZouMing/`。

各工具目录均附有 `README.txt`；提取或自制的外部模型素材仅限个人离线自用。

## 核心机制（全部实测）

- **同名覆盖**：`mod.ff` 里放和原版同名的 `xmodel`（如 `t6_wpn_minigun_view/_world`、`t6_wpn_ar_hk416_view/_world`），可直接覆盖 `common_mp` 原版；同名 xanim、UI 图标 image、`attachmentunique` 同样有效。武器资产本身不动，数值与动作保留原版 → 配装存档和手感不变。
- **骨架照抄原版 glTF**（`Unlinker` 导出的原版 xmodel），只改 `tag_flash`（枪口位置）；顶点单骨骼（刚性）：枪身/弹匣 → `j_gun`（第一人称）/ `tag_weapon`（第三人称），转动或活动部件挂原有骨骼（如枪管簇 → `j_barrel`、侧握把 → `j_handle1/2`、拉机柄 → `j_handle`）。
- **刚性模型（弹匣、配件）的根骨骼名**在 xmodel JSON 的 `rootBoneName`（`type: rigid`，glTF 里没有 skin）：快速弹匣 `tag_fast_mag`、世界弹匣 `tag_clip`、握把 `tag_grip`。
- **StaticMesh 部件组装（以 Snowbreak 导出资源为例）**：glb 不带骨骼和插槽；插槽（`wp_magazine`、`wp_grip`、`wp_scope01`、`wp_fire`、`fx_shell`）位于 `tools/SnowExtract/se.py json <网格路径>` 导出的 `StaticMeshSocket` 中（UE 厘米，**上 = −Y**，右 = +Z）。组装 `_sm` 部件：`world = skm对象.matrix_world @ Rx(90°) @ T·R(socket) @ Rx(90°)⁻¹`，使用 glb 里插槽节点的原始 T/R（glTF 空间），**不要用 Blender 导入后的骨骼矩阵**（导入过程改过骨骼轴向，容易导致握把等部件旋转错误）。也不要轻信直接把零件堆在原点的预览图，以插槽矩阵组装为准。
- **对位**：先核对两把枪的类别与长度比。1:1 不缩放，按「枪膛轴线重合 + 握把/扳机/弹匣井对齐」平移，把平移量记录在对象自定义属性中（如 `QxsqDM` 的 `bo2_to_snow_offset`、`BaishaM27` 的 `(-6.707, 0, 1.154)` in）。Blender 内以 COD 英寸、`j_gun` 空间为准，`export_geom.py` 导出三角形 JSON（坐标 + 法线 + UV + 骨骼名），`build.py` 读取打包；改了模型先重导出再构建。
- **材质**：用原版武器材质模板（techset、武器热成像）+ 外部枪自身颜色/法线/高光（如金属粗糙度贴图 R → gloss、G → 高光强度）+ 白 AO，双面。**半透明段不要套防暴盾玻璃模板**（背面透到前面会显得法线反了，实测踩过）→ 改用与枪身相同的不透明双面武器材质。
- **开镜镜头位置算法**：`tag_torso` 的父骨骼是 `tag_ads`，开镜动画只写 `tag_torso`；枪 = `tag_torso(末帧) × tag_weapon(待机)`，镜头在原点。M27 机瞄：镜头在 `j_gun` 空间 `(-5.0, 0, 5.22)`，视线俯 `0.0116 rad`；红点 `(-3.85, 5.14)`；双瞄具上镜 `(-0.5, 6.13)`。`AnimForge` 的 `rig.pose` 直接取 `tag_camera` 相对枪的位置在开镜时是不准确的。要改瞄具高度，应改**开镜动作**（`tools/BaishaM27/tools/make_ads.py`：末姿态 `tag_torso` `(-7.832, 2.969, -1.236)`、不带俯角、同名覆盖 `ads_up/down`、`gl_ads_up/down`），而不是硬挪瞄具模型。
- **把原版红点镜并入枪模当机瞄**：把原版红点镜几何（`t6_attach_optic_reflex_view/_world`，偏移 = `au_hk416_reflex` `(2.515, 0, 3.749)`）并进枪模挂 `tag_sights`（装其他原版瞄具时自动被 `hideTags` 隐藏），开镜用原版 `viewmodel_hk416_reflex_ads_up/down` 原样改名同名覆盖。
- **握把**：`au_hk416_grip` = `au_hk416_none` 内容，`X+grip` = `X`，`grip+sf` = `sf` → 不显示握把模型，动作与左手 IK 走无握把版（适用于本身没有独立握把动作的枪模）。
- **弹匣**：快速弹匣同名覆盖为「原版几何 + 换色材质」；扩容弹匣原版无独立模型 → `au_*_extclip` 加 `viewModel/worldModel` + **`disableBaseWeaponClip=1`**（原版 `dualclip` 即靠此字段隐藏基础弹匣）。
- **双弹匣**（SWAT-556 机制）：枪模自带藏在镜头后的第二弹匣网格，骨骼 `tag_clip_full`（静止 `(-20.911, 0, -0.383)`），换弹动画同时驱动 `tag_clip` 和 `tag_clip_full`；`au_*_dualclip` 用 `hideTags tag_clip_full` 隐藏。详见 `cases/baisha_m27.md`。
- **UI 图标**：同名 image + 原版材质 JSON 原样复制（techset `trivial_9z33feqw`）；图片左右镜像使枪口朝左（BO2 原版习惯）。M27 两张：`menu_mp_weapons_hk416`（`patch_mp`，256×128 DXT5 单级，列表/HUD/击杀信息）、`_big`（`code_post_gfx_mp`，512×256 DXT1 黑底，配装预览）。死亡机器连杀图标 4 张见 `cases/qxsq_deathmachine.md`。

## 构建三个坑

1. **Linker 的 `--base-folder` 必须是含 `raw/` 和 `zone_source/` 的父目录（`build/`）**：误写成 `build/raw` 时所有自建资产都会被当成外部引用，同名 xmodel 会静默回退到 `common_mp` 原版。
2. **原版材质拖进来的共用 image（`weapon_camo_neutral`、`sw_radiant_default`、`thermal_gradient2` 等）必须写成 `image,,名` 外部引用**，否则 OAT 会打出无像素的同名图覆盖全局贴图导致全黑。`build.py` 会自动把非自建 image/material 改为外部引用并重链，再校验所有自建图都在 `mod.iwd` 中、回读 xmodel 的材质三角形数与 `tag_flash`。
3. **游戏运行时不要替换正在加载的 `mod.ff`**（再次载入会空指针崩溃）→ 安装前完全关闭游戏与 Plutonium 进程；`build.py --install` 会在检测到游戏进程时拒绝覆盖。
- 卸载只删 `mod.ff` / `mod.iwd` / `mod.json`，**不要删除整个 mod 目录**（游戏会在目录内保存 `mpClassSets` / `mpStats`）。

## 与武器数值改动合并

Plutonium 一次只能加载一个 mod。在 WeaponForge「模组管理」中开启该外观 mod 的资产合并（`merge_mods`，`tools/WeaponForge/modpack.py`）即可将 xmodel / 材质 / 贴图并入 `mp_weaponforge`（`mp_qxsq_dm` 已离线验证）。**注意**：若外观 mod 与 WeaponForge 同时改了同一组 `au_hk416_*`，合并后以 WeaponForge 生成的 au 为准（握把 / 扩容弹匣 / 消音器偏移改动可能被覆盖）。

## 命名与显示名

- **独立新武器命名建议**：使用清晰的可读标识（如 `BaiShaZouMing`），避免晦涩缩写。注：大小写混合资产名在 OAT 回读正常，但若在实机遇到拿不到武器或配装不出现，优先改为全小写排查。
- **多语言本地化名**：外部资源包通常自带多语言文本表（例如 Snowbreak 可用 `tools/SnowExtract/se.py raw` 导出本地化文本表查询外服英文名），仅改动 BO2 的 localize 文本，不动内部资产代号。
- 替换武器图标/显示名前先用 `Unlinker --include-assets stringtable` 解包 `patch_mp.ff` 查阅 `mp/statstable.csv`；独立新武器须选用原版空行 key（`< 256`；`>= 79` 需搭配 `scripts/ui_mp/t6/menus/checkclasses.lua`）。

## 标准制作流程

1. **提取与准备源模型**：用 `tools/SnowExtract/se.py`（`list|export|json|raw`）或常规 3D 导出工具拿到枪身网格、附件网格与插槽元数据。
2. **Blender 对位与拆件**：导入 `Unlinker` 导出的 BO2 原版枪模 glTF 与外部枪模，完成 1:1 对位、拆部件（弹匣/握把/枪管/侧握把）、单骨骼权重分配与材质配色。
3. **导出与构建**：Blender 内跑 `export_geom.py` → 运行 `build.py` 生成 xmodel / 材质 / image / au 并回读自检 → 关闭游戏后 `--install` → 实机验收（第一/三人称外观、开镜居中、换弹弹匣、配件挂点、UI 图标）。
4. **做成独立新武器**：整份复制同类原版武器文件（如 `hk416_mp` + `sf_` + `dualoptic_`），修改名称 / 模型 / 图标 / 动作，`ammoName`/`clipName`/`parentWeaponName`/`camo` 保持原版；`statstable` 选空 key；动作配合 `skills/bo2-weapon-anim/SKILL.md` 的动作包。

## 已知局限

迷彩对新建枪身材质默认不生效（除非额外补 `camo_<枪>` 分区映射）；枪身无战队标签/徽章面；未绑定 `j_bolt` 顶点时枪机不随射击往复；镭射盒沿用原版偏移；下挂 M320 榴弹发射器可能与自带前握把穿模；部分外部手游皮肤贴图分辨率仅 512/256；mod 新增武器的消音器声光需用 OAT 0.34.1+ 打包（见 `skills/bo2-mw3-weapon-port/SKILL.md` 规则 9）。
