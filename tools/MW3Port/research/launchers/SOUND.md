# MW3（IW5）发射器与榴弹声音调查报告（第 1–4 节）

> **调查范围**：基于静态只读分析——MW3 原始武器文本（`<IW5_DIR>\weapons\`）、第一人称动画（`<IW5_DIR>\xanim\`）、已提取音频目录（`<IW5_DIR>\sound\`），以及只读解析正版 MW3 安装目录 `<MW3_GAME>\zone\<lang>\` 与 `main\*.iwd`（以 `common.ff` 为主，缺失项补充检索 `localized_common_mp.ff`、`common_survival.ff`、`common_mp.ff` 及全区 `.ff` 锚点/字符串）。

---

## 核心结论：为什么 Javelin / Stinger / AT4 开火没声音？

**一句话结论**：仅解析 `common.ff`（`mw3_aliases.py` 默认来源）时，**Javelin 与 Stinger 的开火别名及专属 `.wav` 资产在 `common.ff` 中根本不存在**，而 **AT4 则是 `fireSound` 缺失且 `fireSoundPlayer` 指向嵌套区指针，导致无法解出任何 AT4 开火 `.wav`**；三者真正的 MP 开火别名均定义在 **`localized_common_mp.ff`** 中（Javelin 与 Stinger 共享 `weap_javelin_fire_v1.wav`，AT4 复用 `weap_rpg_slmn_2.wav`）。

### 证据明细

1. **Javelin（`javelin_mp`）**
   - 武器字段：`fireSound = javelin_fire_npc`，`fireSoundPlayer = javelin_fire_plr`。
   - `common.ff`（183,678,087 B 解压流）：**`javelin_fire_npc` / `javelin_fire_plr` 均无 `snd_alias_list` 定义**，且全包内无任何 `weapons/javelin/*.wav` `LoadedSound` 资产。
   - 实际归属（`localized_common_mp.ff`）：
     - `javelin_fire_npc`：内联 `LoadedSound` → `weapons/javelin/weap_javelin_fire_v1.wav`（44100 Hz / 1ch / 110,420 B 实音 PCM，`secondary = javelin_fire_npc_dist`）。
     - `javelin_fire_plr`：`sf_ptr`（`0x302184ed`）→ `javelin_fire_npc` → 同上 `weap_javelin_fire_v1.wav`。

2. **Stinger（`stinger_mp`）**
   - 武器字段：`fireSound = stinger_fire_npc`，`fireSoundPlayer = stinger_fire_plr`。
   - `common.ff`：连 `"stinger"` 字符串本身在整包内都为 0 次出现。
   - 实际归属（`localized_common_mp.ff` 与 `common_survival.ff`）：
     - `stinger_fire_npc`：内联 `SoundFile(type=1)` 持 `LoadedSound*` 指针（`0x30218421`）指向 `javelin_fire_npc` → `weapons/javelin/weap_javelin_fire_v1.wav`（**与 Javelin 共用同一条开火音频**）。
     - `stinger_fire_plr`：`sf_ptr`（`0x30219791`）→ `stinger_fire_npc` → 同上 `weap_javelin_fire_v1.wav`。

3. **AT4（`at4_mp`）**
   - 武器字段：`fireSound = weap_at4_fire_npc`，`fireSoundPlayer = weap_at4_fire_plr`。
   - `common.ff`：`weap_at4_fire_npc` 不存在；`weap_at4_fire_plr`（`@0x08ac29ff`）指向 `sf_ptr = 0x331a63b1` → `drone_at4_fire_npc` → `LoadedSound* 0x3000f161`，无法解出内联 `.wav`。
   - 实际归属（`localized_common_mp.ff` 与 `common_survival.ff`）：
     - `weap_at4_fire_npc`：内联 `LoadedSound` → **`weapons/rpg7/weap_rpg_slmn_2.wav`**（44100 Hz / 1ch / 351,788 B；AT4 在 MW3 中复用 RPG-7 单声道开火音）。
     - `weap_at4_fire_plr`：`sf_ptr`（`0x301f9099`）→ `weap_at4_fire_npc` → `weapons/rpg7/weap_rpg_slmn_2.wav`（另挂 `secondary = weap_rpg_fire_plr_layer`）。

> **附带发现**：同样的跨 zone 分布也发生在 **RPG-7**（`weap_rpg_fire_npc` 在 `localized_common_mp.ff`，`weap_rpg_fire_plr` 在 `common_survival.ff` / `mp_dome.ff`）以及 **XM25 / M320 的 NPC 开火音**（在 `localized_common_mp.ff`）。

---

## 1. 7 把 MW3 发射器/榴弹全部声音字段 → 别名对照表

> 说明：MW3 武器文本中 **`fireLastSound*`** 字段不存在；`fireSoundPlayerAkimbo`、`loopFireSound*`、`stopFireSound*`、`ammoPickupSoundPlayer`、`reloadStartSound*`、`reloadEndSound*` 在全部 7 把武器上均为空。

### 1.1 武器声音字段映射总表

| 字段 | SMAW (`iw5_smaw_mp`) | RPG-7 (`rpg_mp`) | Javelin (`javelin_mp`) | Stinger (`stinger_mp`) | XM25 (`iw5_xm25_mp`) | M320 (`m320_mp`) | AT4 (`at4_mp`) |
|---|---|---|---|---|---|---|---|
| `fireSound` | `weap_smaw_fire_npc` | `weap_rpg_fire_npc` | `javelin_fire_npc` | `stinger_fire_npc` | `weap_xm25_fire_npc` | `weap_m320_fire_npc` | `weap_at4_fire_npc` |
| `fireSoundPlayer` | `weap_smaw_fire_plr` | `weap_rpg_fire_plr` | `javelin_fire_plr` | `stinger_fire_plr` | `weap_xm25_fire_plr` | `weap_m320_fire_plr` | `weap_at4_fire_plr` |
| `emptyFireSound` | `weap_dryfire_smg_npc` | `weap_dryfire_rifle_npc` | `weap_dryfire_smg_npc` | `weap_dryfire_smg_npc` | `weap_dryfire_smg_npc` | `weap_dryfire_pistol_npc` | `weap_dryfire_smg_npc` |
| `emptyFireSoundPlayer` | *(空)* | `weap_dryfire_rifle_plr` | *(空)* | *(空)* | `weap_dryfire_smg_plr` | `weap_dryfire_pistol_plr` | *(空)* |
| `projExplosionSound` | *(空)* | *(空)* | `exp_javelin_armor_destroy` | `exp_stinger_armor_destroy` | *(空)* | *(空)* | *(空)* |
| `projIgnitionSound` | `javelin_ignition` | *(空)* | `javelin_ignition` | `stinger_ignition` | *(空)* | *(空)* | *(空)* |
| `projectileSound` | `move_javelin_proj_loop_flame` | `weap_rpg_loop` | `move_javelin_proj_loop_flame` | `weap_rpg_loop` | *(空)* | *(空)* | `weap_rpg_loop` |
| `missileConeSoundAlias` | `move_javelin_proj_loop2` | *(空)* | `move_javelin_proj_loop2` | *(空)* | *(空)* | *(空)* | *(空)* |
| `missileConeSoundAliasAtBase` | `move_javelin_proj_loop1` | *(空)* | `move_javelin_proj_loop1` | *(空)* | *(空)* | *(空)* | *(空)* |
| `projDudSound` | `tv_shot_burst` | *(空)* | `tv_shot_burst` | *(空)* | `grenade_bounce_flesh` | `grenade_bounce_flesh` | *(空)* |
| `bounceSound` | *(无/空)* | *(无/空)* | *(无/空)* | *(无/空)* | `projectile_bounce` | `projectile_bounce` | *(无/空)* |
| `raiseSound` | `weap_smaw_raise_npc` | `weap_rpg_raise_npc` | `weap_raise` | `weap_raise` | `weap_raise` | `weap_raise` | `weap_raise` |
| `raiseSoundPlayer` | `weap_smaw_raise_plr` | `weap_rpg_raise_plr` | *(空)* | *(空)* | `weap_raise_plr` *(注1)* | *(空)* | *(空)* |
| `firstRaiseSound` | `weap_smaw_raise_npc` | *(空)* | *(空)* | *(空)* | `weap_raise` | *(空)* | *(空)* |
| `firstRaiseSoundPlayer` | `weap_smaw_raise_plr` | *(空)* | *(空)* | *(空)* | `weap_raise_plr` | *(空)* | *(空)* |
| `putawaySound` | `weap_smaw_drop_npc` | `weap_rpg_drop_npc` | `weap_putaway` | `weap_putaway` | `weap_putaway` | `weap_putaway` | `weap_putaway` |
| `putawaySoundPlayer` | `weap_smaw_drop_plr` | `weap_rpg_drop_plr` | `weap_javelin_drop_plr` | *(空)* | *(空)* | *(空)* | *(空)* |
| `reloadSound` | `weap_smaw_reload_npc` | *(空)* | *(空)* | *(空)* | `weap_xm25_reload_npc` *(注1)* | `weap_m203_reload_npc` | *(空)* |
| `reloadEmptySound` | `weap_smaw_reload_npc` | *(空)* | *(空)* | *(空)* | `weap_xm25_reload_npc` *(注1)* | `weap_m203_reload_npc` | *(空)* |
| `pickupSound` / `Player` | `weap_pickup` | `weap_pickup` | `weap_pickup` | `weap_pickup` | `weap_pickup` | `weap_pickup` | `weap_pickup` |
| `ammoPickupSound` | `weap_ammo_pickup` | `weap_ammo_pickup` | `weap_ammo_pickup` | `weap_ammo_pickup` | `weap_ammo_pickup` | `weap_ammo_pickup` | `weap_ammo_pickup` |
| `meleeSwipeSound` | `melee_swing_ps_large` | `melee_swing_ps_large` | `melee_swing_ps_large` | `melee_swing_ps_large` | `melee_swing_large` | `melee_swing_large` | `melee_swing_ps_large` |
| `meleeSwipeSoundPlayer` | `melee_javelin_swing_plr` | `melee_rpg_swing_plr` | `melee_javelin_swing_plr` | `melee_javelin_swing_plr` | `melee_m4carbine_swing_plr` | `melee_m4carbine_swing_plr` | `melee_at4_swing_plr` |
| `nightVisionWearSoundPlayer` | `nightvision_wear_plr_default` | *(空)* | `nightvision_wear_plr_default` | `nightvision_wear_plr_default` | *(空)* | *(空)* | *(空)* |
| `nightVisionRemoveSoundPlayer` | `nightvision_remove_plr_default` | *(空)* | `nightvision_remove_plr_default` | `nightvision_remove_plr_default` | *(空)* | *(空)* | *(空)* |

> **注 1**：`xm25_mp` 中 `raiseSoundPlayer` 为空，`reloadSound` / `reloadEmptySound` 为 `weap_m203_reload_npc`；其余与 `iw5_xm25_mp` 一致。

### 1.2 `notetrackSoundMap` 与实际 `xanim` 触发的音效 note

| 武器 | `notetrackSoundMap` 声明的别名 | 实际 `xanim` 触发的音效 note（动画名@帧号） |
|---|---|---|
| **SMAW** (`iw5_smaw_mp`) | `weap_smaw_lift_plr`, `weap_smaw_chamber_plr`, `melee_knife_stab` | `viewmodel_smaw_reload`: `weap_smaw_lift_plr`@0, `weap_smaw_chamber_plr`@64<br>`viewmodel_smaw_putaway` / `putaway_fast`: **`weap_stinger_drop_plr`@0** *(未在 map 声明)* |
| **RPG-7** (`rpg_mp`) | `weap_rpg_raise_plr`, `weap_rpg_drop_plr`, `weap_rpg_lift_plr`, `weap_rpg_insert_plr`, `weap_rpg_twist_plr`, `melee_knife_stab` | `viewmodel_rpg_pullout`: **`weap_rpg_drop_plr`@0**<br>`viewmodel_rpg_reload`: `weap_rpg_lift_plr`@0, `weap_rpg_insert_plr`@20, `weap_rpg_twist_plr`@34 |
| **Javelin** (`javelin_mp`) | `weap_javelin_reload_plr`, `weap_javelin_raise_plr`, `weap_javelin_drop_plr`, `weap_javelin_lift_plr`, `weap_javelin_tube_plr`, `weap_javelin_first_lift_plr`, `weap_javelin_first_cap_plr`, `melee_knife_stab` | `viewmodel_javelin_pullout`: `weap_javelin_raise_plr`@5<br>`viewmodel_javelin_pullout_first`: `first_lift`@0, `first_cap`@28, `raise`@46<br>`viewmodel_javelin_putaway`: `weap_javelin_drop_plr`@3<br>`viewmodel_javelin_reload`: `lift`@0, `tube`@37, `tube`@84, `raise`@105 |
| **Stinger** (`stinger_mp`) | `weap_stinger_lift_plr`, `weap_stinger_open_plr`, `melee_knife_stab` | `viewmodel_stinger_first_time_pullout`: `lift`@0, `open`@19<br>`viewmodel_stinger_pullout` / `putaway`: `lift`@0<br>`viewmodel_stinger_reload`: 无声音 note |
| **XM25** (`iw5_xm25_mp`) | `weap_xm25_{lift,clipout,clipin,hit,chamber}_plr`（+7 条未触发的遗留 `weap_m79_*`） | `viewmodel_xm25_rechamber`: `chamber`@14<br>`viewmodel_xm25_reload_empty`: `lift`@0, `clipout`@28, `clipin`@71, `hit`@85, `chamber`@104 |
| **M320** (`m320_mp`) | `weap_m320_{lift,chamber_open,eject,load,chamber_close}_plr`, `melee_knife_stab` | `viewmodel_m320_reload`: `lift`@2, `chamber_open`@5, `eject`@18, `load`@42, `chamber_close`@56 |
| **AT4** (`at4_mp`) | `weap_at4_{raise_first,raise,drop}_plr`, `melee_knife_stab` | `viewmodel_AT4_{first_time_pullout,pullout,putaway}`: 各于 `@0` 触发对应 note |

---

## 2. 别名在 MW3 `common.ff` 与 `<IW5_DIR>\sound\` 的核查

共涉及 **91 个**去重别名：其中 **38 个**可在 `common.ff` 直接解出 `.wav`、**1 个**（`weap_at4_fire_plr`）有锚点但指针链无法解出、**52 个**在 `common.ff` 完全缺失（其中 18 条在其他 zone 有定义且常用包已有 wav、18 条需从 `localized_common_mp.ff` / `main\iw_12.iwd` 补充提取至 `<IW5_DIR>\sound\_launchers\`、3 条指向 `null.wav`、13 条为无锚点遗留别名）。

### 2.1 `common.ff` 中已定义的别名（关键条目，共 39 个）

| 别名 | `common.ff` 解析方式 | 指向的 `.wav` 路径（相对 `<IW5_DIR>\sound\`） | 备注（音量 / 音高 / secondary） |
|---|---|---|---|
| `weap_smaw_fire_npc` / `_plr` | inline loaded | `weapons/smaw/weap_smaw_slmn_1.wav` / `_slst_1.wav` | vol 0.90 / pitch 1.00 |
| `weap_smaw_raise_plr` / `drop_plr` | `sf_ptr → weap_rpg_*` | `foley/wpfoly_at4_{raise,drop}_v1.wav` | vol 0.65..0.70 / pitch 1.00 |
| `weap_smaw_lift_plr` / `chamber_plr` | inline loaded | `foley/wpfoly_smaw_reload_{lift,chamber}_v1.wav` | vol 0.55..0.60 / pitch 1.00 |
| `weap_rpg_raise/drop_{npc,plr}` | inline loaded | `weapons/at4/wpn_at4_*` / `foley/wpfoly_at4_*` | vol 0.55..0.60 |
| `weap_rpg_{lift,insert,twist}_plr` | inline / `sf_ptr` | `foley/wpfoly_rpg_reload_{lift_v1,insert_v2,twist_v2}.wav` | vol 0.55..0.60 / pitch 1.00 |
| `weap_xm25_fire_plr` | `sf_ptr → weap_xm25_fire_aki` | `weapons/xm25/weap_xm25_slst_1.wav` | vol 0.85..0.89 / pitch 1.05..1.15 / sec=`weap_glock_fire_plr` |
| `weap_xm25_{lift,clipout,clipin,hit,chamber}_plr` | inline loaded | `foley/wpfoly_xm25_reload_*_v1.wav` | vol 0.55..0.60 / pitch 1.00 |
| `weap_m320_fire_plr` | `sf_ptr → weap_m320_fire_aki` | `weapons/m320/weap_m320_slst_1.wav` | vol 0.75..0.80 / pitch 0.95..1.05 / sec=`weap_glock_fire_plr` |
| `weap_m320_{lift,chamber_open,eject,load,chamber_close}_plr` | inline loaded | `foley/wpfoly_m320_reload_*_v1.wav` | vol 0.55..0.60 / pitch 1.00 |
| `weap_at4_fire_plr` | `sf_ptr(0x331a63b1)` | `common.ff` 无法解出；`localized_common_mp.ff` 指向 `weap_rpg_slmn_2.wav` | sec=`weap_rpg_fire_plr_layer` |
| `weap_dryfire_{rifle,pistol,smg}_{npc,plr}` | inline / `sf_ptr` | `weapons/weap_dryfire_{rifle,pistol,smg}.wav` | `weap_dryfire_smg_plr` 在 `localized_common_mp.ff` 指 `weap_dryfire_smg.wav` |
| `weap_raise_plr` | `sf_ptr` | `localized_common_mp.ff` 正确指向 `misc/wpnarm_2.wav` | `common.ff` 中误指 qbz95 |
| `melee_*` | inline / `sf_ptr` | `weapons/melee/h2h_knife_{stab1,swing1}.wav` / `melee_swing01.wav` | — |

### 2.2 需要从 `localized_common_mp.ff` / `main\iw_12.iwd` 补充提取的 18 条核心音频

可用同目录 [`extract_launcher_sounds.py`](extract_launcher_sounds.py) 从正版 MW3 提取至 `<IW5_DIR>\sound\_launchers\`：
- Javelin / Stinger 共用开火音：`weapons/javelin/weap_javelin_fire_v1.wav`（44.1 kHz / 1ch / 110,420 B PCM）及远距层 `weap_javelin_ignition_dist_v1.wav`
- 点火与飞行循环：`weapons/javelin/weap_javelin_ignition_v1.wav`、`move_05_proj_loop1_stereo.wav`、`weap_rpg_loop_trail2_stereo.wav`
- Javelin 换弹/拔枪：`foley/wpfoly_javelin_{reload_lift,reload_tube,pickup_lift,pickup_removecap}_v1.wav`
- Stinger 拔枪：`foley/wpfoly_stinger_{pickup_lift,pickup_open}_v1.wav`
- 爆炸层：`explosions/exp_metal_armor_veh02.wav`（`loc_mp`）与 `sound/Explosions/mrk_building_big_explod_{1b,2b,3b}.wav`（streamed，位于 `main\iw_12.iwd`）

---

## 3. 6 把移植发射器最终音频对照与 RPG 归属证据

### 3.1 6 把枪开火（plr / npc）与换弹/拔枪 foley 最终 wav 对照

| 武器 | 开火 `fireSoundPlayer` (plr) | 开火 `fireSound` (npc) | 换弹 / 拔枪 foley (`xanim` notetrack) |
|---|---|---|---|
| **SMAW** (`iw5_smaw_mp`) | `weapons/smaw/weap_smaw_slst_1.wav` *(2ch, 3.161s, vol 0.90, p=1.00)* | `weapons/smaw/weap_smaw_slmn_1.wav` *(1ch, 3.161s, vol 0.90, p=1.00)* | 换弹：`foley/wpfoly_smaw_reload_{lift,chamber}_v1.wav`<br>收枪：`foley/wpfoly_at4_drop_v1.wav` |
| **RPG-7** (`rpg_mp`) | `weapons/rpg7/weap_rpg7_slst_1.wav` *(2ch, 3.989s, vol 0.86..0.91, p=0.95..1.05)* | `weapons/rpg7/weap_rpg_slmn_2.wav` *(1ch, 3.989s, vol 0.91..0.96, p=0.85..0.95)* | `foley/wpfoly_at4_drop_v1.wav`、`foley/wpfoly_rpg_reload_{lift_v1,insert_v2,twist_v2}.wav` |
| **M320** (`m320_mp`) | `weapons/m320/weap_m320_slst_1.wav` *(2ch, 1.327s, vol 0.75..0.80, p=0.95..1.05)* | `weapons/m320/weap_m320_slmn_1.wav` *(1ch, 1.327s, vol 0.75..0.80, p=1.05..1.15)* | `foley/wpfoly_m320_reload_{lift,open,eject,load,close}_v1.wav` |
| **Javelin** (`javelin_mp`) | `_launchers/weapons/javelin/weap_javelin_fire_v1.wav` *(1ch, 1.252s, vol 0.80, p=1.00)* | `_launchers/weapons/javelin/weap_javelin_fire_v1.wav` *(1ch, 1.252s)* | `_launchers/foley/wpfoly_javelin_{reload_lift,reload_tube,pickup_lift,pickup_removecap}_v1.wav` + `foley/wpfoly_at4_{raise,drop}_v1.wav` |
| **Stinger** (`stinger_mp`) | `_launchers/weapons/javelin/weap_javelin_fire_v1.wav` *(1ch, 1.252s, vol 0.80, p=1.00; MW3 复用 Javelin)* | `_launchers/weapons/javelin/weap_javelin_fire_v1.wav` *(1ch, 1.252s)* | `_launchers/foley/wpfoly_stinger_{pickup_lift,pickup_open}_v1.wav` |
| **XM25** (`iw5_xm25_mp`) | `weapons/xm25/weap_xm25_slst_1.wav` *(2ch, 1.789s, vol 0.85..0.89, p=1.05..1.15)* | `weapons/xm25/weap_xm25_slmn_1.wav` *(1ch, 1.789s, vol 0.81..0.86, p=1.00..1.10)* | `foley/wpfoly_xm25_reload_{lift,clipout,clipin,hit,chamber}_v1.wav` |

### 3.2 RPG 开火别名所在 zone 核实证据
1. `weap_rpg_fire_plr` 与 `weap_rpg_loop` 定义在全部 16 个 MP 地图 zone（`mp_alpha.ff` ~ `mp_village.ff`）及 `common_survival.ff` 中，内联指向 `weapons/rpg7/weap_rpg7_slst_1.wav`。
2. `weap_rpg_fire_npc` 定义在 `localized_common_mp.ff` 与 `common_survival.ff` 中，指向 `weapons/rpg7/weap_rpg_slmn_2.wav`。
3. 与常规解包所得 `<IW5_DIR>\sound\weapons\rpg7\` PCM 逐字节一致，无需重复提取。

---

## 4. `sounds.py` 接入与未接字段建议

- 三把发射器音效配置位于 [`smg_drafts/javelin_sounds.py`](../../smg_drafts/javelin_sounds.py)、[`smg_drafts/stinger_sounds.py`](../../smg_drafts/stinger_sounds.py)、[`smg_drafts/xm25_sounds.py`](../../smg_drafts/xm25_sounds.py)，接入 `wpn_<gun>mw3_{fire,dryfire}_{plr,npc}` 与全部 `fly_<gun>mw3_*` notetrack，零重名。
- **点火（`projIgnitionSound`）、导弹飞行循环（`projectileSound`）、爆炸（`projExplosionSound`）**：暂保留 BO2 底板原版共享别名，以免覆盖同局原版发射器音效；若后续接入 MW3 版本，需从 BO2 `mpl_common.all.aliases.csv` 追加 `Looping=looping` 与爆炸模板行到 `bo2_alias_templates.csv`，并新建独立前缀的 mod 别名（切勿复用 BO2 原版别名名）。
