# Stinger (`stingermw3_mp`) 移植草稿说明

- **MW3 源武器**：`<IW5_DIR>\weapons\stinger_mp`
- **BO2 底板**：`fhj18_mp`（1027 字段完整拷贝）
- **statstable key**：`121`（原版 `statstable.csv` 第 121 行为空；第 11 列留空；`weapon_launcher` / `secondary`）
- **定位**：保留对空锁定机制（参照 BO2 原版 FHJ-18 `fhj18_mp`）。

---

## 1. 字段对照表（MW3 `stinger_mp` → BO2 `stingermw3_mp`）

| 字段 | BO2 底板 (`fhj18_mp`) | MW3 (`stinger_mp`) | 写入值 | 理由 |
|---|---|---|---|---|
| `displayName` | `WEAPON_FHJ18` | `WEAPON_STINGER` | `WEAPON_STINGERMW3` | 对应 `mod.str` 本地化键 |
| `gunModel` | `t6_wpn_launch_fhj18_view` | `viewmodel_stinger` | `viewmodel_stingermw3` | MW3Port 重命名第一人称模型 |
| `worldModel` | `t6_wpn_launch_fhj18_world` | `weapon_stinger` | `weapon_stingermw3` | MW3Port 重命名第三人称模型 |
| `worldModel2` | `t6_wpn_launch_fhj18_stow` | — | `""` | 清空原版 FHJ-18 背负模型 |
| `hudIcon` / `killIcon` / `dpadIcon` / `ammoCounterIcon` | `menu_mp_weapons_fhj` | `hud_icon_stinger` | `menu_mp_weapons_stingermw3` | 自建小图（256×64 居中于 256×128 DXT5）+ `_big`（512×256 DXT1）；`killIconRatio` 改为 `2:1` |
| `ammoName` / `clipName` | `rocket strela` / `strela` | `""` | `stingermw3` | 独立弹药名 |
| `requireLockonToFire` / `guidedMissileType` / `maxSteeringAccel` | `1 / Sidewinder / 10000` | `1 / Sidewinder / 10000` | `1 / Sidewinder / 10000` | 保留 FHJ-18 对空锁定；两端数值一致 |
| `adsFire` | `0` | `1` | `0` | 保留 `fhj18_mp` 原值（仅锁定后触发发射） |
| `clipSize` / `startAmmo` / `maxAmmo` / `reloadAmmoAdd` | `1 / 2 / 1 / 1` | `1 / 2 / 1 / 1` | `1 / 2 / 1 / 1` | 两端一致（1 发在膛 + 1 发备弹） |
| `damage` / `minDamage` | `1000 / 0` | `1000 / 0` | `1000 / 0` | 两端一致 |
| `explosionRadius` / `InnerDamage` / `OuterDamage` | `225 / 175 / 25` | `400 / 155 / 55` | `400 / 155 / 55` | 按 MW3 数值写入 |
| `projectileSpeed` / `projectileLifetime` | `3000 / 15` | `4000 / 7` | `4000 / 7` | 按 MW3 数值写入 |
| `projectileSpeedUp` | `0` | `500` | `0` | 见 `research/launchers/BALLISTICS.md` |
| `projectileModel` | `projectile_at4` | `projectile_stinger_missile` | `projectile_stinger_missile` | BO2 `common_mp` 已自带同名 `projectile_stinger_missile` |
| `fireTime` | `0.3` | `1.059` | `1.059` | MW3 原值 |
| `reloadTime` / `reloadEmptyTime` / `reloadAddTime` | `2.5 / 2.5 / 2` | `3 / 0 / 2` | `3 / 3 / 2` | MW3 原值 |
| `raiseTime` / `emptyRaiseTime` / `firstRaiseTime` / `quickRaiseTime` | `0.7 / 0.66 / 1.5 / 0.75` | `1 / 1 / 1.5 / 0.75` | `1 / 1 / 1.5 / 0.75` | MW3 原值 |
| `dropTime` / `emptyDropTime` / `quickDropTime` | `0.7 / 0.9 / 0.25` | `0.699 / 0.699 / 0.259` | `0.699 / 0.699 / 0.259` | MW3 原值 |
| `adsTransInTime` / `adsTransOutTime` / `adsReloadTransTime` | `0.35 / 0.35 / 0.35` | `0.8 / 0.66 / 0.6` | `0.8 / 0.66 / 0.6` | MW3 原值 |
| `sprintInTime` / `sprintLoopTime` / `sprintOutTime` | `0.3 / 1.73 / 0.3` | `0.3 / 0.699 / 0.3` | base `0.699` / `fields` `2.12` | `sprint_loop` `slow=2` |

---

## 2. MW3 动画清单与 fps（`<IW5_DIR>\xanim\viewmodel_stinger_*`）

| 动画文件 | fps | frames | looped | 备注 / 映射 |
|---|---|---|---|---|
| `viewmodel_stinger_idle` | 30 | 2 | False | `idleAnim` / `emptyIdleAnim` / `dtp_*` |
| `viewmodel_stinger_ads_fire` | 30 | 10 | False | `adsFireAnim` / `adsLastShotAnim`；`make_scene` 别名 `'fire': 'ads_fire'` |
| `viewmodel_stinger_ads_up` | 30 | 13 | False | `adsUpAnim`（`tag_ads` 轨道） |
| `viewmodel_stinger_ads_down` | 30 | 13 | False | `adsDownAnim`（`tag_ads` 轨道） |
| `viewmodel_stinger_pullout` | 30 | 30 | False | `raiseAnim` / `emptyRaiseAnim` / `altRaiseAnim` / `quickRaiseAnim` |
| `viewmodel_stinger_first_time_pullout` | 30 | 44 | False | `firstRaiseAnim` |
| `viewmodel_stinger_putaway` | 30 | 20 | False | `dropAnim` / `emptyDropAnim` / `altDropAnim` / `quickDropAnim` |
| `viewmodel_stinger_reload` | 30 | 100 | False | `reloadAnim` / `reloadEmptyAnim` |
| `viewmodel_stinger_sprint_in` | 30 | 10 | False | `sprintInAnim` / `sprintInEmptyAnim` |
| `viewmodel_stinger_sprint_loop` | 30 | 30 | True | `sprintLoopAnim` / `sprintLoopEmptyAnim`（`slow=2`） |
| `viewmodel_stinger_sprint_out` | 30 | 10 | False | `sprintOutAnim` / `sprintOutEmptyAnim` |
| `viewmodel_stinger_nvg_puton` / `takeoff` | 30 | 53 / 53 | False | MW3 夜视仪动画，BO2 不用 |

---

## 3. 模型骨骼与材质清单

- **第一人称** (`viewmodel_stinger_lod0.xmodel_export`, 1384 verts, 2402 tris):
  - 骨骼（4 根）：`j_gun`, `j_aim`, `tag_flash`, `tag_flash_silenced`
  - 相对 `viewmodel_smaw_idle` 的 `extra_bones`：`['j_aim', 'tag_flash', 'tag_flash_silenced']`
  - 材质（2 个）：
    1. `mc/mtl_weapon_stinger_iw5`（主体）
    2. `mc/mtl_weapon_stinger_iw5_glass`（瞄具镜片，100 tris，使用 `mtl_t6_wpn_launch_usrpg_alpha.json` 透明模板配 `extra_materials`）
- **第三人称** (`weapon_stinger_lod0..2.xmodel_export`, 580/332/17 verts):
  - 骨骼（5 根）：`tag_weapon`, `tag_flash`, `tag_flash_silenced`, `tag_origin`, `tag_fx`
- **BO2 匍匐参照**：默认回退到 `tools/AnimForge/stock/` 的 `smaw`（`t6_wpn_launch_smaw_view_lod0.glb` 与 `viewmodel_smaw_idle`）；若需 FHJ-18 原版匍匐，先从 `common_mp.ff` 导出 `viewmodel_fhj18_*` 与 `t6_wpn_launch_fhj18_view_lod0.glb` 到 `tools/AnimForge/stock/`。

---

## 4. 技术注意点

1. 玻璃材质模板 `mtl_t6_wpn_launch_usrpg_alpha.json` 可与 `mtl_t6_wpn_launch_fhj18_lens.json` 对照调整镜片通透度。
2. 开火音频来源：MW3 `localized_common_mp.ff`（Stinger 与 Javelin 共享 `weap_javelin_fire_v1.wav`，详见 `research/launchers/SOUND.md`）。
