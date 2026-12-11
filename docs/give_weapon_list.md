# give_weapon 编号表（MW3 移植 49 把）

控制台（房主，不用开 `sv_cheats`）：`set give_weapon 12`；双持加 `d`：`set give_weapon 38d`（只限 34–43）；`set give_weapon next` / `prev` 按顺序换下一把 / 上一把。
**默认带消音器**（2026-12-02 起）：武器支持消音器就发 `<枪>+silencer`，不支持的发裸枪并提示 `(no silencer slot)`；编号后加 `n` 发裸枪（`12n`、`38dn`）；`set give_weapon_sil 0` 恢复默认发裸枪。
替换你手里的枪并补满弹药。脚本：[`scripts/mp/give_weapon.gsc`](../scripts/mp/give_weapon.gsc)（部署到 `%LOCALAPPDATA%\Plutonium\storage\t6\raw\scripts\mp\` 或 `<BO2_GAME>\storage\t6\scripts\mp\`）。需要加载含对应武器的自定义 mod（由 [`tools/MW3Port/`](../tools/MW3Port/README.md) 构建，如 `mp_mw3_weapons_lite`）。

| # | 武器 | 资源名 | 类别 |
|---|---|---|---|
| 1 | ACR 6.8 | `mw3_acr_mp` | 突击步枪 |
| 2 | M4A1 | `mw3_m4_mp` | 突击步枪 |
| 3 | AK-47 | `mw3_ak47_mp` | 突击步枪 |
| 4 | G36C | `mw3_g36c_mp` | 突击步枪 |
| 5 | CM901 | `mw3_cm901_mp` | 突击步枪 |
| 6 | FAD | `mw3_fad_mp` | 突击步枪 |
| 7 | M16A4 | `mw3_m16_mp` | 突击步枪 |
| 8 | SCAR-L | `mw3_scar_mp` | 突击步枪 |
| 9 | Type 95 | `mw3_type95_mp` | 突击步枪 |
| 10 | MK14 | `mw3_mk14_mp` | 突击步枪 |
| 11 | MP7 | `mp7mw3_mp` | 冲锋枪 |
| 12 | MP5 | `mp5mw3_mp` | 冲锋枪 |
| 13 | UMP45 | `ump45mw3_mp` | 冲锋枪 |
| 14 | PM-9 | `pm9mw3_mp` | 冲锋枪 |
| 15 | P90 | `p90mw3_mp` | 冲锋枪 |
| 16 | PP90M1 | `pp90m1mw3_mp` | 冲锋枪 |
| 17 | M60E4 | `mw3_m60_mp` | 轻机枪 |
| 18 | MG36 | `mw3_mg36_mp` | 轻机枪 |
| 19 | MK46 | `mw3_mk46_mp` | 轻机枪 |
| 20 | PKP Pecheneg | `mw3_pecheneg_mp` | 轻机枪 |
| 21 | L86 LSW | `mw3_sa80_mp` | 轻机枪 |
| 22 | AS50 | `mw3_as50_mp` | 狙击枪 |
| 23 | Barrett .50cal | `mw3_barrett_mp` | 狙击枪 |
| 24 | Dragunov | `mw3_dragunov_mp` | 狙击枪 |
| 25 | L118A | `mw3_l96a1_mp` | 狙击枪 |
| 26 | MSR | `mw3_msr_mp` | 狙击枪 |
| 27 | RSASS | `mw3_rsass_mp` | 狙击枪 |
| 28 | Model 1887 | `mw3_1887_mp` | 霰弹枪 |
| 29 | AA-12 | `mw3_aa12_mp` | 霰弹枪 |
| 30 | KSG 12 | `mw3_ksg_mp` | 霰弹枪 |
| 31 | SPAS-12 | `mw3_spas12_mp` | 霰弹枪 |
| 32 | Striker | `mw3_striker_mp` | 霰弹枪 |
| 33 | USAS 12 | `mw3_usas12_mp` | 霰弹枪 |
| 34 | FMG9 | `mw3_fmg9_mp` | 自动手枪（可双持） |
| 35 | G18 | `mw3_g18_mp` | 自动手枪（可双持） |
| 36 | MP9 | `mw3_mp9_mp` | 自动手枪（可双持） |
| 37 | Skorpion | `mw3_skorpion_mp` | 自动手枪（可双持） |
| 38 | .44 Magnum | `mw3_44magnum_mp` | 手枪（可双持） |
| 39 | Desert Eagle | `mw3_deserteagle_mp` | 手枪（可双持） |
| 40 | Five Seven | `mw3_fnfiveseven_mp` | 手枪（可双持） |
| 41 | MP412 | `mw3_mp412_mp` | 手枪（可双持） |
| 42 | P99 | `mw3_p99_mp` | 手枪（可双持） |
| 43 | USP .45 | `mw3_usp45_mp` | 手枪（可双持） |
| 44 | SMAW | `smawmw3_mp` | 发射器 |
| 45 | RPG-7 | `rpgmw3_mp` | 发射器 |
| 46 | M320 GLM | `m320mw3_mp` | 发射器 |
| 47 | Javelin | `javelinmw3_mp` | 发射器 |
| 48 | Stinger | `stingermw3_mp` | 发射器 |
| 49 | XM25 | `xm25mw3_mp` | 发射器 |
