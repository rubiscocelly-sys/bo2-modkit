# Javelin (`javelinmw3_mp`) 移植草稿说明

- **MW3 源武器**：`<IW5_DIR>\weapons\javelin_mp`
- **BO2 底板**：`smaw_mp`（1027 字段完整拷贝）
- **statstable key**：`120`（原版 `statstable.csv` 第 120 行为空；第 11 列留空；`weapon_launcher` / `secondary`）
- **定位**：不做锁定 / 攻顶特殊功能，改为**不用锁定的直射火箭**（可配合 `scripts/mp/tvjavelin.gsc` 启用电视制导模式）。

---

## 1. 字段对照表（MW3 `javelin_mp` → BO2 `javelinmw3_mp`）

| 字段 | BO2 底板 (`smaw_mp`) | MW3 (`javelin_mp`) | 写入值 | 理由 |
|---|---|---|---|---|
| `displayName` | `WEAPON_SMAW` | `WEAPON_JAVELIN` | `WEAPON_JAVELINMW3` | 对应 `mod.str` 本地化键 |
| `gunModel` | `t6_wpn_launch_smaw_view` | `viewmodel_javelin` | `viewmodel_javelinmw3` | MW3Port 重命名第一人称模型 |
| `worldModel` | `t6_wpn_launch_smaw_world` | `weapon_javelin` | `weapon_javelinmw3` | MW3Port 重命名第三人称模型 |
| `hudIcon` / `killIcon` / `ammoCounterIcon` | `menu_mp_weapons_smaw` | `hud_icon_javelin` | `menu_mp_weapons_javelinmw3` | 自建小图（128×64 → 256×128 DXT5）+ `_big`（300×152 → 512×256 DXT1） |
| `ammoName` / `clipName` | `rocket m72_law` / `m72_law` | `""` | `javelinmw3` | 独立弹药名防止共享冲突 |
| `requireLockonToFire` | `0` | `1` | `0` | 不做锁定功能 |
| `guidedMissileType` | `Sidewinder` | `Javelin` | `None` | 关闭制导与攻顶（`lockonSupported` 为 IW5 独有字段，BO2 无此键） |
| `fireTypeIcon` | `hud_mp_firerate_hybrid` | — | `hud_mp_firerate_free` | 无锁定直射火箭图标 |
| `clipSize` / `startAmmo` / `maxAmmo` / `reloadAmmoAdd` | `1 / 1 / 1 / 1` | `1 / 1 / 1 / 1` | `1 / 1 / 1 / 1` | 两端一致（1 发，无备弹） |
| `damage` / `minDamage` | `1000 / 0` | `1000 / 0` | `1000 / 0` | 两端一致 |
| `explosionRadius` / `InnerDamage` / `OuterDamage` | `225 / 150 / 70` | `900 / 300 / 50` | `900 / 300 / 50` | 按 MW3 数值写入 |
| `projectileSpeed` / `projectileLifetime` | `2500 / 7` | `600 / 30` | `600 / 30` | 按 MW3 数值写入 |
| `projectileSpeedUp` | `0` | `500` | `0` | 见 `research/launchers/BALLISTICS.md`（MW3 火箭忽略该字段） |
| `projectileModel` | `t6_wpn_launch_smaw_missile` | `projectile_javelin_missile` | `t6_wpn_launch_smaw_missile` | BO2 `common_mp` 无 `projectile_javelin_missile`，沿用底板 |
| `impactType` / `projExplosionType` | `rocket_explode` / `rocket` | `none` / `rocket` | `rocket_explode` / `rocket` | BO2 靠 `fximpacttable` 出爆炸特效，`none` 会无爆炸画面 |
| `fireTime` | `0.5` | `1.059` | `1.059` | MW3 原值 |
| `reloadTime` / `reloadEmptyTime` / `reloadAddTime` | `2.5 / 2.5 / 2` | `3 / 0 / 2.5` | `3 / 3 / 2.5` | MW3 原值 |
| `reloadShowRocketTime` | `0.1` | `0` | `0` | MW3 无独立火箭显示时间 |
| `raiseTime` / `emptyRaiseTime` / `firstRaiseTime` / `quickRaiseTime` | `0.7 / 0.75 / 1 / 0.5` | `1.399 / 1.399 / 2.299 / 1.33` | `1.399 / 1.399 / 2.299 / 1.33` | MW3 原值 |
| `dropTime` / `emptyDropTime` / `quickDropTime` | `0.7 / 0.75 / 0.25` | `0.75 / 0.75 / 0.349` | `0.75 / 0.75 / 0.349` | MW3 原值 |
| `adsTransInTime` / `adsTransOutTime` / `adsReloadTransTime` | `0.35 / 0.35 / 0.6` | `0.8 / 0.66 / 0.6` | `0.8 / 0.66 / 0.6` | MW3 原值 |
| `sprintInTime` / `sprintLoopTime` / `sprintOutTime` | `0.3 / 1.68 / 0.3` | `0.3 / 0.699 / 0.3` | base `0.699` / `fields` `2.12` | `sprint_loop` `slow=2` |

---

## 2. MW3 动画清单与 fps（`<IW5_DIR>\xanim\viewmodel_javelin_*`）

| 动画文件 | fps | frames | looped | 备注 / 映射 |
|---|---|---|---|---|
| `viewmodel_javelin_idle` | 30 | 0 | False | `idleAnim` / `emptyIdleAnim` / `fireAnim` / `lastShotAnim` / `adsFireAnim` / `adsLastShotAnim` / `dtp_*` |
| `viewmodel_javelin_ads_up` | 30 | 25 | False | `adsUpAnim`（`tag_ads` 轨道） |
| `viewmodel_javelin_ads_down` | 30 | 20 | False | `adsDownAnim`（`tag_ads` 轨道） |
| `viewmodel_javelin_pullout` | 30 | 42 | False | `raiseAnim` / `emptyRaiseAnim` / `altRaiseAnim` / `quickRaiseAnim` |
| `viewmodel_javelin_pullout_first` | 30 | 68 | False | `firstRaiseAnim` |
| `viewmodel_javelin_putaway` | 30 | 23 | False | `dropAnim` / `emptyDropAnim` / `altDropAnim` |
| `viewmodel_javelin_putaway_fast` | 30 | 7 | False | `quickDropAnim` |
| `viewmodel_javelin_reload` | 30 | 135 | False | `reloadAnim` / `reloadEmptyAnim` |
| `viewmodel_javelin_sprint_in` | 30 | 10 | False | `sprintInAnim` / `sprintInEmptyAnim` |
| `viewmodel_javelin_sprint_loop` | 30 | 30 | True | `sprintLoopAnim` / `sprintLoopEmptyAnim`（`slow=2`） |
| `viewmodel_javelin_sprint_out` | 30 | 10 | False | `sprintOutAnim` / `sprintOutEmptyAnim` |
| `viewmodel_javelin_nvg_puton` / `takeoff` | 30 | 53 / 63 | False | MW3 夜视仪动画，BO2 不用 |

---

## 3. 模型骨骼与材质清单

- **第一人称** (`viewmodel_javelin_lod0.xmodel_export`, 1214 verts, 1868 tris):
  - 骨骼（5 根）：`j_gun`, `tag_clip`, `tag_flash`, `tag_flash_silenced`, `j_lid`
  - 相对 `viewmodel_smaw_idle` 的 `extra_bones`：`['j_lid', 'tag_clip', 'tag_flash', 'tag_flash_silenced']`
  - 材质（1 个）：`mc/mtl_weapon_javelin_iw5`（`javelin_iw5_col.iwi`、`javelin_iw5_nml.iwi`、`~javelin_iw5_spc-rgb&javelin_~93015a58.iwi`）
- **第三人称** (`weapon_javelin_lod0..2.xmodel_export`, 584/250/91 verts):
  - 骨骼（5 根）：`tag_weapon`, `tag_flash`, `tag_flash_silenced`, `tag_origin`, `tag_fx`
- **BO2 匍匐参照**：`tools/AnimForge/stock/model_export/t6_wpn_launch_smaw_view_lod0.glb`（本地解包）。

---

## 4. 技术注意点

1. **Javelin 腰射 `tag_torso` 偏移异常**：MW3 全部腰射/换弹/冲刺动画中 `tag_torso` 为 `(13.515, -7.341, -1.404)`（常规 MW3 枪为 `(-4.632, 0.0, -1.377)`），且 `ads_up` 的 `tag_ads` 从 `(0, 0, 0)` 走到 `(-14.262, -0.322, -3.137)`，构建时需核对开镜画面居中。
2. **`viewmodel_javelin_idle` 帧数为 `frames=0`**（仅 1 帧 `nfr = 1`）。
3. **`reloadTime` vs 动画时长**：MW3 `javelin_mp` 字段 `reloadTime=3`、`reloadAddTime=2.5`，但 `viewmodel_javelin_reload` 共 135 帧（@30fps = 4.5s）。
4. **开镜覆盖层**：见 [`OVERLAY_NOTES.md`](OVERLAY_NOTES.md)。
