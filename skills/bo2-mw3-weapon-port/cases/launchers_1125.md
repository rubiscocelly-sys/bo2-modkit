# 案例：MW3 发射器补全 + RPG-7 动作重做 + 弹道 / 音效调查（已定稿）

三把新发射器（Javelin / Stinger / XM25）移植、RPG-7 开镜与腰射旋转修复、六把发射器弹道与音效全面审计，并合并为 `mp_mw3_launchers` 合集，实测全部通过。
研究脚本与报告目录：`tools/MW3Port/research/launchers/`，各枪参考笔记见 `tools/MW3Port/work/{javelin,stinger,xm25}/DRAFT_NOTES.md` 与 `work/javelin/OVERLAY_NOTES.md`。

## 新武器（配置在 `tools/MW3Port/smg_drafts/<gun>_build.py`，由 `smg_guns.py` 加载）

| 枪 | mod / 武器 | key | BO2 底板 | 特殊功能 |
|---|---|---|---|---|
| Javelin | `mp_javelin_mw3` / `javelinmw3_mp` | 120 | `smaw_mp` | 无锁定直射：`requireLockonToFire 0`、`guidedMissileType None` |
| Stinger | `mp_stinger_mw3` / `stingermw3_mp` | 121 | `fhj18_mp` | 保留对空锁定（FHJ-18 机制） |
| XM25 | `mp_xm25_mw3` / `xm25mw3_mp` | 122 | `usrpg_mp` 骨架 + M320 弹体 | 无空爆；4 发弹匣、栓动 `rechamber`、`Ballistic` 抛物线 |

- 匍匐全部借 BO2 SMAW / USRPG（`fhj18` 没有 stock glb / xanim；Stinger 和 SMAW 的 MW3 腰射骨架位置完全一致）。
- Javelin 在 MW3 没有开火动作（`fire = idle`），`idle` 只有 1 帧；`reload` 4.5 s 动画配 `reloadTime 3`（引擎按字段缩放，与 MW3 一致）。Javelin 腰射 `tag_torso` 在 `(13.5, −7.3, −1.4)`（扛肩），通用 pack 公式直接适用，但手指 int16 误差被杠杆放大到 0.11–0.22 英寸（`verify_pack` FAIL 属已接受例外）；Stinger `crawl_left` 0.28 同类。
- **开镜全屏界面**：Stinger 走觇孔，Blender 居中。**Javelin / XM25 开镜镜头贴进目镜（全黑）** → MW3 原版是全屏 2D 界面（Javelin `adsOverlayInterface=Javelin` 画 `hud_javelin_bg` CLU；XM25 脚本画 `hud_mp_xm25_overlay`）。BO2 侧改用狙击镜机制 `adsOverlayShader`（模板 `scope_overlay_dsr50`），材质 `scope_overlay_javelinmw3` / `scope_overlay_xm25mw3`（3840×960 DXT5，`adsOverlayWidth/Height` 设为 1920/480；详见 `tools/MW3Port/work/javelin/OVERLAY_NOTES.md`）。
- `adsZoomFov1/2/3` = MW3 `adsZoomFov`（Javelin / Stinger 25、XM25 40）。

## RPG-7 动作重做（`make_scene.py` `ads_torso`）

- 根因：MW3 RPG 的开镜写在 `tag_torso` 上**带旋转**；腰射时 torso = `ads_up` 第 0 帧 = 位置 `(−2.168, −3.287, 2.377)` + **俯仰 11.1°、偏航 5.0°**（RPG 斜扛在右肩），开镜终点俯仰 `−1.6°`。旧版只取平移（`Rt.q`），整套腰射动作少了倾斜，开镜也少了 `−1.6°`。
- 修法：改为全变换形式 `X = H·R⁻¹`（腰射 `tag_ads`）、`tt(f) = MW3(f)·H⁻¹·R`，scene 里世界 torso 逐帧等于 MW3（`ads_up` 第 0 / 7 / 15 帧位置和四元数完全一致）。无旋转时退化为旧公式，其他枪不受影响；`ads_torso_rot=False` 可退回旧行为。

## 弹道逆向结论

- **MW3**：`FireWeapon` 按 `weaponClass` 分流。`rocketlauncher` → `G_FireRocket`：`trType` 线性**无重力**，`projectileSpeedUp` **读出后丢弃**（死字段），火箭严格沿准星；`grenade` → 加 `projectileSpeedUp` 到 Z、`TR_GRAVITY`（800）、置 `0x20000` 不失稳。
- **RPG-7 「飞一段往下掉 / 乱飘」不是重力**：`Missile_Destabilize` 在飞出 `destabilizeDistance / projectileSpeed`（500/1600 = 312 ms）后，每 `destabilizationRateTime`（0.4 s）在 `±destabilizationCurvatureMax`（7°/s）内随机重设俯仰 / 偏航角速率。MW3 只对 `guidedMissileType None` 的火箭启用；SMAW（Sidewinder）不飘。
- **BO2**：`G_FireRocket` 把 `projectileSpeedUp` **直接加到 Z 速度** → SMAW 500/2500 抬 11.3°、RPG 500/1600 抬 17.4°。BO2 的 Sidewinder 不锁定时也会失稳（`destabilizationRateTime > 0` 且 `destabilizeDistance > 0`），设 `destabilizationRateTime 0` 才笔直。武器文本没有 `gravityScale`。
- **M320 与 XM25 抛物线**：BO2 所有 `weaponType projectile` 都走 `G_FireRocket`，只有 `guidedMissileType` 3/7/**4 Ballistic** 开重力。改成 `weaponClass grenade` 会导致实机榴弹看不见、无拖尾 → 必须保持 `rocketlauncher` + `guidedMissileType Ballistic` + `destabilizationRateTime 0`（同 BO2 弩）。
- **最终写入值**：
  - 全部火箭类 `projectileSpeedUp 0`；
  - SMAW / Stinger / Javelin：`destabilizationRateTime 0`（直飞不飘）；Javelin `projectileSpeed 600`（MW3 原值）；
  - RPG-7：`destabilizeDistance 500 / CurvatureMax 7 / RateTime 0.4`；
  - M320：`rocketlauncher` + `Ballistic` + `destabilizationRateTime 0`；
  - XM25：`rocketlauncher` + `Ballistic` + `destabilizationRateTime 0` + `projectileSpeedUp 10` + 弹速 2500 + 备弹 `4/6/6`（出生 4+2、补满 4+6，与 MW3 原版一致：两边引擎均为 `startAmmo` = 出生总数、`maxAmmo` = 备弹上限）。

## 音效调查与补全

- **为什么部分发射器原声在 `common.ff` 找不到**：Javelin / Stinger / AT4 的开火别名与 wav 只存在于 `<MW3_GAME>/zone/<lang>/localized_common_mp.ff`（签名格式 `IWff0100`：`0x4015` 头，之后每 `0x200000` 字节夹 `0x2000` 字节哈希块，再整体 zlib；见 `tools/MW3Port/research/launchers/mw3_sound_audit.py::load_ff`）。Stinger 开火与 Javelin 共用 `weapons/javelin/weap_javelin_fire_v1.wav`；AT4 开火用 RPG 的 `weap_rpg_slmn_2.wav`。`exp_stinger_armor_destroy` 是 streamed，位于 `main/iw_12.iwd`。
- 另有指向静音 `null.wav` 的占位别名（`weap_javelin_reload_plr` 等）和全 zone 无定义的孤儿别名（`weap_stinger_drop_plr` —— SMAW 收枪 note 用它，原版就静音）。缺 wav 时 Linker 不会报错但游戏内静默。
- **全套 MW3 音效接入**（`tools/MW3Port/sounds.py` 的 `_LAUNCHER_SND` + `_apply_launcher_sounds()`）：
  - 六把发射器的拔 / 收 / 首次拔枪、拾取、飞行循环（`projectileSound`）、点火（`projIgnitionSound`）、Javelin / Stinger 爆炸和远处开火 Secondary 全部替换为 `wpn_<gun>mw3_*`。
  - **Stinger 特殊坑**：`fhj18` 底板残留 `lastShotSound = wpn_strela_fire_*`，单发弹匣每发都是最后一发 → 必须清空。
  - MW3 字段为空 / `null.wav` → BO2 字段留空；保留 BO2：开镜衣料声（MW3 无此字段）、M320 / XM25 `projExplosionSound wpn_grenade_explode`（MW3 走撞击表）、SMAW / RPG / M320 / XM25 远处开火 Secondary（MW3 无 `_dist`）。
  - 新增模板行（来自 BO2 `mpl_common`）：`wpn_rpg_loop`、`wpn_rpg_raise_plr`、`wpn_rpg_raise_npc`、`wpn_grenade_explode`。

## 其他修复与合集构建

- **Stinger 镜片反光过强**：原套 `usrpg_alpha` 模板（`Reflection_Amount` / `Specular_Amount` 2.5）导致镜片几乎不透明 → 改为 MW3 狙击镜片参数 `0.2 / 1.0`（`build_mod` 的 `extra_materials` 支持 `constants` 覆盖）。
- **合集安装保护**：`collections.json` 中的子 mod 由 `build_mod --install` 安装到 `tools/WeaponForge/weapon_mods/`，旧逻辑对 `<Plutonium>/storage/t6/mods/<mod>` 执行 `rmtree` 会误删玩家数据（`mpStats` / `mpClassSets` / `games_mp.log`）；已改为仅移走 `mod.*` / `.sabl`，保留文件夹。
- **实测验收**：合集 `mp_mw3_launchers`（6 个 weapon、`mpl_merged.all.sabl` 49 个 alias、`mod.ff` 约 883 KB）中六把发射器的弹道、覆盖层、镜片反光与全套 MW3 音效均已实测通过。
