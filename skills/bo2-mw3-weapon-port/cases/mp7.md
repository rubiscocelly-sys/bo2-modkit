# 案例：MW3 MP7 → BO2（第二把枪，SMG，已定稿）

mod `mp_mp7_mw3`（武器 `mp7mw3_mp`，显示名 `"MP7 (MW3)"`，`statstable` key 20，SMG 类），参照枪原版 `mp7_mp`。

## 命名规则（最重要，踩过一次）

**`mod.ff` 里和原版同名的资产会直接覆盖原版。** 新枪的下列名称都不能等于参照枪的名字：
- 动画前缀 `anim_prefix` / `out_prefix`：`viewmodel_mp7mw3_`（不能用 `viewmodel_mp7_`）
- `build_mod.GUNS[..]['gun']`：`mp7mw3`（决定 `au_mp7mw3_*`、`sf_mp7mw3_mp`；`stock_gun` 才是 `mp7`）
- 武器 `mp7mw3_mp`、模型 `t6_wpn_smg_mp7_mw3_*`、声音库 `mpl_mp7_mw3.all`、别名 `*_mp7_mw3_*`

第一版曾把 `gun` 写成 `mp7`，导致原版 MP7 被 30 个动画 + 15 个 au + `sf_mp7_mp` 同名覆盖，表现为原版 MP7 的换弹声与火光被篡改。**构建后必须检查 `zone_source/*.zone`：自有 xanim / attachmentunique / weapon 行里不能有任何与参照枪重名的项；`xanim,,名`（双逗号）是外部引用，不算。**

## 与 ACR 的差异

- 参照枪 = BO2 原版 `mp7_mp`（从原版 `common_mp.ff` 本地解包 66 个 `viewmodel_mp7_*` xanim 与 glb）。**MW3 与 BO2 的 MP7 第一人称模型在 `j_gun` 空间几乎重合**（`tag_flash` / `j_reload` / `tag_brass` 差 `0.0000`，右手腕 x 差 `0.0008`，上导轨 z 差 `0.01`）→ 瞄具 / 镭射挂点 `optic_shift=(0, 0, 0)`，直接沿用原版 au 偏移。
- 枪机 = `j_reload`（无 `j_bolt` / `j_handle`）；`pack_anims.bo2_ref` 必须用 `viewmodel_mp7_idle`（用 `hk416` 的骨骼表会丢掉 `j_reload`）。
- MW3 MP7 的 ADS 动画只有 `tag_ads` **平移**、没有旋转轨：`make_scene` 缺旋转时取静止旋转；`attach_anims.optic_ads` 对原版开镜缺旋转同理。腰射 `tag_ads` 每把枪不同（MP7 `(0.49, 0, −0.78)`，ACR `(−1.11, 0, 0)`），工具已从 `ads_down` 末帧动态读取，不再写死。
- MW3 MP7 没有 `first_time_pullout`（用 `pullout`，另复制一份 `first_time_pullout` 供配件 `AnimMap` 解析）、没有独立 `ads_fire`（`adsFireAnim = fire`）：`make_scene.GUNS[..]['alias']={'ads_fire': 'fire'}`，按 `ads_pose` 处理。BO2 原版 MP7 没有 `putaway_quick`（`quickDropAnim = putaway`）。
- 握把：MW3 MP7 没有握把动作 → 按规则不显示握把模型、用无握把动画（`grip=[]`），`attach_anims` 与 `attach_preview` 对 `tag_foregrip` / `_grip` 改为条件执行；没有 `dualoptic_mp7_mp`，`attachments.make` 的别名武器按文件是否存在生成。
- BO2 MP7 的**每一个 au 文件都重复写了 `fireSound` / `fireSoundPlayer`**：旧逻辑「有非空 `fireSound` 就换成消音声」曾导致 15 个 au 全变成消音枪声。已修复为仅 `attachmentType=silencer` 的 au 用消音声，其余用新枪普通枪声。
- BO2 原版 MP7 没有 plain 材质（只有 `camo1..4`）：`material_tpl` 用 `mtl_t6_wpn_smg_mp7_camo1`。

## 铁瞄开镜

MW3 数据把镜头放在 `j_gun (−6.702, 0, 3.4)`，照门翼顶 `3.39`、准星尖 `3.40` —— 照门顶边正好在屏幕中心，整个照门在视线下方。
- 早期用 `tools/MW3Port/blender_ads_drop.py`（`GUN='mp7'; DROP=0.14`）抬高 0.14 英寸；
- 后续实测偏高，改由 `tools/MW3Port/apply_ads_fix.py` 精确把前准星尖与照门平头对齐到屏幕中心 0.0 px（见 `cases/ads_alignment.md`）。

## 匍匐

原版 MP7 六个匍匐里双手相对枪位移 `< 0.04` 英寸，只有 `crawl_left` 右手在第 9–15 帧在握把上滑动最大 2.0 英寸 → `bo2_only.GUNS['mp7']['hand_delta']=['crawl_left']` 保留这段滑动（其余刚性）。

## 多枪同场景导出

`blender_export.py` 需传 `GUN='mp7'` 只导出该枪的 rig 和 `<gun>_*` 动作；**导出前确认 Blender 里已通过 `ADD_JSON` 载入最新的 `bo2_only` / `attach` 动作。**

## 声音与消音器

- 玩家开火 `weapons/mp7/weap_mp7_slst_1.wav`（2.04 s，立体声与 `slmn` 时长一致）；NPC / 消音按同族文件配对（冲锋枪消音统一用 `mp5sd`，音高 `0.80–0.90`）。换弹 4 个 foley（lift / clipout / clipin / chamber）均有 MP7 专属文件。
- **消音器声光历史记录**：本案曾通过「红点镜替换模型」和「换指原版 `au_mp7_silencer`」两组对照实验发现 OAT 0.34.0 打包时消音枪声 / 火光不生效；后已查清根因是 OAT 0.34.0 把 `au_*_none` 的声光覆盖掩码清零，升级 **OAT 0.34.1+** 重新打包即可彻底解决（详见 `SKILL.md` 规则 9 与 `silencer-research.md`）。

## 图标

配装预览大图 `_big` 用 MW3 `weapon_mp7`（彩色）；小图（`hudIcon` / `killIcon` / `ammoCounterIcon`）用 MW3 `hud_mp7` 灰度剪影（后续所有 MW3 移植枪沿用此规范）。
