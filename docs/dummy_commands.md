# 无 AI 假人 —— 命令速查

假人就是**不动、不开枪、不会死**的 bot，用来看人物模型、试枪、看命中效果。
脚本：[`scripts/mp/bots_dummy.gsc`](../scripts/mp/bots_dummy.gsc)（部署到 `%LOCALAPPDATA%\Plutonium\storage\t6\raw\scripts\mp\` 或 `<BO2_GAME>\storage\t6\scripts\mp\` 后每张图自动加载，不用装 mod）。

## 怎么输入

1. 开一局私人比赛（自己当房主）。
2. 按 `~` 打开控制台，输入命令，回车。
3. 所有命令都是 `set 名字 值` 的形式，大小写无所谓。

> 建议开局前在大厅「设置人机」里把 **友军/敌军人机都设为 0**、**BOT WARFARE AUTO-FILL 设为 OFF**，场上就只有你和假人。

## 最常用

| 想做什么 | 输入 |
|---|---|
| **一键生成 5 个假人：突击步枪 / 冲锋枪 / 机枪 / 霰弹枪 / 狙击枪，并排在你面前**（`1` = 友军 `allies`，`2` = 敌军 `axis`） | `set dummy_lineup 1` 或 `2` |
| **按兵种生成假人：1 个步枪兵 + 1 个机枪兵，并排在你面前** | `set dummy_units "ar lmg"` |
| 生成 3 个假人（拿各自职业的枪） | `set dummy_add 3` |
| **在你面前生成一个拿指定枪的假人** | `set dummy_weapon mw3_acr_mp` |
| 把所有假人排到你面前、面朝你 | `set dummy_bring 1` |
| 踢掉所有假人 | `set dummy_kick 1` |

## 全部命令

| 命令 | 作用 | 默认值 |
|---|---|---|
| `set dummy_add N` | 加 N 个假人 | — |
| `set dummy_lineup 1` / `2` | 按 `dummy_lineup_weapons` 每把枪加 1 个假人，等他们出生后自动排到你面前。`1` 全部设为 `allies`，`2` 全部设为 `axis`，其他非 0 值沿用 `dummy_team`；非团队模式（如 FFA）忽略阵营参数并提示 | — |
| `set dummy_lineup_weapons "枪1 枪2 …"` | `dummy_lineup` 用哪些枪，几把枪就几个假人 | `"hk416_mp mp7_mp mk48_mp 870mcs_mp ballista_mp"` |
| `set dummy_units "ar smg lmg"` | 按兵种生成假人：每个兵种 1 个，用该兵种的默认枪，自动排到你面前（兵种见下表） | — |
| `set dummy_team 阵营` | 新假人进哪队：`autoassign`（自动）/ `allies` / `axis` | `autoassign` |
| `set dummy_bring 1` | 把假人排成一排放到你前方约 4 米、面朝你；之后假人死了也在这个位置重生 | — |
| `set dummy_stance 姿势` | 所有假人的姿势：`stand` 站 / `crouch` 蹲 / `prone` 趴 | `stand` |
| `set dummy_god 0` 或 `1` | `1` 无敌，`0` 可以打死（打死后自动重生） | `1` |
| `set dummy_weapon 枪名` | **立即在你面前生成 1 个拿这把枪的假人**（同时把这个假人排进面前的队伍）。枪名可写武器资源名（如 `hk416_mp`、`mw3_acr_mp`）、去掉 `_mp` 的简写，或部分旧版 mod 名，见下文「自定义武器」 | — |
| `set dummy_kick 1` | 踢掉所有假人 | — |
| `set dummy_list 1` | 在控制台列出所有假人（名字、阵营、是否活着、武器、兵种） | — |

命令输完会在屏幕左下角提示结果。`dummy_stance`、`dummy_god` 每 0.5 秒刷新一次，随时改随时生效；`dummy_weapon` 是即时命令——输一次生成一个假人，不会影响已有的假人。

## 兵种与默认枪

假人的**外观（兵种模型）由它手里主武器的类别决定**，和原版人机一致：

| 兵种 | `dummy_units` 里怎么写 | 默认枪 | 武器类别 |
|---|---|---|---|
| 突击步枪兵 | `ar`（或 `assault`） | `hk416_mp`（M27） | 突击步枪 |
| 冲锋枪兵 | `smg` | `mp7_mp`（MP7） | 冲锋枪 |
| 机枪兵 | `lmg` | `mk48_mp`（Mk 48） | 轻机枪 |
| 狙击兵 | `snp`（或 `sniper` / `rifle`） | `ballista_mp`（Ballista） | 狙击枪 |
| 霰弹兵 | `sho`（或 `shotgun` / `cqb`） | `870mcs_mp`（R870 MCS） | 霰弹枪 |

- 兵种名用小写；写 `set dummy_units "ar ar lmg"` 会生成 2 个步枪兵 + 1 个机枪兵。
- 兵种名写错会提示 `unknown unit` 并跳过那个，其余照常生成。
- `dummy_units` 走的是兵种默认枪；想换成同类别的其他枪，用 `dummy_lineup_weapons` 或 `dummy_weapon`。
- 用 `dummy_lineup_weapons` / `dummy_weapon` 指定别的枪时，**外观也会跟着那把枪的类别变**（脚本在给完枪后按武器类别重新设置模型）。

## 常用枪名

| 类别 | 枪名（游戏内名称） |
|---|---|
| 突击步枪 | `hk416_mp`（M27）、`an94_mp`（AN-94）、`scar_mp`（SCAR-H）、`sig556_mp`（SWAT-556）、`tar21_mp`（MTAR）、`type95_mp`（Type 25）、`xm8_mp`（M8A1）、`sa58_mp`（FAL OSW）、`saritch_mp`（SMR） |
| 冲锋枪 | `mp7_mp`（MP7）、`pdw57_mp`（PDW-57）、`vector_mp`（Vector K10）、`insas_mp`（MSMC）、`qcw05_mp`（Chicom CQB）、`evoskorpion_mp`（Skorpion EVO） |
| 轻机枪 | `mk48_mp`（Mk 48）、`lsat_mp`（LSAT）、`hamr_mp`（HAMR）、`qbb95_mp`（QBB LSW） |
| 霰弹枪 | `870mcs_mp`（R870 MCS）、`ksg_mp`（KSG）、`saiga12_mp`（S12）、`srm1216_mp`（M1216） |
| 狙击枪 | `ballista_mp`（Ballista）、`dsr50_mp`（DSR 50）、`svu_mp`（SVU-AS）、`as50_mp`（XPR-50） |

完整列表可以在 WeaponForge 修改器的武器列表里看到（资源名后面加 `_mp`）。

## 自定义武器（WeaponForge / MW3Port 合并进来的枪）

WeaponForge 模组列表里显示的是 **mod 名**（如 `mp_mp7_mw3`），游戏里给枪要用 **武器资源名**（如 `mp7mw3_mp` 或 `mw3_acr_mp`）。`dummy_weapon` / `dummy_lineup_weapons` 支持直接写武器资源名或去掉 `_mp` 的简写，并兼容以下旧版 mod 名映射：

| 模组列表里的名字 | 可以直接写的枪名 |
|---|---|
| `mp_mp7_mw3` | `mp7mw3_mp`（或 `mp7mw3`） |
| `mp_mp5_mw3` | `mp5mw3_mp`（或 `mp5mw3`） |
| `mp_ump45_mw3` | `ump45mw3_mp`（或 `ump45mw3`） |
| `mp_m320_mw3` | `m320mw3_mp`（或 `m320mw3`） |
| `mp_smaw_mw3` | `smawmw3_mp`（或 `smawmw3`） |
| `mp_rpg_mw3` | `rpgmw3_mp`（或 `rpgmw3`） |

> 注：新移植的 MW3 步枪/机枪/狙击/霰弹/手枪统一使用 `mw3_<名>_mp` 命名（见 [`docs/give_weapon_list.md`](give_weapon_list.md)），直接输入完整武器资源名即可。名字写错时假人会空手，命令会提示 `did not equip`。

## 例子

```
// 友军（allies）5 个假人，各拿一类枪
set dummy_lineup 1

// 敌方（axis）5 个假人，各拿一类枪，蹲着，可以打死
set dummy_lineup 2
set dummy_stance crouch
set dummy_god 0

// 换一组枪再来一排：3 把狙
set dummy_lineup_weapons "dsr50_mp ballista_mp svu_mp"
set dummy_lineup 1

// 在面前生成一个拿 MW3 ACR 的假人
set dummy_weapon mw3_acr_mp

// 按兵种来一排：步枪 / 冲锋枪 / 机枪 / 狙击 / 霰弹 各 1 个
set dummy_units "ar smg lmg snp sho"

// 收工
set dummy_kick 1
map_restart
```

## 注意

- 总人数上限 18（你 + 17）。位置不够时会提示 `no free client slot`，先踢掉一些人机或假人。
- 有假人时会自动关掉 Bot Warfare 补位和队伍平衡；`dummy_kick 1` 之后 `map_restart` 恢复正常。
- 枪名写错时会提示 `did not equip`，假人空手；换个正确的名字重新生成即可。
- 假人的兵种外观跟着主武器的类别走；Bot Warfare 偶尔会给假人随机换兵种，脚本会在 0.5 秒内把枪和外观改回你指定的样子。

## 给自己发 MW3 枪（`give_weapon.gsc`）

`set give_weapon 12` / `38d`（双持）/ `next` / `prev`；编号表见 [`docs/give_weapon_list.md`](give_weapon_list.md)。
