# XM25 (`xm25mw3_mp`) 移植草稿说明

- **MW3 源武器**：`<IW5_DIR>\weapons\iw5_xm25_mp`
- **BO2 底板**：骨架取 `usrpg_mp`（副武器槽、`ignoreAttachments=1`）；弹体 / 爆炸取 `m320mw3_mp`（`grenade_explode` + `projExplosionType=grenade`）
- **statstable key**：`122`（原版 `statstable.csv` 第 122 行为空；第 11 列留空；`weapon_launcher` / `secondary`）
- **定位**：不做空爆功能（`airburstWeapon=0`），改为 **4 发弹匣、栓动式 rechamber 的普通碰炸榴弹**。

---

## 1. 字段对照表（MW3 `iw5_xm25_mp` → BO2 `xm25mw3_mp`）

| 字段 | BO2 底板 (`usrpg_mp` / `m320mw3`) | MW3 (`iw5_xm25_mp`) | 写入值 | 理由 |
|---|---|---|---|---|
| `displayName` | `WEAPON_USRPG` | `WEAPON_XM25` | `WEAPON_XM25MW3` | 对应 `mod.str` 本地化键 |
| `gunModel` | `t6_wpn_launch_usrpg_view` | `viewmodel_xm25` | `viewmodel_xm25mw3` | MW3Port 重命名第一人称模型 |
| `worldModel` | `t6_wpn_launch_usrpg_world` | `weapon_xm25` | `weapon_xm25mw3` | MW3Port 重命名第三人称模型 |
| `attachWorldModel7` / `worldClipModel` / `Offset7` | `t6_attach_mag_usrpg_world` | `""` | `""` / `0` | 无独立世界弹匣模型（`tag_clip` 在枪模内），清掉防止大黑块 |
| `ignoreAttachments` | `0` (`m320`: `1`) | — | `1` | 副武器发射器无配件系统 |
| `hudIcon` / `killIcon` / `ammoCounterIcon` | `menu_mp_weapons_rpg` | `hud_icon_xm25` | `menu_mp_weapons_xm25mw3` | 自建小图（256×128 DXT5）+ `_big`（512×256 DXT1） |
| `ammoName` / `clipName` | `usrpg` | `""` | `xm25mw3` | 独立弹药名 |
| `impactType` / `projExplosionType` | `m320`: `grenade_explode` / `grenade` | `grenade_explode` / `grenade` | `grenade_explode` / `grenade` | 照 M320 碰炸榴弹（注：启用重力抛物线需设 `weaponClass=grenade`，见 `BALLISTICS.md`） |
| `projExplosionSound` / `projDudEffect` / `projTrailEffect` / `projectileModel` | 照 `m320mw3_mp` | — | 照 `m320mw3_mp` | BO2 原版榴弹弹体与特效 |
| `viewFlashEffect` / `worldFlashEffect` / `projectileSound` | 照 `m320mw3_mp` | — | 照 `m320mw3_mp` | BO2 原版榴弹发射器火光与弹道音 |
| `reticleCenter` / `Size` / `MinOfs` | 照 `m320mw3_mp` | `"" / 4 / 0` | `reticle_m203 / 128 / 0` | 照 `m320mw3_mp` |
| `airburstWeapon` | `0` | (`isAirburstWeapon=1`) | `0` | 不做空爆功能 |
| `boltAction` / `rechamberTime` / `rechamberBoltTime` / `rechamberWhileAds` | `0 / 0.1 / 0 / 1` | `1 / 1.1 / 1.1 / 1` | `1 / 1.1 / 1.1 / 1` | 栓动式 rechamber |
| `adsFire` | `1` | `0` | `1` | 保留底板 `1` 允许开镜直接发射并走 `adsRechamberAnim` |
| `clipSize` / `startAmmo` / `maxAmmo` / `reloadAmmoAdd` | `1 / 2 / 1 / 1` | `4 / 6 / 6 / 4` | `4 / 6 / 6 / 4` | 4 发弹匣，MW3 原值 6/6（出生 4+2、补满 4+6，详见 `AMMO.md`） |
| `damage` / `minDamage` | `150 / 0` | `65 / 0` | `65 / 0` | MW3 直击伤害 |
| `explosionRadius` / `InnerDamage` / `OuterDamage` | `225 / 150 / 70` | `150 / 55 / 35` | `150 / 55 / 35` | MW3 爆炸半径与内外伤害 |
| `projectileSpeed` / `projectileActivateDist` / `projectileLifetime` | `1500 / 0 / 5` | `2500 / 175 / 30` | `2500 / 175 / 30` | MW3 弹体参数 |
| `projectileSpeedUp` | `0` | `1000` | `0` / `10` | **绝不可照搬 MW3 的 1000**（详见 `BALLISTICS.md`） |
| `fireTime` | `0.32` | `0.6` | `0.6` | MW3 原值 |
| `reloadTime` / `reloadEmptyTime` / `reloadAddTime` | `3.292 / 3.292 / 1.5` | `4.329 / 0 / 2.866` | `4.329 / 4.329 / 2.866` | MW3 原值 |
| `reloadShowRocketTime` | `0.1` | `0` | `0` | 非 RPG 火箭，清 `0` |
| `raiseTime` / `emptyRaiseTime` / `firstRaiseTime` / `quickRaiseTime` | `0.85 / 0.85 / 0.85 / 0.75` | `1.059 / 0.829 / 1.059 / 1.059` | `1.059 / 0.829 / 1.059 / 1.059` | MW3 原值 |
| `dropTime` / `emptyDropTime` / `quickDropTime` | `0.7 / 0.7 / 0.25` | `0.5 / 0.5 / 0.25` | `0.5 / 0.5 / 0.25` | MW3 原值 |
| `adsTransInTime` / `adsTransOutTime` / `adsReloadTransTime` | `0.4 / 0.4 / 0.6` | `0.4 / 0.4 / 0.6` | `0.4 / 0.4 / 0.6` | 两端一致 |
| `sprintInTime` / `sprintLoopTime` / `sprintOutTime` | `0.3 / 1.68 / 0.25` | `0.23 / 0.579 / 0.3` | base `0.579` / `fields` `1.13` | `sprint_loop` `slow=2` |

---

## 2. MW3 动画清单与 fps（`<IW5_DIR>\xanim\viewmodel_xm25_*`）

| 动画文件 | fps | frames | looped | 备注 / 映射 |
|---|---|---|---|---|
| `viewmodel_xm25_idle` | 30 | 1 | False | `idleAnim` / `emptyIdleAnim` / `dtp_*` |
| `viewmodel_xm25_fire` | 30 | 18 | False | `fireAnim` / `lastShotAnim`；`make_scene` 别名 `'ads_fire': 'fire'` |
| `viewmodel_xm25_rechamber` | 30 | 37 | False | `rechamberAnim`（带 `weap_xm25_chamber_plr@14`） |
| `viewmodel_xm25_ads_rechamber` | 30 | 37 | False | `adsRechamberAnim` |
| `viewmodel_xm25_reload_empty` | 30 | 133 | False | `reloadAnim` / `reloadEmptyAnim`（无非空仓 reload） |
| `viewmodel_xm25_pullout` | 30 | 30 | False | `raiseAnim` / `emptyRaiseAnim` / `altRaiseAnim` / `quickRaiseAnim` / `firstRaiseAnim` |
| `viewmodel_xm25_putaway` | 30 | 15 | False | `dropAnim` / `emptyDropAnim` / `altDropAnim` / `quickDropAnim` |
| `viewmodel_xm25_sprint_in` | 30 | 6 | False | `sprintInAnim` / `sprintInEmptyAnim` |
| `viewmodel_xm25_sprint_loop` | 30 | 16 | True | `sprintLoopAnim` / `sprintLoopEmptyAnim`（`slow=2`） |
| `viewmodel_xm25_sprint_out` | 30 | 9 | False | `sprintOutAnim` / `sprintOutEmptyAnim` |
| `viewmodel_xm25_ads_up` | 30 | 11 | False | `adsUpAnim` |
| `viewmodel_xm25_ads_down` | 30 | 12 | False | `adsDownAnim` |

---

## 3. 模型骨骼与材质清单

- **第一人称** (`viewmodel_xm25_lod0.xmodel_export`, 1821 verts, 3006 tris):
  - 骨骼（5 根）：`j_gun`, `j_reload`, `tag_brass`, `tag_clip`（24 verts，弹匣网格在枪模内随 `reload_empty` 动画移动）, `tag_flash`
  - 相对 `viewmodel_usrpg_idle` 的 `extra_bones`：`['j_reload', 'tag_brass', 'tag_flash']`
  - 材质（1 个）：`mc/mtl_weapon_xm25`
- **第三人称** (`weapon_xm25_lod0..2.xmodel_export`, 722/501/52 verts):
  - 骨骼（4 根）：`tag_weapon`, `tag_brass`, `tag_clip`（24 verts）, `tag_flash`
- **BO2 匍匐参照**：`tools/AnimForge/stock/model_export/t6_wpn_launch_usrpg_view_lod0.glb`（本地解包）。

---

## 4. 技术注意点

1. `adsFire=1` 配合 `viewmodel_xm25_ads_rechamber` 与 `adsOverlayShader`（见 [`../javelin/OVERLAY_NOTES.md`](../javelin/OVERLAY_NOTES.md)）实现开镜连发拉栓。
2. 弹药计算与弹道参数已分别在 `research/launchers/AMMO.md` 与 `BALLISTICS.md` 静态核实。
