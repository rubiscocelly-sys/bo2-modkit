# MW3（IW5）多人模式 · 玩家可选武器清单（移植用资料）

> 本文档 + 同名 csv 由 `build_weapon_list.py` 从用户自行解包的 MW3 零售资产（`<IW5_DIR>`，配置于 `tools/paths.py` 的 `IW5`）现读生成，**所有数字均来自脚本**。
> 数据源（只读，需用户从正版 MW3 本地解包）：`<IW5_DIR>\` —— `weapons\` 156 个 weapondef、`xanim\` 2780 个动画、`xmodel\` 1330 个 json、`model_export\` 2719 个、`sound\` 1167 个 wav、`zone_source\common_mp.zone` 15077 条资产。
> 生成：`python -I tools/MW3Port/build_weapon_list.py`　　校验：`python -I tools/MW3Port/build_weapon_list.py --check`

---

## 0. 结论摘要

| 项目 | 数量 |
|---|---|
| 武器定义总数（`<IW5_DIR>\weapons\`） | 156 |
| **可选 · 武器槽（主 / 副武器）** | **50** |
| 可选 · 非武器槽（致命 / 战术装备） | 13 |
| 待确认（资产齐全但很可能不可选） | 2 |
| 不可选 / 排除 | 91 |

按类别（「可选」按槽位分开数；待确认与排除单独统计）：

| 类别 | 数量 | 资产名 |
|---|---|---|
| 突击步枪（Assault Rifle） | 10 把 | `iw5_acr_mp`, `iw5_ak47_mp`, `iw5_cm901_mp`, `iw5_fad_mp`, `iw5_g36c_mp`, `iw5_m16_mp`, `iw5_m4_mp`, `iw5_mk14_mp`, `iw5_scar_mp`, `iw5_type95_mp` |
| 冲锋枪（Submachine Gun） | 6 把 | `iw5_m9_mp`, `iw5_mp5_mp`, `iw5_mp7_mp`, `iw5_p90_mp`, `iw5_pp90m1_mp`, `iw5_ump45_mp` |
| 轻机枪（Light Machine Gun） | 5 把 | `iw5_m60_mp`, `iw5_mg36_mp`, `iw5_mk46_mp`, `iw5_pecheneg_mp`, `iw5_sa80_mp` |
| 狙击枪（Sniper Rifle） | 6 把 | `iw5_as50_mp`, `iw5_barrett_mp`, `iw5_dragunov_mp`, `iw5_l96a1_mp`, `iw5_msr_mp`, `iw5_rsass_mp` |
| 霰弹枪（Shotgun） | 6 把 | `iw5_1887_mp`, `iw5_aa12_mp`, `iw5_ksg_mp`, `iw5_spas12_mp`, `iw5_striker_mp`, `iw5_usas12_mp` |
| 机关手枪（Machine Pistol） | 4 把 | `iw5_fmg9_mp`, `iw5_g18_mp`, `iw5_mp9_mp`, `iw5_skorpion_mp` |
| 手枪（Handgun） | 6 把 | `iw5_44magnum_mp`, `iw5_deserteagle_mp`, `iw5_fnfiveseven_mp`, `iw5_mp412_mp`, `iw5_p99_mp`, `iw5_usp45_mp` |
| 发射器（Launcher） | 6 把 | `iw5_smaw_mp`, `iw5_xm25_mp`, `javelin_mp`, `m320_mp`, `rpg_mp`, `stinger_mp` |
| 盾牌（Riot Shield） | 1 把 | `iw5_riotshield_mp` |
| 装备/投掷物（Lethal / Tactical） | 13 件 | `bouncingbetty_mp`, `c4_mp`, `claymore_mp`, `concussion_grenade_mp`, `emp_grenade_mp`, `flash_grenade_mp`, `frag_grenade_mp`, `portable_radar_mp`, `scrambler_mp`, `semtex_mp`, `smoke_grenade_mp`, `throwingknife_mp`, `trophy_mp` |
| **合计** | **63** | 武器槽 50 + 装备 13 |

MW3 多人配装武器槽 = **50 把**（10 AR + 6 SMG + 5 LMG + 6 狙 + 6 霰弹 + 4 机关手枪 + 6 手枪 + 6 发射器 + 1 盾牌）；
另有致命 6 + 战术 7 = 13 件装备。MW3 没有第三个装备槽。

> 注：下表「已移植」列为初始脚本生成时的快照状态（首批 7 把）；最新全量移植进度（49 把主/副武器，除盾牌外全覆盖）请见 [`skills/bo2-mw3-weapon-port/guns_status.md`](../../skills/bo2-mw3-weapon-port/guns_status.md)。

---

## 1. 判定方法（「玩家可选」怎么判定）

MW3 的 `common_mp.ff` **没有** statstable / 配装表（`zone_source\common_mp.zone` 里 `statstable` 命中 **0**），
CAC 菜单图标（`hud_icon_*`）也 **0** 个（都在 frontend zone，没解包）。所以没有单一开关字段，本文用**四路交叉**判定：

1. **武器定义字段**：`weaponClass` / `weaponType` / `inventoryType` / `playerAnimType` / `offhandClass`；
   配件表 `attachments` 是否给全（CAC 武器给全表；机关手枪 / 手枪是缩水表且带 `akimbo`）。
2. **资产完整度**：是否有**专属**第一人称模型（`gunModel` 指向自己的 `viewmodel_*`）、专属 `hudIcon`、
   专属 `viewmodel_*` 动画、专属开火 wav。**借别人的模型 / 图标**是「没接进配装」的强信号（MK12 SPR 就是这么认出来的）。
3. **`zone_source` 交叉**：每个候选的资产名都要能在 `weapon,...` 行里找到（脚本逐个校验，缺了会打印）。
4. **MW3 多人武器表核对**：MW3 多人武器槽是 50 把；脚本按上面三路跑出来的「可选」也是 50 把，
   而且文件里多出来的定义都能归到 CUT / 变体 / 连杀 / 重复（§5 漏斗逐项对账）。

> 刻意**没有**用的判据：文件名有没有 `iw5_` 前缀。反例：`rpg_mp` / `javelin_mp` / `stinger_mp` / `m320_mp` 没前缀但是 CAC 武器；
> `at4_mp` 没前缀、资产还特别全，却不在多人发射器表里。前缀只反映「MW2 继承 vs MW3 新增」。

字段坑（都踩过）：
- `inventoryType` 对**所有枪**都是 `primary`，连手枪 / 机关手枪也是 → **不能**用它分主副武器。
- `weaponClass=smg` 同时包含冲锋枪和机关手枪 → 靠 `attachments` 里有没有 `akimbo`、有没有 `acog/thermal/hamrhybrid/rof` 区分。
- `weaponClass=rifle` 里混着 Dragunov（`playerAnimType=sniper`）和 MK12 SPR → 要 `weaponClass` + `playerAnimType` 一起看。
- 霰弹枪的 `weaponType` 是 `bullet` 不是 `shotgun`，靠 `weaponClass=spread` 认。
- 机关手枪的 `weaponClass` 是 `smg`、`hudIcon` 却是手枪风格（`hud_icon_glock` / `hud_icon_pm9`），分类只能靠配件表 + 表知识。

---

## 2. 按类别清单

列说明：**动画** = `xanim\` 里以该枪 `idleAnim` 前缀（去掉 `_idle`）开头的文件数（含配件变体动画）；
**声音** = `sound\` 里命中该枪搜索词的 wav 数（搜索词见 csv 的 `sound_tokens`）；**配件** = `attachments` 条目数；
**机制** 全部由字段自动推出；**备注** 是人工补充 / 移植提示。

> 动画前缀多数就是 `viewmodel_<枪名>`，但有几把是「代号」：PM-9 → `viewmodel_uzi_m9`、MP9 → `viewmodel_tmp`、
> G18 → `viewmodel_glock`、.44 Magnum → `viewmodel_coltanaconda`、Model 1887 → `viewmodel_model1887`、
> L86 LSW → `viewmodel_sa80lmg`、MK14 → `viewmodel_M14ebr`、SCAR-L → `viewmodel_scar_h`、ACR → `viewmodel_acr`（模型叫 `remington_acr`）。
> 全部逐把的前缀在 csv 的 `anim_prefix` 列。

### 突击步枪（Assault Rifle）— 10 把

| 资产名 | 显示名 | class/type | viewmodel | worldmodel | 动画 | 声音 | 配件 | 首批快照 | 机制 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|
| `iw5_acr_mp` | ACR 6.8 | rifle/bullet | `viewmodel_remington_acr_iw5` ✓ | `weapon_remington_acr_iw5` ✓ | 70 | 4 | 10 | **mp_acr_mw3** | 全自动；可下挂榴弹 `m320`；可下挂霰弹；心跳感应器；混合瞄具 | **已移植**（`mp_acr_mw3`，实测通过）。开火声借用 magpul 别名，无专属换弹 foley（借 M4） |
| `iw5_ak47_mp` | AK-47 | rifle/bullet | `viewmodel_ak47_iw5` ✓ | `weapon_ak47_iw5` ✓ | 23 | 9 | 10 | - | 全自动；可下挂榴弹 `gp25`；可下挂霰弹；心跳感应器；混合瞄具 | 下挂是 GP-25（`gp25`），和 M203 共用 `gl_mp` 定义；动画前缀 `viewmodel_ak47_tac` |
| `iw5_cm901_mp` | CM901 | rifle/bullet | `viewmodel_cm901` ✓ | `weapon_cm901` ✓ | 84 | 6 | 10 | - | 全自动；可下挂榴弹 `m320`；可下挂霰弹；心跳感应器；混合瞄具 | 84 个专属动画（配件变体最全的枪之一） |
| `iw5_fad_mp` | FAD | rifle/bullet | `viewmodel_fad_iw5` ✓ | `weapon_fad_iw5` ✓ | 88 | 6 | 10 | - | 全自动；可下挂榴弹 `m320`；可下挂霰弹；心跳感应器；混合瞄具 | 弹匣 40 发；88 个专属动画 |
| `iw5_g36c_mp` | G36C | rifle/bullet | `viewmodel_g36_iw5` ✓ | `weapon_g36_iw5` ✓ | 66 | 4 | 10 | - | 全自动；可下挂榴弹 `m320`；可下挂霰弹；心跳感应器；混合瞄具 | 动画前缀 `viewmodel_g36` |
| `iw5_m16_mp` | M16A4 | rifle/bullet | `viewmodel_m16_iw5` ✓ | `weapon_m16_iw5` ✓ | 60 | 1 | 11 | - | 三连发；可下挂榴弹 `gl`；可下挂霰弹；心跳感应器；混合瞄具 | MW3 的 M16 是三连发；下挂 M203 走 `gl_mp` |
| `iw5_m4_mp` | M4A1 | rifle/bullet | `viewmodel_m4_iw5` ✓ | `weapon_m4_iw5` ✓ | 60 | 9 | 10 | - | 全自动；可下挂榴弹 `gl`；可下挂霰弹；心跳感应器；混合瞄具 | `attachments` 里的 `gl` = 下挂 M203（`gl_mp`） |
| `iw5_mk14_mp` | MK14 | rifle/bullet | `viewmodel_m14_iw5` ✓ | `weapon_m14_iw5` ✓ | 57 | 4 | 11 | - | 单发（半自动）；可下挂榴弹 `m320`；可下挂霰弹；心跳感应器；混合瞄具 | MW3 里当精确射手步枪用；`damage=75`、20 发；动画前缀 `viewmodel_M14ebr` |
| `iw5_scar_mp` | SCAR-L | rifle/bullet | `viewmodel_scar_iw5` ✓ | `weapon_scar_iw5` ✓ | 92 | 7 | 10 | - | 全自动；可下挂榴弹 `m320`；可下挂霰弹；心跳感应器；混合瞄具 | `gunModel` 是 `viewmodel_scar_iw5`，但动画前缀是 `viewmodel_scar_h` |
| `iw5_type95_mp` | Type 95 | rifle/bullet | `viewmodel_type95_iw5` ✓ | `weapon_type95_iw5` ✓ | 77 | 6 | 11 | - | 三连发；可下挂榴弹 `m320`；可下挂霰弹；心跳感应器；混合瞄具 | `fireSoundPlayer` 是 `weap_qbz95_fire_plr`（QBZ-95 别名），不是 `type95` |

### 冲锋枪（Submachine Gun）— 6 把

| 资产名 | 显示名 | class/type | viewmodel | worldmodel | 动画 | 声音 | 配件 | 首批快照 | 机制 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|
| `iw5_m9_mp` | PM-9 | smg/bullet | `viewmodel_uzi_m9_iw5` ✓ | `weapon_uzi_m9_iw5` ✓ | 16 | 6 | 8 | - | 全自动；混合瞄具 | `displayName=WEAPON_UZIM9`，模型/动画前缀是 `viewmodel_uzi_m9`（Mini-Uzi 底子） |
| `iw5_mp5_mp` | MP5 | smg/bullet | `viewmodel_mp5_iw5` ✓ | `weapon_mp5_iw5` ✓ | 28 | 9 | 8 | **mp_mp5_mw3** | 全自动；混合瞄具 | `displayName=WEAPON_MP5K`；枪机 `j_reload`、有真 `first_time_pullout`、消音器挂 `tag_silencer` |
| `iw5_mp7_mp` | MP7 | smg/bullet | `viewmodel_mp7_iw5` ✓ | `weapon_mp7_iw5` ✓ | 25 | 6 | 8 | **mp_mp7_mw3** | 全自动；混合瞄具 | 参照枪 = BO2 原版 `mp7_mp`。MW3 与 BO2 的 MP7 第一人称模型同一套 `j_gun` 坐标 |
| `iw5_p90_mp` | P90 | smg/bullet | `viewmodel_p90_iw5` ✓ | `weapon_p90_iw5` ✓ | 30 | 6 | 8 | - | 全自动；混合瞄具 | 50 发；`fireSoundPlayer` 是 `weap_fnp90_fire_plr` |
| `iw5_pp90m1_mp` | PP90M1 | smg/bullet | `viewmodel_pp90m1_iw5` ✓ | `weapon_pp90m1_iw5` ✓ | 29 | 6 | 8 | - | 全自动；混合瞄具 | 动画前缀 `viewmodel_pp90m1`，和 P90 的 `viewmodel_p90` 不冲突 |
| `iw5_ump45_mp` | UMP45 | smg/bullet | `viewmodel_ump45_iw5` ✓ | `weapon_ump45_iw5` ✓ | 44 | 6 | 8 | **mp_ump45_mw3** | 全自动；混合瞄具 | 枪机 `j_bolt`；无专属首次拔枪；枪模没有弹匣（要拆） |

### 轻机枪（Light Machine Gun）— 5 把

| 资产名 | 显示名 | class/type | viewmodel | worldmodel | 动画 | 声音 | 配件 | 首批快照 | 机制 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|
| `iw5_m60_mp` | M60E4 | mg/bullet | `viewmodel_m60_iw5` ✓ | `weapon_m60_iw5` ✓ | 38 | 11 | 9 | - | 全自动；心跳感应器；握把 | `displayName=WEAPON_M60`；100 发；拔/收枪有专属声音 |
| `iw5_mg36_mp` | MG36 | mg/bullet | `viewmodel_mg36` ✓ | `weapon_mg36` ✓ | 30 | 6 | 9 | - | 全自动；心跳感应器；握把 | 有握把配件（`grip`）；MW3 只有机枪/霰弹枪有握把动作 |
| `iw5_mk46_mp` | MK46 | mg/bullet | `viewmodel_mk46_iw5` ✓ | `weapon_mk46_iw5` ✓ | 29 | 9 | 9 | - | 全自动；心跳感应器；握把 | `reloadAnim` 直接写 `viewmodel_mk46_reload_empty`（数据里没有非空仓换弹动作） |
| `iw5_pecheneg_mp` | PKP Pecheneg | mg/bullet | `viewmodel_pecheneg_iw5` ✓ | `weapon_pecheneg_iw5` ✓ | 30 | 8 | 9 | - | 全自动；心跳感应器；握把 | 拔/收枪有专属声音 `weap_pecheneg_raise/drop_plr` |
| `iw5_sa80_mp` | L86 LSW | mg/bullet | `viewmodel_sa80_iw5` ✓ | `weapon_sa80_iw5` ✓ | 31 | 7 | 9 | - | 全自动；心跳感应器；握把 | `displayName=WEAPON_SA80`，动画前缀 `viewmodel_sa80lmg`（LMG 版，不是步枪版） |

### 狙击枪（Sniper Rifle）— 6 把

> MW3 多人狙击枪共 6 把。注意 **`iw5_l96a1_mp` 的游戏内名称是 L118A** —— 文件名、`displayName` 键（`WEAPON_L96A1`）和模型都还叫 l96a1，只有菜单名是 L118A；找资产时按 `l96a1` 搜。

| 资产名 | 显示名 | class/type | viewmodel | worldmodel | 动画 | 声音 | 配件 | 首批快照 | 机制 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|
| `iw5_as50_mp` | AS50 | sniper/bullet | `viewmodel_as50_iw5` ✓ | `weapon_as50_iw5` ✓ | 18 | 7 | 7 | - | 单发（半自动）；专属镜 `as50scope/as50scopevz`；心跳感应器 | 半自动；专属镜 `as50scope`；wav 目录是 `weapons\aw50`（历史命名） |
| `iw5_barrett_mp` | Barrett .50cal | sniper/bullet | `viewmodel_m82_iw5` ✓ | `weapon_m82_iw5` ✓ | 18 | 6 | 7 | - | 单发（半自动）；专属镜 `barrettscope/barrettscopevz`；心跳感应器 | 半自动；10 发；专属镜 `barrettscope` + 可变倍 `barrettscopevz` |
| `iw5_dragunov_mp` | Dragunov | rifle/bullet | `viewmodel_dragunov_iw5` ✓ | `weapon_dragunov_iw5` ✓ | 16 | 6 | 7 | - | 单发（半自动）；专属镜 `dragunovscope/dragunovscopevz`；心跳感应器 | 半自动；**`weaponClass=rifle` 而不是 sniper**（`playerAnimType=sniper`）→ 只按 weaponClass 分类会误判；专属镜 `dragunovscope` |
| `iw5_l96a1_mp` | L118A | sniper/bullet | `viewmodel_l96a1_iw5` ✓ | `weapon_l96a1_iw5` ✓ | 19 | 7 | 7 | - | `boltAction=1`（栓动/泵动/杠杆）；专属镜 `l96a1scope/l96a1scopevz`；心跳感应器 | 栓动；`displayName=WEAPON_L96A1`（模型是 L96A1，菜单名 L118A）；专属镜 `l96a1scope` |
| `iw5_msr_mp` | MSR | sniper/bullet | `viewmodel_remington_msr_iw5` ✓ | `weapon_remington_msr_iw5` ✓ | 19 | 7 | 7 | - | `boltAction=1`（栓动/泵动/杠杆）；专属镜 `msrscope/msrscopevz`；心跳感应器 | 栓动；专属镜 `msrscope`；`gunModel` 前缀是 `remington_msr` |
| `iw5_rsass_mp` | RSASS | sniper/bullet | `viewmodel_rsass_iw5` ✓ | `weapon_rsass_iw5` ✓ | 19 | 6 | 7 | - | 单发（半自动）；专属镜 `rsassscope/rsassscopevz`；心跳感应器 | 半自动、20 发；`fireTime=0.05`（1200 RPM）是 MW3 原版数据，照抄后按实测调手感 |

### 霰弹枪（Shotgun）— 6 把

| 资产名 | 显示名 | class/type | viewmodel | worldmodel | 动画 | 声音 | 配件 | 首批快照 | 机制 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|
| `iw5_1887_mp` | Model 1887 | spread/bullet | `viewmodel_model_1887` ✓ | `weapon_model1887` ✓ | 43 | 6 | 0 | - | `boltAction=1`（栓动/泵动/杠杆）；无任何配件 | **`attachments` 为空** —— MW3 里 1887 没有任何配件；wav 名是 `weap_model1889_*` |
| `iw5_aa12_mp` | AA-12 | spread/bullet | `viewmodel_aa12_iw5` ✓ | `weapon_aa12_iw5` ✓ | 29 | 6 | 5 | - | 全自动；握把 | 8 发弹鼓 |
| `iw5_ksg_mp` | KSG 12 | spread/bullet | `viewmodel_ksg_iw5` ✓ | `weapon_ksg_iw5` ✓ | 40 | 7 | 5 | - | `boltAction=1`（栓动/泵动/杠杆）；握把 | `reloadAnim` 是 `viewmodel_ksg_reloadloop`；12 发 |
| `iw5_spas12_mp` | SPAS-12 | spread/bullet | `viewmodel_spas12_iw5` ✓ | `weapon_spas12_iw5` ✓ | 42 | 4 | 5 | - | `boltAction=1`（栓动/泵动/杠杆）；握把 | **开火声借用 USAS 12**（`weap_usas12_fire_*`），换弹 foley 是自己的 |
| `iw5_striker_mp` | Striker | spread/bullet | `viewmodel_striker_iw5` ✓ | `weapon_striker_iw5` ✓ | 21 | 6 | 5 | - | 单发（半自动）；握把 | 半自动；wav 名是 `weap_stryker_*`（拼写差异） |
| `iw5_usas12_mp` | USAS 12 | spread/bullet | `viewmodel_usas12_iw5` ✓ | `weapon_usas12_iw5` ✓ | 41 | 4 | 5 | - | 全自动；握把 | 与 SPAS-12 共用 `weap_usas12_fire_*`；`sound\` 里**没有** usas12 的开火 wav |

### 机关手枪（Machine Pistol）— 4 把

| 资产名 | 显示名 | class/type | viewmodel | worldmodel | 动画 | 声音 | 配件 | 首批快照 | 机制 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|
| `iw5_fmg9_mp` | FMG9 | smg/bullet | `viewmodel_fmg_iw5` ✓ | `weapon_fmg_iw5` ✓ | 38 | 10 | 5 | - | 全自动；双持 | 36 发；`gunModel=viewmodel_fmg_iw5` |
| `iw5_g18_mp` | G18 | smg/bullet | `viewmodel_g18_iw5` ✓ | `weapon_g18_iw5` ✓ | 34 | 8 | 5 | - | 全自动；双持 | 动画前缀 `viewmodel_glock`；`displayName=WEAPON_GLOCK_18` |
| `iw5_mp9_mp` | MP9 | smg/bullet | `viewmodel_mp9_iw5` ✓ | `weapon_mp9_iw5` ✓ | 35 | 5 | 5 | - | 全自动；双持 | **动画前缀是 `viewmodel_tmp`（TMP 底子）**；`weaponClass=smg` |
| `iw5_skorpion_mp` | Skorpion | smg/bullet | `viewmodel_skorpion_iw5` ✓ | `weapon_skorpion_iw5` ✓ | 33 | 6 | 5 | - | 全自动；双持 | 20 发；`weaponClass=smg` |

### 手枪（Handgun）— 6 把

| 资产名 | 显示名 | class/type | viewmodel | worldmodel | 动画 | 声音 | 配件 | 首批快照 | 机制 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|
| `iw5_44magnum_mp` | .44 Magnum | pistol/bullet | `viewmodel_44_magnum_iw5` ✓ | `weapon_44_magnum_iw5` ✓ | 39 | 6 | 4 | - | 单发（半自动）；双持 | 左轮；动画前缀 `viewmodel_coltanaconda`（Anaconda 模型），wav 是 `weap_anaconda_*` |
| `iw5_deserteagle_mp` | Desert Eagle | pistol/bullet | `viewmodel_desert_eagle_iw5` ✓ | `weapon_desert_eagle_iw5` ✓ | 43 | 5 | 4 | - | 单发（半自动）；双持 | 8 发；wav 目录 `de`（`weap_deserteagle_*`） |
| `iw5_fnfiveseven_mp` | Five-Seven | pistol/bullet | `viewmodel_fn_five_seven_iw5` ✓ | `weapon_fn_fiveseven_iw5` ✓ | 43 | 7 | 4 | - | 单发（半自动）；双持 | 16 发；wav 目录 `fn57` |
| `iw5_mp412_mp` | MP412 | pistol/bullet | `viewmodel_mp412` ✓ | `weapon_mp412` ✓ | 39 | 6 | 4 | - | 单发（半自动）；双持 | 左轮；有 L/R 双持动画组（`*AnimR` / `*AnimL`） |
| `iw5_p99_mp` | P99 | pistol/bullet | `viewmodel_walther_p99_iw5` ✓ | `weapon_walther_p99_iw5` ✓ | 53 | 6 | 4 | - | 单发（半自动）；双持 | 12 发；`gunModel` 前缀是 `walther_p99` |
| `iw5_usp45_mp` | USP .45 | pistol/bullet | `viewmodel_usp45_iw5` ✓ | `weapon_usp45_iw5` ✓ | 13 | 8 | 4 | - | 单发（半自动）；双持 | `tactical` 配件 = 战术刀；动画前缀 `viewmodel_USP` |

### 发射器（Launcher）— 6 把

| 资产名 | 显示名 | class/type | viewmodel | worldmodel | 动画 | 声音 | 配件 | 首批快照 | 机制 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|
| `iw5_smaw_mp` | SMAW | rocketlauncher/projectile | `viewmodel_smaw` ✓ | `weapon_smaw` ✓ | 11 | 4 | 0 | **mp_smaw_mw3** | 弹匣 1 发；制导=`Sidewinder`；可锁定但不强制 | `lockonSupported=1` 但 `requireLockonToFire=0`（可锁不强制）；**MW3 没有 `fire` 动作**（`fireAnim=ads_fire`） |
| `iw5_xm25_mp` | XM25 | rocketlauncher/projectile | `viewmodel_xm25` ✓ | `weapon_xm25` ✓ | 12 | 7 | 0 | - | 弹匣 4 发；空爆弹 | 空爆弹（`isAirburstWeapon=1`）+ `boltAction=1` 拉栓；`playerAnimType=m203`；BO2 没有空爆字段 |
| `javelin_mp` | Javelin | rocketlauncher/projectile | `viewmodel_javelin` ✓ | `weapon_javelin` ✓ | 13 | 0 | 0 | - | 弹匣 1 发；强制锁定；制导=`Javelin`；攻顶 | 强制锁定 + 攻顶（`guidedMissileType=Javelin`）；开火音频在 `localized_common_mp.ff`（见 `research/launchers/SOUND.md`） |
| `m320_mp` | M320 | grenade/projectile | `viewmodel_m320_gl` ✓ | `weapon_m320_gl` ✓ | 11 | 7 | 0 | **mp_m320_mw3** | 弹匣 1 发；兼作下挂（7 把步枪引用）；无配件系统 | 同时被 7 把步枪当**下挂**（`attachments` 里写 `m320`）；`gunModel=viewmodel_m320_gl` 是自己的模型 |
| `rpg_mp` | RPG-7 | rocketlauncher/projectile | `viewmodel_rpg7` ✓ | `weapon_rpg7` ✓ | 11 | 8 | 0 | **mp_rpg_mw3** | 弹匣 1 发 | 无制导；火箭弹是独立模型 `viewmodel_rpg7_rocket`；**MW3 动画 24 fps**；开镜写在 `tag_torso` 上 |
| `stinger_mp` | Stinger | rocketlauncher/projectile | `viewmodel_stinger` ✓ | `weapon_stinger` ✓ | 13 | 0 | 0 | - | 弹匣 1 发；强制锁定；制导=`Sidewinder`；只能锁空中目标（不在文件里） | 强制锁定（`Sidewinder`）；开火音频在 `localized_common_mp.ff`（与 Javelin 共用） |

### 盾牌（Riot Shield）— 1 把

| 资产名 | 显示名 | class/type | viewmodel | worldmodel | 动画 | 声音 | 配件 | 首批快照 | 机制 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|
| `iw5_riotshield_mp` | Riot Shield | rifle/riotshield | `viewmodel_riot_shield_mp` ✓ | `weapon_riot_shield_mp` ✓ | 9 | 5 | 0 | - | 盾牌 | 没有开火/换弹动画（idle/fire/reload 全指向 `viewmodel_riotshield_idle`）；没有开火声，只有冲击声；`hudIcon` 是 `hudstopwatch`（MW3 数据原样） |

### 装备/投掷物（Lethal / Tactical）— 13 件

这些**不占武器槽**，是配装里的致命 / 战术槽。

> `offhandClass` 是引擎的**投掷类别**，不一定等于武器本体：`concussion_grenade_mp` 复用 `Smoke Grenade`、
> `emp_grenade_mp` / `trophy_mp` / `scrambler_mp` / `portable_radar_mp` 复用 `Flash Grenade` —— 这是 MW3 数据的原样。

| 资产名 | 显示名 | 槽位 | class / type | offhandClass | 备注 |
|---|---|---|---|---|---|
| `bouncingbetty_mp` | Bouncing Betty | 致命装备 | grenade / grenade | Other | 弹跳地雷 |
| `c4_mp` | C4 | 致命装备 | grenade / grenade | Other | 遥控引爆（`detonateAnim` / `detonateSound`） |
| `claymore_mp` | Claymore | 致命装备 | grenade / grenade | Other | 定向地雷 |
| `concussion_grenade_mp` | Concussion Grenade | 战术装备 | grenade / grenade | Smoke Grenade | - |
| `emp_grenade_mp` | EMP Grenade | 战术装备 | grenade / grenade | Flash Grenade | - |
| `flash_grenade_mp` | Flash Grenade | 战术装备 | grenade / grenade | Flash Grenade | - |
| `frag_grenade_mp` | Frag Grenade | 致命装备 | grenade / grenade | Frag Grenade | `fuseTime=3.5`、内爆 130；另有短引信版 `frag_grenade_short_mp`（fuse 2.5、M67 模型、150）见排除表 |
| `portable_radar_mp` | Portable Radar | 战术装备 | grenade / grenade | Flash Grenade | `displayName=WEAPON_PORTABLE_RADAR_ITEM` |
| `scrambler_mp` | Scrambler | 战术装备 | grenade / grenade | Flash Grenade | `displayName=WEAPON_SCRAMBLER_ITEM` |
| `semtex_mp` | Semtex | 致命装备 | grenade / grenade | Other | 粘性手雷 |
| `smoke_grenade_mp` | Smoke Grenade | 战术装备 | grenade / grenade | Smoke Grenade | - |
| `throwingknife_mp` | Throwing Knife | 致命装备 | throwingknife / grenade | Throwing Knife | `weaponClass=throwingknife`；专属准星 `reticle_center_throwingknife` |
| `trophy_mp` | Trophy System | 战术装备 | grenade / grenade | Flash Grenade | `displayName=WEAPON_TROPHY`；拦截敌方投掷物 |

### 精确射手步枪（DMR）— 0 把（MW3 没有这个分类）

BO2 的 CAC 也没有独立 DMR 栏，MW3 同样没有：
- **MK14** —— `weaponClass=rifle` / `playerAnimType=autorifle`，MW3 放在**突击步枪**栏（半自动、`damage=75`、20 发、`adsZoomFov=50`）。已计入 AR 表。
- **MK12 SPR** —— `weaponClass=rifle` / `playerAnimType=sniper`、`adsZoomFov=15`，属于 CUT 资产（见 §3）。

---

## 3. 待确认（资产齐全，但判定「很可能不可选」，2 把）

### `iw5_mk12spr_mp`（MK12 SPR）
- 归类：狙击枪　字段：`rifle/bullet/primary`，`playerAnimType=sniper`
- 资产：viewmodel `viewmodel_m4_iw5`（借用 M4）、worldmodel `weapon_m4_spr`、`hudIcon=hud_icon_dragunov`（借用 Dragunov）、动画 13 个、声音 wav 6 个、配件 5 类
- 结论：**未接进配装（CUT）**

### `at4_mp`（AT4）
- 归类：发射器　字段：`rocketlauncher/projectile/primary`，`playerAnimType=rocketlauncher`
- 资产：viewmodel `viewmodel_at4`、worldmodel `weapon_at4`、动画 14 个、`weapon_at4_stow`，不在 MW3 多人发射器 6 把之内，开火音复用 RPG-7
- 判定：**非配装**（仅 Spec Ops / 遗留资产）

---

## 4. 不可选 / 排除附表（91 个定义）

156 个 weapondef 全部逐条核对过，91 个不进配装。完整逐条见由脚本生成的 `mw3_mp_weapons.csv` 中 `状态=不可选` 的 91 行。

### Juggernaut / 生存模式变体（4 个）
| 资产名 | class / type / inv | 这一条自己的差异 |
|---|---|---|
| `iw5_m60jugg_mp` | mg/bullet/primary | `killIcon=death_juggernaut`；迷彩模型指向 `viewmodel_steyr_*`（MW2 遗留，只有 8 套）；`hudIconRatio=2:1` |
| `iw5_mp412jugg_mp` | pistol/bullet/primary | `hudIcon`/`pickupIcon=hud_icon_colt_anaconda`；没有 L/R 双持动画组；`reloadAddTime=1.429`（玩家版 3.2） |
| `iw5_riotshieldjugg_mp` | rifle/riotshield/primary | 只差 `killIcon=death_juggernaut` 和 `flipKillIcon=1`，其余逐字段相同 |
| `iw5_usp45jugg_mp` | pistol/bullet/primary | 空仓态用 `viewmodel_akimbo_USP_empty_*`；冲刺时间 0.3/0.699/0.3（玩家版 0.25/0.55/0.33） |

### 重复定义（2 个）
| 资产名 | class / type / inv | 这一条自己的差异 |
|---|---|---|
| `riotshield_mp` | rifle/riotshield/primary | 与 `iw5_riotshield_mp` **逐字段完全相同**（0 处不同） |
| `xm25_mp` | rocketlauncher/projectile/primary | 与 `iw5_xm25_mp` 同 `displayName` 的第二份定义（21 字段不同，数值更占位：备弹 16/32、`rechamberTime=0.349`） |

### 纯配件（下挂）武器（1 个）
| 资产名 | class / type / inv | 这一条自己的差异 |
|---|---|---|
| `gl_mp` | grenade/projectile/altmode | `inventoryType=altmode`、`gunModel=viewmodel_m16`（没有自己的第一人称模型），只能挂在步枪上当 M203 |

### AI / 载具 / 炮塔专用（17 个）
`apache_minigun_mp`、`cobra_20mm_mp`、`harrier_20mm_mp`、`harrier_ffar_mp`、`littlebird_20mm_mp`、`littlebird_guard_minigun_mp`、`manned_gl_turret_mp`、`manned_minigun_turret_mp`、`osprey_minigun_mp`、`osprey_player_minigun_mp`、`pavelow_minigun_mp`、`remote_turret_mp`、`remote_uav_weapon_mp`、`sam_mp`、`sentry_minigun_mp`、`ugv_gl_turret_mp`、`ugv_turret_mp`。

### 连杀奖励道具（25 个）
`killstreak_ac130_mp`、`killstreak_counter_uav_mp`、`killstreak_double_uav_mp`、`killstreak_emp_mp`、`killstreak_helicopter_flares_mp`、`killstreak_helicopter_minigun_mp`、`killstreak_helicopter_mp`、`killstreak_ims_mp`、`killstreak_precision_airstrike_mp`、`killstreak_predator_missile_mp`、`killstreak_remote_mortar_mp`、`killstreak_remote_tank_laptop_mp`、`killstreak_remote_tank_mp`、`killstreak_remote_tank_remote_mp`、`killstreak_remote_turret_laptop_mp`、`killstreak_remote_turret_mp`、`killstreak_remote_turret_remote_mp`、`killstreak_remote_uav_mp`、`killstreak_sentry_mp`、`killstreak_stealth_airstrike_mp`、`killstreak_triple_uav_mp`、`killstreak_uav_mp`、`uav_strike_marker_mp`、`uav_strike_missile_mp`、`uav_strike_projectile_mp`。

### 连杀 / 遥控 / 载具弹体（14 个）
`aamissile_projectile_mp`、`ac130_105mm_mp`、`ac130_25mm_mp`、`ac130_40mm_mp`、`harrier_missile_mp`、`heli_remote_mp`、`ims_projectile_mp`、`mortar_remote_mp`、`mortar_remote_zoom_mp`、`remote_mortar_missile_mp`、`remote_tank_projectile_mp`、`remotemissile_projectile_mp`、`sam_projectile_mp`、`uav_remote_mp`。

### 空投 / 标记 / 生存模式道具（12 个）
`airdrop_escort_marker_mp`、`airdrop_juggernaut_def_mp`、`airdrop_juggernaut_mp`、`airdrop_marker_mp`、`airdrop_mega_marker_mp`、`airdrop_sentry_marker_mp`、`airdrop_tank_marker_mp`、`airdrop_trap_explosive_mp`、`airdrop_trap_marker_mp`、`deployable_vest_marker_mp`、`scavenger_bag_mp`、`strike_marker_mp`。

### 投掷物 / 装备的其它变体（5 个）
`c4death_mp`、`flare_mp`、`frag_grenade_short_mp`、`lightstick_mp`、`throwingknife_rhand_mp`。

### 引擎占位 / 地图道具（11 个）
`artillery_mp`、`barrel_mp`、`bomb_site_mp`、`briefcase_bomb_defuse_mp`、`briefcase_bomb_mp`、`defaultweapon_mp`、`destructible_car`、`destructible_toy`、`none`、`nuke_mp`、`stealth_bomb_mp`。

---

## 5. 漏斗与自洽检查

| 步骤 | 数量 | 说明 |
|---|---|---|
| `weapons\` 文件数 | 156 | 每个 772 字段 / 1544 token |
| 能在 `zone_source` 的 `weapon,` 行里找到 | 156 | 逐个比对，应为 156/156 |
| − Juggernaut / 生存模式变体 | 4 | 剩 152 |
| − 重复定义 | 2 | 剩 150 |
| − 纯配件（下挂）武器 | 1 | 剩 149 |
| − AI / 载具 / 炮塔专用 | 17 | 剩 132 |
| − 连杀奖励道具 | 25 | 剩 107 |
| − 连杀 / 遥控 / 载具弹体 | 14 | 剩 93 |
| − 空投 / 标记 / 生存模式道具 | 12 | 剩 81 |
| − 投掷物 / 装备的其它变体 | 5 | 剩 76 |
| − 引擎占位 / 地图道具 | 11 | 剩 65 |
| = 可选 + 待确认 | 65 | |
| − 待确认 | 2 | `iw5_mk12spr_mp`、`at4_mp` |
| **= 可选** | **63** | 武器槽 50 + 装备 13 |

### 5.1 图标独占性检查（`hudIcon` 现算）
共 15 例共用，三类：① 与连杀/遥控弹体、重复定义、Juggernaut 变体、引擎占位、投掷物变体共用；② 两件战术装备之间共用（`concussion_grenade_mp` 和 `emp_grenade_mp` 都是 `hud_us_stungrenade`）；③ **`iw5_mk12spr_mp` 借了 `iw5_dragunov_mp` 的图标**（判为 CUT 的关键证据之一）。

---

## 6. 已知局限

1. MW3 `common_mp.ff` 没有 statstable / CAC 配装表，菜单图标位于 frontend zone。
2. 声音数按文件名词条命中统计；精确别名映射请用 `mw3_aliases.py` 或参考 `research/launchers/SOUND.md`。
3. `anim_count` 为前缀统计，包含配件变体动画。
4. `viewmodel/worldmodel` 存在性检查只查 `xmodel\*.json` 或 `model_export\*_lod0.xmodel_export`。

---

## 7. 复现与验收

```powershell
python -I tools\MW3Port\build_weapon_list.py            # 重写 csv + md 并自动校验
python -I tools\MW3Port\build_weapon_list.py --check    # 仅校验（正常输出 MISSING: 0）
```

---

## 附：数值核对说明

- `playerDamage` 字段不是多人伤害，应使用 `damage` / `minDamage`。
- 狙击 / 半自动 / 栓动枪械的 `rpm_calc` 不可直接按 `fireTime` 算，需看 `rechamberTime`。
- `iw5_m9_mp` = PM-9；`iw5_l96a1_mp` 游戏内菜单名为 L118A；SMG weapondef `locHead` = 1.5。
