# MW3 移植武器消音器对照表（2026-12-02）

数据来源：MW3 武器文件（`<IW5_DIR>\weapons\iw5_*_mp` 的配件列表 / `soundOverrides`）、
MW3 attachment 资产（OAT 0.34.1 `Unlinker --include-assets attachment common_mp.ff`：`silencer` / `silencer02` / `silencer03`
→ `viewmodel_silencer_01/02/03`，**没有 tag、偏移、hideTags**，引擎挂到枪的 `tag_silencer`）、
各枪 MW3 枪模骨骼（`j_gun` 空间）、BO2 消音器 glb 尺寸（原点都在后端、居中）。
脚本：`sil_audit.py` / `sil_preview_data.py`（本目录）。

## 根因

旧规则 = BO2 原版消音器模型 + 原版 au 偏移 + (MW3 枪口 − 原版枪口)。BO2 消音器是「套进枪管」的设计，原版偏移自带
枪口后方的套入深度（AR 7.2 in、LMG 5.0、SMG 3.8、霰弹 2.4–8.6），照搬到 MW3 枪上就把前准星包进去、前端几乎不出枪口；
`mw3_flash` 有的草稿写成 `tag_silencer`、有的写 `tag_flash`（MSR 反而悬空在枪口前 5.7 in）。BO2 手枪消音器本身向下偏心 0.3 in（偏低）。
狙击枪用的是 BO2 svu / ballista 消音器（不是 MW3 的 `silencer03`），巴雷特 / AS50 的制退器在 MW3 枪模里是独立骨骼 `tag_tip`，旧版没藏。
六把狙击的消音枪声此前曾误匹配为占位 foley，现已修正。

## 新规则（`attachments.MW3_SIL_KIND` + `build_mod`）

- 模型：MW3 自己的 `viewmodel_silencer_0N` / `weapon_silencer_0N`（3 LOD）→ `t6_attach_silencer0N_mw3_view/_world`，
  材质 `mc/mtl_t6_attach_suppressor_mw3`（MW3 `weapon_suppressor_01_*` 贴图），所有枪同名同内容（合集合并去重）。
- 挂点：`viewModelTag = worldModelTag = tag_silencer`，偏移 0（与 MW3 完全一致，跟着 `j_recoil` 等活动骨走）；
  枪模没有 `tag_silencer`（.44 Magnum / MP412 / 1887）→ `j_gun` 空间放在 `tag_flash`（后端顶住枪口）。
- hideTags：MW3 配件没有 hideTags → 清空原版 BO2 的（ballista 的 `tag_sights` 会藏掉 MW3 机瞄）；只自动加 MW3 制退器骨 `tag_tip`（巴雷特、AS50）。
  单枪覆盖：`silencer_hide_tags=[...]`；`mw3_silencer=False` 退回旧 BO2 消音器；`mw3_silencer='01'/'02'/'03'` 指定型号。
- 狙击消音枪声：`weapons\sniper\weap_snipersilenced_slst_1.wav`（plr，立体声 2.2 s，有声到 1.14 s）/ `slmn_1.wav`（npc，0.15 s），音高 0.95–1.05（MW3 plr 音高记录在 zone 指针里读不到）。

## 49 把枪对照表

发射器 6 把（m320 / smaw / rpg / javelin / stinger / xm25）没有消音器，不在表内。「旧后端 − tag_silencer」负数 = 往枪身里套得太深。

| 枪 | BO2 参照 | 旧模型（BO2） | 旧后端 − MW3 tag_silencer (in) | 旧前端 − 枪口 (in) | 旧 hideTags | MW3 模型 → 新挂法 | 新 hideTags | 消音枪声族 / 状态 | 问题类型 |
|---|---|---|---|---|---|---|---|---|---|
| 1887 | 870mcs | shotgun_silencer1_view | 无 tag_silencer | +4.68 | tag_fast_mag | silencer03 @ tag_flash（无 tag_silencer） | — | —；MW3 无消音器；沿用霰弹消音声 | 模型 ≠ MW3 |
| 44magnum | kard | pistol_silencer_view | 无 tag_silencer | +7.43 | — | silencer02 @ tag_flash（无 tag_silencer） | — | weap_usp45sd；OK | BO2 手枪消音器偏心 z−0.31（偏低）；模型 ≠ MW3 |
| aa12 | saiga12 | shotgun_silencer2_view | -8.63 | +4.62 | tag_rail tag_skull | silencer03 @ tag_silencer +0 | — | weap_aa12silenced；OK | 太靠后/包住准星区；模型 ≠ MW3 |
| acr | hk416 | ar_silencer1_view | -7.21 | +2.99 | — | silencer01 @ tag_silencer +0 | — | weap_m4silenced；OK | 太靠后/包住准星区；模型 ≠ MW3 |
| ak47 | hk416 | ar_silencer1_view | -7.20 | +0.99 | — | silencer01 @ tag_silencer +0 | — | weap_m4silenced；OK | 太靠后/包住准星区；没伸出枪口；模型 ≠ MW3 |
| as50 | svu | sniper_svu_silencer_view | -1.45 | +2.08 | — | silencer03 @ tag_silencer +0 | tag_tip | weap_snipersilenced；**已改 sniper\weap_snipersilenced_slst/slmn_1** | 太靠后/包住准星区；模型 ≠ MW3；制退器 tag_tip 未隐藏；消音枪声错 |
| barrett | svu | sniper_svu_silencer_view | -1.45 | +2.09 | — | silencer03 @ tag_silencer +0 | tag_tip | weap_snipersilenced；**已改 sniper\weap_snipersilenced_slst/slmn_1** | 太靠后/包住准星区；模型 ≠ MW3；制退器 tag_tip 未隐藏；消音枪声错 |
| cm901 | hk416 | ar_silencer1_view | -7.20 | +0.10 | — | silencer01 @ tag_silencer +0 | — | weap_m4silenced；OK | 太靠后/包住准星区；没伸出枪口；模型 ≠ MW3 |
| deserteagle | kard | pistol_silencer_view | -0.43 | +7.44 | — | silencer02 @ tag_silencer +0（见下方盒式修订） | — | weap_usp45sd；OK | BO2 手枪消音器偏心 z−0.31（偏低）；模型 ≠ MW3 |
| dragunov | svu | sniper_svu_silencer_view | -1.14 | +2.09 | — | silencer03 @ tag_silencer +0 | — | weap_snipersilenced；**已改 sniper\weap_snipersilenced_slst/slmn_1** | 太靠后/包住准星区；模型 ≠ MW3；消音枪声错 |
| fad | hk416 | ar_silencer1_view | -7.21 | +1.49 | — | silencer01 @ tag_silencer +0 | — | weap_m4silenced；OK | 太靠后/包住准星区；模型 ≠ MW3 |
| fmg9 | kard | pistol_silencer_view | -0.44 | +7.43 | — | silencer02 @ tag_silencer +0（见下方盒式修订） | — | weap_mp5sd；wav 对；音高 0.95–1.05（MW3 mp5sd 0.80–0.90）；未改 | BO2 手枪消音器偏心 z−0.31（偏低）；模型 ≠ MW3 |
| fnfiveseven | kard | pistol_silencer_view | -0.44 | +7.43 | — | silencer02 @ tag_silencer +0（见下方盒式修订） | — | weap_usp45sd；OK | BO2 手枪消音器偏心 z−0.31（偏低）；模型 ≠ MW3 |
| g18 | kard | pistol_silencer_view | -0.44 | +7.44 | — | silencer02 @ tag_silencer +0（见下方盒式修订） | — | weap_mp5sd；wav 对；音高 0.95–1.05；未改 | BO2 手枪消音器偏心 z−0.31（偏低）；模型 ≠ MW3 |
| g36c | hk416 | ar_silencer1_view | -7.21 | +2.55 | — | silencer01 @ tag_silencer +0 | — | weap_magpulsilenced；OK | 太靠后/包住准星区；模型 ≠ MW3 |
| ksg | 870mcs | shotgun_silencer1_view | -2.41 | +4.67 | tag_fast_mag | silencer03 @ tag_silencer +0 | — | weap_aa12silenced；OK | 太靠后/包住准星区；模型 ≠ MW3 |
| l96a1 | ballista | sniper_silencer2_view | -0.20 | +8.09 | tag_sights | silencer03 @ tag_silencer +0 | — | weap_snipersilenced；**已改 sniper\weap_snipersilenced_slst/slmn_1** | 模型 ≠ MW3；消音枪声错；旧 hideTags tag_sights 藏掉 MW3 机瞄 |
| m16 | hk416 | ar_silencer1_view | -7.20 | +0.82 | — | silencer01 @ tag_silencer +0 | — | weap_magpulsilenced；OK | 太靠后/包住准星区；没伸出枪口；模型 ≠ MW3 |
| m4 | hk416 | ar_silencer1_view | -7.21 | +0.15 | — | silencer01 @ tag_silencer +0 | — | weap_m4silenced；OK | 太靠后/包住准星区；没伸出枪口；模型 ≠ MW3 |
| m60 | lsat | shotgun_silencer2_view | -5.04 | +8.20 | tag_sights_off tag_grip_on | silencer01 @ tag_silencer +0 | — | weap_lmgsilenced；OK | 太靠后/包住准星区；模型 ≠ MW3 |
| mg36 | lsat | shotgun_silencer2_view | -5.04 | +5.23 | tag_sights_off tag_grip_on | silencer01 @ tag_silencer +0 | — | weap_lmgsilenced；OK | 太靠后/包住准星区；模型 ≠ MW3 |
| mk14 | hk416 | ar_silencer1_view | -7.21 | -1.32 | — | silencer01 @ tag_silencer +0 | — | weap_magpulsilenced；OK | 太靠后/包住准星区；没伸出枪口；模型 ≠ MW3 |
| mk46 | lsat | shotgun_silencer2_view | -5.04 | +8.21 | tag_sights_off tag_grip_on | silencer01 @ tag_silencer +0 | — | weap_lmgsilenced；OK | 太靠后/包住准星区；模型 ≠ MW3 |
| mp412 | kard | pistol_silencer_view | 无 tag_silencer | +7.43 | — | silencer02 @ j_reload（见下方左轮修订） | — | weap_usp45sd；OK | BO2 手枪消音器偏心 z−0.31（偏低）；模型 ≠ MW3 |
| mp5 | mp7 | smg_silencer1_view | -3.78 | +0.60 | tag_grip_on | silencer01 @ tag_silencer +0 | — | weap_mp5sd；OK | 太靠后/包住准星区；没伸出枪口；模型 ≠ MW3 |
| mp7 | mp7 | smg_silencer1_view | -0.84 | +3.63 | tag_grip_on | silencer01 @ tag_silencer +0 | — | weap_mp5sd；OK | 模型 ≠ MW3 |
| mp9 | kard | pistol_silencer_view | -0.44 | +7.43 | — | silencer02 @ tag_silencer +0（见下方盒式修订） | — | weap_mp5sd；wav 对；音高 0.95–1.05；未改 | BO2 手枪消音器偏心 z−0.31（偏低）；模型 ≠ MW3 |
| msr | ballista | sniper_silencer2_view | +5.74 | +8.09 | tag_sights | silencer03 @ tag_silencer +0 | — | weap_snipersilenced；**已改 sniper\weap_snipersilenced_slst/slmn_1** | 太靠前；模型 ≠ MW3；消音枪声错；旧 hideTags tag_sights 藏掉 MW3 机瞄 |
| p90 | mp7 | smg_silencer1_view | -3.78 | +2.39 | tag_grip_on | silencer01 @ tag_silencer +0 | — | weap_mp5sd；用 P90 自己的消音 wav；已定稿，未改 | 太靠后/包住准星区；模型 ≠ MW3 |
| p99 | kard | pistol_silencer_view | -0.44 | +7.43 | — | silencer02 @ tag_silencer +0（见下方盒式修订） | — | weap_usp45sd；OK | BO2 手枪消音器偏心 z−0.31（偏低）；模型 ≠ MW3 |
| pecheneg | lsat | shotgun_silencer2_view | -5.04 | +8.21 | tag_sights_off tag_grip_on | silencer01 @ tag_silencer +0 | — | weap_lmgsilenced；OK | 太靠后/包住准星区；模型 ≠ MW3 |
| pm9 | mp7 | smg_silencer1_view | -3.78 | +3.63 | tag_grip_on | silencer01 @ tag_silencer +0 | — | weap_mp5sd；OK | 太靠后/包住准星区；模型 ≠ MW3 |
| pp90m1 | mp7 | smg_silencer1_view | -3.78 | +2.78 | tag_grip_on | silencer01 @ tag_silencer +0 | — | weap_mp5sd；OK | 太靠后/包住准星区；模型 ≠ MW3 |
| rsass | svu | sniper_svu_silencer_view | -3.42 | +2.08 | — | silencer03 @ tag_silencer +0 | — | weap_snipersilenced；**已改 sniper\weap_snipersilenced_slst/slmn_1** | 太靠后/包住准星区；模型 ≠ MW3；消音枪声错 |
| sa80 | lsat | shotgun_silencer2_view | -5.04 | +6.61 | tag_sights_off tag_grip_on | silencer01 @ tag_silencer +0 | — | weap_lmgsilenced；OK | 太靠后/包住准星区；模型 ≠ MW3 |
| scar | hk416 | ar_silencer1_view | -7.20 | +1.80 | — | silencer01 @ tag_silencer +0 | — | weap_magpulsilenced；OK | 太靠后/包住准星区；模型 ≠ MW3 |
| skorpion | kard | pistol_silencer_view | -0.76 | +7.44 | — | silencer02 @ tag_silencer +0（见下方盒式修订） | — | weap_mp5sd；wav 对；音高 0.95–1.05；未改 | BO2 手枪消音器偏心 z−0.31（偏低）；模型 ≠ MW3 |
| spas12 | 870mcs | shotgun_silencer1_view | -5.74 | +4.67 | tag_fast_mag | silencer03 @ tag_silencer +0 | — | weap_aa12silenced；OK | 太靠后/包住准星区；模型 ≠ MW3 |
| striker | 870mcs | shotgun_silencer1_view | +0.61 | +4.68 | tag_fast_mag | silencer03 @ tag_silencer +0 | — | weap_aa12silenced；OK | 模型 ≠ MW3 |
| type95 | hk416 | ar_silencer1_view | -7.20 | +0.59 | — | silencer01 @ tag_silencer +0 | — | weap_magpulsilenced；OK | 太靠后/包住准星区；没伸出枪口；模型 ≠ MW3 |
| ump45 | mp7 | smg_silencer1_view | -3.78 | +3.63 | tag_grip_on | silencer01 @ tag_silencer +0 | — | weap_mp5sd；OK | 太靠后/包住准星区；模型 ≠ MW3 |
| usas12 | saiga12 | shotgun_silencer2_view | -6.40 | +4.61 | tag_rail tag_skull | silencer03 @ tag_silencer +0 | — | weap_aa12silenced；OK | 太靠后/包住准星区；模型 ≠ MW3 |
| usp45 | kard | pistol_silencer_view | -0.44 | +7.44 | — | silencer02 @ tag_silencer +0（见下方盒式修订） | — | weap_usp45sd；OK | BO2 手枪消音器偏心 z−0.31（偏低）；模型 ≠ MW3 |

## 未改、只记录

- P90 消音声用 P90 自己的 wav（MW3 武器文件写的是 mp5sd 族）；FMG9 / G18 / MP9 / Skorpion 音高 0.95–1.05（MW3 mp5sd 0.80–0.90）。都已实测定稿，未动。
- 1887 在 MW3 没有消音器；沿用 BO2 870mcs 底板的消音配件，新规则给它 `silencer03` 顶在枪口。

## 2026-12-02 修订：手枪盒式消音器 / 左轮

- **非左轮手枪 + 自动手枪**（Desert Eagle、Five-Seven、P99、USP .45、FMG9、G18、MP9、Skorpion）：继续用 BO2 盒式消音器
  `t6_attach_pistol_silencer`（`MW3_SIL_KIND = 'box'`），挂 `tag_silencer`（FMG9 跟着 `j_gun_child` 折叠），
  沿用原版 Kard 间距：后端在枪口后 0.44 in，盒子原点比枪膛高 0.07 → 枪管在盒子偏上，盒顶 = 枪膛 + 0.65 in；
  规则 `attachments.box_offset`：盒顶最多比准星（枪口后 3 in 内最高点）高 0.05 in，超了就整体压低。
  实测准星高度（枪膛以上）：Deagle 0.73、Five-Seven 0.74、P99 0.62（盒顶高 0.027，在允许范围内）、USP 0.66、G18 0.94、MP9 1.73、Skorpion 1.34、FMG9 2.86。
  上表中这 8 把的「新挂法」列以本节为准。第三人称偏移按世界模型 0.88 倍缩放。
- **左轮**：.44 Magnum 用 MW3 `silencer02` 顶在枪口（枪管不动）；**MP412** 是折开式，枪管和准星在 `j_reload` 上，
  `mp412_build.py` 写 `silencer_bone='j_reload'` → 消音器挂 `j_reload`，偏移 `(5.483, 0, 1.664)`，换弹折枪管时一起转（Blender 用 MW3 换弹第 91 帧 57.6° 验证）。

## Five-Seven / Desert Eagle centreline fix (2026-12-02)

The MW3 `tag_silencer` of two guns is off the centreline (`j_gun` space): `fnfiveseven` y +0.085 (left), `deserteagle` y -0.123 (right); every other gun's mount is within 0.02.
`box_offset` returns `y = -tag_silencer.y` so the box is centred on `j_gun` y=0 (view and world; world y is not scaled by `BOX_WORLD_SCALE`). Recomputed box y range: `-0.597..+0.597` (centre `0.000`) on both guns.
