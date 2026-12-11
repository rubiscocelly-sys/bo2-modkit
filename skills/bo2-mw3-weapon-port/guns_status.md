# MW3Port 已移植武器状态表与跨枪公共事项

工具目录：`tools/MW3Port/`；武器总表见 `tools/MW3Port/MW3_MP_WEAPONS.md`（156 个 weapondef：武器槽 50 把 + 装备 13 + 待确认 2 + 排除 91；`python -I tools/MW3Port/build_weapon_list.py --check` 校验）。

## 已移植武器状态表

步枪武器资产名已统一为 `mw3_<名>_mp`；表里「武器」列写当前名，括号内是旧名。**单枪 mod 文件夹名未变**（与 WeaponForge `merge_mods` 兼容），`statstable` key 不变（保留配装存档）。

| mod 文件夹 | 武器 | key | 类别 / 参照枪 | 状态 | 案例 |
|---|---|---|---|---|---|
| `mp_acr_mw3` | `mw3_acr_mp`（`acr_mp`） | 33 | AR / hk416 | 已定稿（实测：动作、数值、配件、第三人称、声音）；改名和 `sf` 修复后重装，待复测 | `cases/acr.md` |
| `mp_mp7_mw3` | `mp7mw3_mp` | 20 | SMG / mp7 | 已定稿（实测通过） | `cases/mp7.md` |
| `mp_mp5_mw3` | `mp5mw3_mp` | 21 | SMG / mp7 | 已定稿（接入精细分区迷彩 `camo_mp5mw3` 原版全迷彩 + 白金 9 槽、`adsViewKickMinMagnitude=0`；白金视觉效果在 `mp_mw3_smgs` 验证通过，归零后坐已对照验证、合集版待复测） | `cases/mp5_ump45.md` |
| `mp_ump45_mw3` | `ump45mw3_mp` | 22 | SMG / mp7 | 已定稿（实测通过） | `cases/mp5_ump45.md` |
| `mp_pm9_mw3` | `pm9mw3_mp` | 1 | SMG / mp7 | 已定稿 | `cases/pm9_p90_pp90m1.md` |
| `mp_p90_mw3` | `p90mw3_mp` | 12 | SMG / mp7 | 已定稿 | `cases/pm9_p90_pp90m1.md` |
| `mp_pp90m1_mw3` | `pp90m1mw3_mp` | 85 | SMG / mp7 | 已定稿（85 号槽依赖 Lua 覆盖；机瞄 `-0.02` 收尾） | `cases/pm9_p90_pp90m1.md` |
| `mp_m320_mw3` | `m320mw3_mp` | 56 | 发射器 / usrpg+gl | **已定稿**（实测：`rocketlauncher` + `Ballistic` 抛物线、榴弹可见有拖尾、MW3 全套音效） | `cases/m320.md`、`cases/launchers_1125.md` |
| `mp_smaw_mw3` | `smawmw3_mp` | 60 | 发射器 / smaw | **已定稿**（实测：直飞不抬头、MW3 音效） | `cases/smaw_rpg.md`、`cases/launchers_1125.md` |
| `mp_rpg_mw3` | `rpgmw3_mp` | 62 | 发射器 / usrpg | **已定稿**（实测：动作重做 torso 旋转、MW3 失稳弹道、MW3 音效） | `cases/smaw_rpg.md`、`cases/launchers_1125.md` |
| `mp_javelin_mw3` | `javelinmw3_mp` | 120 | 发射器 / smaw（无锁定直射） | **已定稿**（实测：无锁定直射，600 u/s，CLU 开镜覆盖层） | `cases/launchers_1125.md` |
| `mp_stinger_mw3` | `stingermw3_mp` | 121 | 发射器 / fhj18（对空锁定） | **已定稿**（实测：对空锁定，镜片反光已降） | `cases/launchers_1125.md` |
| `mp_xm25_mw3` | `xm25mw3_mp` | 122 | 发射器 / usrpg+m320（无空爆） | **已定稿**（实测：无空爆，`Ballistic` 抛物线 2500，4+2 备弹，开镜覆盖层） | `cases/launchers_1125.md` |
| `mp_mw3_launchers`（合集） | 6 把发射器（M320 / SMAW / RPG-7 / Javelin / Stinger / XM25）的合并 mod | 56, 60, 62, 120–122 | 发射器合集 | **已定稿**（实测：6 weapon、`mpl_merged.all.sabl` 49 alias） | `cases/launchers_1125.md` |
| `mp_m4_mw3` | `mw3_m4_mp` | 23 | AR / hk416 | 已定稿（实测确认） | `cases/m4.md` |
| `mp_ak47_mw3` | `mw3_ak47_mp` | 34 | AR / hk416，`sf` 参照 an94 | 已定稿（实测确认） | `cases/ak47.md` |
| `mp_g36c_mw3` | `mw3_g36c_mp` | 35 | AR / hk416 | 已定稿（实测确认） | `cases/g36c_cm901.md` |
| `mp_cm901_mw3` | `mw3_cm901_mp` | 40 | AR / hk416 | 已定稿（实测确认；CM901 导轨基座保留为原枪体特征） | `cases/g36c_cm901.md` |
| `mp_fad_mw3` | `mw3_fad_mp` | 41 | AR / hk416 | 已定稿（实测确认） | `cases/fad_m16.md` |
| `mp_m16_mw3` | `mw3_m16_mp` | 46 | AR（三连发）/ hk416 | 已定稿（实测确认） | `cases/fad_m16.md` |
| `mp_scar_mw3` | `mw3_scar_mp` | 51 | AR / hk416 | 已定稿（实测确认） | `cases/scar_type95_mk14.md` |
| `mp_type95_mw3` | `mw3_type95_mp` | 52 | AR（三连发 bullpup） | 已定稿（实测确认）；`sf` 配件补做已构建、未复测 | `cases/scar_type95_mk14.md` |
| `mp_mk14_mw3` | `mw3_mk14_mp` | 69 | AR（单发，右侧保险） | 已定稿（实测确认）；`sf` 配件补做已构建、未复测 | `cases/scar_type95_mk14.md` |
| `mp_mw3_rifles`（合集） | 10 把步枪（ACR / M4A1 / AK-47 / G36C / CM901 / FAD / M16A4 / SCAR / Type 95 / MK14）的合并 mod | 33/23/34/35/40/41/46/51/52/69 | 步枪合集 | 已重建（`adsViewKickMinMagnitude=0` + 单库 `mpl_merged.all.sabl`）；待复测 | 见下 |
| `mp_mw3_smgs`（合集） | 6 把冲锋枪（MP7 / MP5 / UMP45 / PM-9 / P90 / PP90M1）的合并 mod | 20/21/22/1/12/85 | 冲锋枪合集 | 已重建（含 MP5 精细白金/原版迷彩、`adsViewKickMinMagnitude=0` + `mpl_merged.all.sabl`）；待复测 | `tools/WeaponForge/collections.json` |
| `mp_m60_mw3`（合集子项） | `mw3_m60_mp` | 79 | LMG / lsat，爬行参照 hk416 | 已定稿（`adsViewKickMinMagnitude=0`，并入 `mp_mw3_lmgs`） | |
| `mp_mg36_mw3`（合集子项） | `mw3_mg36_mp` | 80 | LMG / lsat，爬行参照 hk416 | 已定稿（`adsViewKickMinMagnitude=0`，并入 `mp_mw3_lmgs`） | |
| `mp_mk46_mw3`（合集子项） | `mw3_mk46_mp` | 83 | LMG / lsat，爬行参照 hk416 | 已定稿（还原 MW3 装镜保留机械准星、`adsViewKickMinMagnitude=0`；并入 `mp_mw3_lmgs`） | |
| `mp_pecheneg_mw3`（合集子项） | `mw3_pecheneg_mp` | 86 | LMG / lsat，爬行参照 hk416 | 已定稿（`adsViewKickMinMagnitude=0`，并入 `mp_mw3_lmgs`） | |
| `mp_sa80_mw3`（合集子项） | `mw3_sa80_mp` | 87 | LMG / lsat，爬行参照 hk416 | 已定稿（`adsViewKickMinMagnitude=0`，并入 `mp_mw3_lmgs`） | |
| `mp_mw3_lmgs`（合集） | 5 把轻机枪（M60E4 / MG36 / MK46 / PKP Pecheneg / L86 LSW）的合并 mod | 79/80/83/86/87 | 轻机枪合集 | 已重建（MK46 恢复机瞄、全部 `adsViewKickMinMagnitude=0`、`mpl_merged.all.sabl`） | `tools/WeaponForge/collections.json` |
| `mp_as50_mw3` | `mw3_as50_mp` | 88 | 狙击 / svu | 已完成（98 伤害、25 FOV、支持 `reflex` 红点、重狙手臂倍率 1） | |
| `mp_barrett_mw3` | `mw3_barrett_mp` | 89 | 狙击 / svu | 已完成（98 伤害、15 FOV、重狙手臂倍率 1） | |
| `mp_dragunov_mw3` | `mw3_dragunov_mp` | 90 | 狙击 / svu | 已完成（70 伤害、15 FOV） | |
| `mp_l96a1_mw3` | `mw3_l96a1_mp` | 91 | 狙击 / ballista（L118A） | 已完成（98 伤害、15 FOV、`is` 换 `reflex`、重狙手臂倍率 1） | |
| `mp_msr_mw3` | `mw3_msr_mp` | 92 | 狙击 / ballista | 已完成（98 伤害、15 FOV、`is` 换 `reflex`、重狙手臂倍率 1） | |
| `mp_rsass_mw3` | `mw3_rsass_mp` | 93 | 狙击 / svu | 已完成（70 伤害、15 FOV、支持 `grip`） | |
| `mp_mw3_snipers`（合集） | 6 把狙击枪（AS50 / Barrett .50cal / Dragunov / L118A / MSR / RSASS）的合并 mod | 88/89/90/91/92/93 | 狙击合集 | 已重建（含 AS50 `reflex`、`grip`、`loc*` 同步、`mpl_merged.all.sabl`） | `tools/WeaponForge/collections.json` |
| `mp_1887_mw3` | `mw3_1887_mp` | 94 | 霰弹 / 870mcs | 实测通过基础动作与衔接（48 fps 开火 + `rechamberTime=1.0`）；`steadyaim` 镭射 `tag_pump` 问题已修（待复测） | |
| `mp_aa12_mw3` | `mw3_aa12_mp` | 95 | 霰弹 / saiga12 | 实测全自动（原版 24 fps 动作、`Full Auto`）；空仓奔跑改用 MW3 冲刺（已实测定稿，见规则 28） | |
| `mp_ksg_mw3` | `mw3_ksg_mp` | 96 | 霰弹 / 870mcs | 实测泵动正常；`steadyaim` 镭射 `tag_pump` 已修；已改用 MW3 `grip_*` 动作（模型自带握把，左手握握把），待复测 | |
| `mp_spas12_mw3` | `mw3_spas12_mp` | 97 | 霰弹 / 870mcs | 实测泵动与衔接正常（36 fps 开火 + `0.34/0.65`）；`steadyaim` 镭射 `tag_pump` 已修（待复测） | |
| `mp_striker_mw3` | `mw3_striker_mp` | 98 | 霰弹 / 870mcs | 实测半自动正常（`bolt=0`、`rechamberTime=0`）；镭射 `tag_pump` 已修（待复测） | |
| `mp_usas12_mw3` | `mw3_usas12_mp` | 99 | 霰弹 / saiga12 | 实测全自动与瞄具贴合正常（`Full Auto`、`optic_shift` Z `-0.22`）；空仓奔跑改用 MW3 冲刺（已实测定稿，见规则 28） | |
| `mp_mw3_shotguns`（合集） | 6 把霰弹枪（Model 1887 / AA-12 / KSG 12 / SPAS-12 / Striker / USAS 12）的合并 mod | 94/95/96/97/98/99 | 霰弹合集 | 已构建并实测（`sort 5..10`、`mpl_merged.all.sabl` 61 alias） | `tools/WeaponForge/collections.json` |
| `mp_fmg9_mw3` | `mw3_fmg9_mp`（含 `_dw`/`_lh`） | 100（dw 104） | 手枪 / kard | 已定稿（MW3 原速奔跑、MW3 双持数值、无外观镭射、`tag_mag` 换弹、`tag_sights` 红点隐藏） | |
| `mp_g18_mw3` | `mw3_g18_mp`（含 `_dw`/`_lh`） | 101（dw 105） | 手枪 / kard | 已定稿（同上 + `tag_rail` 无镜隐藏） | |
| `mp_mp9_mw3` | `mw3_mp9_mp`（含 `_dw`/`_lh`） | 102（dw 106） | 手枪 / kard | 已定稿（同上 + `LimitCount=12` 修复双持枪声截断） | |
| `mp_skorpion_mw3` | `mw3_skorpion_mp`（含 `_dw`/`_lh`） | 103（dw 107） | 手枪 / kard | 已定稿（同上 + `tag_rail` 无镜隐藏） | |
| `mp_mw3_mpistols`（合集） | 4 把自动手枪（FMG9 / G18 / MP9 / Skorpion，含双持）的合并 mod | 100–103（dw 104–107） | 自动手枪合集 | 已构建并实测通过（手枪分类 `secondary`、`sort 6..9`、`mpl_merged.all.sabl` 45 alias） | `tools/WeaponForge/collections.json` |
| `mp_44magnum_mw3` | `mw3_44magnum_mp`（含 `_dw`/`_lh`） | 108（dw 114） | 手枪 / kard | 已定稿（左轮无抛壳、MW3 双持数值、无外观镭射、MW3 战术刀 + 23f 平滑回归、RMR `optic_shift` Z `0.00`） | |
| `mp_deserteagle_mw3` | `mw3_deserteagle_mp`（含 `_dw`/`_lh`） | 109（dw 115） | 手枪 / kard | 已定稿（MW3 双持数值、无外观镭射、MW3 战术刀、RMR 挂 `j_bolt` + `Y=-0.1234` 居中） | |
| `mp_fnfiveseven_mw3` | `mw3_fnfiveseven_mp`（含 `_dw`/`_lh`） | 110（dw 116） | 手枪 / kard | 已定稿（MW3 双持数值、无外观镭射、MW3 战术刀、RMR 挂 `j_bolt`、`mag=None` 弹匣内置 + `idle looped`） | |
| `mp_mp412_mw3` | `mw3_mp412_mp`（含 `_dw`/`_lh`） | 111（dw 117） | 手枪 / kard | 已定稿（左轮无抛壳、双材质 9mm 弹药、MW3 双持数值、无外观镭射、MW3 战术刀含 `tag_knife` 锁手修复、RMR 挂折管骨 `j_reload`） | |
| `mp_p99_mw3` | `mw3_p99_mp`（含 `_dw`/`_lh`） | 112（dw 118） | 手枪 / kard | 已定稿（`tag_clip2` 双弹匣换弹、MW3 双持数值、无外观镭射、MW3 战术刀、RMR 挂 `j_bolt` 前移至抛壳窗前 + `Pitch=+1.4129°` 旋转补偿） | |
| `mp_usp45_mw3` | `mw3_usp45_mp`（含 `_dw`/`_lh`） | 113（dw 119） | 手枪 / kard | 已定稿（原生 24 fps 单/双持 + 30 fps `uspmgs` 战术刀、MW3 双持数值、无外观镭射、RMR 挂 `j_bolt`） | |
| `mp_mw3_pistols`（合集） | 6 把手枪（.44 Magnum / Desert Eagle / Five-Seven / MP412 / P99 / USP .45，含双持与 MW3 战术刀）的合并 mod | 108–113（dw 114–119） | 手枪合集 | 已定稿（实测通过：手枪分类 `secondary`、`sort 10..15`、18 `weapon` / 60 `au` / 318 `xanim`、`t6_wpn_knife_mw3_view`、`mpl_merged.all.sabl` 63 alias） | `tools/WeaponForge/collections.json` |

- 未实现项：M203 下挂榴弹、鱼跃趴下（`hk416` 未设字段）、T6 fx 编译器、AT4（非 CAC 武器）。

## 合集构建（`tools/WeaponForge/collection.py` + `collections.json`）

- `python -I tools/WeaponForge/collection.py build mp_mw3_rifles --install [--only mp_acr_mw3,...]`：通过 `modpack.prepare` 将 `children` 合成独立 mod（与 WeaponForge 资产合并同链路：`statstable` 三方合并、localize 合并、soundbank 合并），安装到 `<Plutonium>/storage/t6/mods/mp_mw3_rifles`。回读核对：武器资产 3 × 枪数（主 + `sf` + `dualoptic`）、`au` 18 × 枪数、声音库合并正常、`statstable` 一枪一行。
- **单枪 mod 重建后要重新跑一次合集构建**（或点 WeaponForge 合集行的「重新构建并安装」按钮）。
- WeaponForge 模组页：合集母行（kind `wgroup`，类型「武器合集」）下挂各单枪合并行；支持批量开关，勾选后在下次「安装到游戏」时合并进 `mp_weaponforge`（`merge_mods`）。合集 mod 本身不作为合并候选。

## 命名规范 `mw3_<名>_mp`

`tools/MW3Port/rename_to_mw3.py` 一次性迁移脚本用于将步枪统一为 `mw3_<名>_mp` / `gun='mw3_<名>'`（别名武器 `sf_mw3_<名>_mp` / `dualoptic_mw3_<名>_mp`，配件 `au_mw3_<名>_*`）。**新步枪直接用 `mw3_<名>_mp` / `gun='mw3_<名>'`。** SMG / 发射器（`mp7mw3_mp`、`m320mw3_mp`…）沿用既有命名即可。

## 小图标：MW3 自己的 HUD 灰度图

MW3 武器文件的 `hudIcon` / `killIcon` / `ammoCounterIcon` → 材质 `hud_icon_<枪>` → 图片 `hud_<枪>.iwi`（128×64 DXT5，灰度带细节 + 透明背景，每把枪都有）；`weapon_<枪>` 彩色图只给配装菜单 `_big`。`tools/MW3Port/hud_icons.py` 将 hud 图保持宽高比放入 256×128 DXT5（发射器 128×32 → 256×64 居中）写回 `work/<枪>/base/{images,iwd/images}`。`python -I tools/MW3Port/install_all.py` 可批量安装单枪 mod 与合集（游戏关闭时执行）。**新枪的小图标一律取 `hud_<枪>`。**

## 持续奔跑循环默认放慢

实测 MW3 步枪 / SMG 原速冲刺循环在 BO2 里偏快，只放慢 `sprint_loop`（进入 / 退出不动）：
- 步枪：`pack_anims` 的 `slow={'sprint_loop': 1.5}`（帧率 30→20；ACR 另有 `grip_sprint_loop`）+ `sprintLoopTime` `0.579→0.869`；
- SMG：统一为 9/10 速（27 fps，`slow={'sprint_loop': 10/9}`，`sprintLoopTime` `0.643` / PM-9 `0.667`）；
- 发射器：`slow={'sprint_loop': 2}` + `sprintLoopTime` ≈ 新动画长度 × 1.06（见 `cases/smaw_rpg.md`）。

## MW3 数值交叉核对结论

对照公开资料核对突击步枪 10 / 冲锋枪 6 / 轻机枪 5 / 狙击 6 / 霰弹 6，确认本地提取的 weapondef 数据准确：
- 一致项：弹匣容量、近远伤害（`damage` / `minDamage`，如 M4A1 42-20、AK-47 49-25、ACR 45-30、FAD 30-24、MK14 75-49、Type 95 55-20、MP5 42-20、UMP45 49-17、M60 50-30）、霰弹弹丸数、射速（`rpm_calc = 60 / fireTime`）、FAD 爆头 1.7 / SCAR 1.5。
- **`playerDamage` 字段不是多人伤害**，移植只用 `damage` / `minDamage`。
- **狙击 / 半自动 / 栓动的 `rpm_calc`（常为 1200）不可用**：`fireTime` 不是实际射速，真实间隔在 `rechamberTime` 与动画长度。
- 差异备忘：① 公开攻略常写 SMG 爆头 1.8，weapondef `locHead` 实为 1.5（移植按 weapondef 1.5）；② 狙击枪伤害：Barrett / L118A / MSR / AS50 = 98、Dragunov / RSASS / MK12 SPR = 70（消音 50）；③ CM901 射速数据 667。
- 分类注意：`iw5_m9_mp` = PM-9（冲锋枪）、`iw5_l96a1_mp` = L118A；`iw5_mk12spr_mp` 借 M4 模型和 Dragunov 图标，判 CUT。

## 特效 fx / 后坐 / 迷彩通用规则

- **特效**：详见 `SKILL.md`「特效」节；MP7 `fx_pistol_shell` 是 `common_mp` 自有资产（所有手枪共用），不覆盖；MW3 枪口闪光材质 BO2 无同名且 `gfx_fxt_*` 为全局材质 → 保留 BO2 原版。`--fx-shell` 默认关闭，按需显式开启。
- **后坐力归零（MP5 / MK46 对照实测确认）**：BO2 独有字段 `adsViewKickMinMagnitude`（模板枪默认 `25~35`）会强行拉高单发视角跳动下限；`build_mod.py` 的 `STAT_CLEAR` 已将该项统一清 `0`，使启用 `stats=True` 的 MW3 移植枪恢复原作柔和连射分布。
- **精细分区迷彩（已覆盖全部 49 把）**：`build_mod.py` 支持可选 `camo_partition` 字段，按焊接壳（`_camo_shells`）拆分第一/第三人称面片为 `camo1`/`camo2`/原材质，并生成独立 `camo_<gun>` 资产（含全原版迷彩与可选白金 9 槽）。发射器 6 把 + L118A / SVD / RSASS 预览脚本见 `tools/Camo/whitegold/tools/render_launchers.py`。RPG 弹头随枪身分区：`camo_partition['rocket_a_fn']`（弹头 + 后锥 → A，探针 / 发动机 / 尾翼 → B）。发射器 `base_camo`：`usrpg` / `smaw` / `fhj18`；DMR 狙：`svu`，栓动：`dsr50`。已知：M320 第三人称全是 B 层。
- **普通迷彩解锁**：新枪普通迷彩锁定 / 发射器只剩钻石的原因与修法见 `skills/bo2-weapon-camo/SKILL.md` 坑表，工具 `tools/WeaponForge/camo_unlock.py`。
- **单枪子 Mod 仓库隔离**：`collections.json` 中各合集下的单枪子 Mod 统一存放在本地 `tools/WeaponForge/weapon_mods/`，`storage/t6/mods/` 仅保留合集 Mod（游戏内列表不再冗长）；`build_mod.py --install` 与 WeaponForge（`modpack.py` / `modpreview.py` / `WeaponForge.pyw`）均已适配该目录。
- **全武器 `loc*` 部位倍率同步**：`build_mod.py` 的 `STAT_COPY` 补全 `locHelmet`/`locNeck`/`locTorsoUpper`/`locTorsoLower`，`attachments.py` 强制将武器本体 `loc*` 同步到所有 `au_*` 配件变体。
