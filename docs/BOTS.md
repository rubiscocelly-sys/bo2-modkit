# 人机（17 个 + 难度混搭）与无 AI 假人

仓库中的自写脚本位于 [`scripts/mp/`](../scripts/mp/)，部署到游戏后位于 `%LOCALAPPDATA%\Plutonium\storage\t6\raw\scripts\mp\`（Plutonium r5369）或 `<BO2_GAME>\storage\t6\scripts\mp\`（r4047）。Plutonium 直接加载源码，不需要编译；修改脚本后先运行 `python tools/gsc_check.py`。
假人用户命令速查见 [`docs/dummy_commands.md`](dummy_commands.md)（改命令时同步更新）。状态：人机 17 + 混搭 + 假人基本功能已实测正常。

## 1. 人机 17 个

- 引擎上限 18 人（`party_maxplayers` 只读）→ 房主 + 17 人机是上限。原版 `_bot.gsc::bot_local_think` 在 `players.size < 18`（本地局 10）时补人机，**11 的限制只来自原版人机菜单**（`ui_mp/t6/gameoptions.lua`，选项标签只有 `MPUI_0_BOTS`..`MPUI_11_BOTS`）。
- `bots.gsc` + `bots_adapter_pt6.gsc`：第三方 [Bot Warfare](https://github.com/ineedbots/t6_bot_warfare)（ineedbots，本仓库不随附，见 [`THIRD_PARTY.md`](../THIRD_PARTY.md)），负责补人、分队、难度、配装。参考修改：`bots.gsc` 第 999 行将 `level` 改为 `self`（使跳跃/趴射几率按单个人机计算，而非全局）。
- `bots_17.gsc`（自写，[`scripts/mp/bots_17.gsc`](../scripts/mp/bots_17.gsc)）：
  - 大厅人机数 > 0 → 关闭 Bot Warfare 补人，由原版系统按大厅数量生成；= 0 → `bots_manage_fill 18`（mode 0，人+机共计）。
  - 补位开关 `bots17_fill`（大厅人机菜单「BOT WARFARE AUTO-FILL」ON/OFF，默认 1）：0 时主动把 `bots_manage_fill` 设为 0（首次关闭实测有效）。
  - **坑：Bot Warfare 每局结束时 `handleBots()`（`bots.gsc:205`）把 `bots_manage_add` 设成场上人机数，下一局开局就把这么多人机加回来**，与补位开关无关；表现为「开过一局补位后再关，人机还在」。`bots_17.gsc` 在每张图开局把 `bots_manage_add` 清 0（2026-11-07 修，**r5369 回归已实测有效**）。
  - `set bots17 0` 只是让 `bots_17` 不再写任何设置，**不会关掉本次会话里已设成 18 的补位**；要关补位用 `bots17_fill 0`。
  - 难度混搭：`bots17_mix "新兵 普通 困难 老兵"` 权重，替换 `bot_get_difficulty()`，对人机返回其 `self.pers["bots17_diff"]`。
- 大厅 Lua（[`scripts/ui_mp/t6/menus/privategamelobby_project.lua`](../scripts/ui_mp/t6/menus/privategamelobby_project.lua)）：人机按钮改开自定义菜单 `EditBotOptions17`（团队 友 0–8 / 敌 0–9，FFA 0–17，难度，混搭预设，补位开关）。UI 里 `Engine.SetDvar` 写的 dvar，服务器 GSC 下次开局就能读到（同一进程）。注：在 r5369 上散装 Lua 仅在加载了 mod（`fs_game` 非空）时生效。
- 难度的两层：
  - **脚本层（已按人机区分）**：瞄准误差、收敛时间、开火判定、思考间隔、`self.bot.fov`、掩体/追击/扔雷等 `== "easy"` 分支，全部经过 `bot_get_difficulty()`。
  - **引擎层（仍全局）**：`bot_set_difficulty()` 写入的 23 个 `bot_*` dvar，跟随大厅「人机难度」。2026-12-07 静态逆向结论（详见 [`tools/BotEngineDiff/REPORT.md`](../tools/BotEngineDiff/REPORT.md)）：
    - **17 个是死 dvar**：`t6mp.exe` 里只注册、从不读取（全文件扫 `dvar_t*` 指针只有注册处 1 次引用）——含 `bot_MinReactionTime/MaxReactionTime`、`PitchUp/Down`、`TargetLeadBias`、`StrafeChance`、`MeleeDist`、ADS / 蹲 / 扫射 / 死亡 / 手雷时间。`bot_Fov` 只算出一个没人读的全局 cos 值，也等于没用。反应、收敛这些早已在脚本层，已按人机区分。
    - **真正生效的只有 5 个**：`bot_YawSpeed`（转向速度，同时乘俯仰和偏航，读点 `0x0081F538`）、`bot_MinFireTime` / `bot_MaxFireTime`（连射间隔，`0x0056F157` / `0x0056F147`）、`bot_SprintDistance`（`0x0066975D`）、`bot_AllowGrenades`（只在 GSC `throwgrenade()` 里查，脚本层可自己控制）。原版新兵档不写 `bot_YawSpeed`（沿用上次的值或默认 1.0），普通 1.2 / 困难 1.4 / 老兵 2.0。
    - 不缓存、实时读；`SV_BotFrame` 在同一帧里同步跑完所有人机，中间不执行 GSC → **纯脚本不可能按人机区分**。
    - **r5369 插件方案（[`plugins/BotSkill/`](../plugins/BotSkill/README.md)，2026-12-07 实测效果明显）**：仅离线 / LAN 模式使用，源码自编译。改 3 处调用点（`YawSpeed`、`Min/MaxFireTime`；`SprintDistance` 原版四档相同未改），按槽位 dvar `bots17_diff_<实体号>`（0..3，-1 = 不管）返回该档原版数值，数值可在 `botskill.ini` 调。`bots_17.gsc` 每图清零、人机进场写入、离开写 -1；`bots17_mix` 关闭时插件不起作用。加载时核对 10 处字节，不符就不打补丁。
- 人机等级（`bots_loadout_rank`，默认 -1 跟随真人）只影响配装解锁和外观，不影响枪法。连杀奖励：配装从已解锁里随机 3 个，禁用 RC-XD / Dragonfire / Hellstorm / Lodestar / VTOL。
- 如需查看原版人机逻辑，可用 OAT `Unlinker` 从 `zone/all/patch_mp.ff` 导出并使用 `gsc-tool` 反编译 `_bot*.gsc`。

## 2. 无 AI 假人 `bots_dummy.gsc`

给模型/动作测试用（站桩靶），脚本位于 [`scripts/mp/bots_dummy.gsc`](../scripts/mp/bots_dummy.gsc)。依赖 Bot Warfare 给新加的 bot 选队伍和职业。

- 原理：`replacefunc` 替换原版 `bot_main`，假人（`self.pers["bots_dummy"]`）不跑 AI，只做重生；其他人机用 `disabledetouronce` 调原函数。另替换 `bot_count_bots` / `bot_comp_stomp_remove`，让大厅人机系统不统计、不踢假人。
- 有假人时关掉 Bot Warfare 补人和队伍平衡（`dummy_count` dvar 记录）；`dummy_kick 1` 后 `map_restart` 恢复。
- 控制台：`set dummy_add N`、`dummy_units "ar smg lmg"`、`dummy_team autoassign|allies|axis`、`dummy_bring 1`（排到你面前、面朝你，重生回原位）、`dummy_stance stand|crouch|prone`、`dummy_god 0|1`（默认 1）、`dummy_weapon <武器>`、`dummy_kick 1`、`dummy_list 1`（也打印武器和兵种）。
- 一键五类武器 `set dummy_lineup 1|2`（枪表 `dummy_lineup_weapons`，默认 `hk416_mp mp7_mp mk48_mp 870mcs_mp ballista_mp`，枪存在 `pers["bots_dummy_weapon"]`）：`1` 强制 `allies`、`2` 强制 `axis`、其他非 0 值沿用 `dummy_team`，非团队模式忽略并 `iprintln` 提示（2026-11-29 实测通过）。
- **兵种外观（已实测正常）**：假人的模型原先只由 Bot Warfare 随机兵种决定，指定武器后外观不变。现在给完枪后调 `maps\mp\teams\_teams::set_player_model( self.team, weapon )`（原版规则 `getweaponclass` → sniper/rifle、cqb/spread、lmg/mg、smg/smg、其余/default；CharForge 替换的正是这个函数），模型跟武器类别走。`bots_dummy_life` 循环监听 `self.class` 变化（Bot Warfare `classWatch` 出生后会随机换兵种并重置配装/模型）时重新上枪+设模型，另有「武器对不上就补」（每局最多 2 次）兜底同名兵种重选。`set dummy_units "ar smg lmg snp sho"`：每个兵种 1 个假人，用该兵种默认枪（ar→`hk416_mp`、smg→`mp7_mp`、lmg→`mk48_mp`、snp→`ballista_mp`、sho→`870mcs_mp`；别名 `assault`/`sniper`/`rifle`/`shotgun`/`cqb`）。武器类别来自 `mp/statstable.csv`（stringtable，在 `patch_mp.ff` 里，OAT 要 `--include-assets stringtable` 才能导出）。
- **枪名解析 + `dummy_weapon` 即时生成（2026-11-19，未进游戏实测）**：`bots_dummy_resolve_weapon` 同时接受武器资源名（`acr_mp`）、去掉 `_mp` 的简写（`acr`）和 WeaponForge mod 名（`mp_acr_mw3` → `acr_mp`；`mp_<gun>_mw3` → `<gun>mw3_mp`，ACR 例外；**此映射写于 MW3 步枪/机枪/狙击/霰弹/手枪统一改名为 `mw3_<名>_mp` 之前，使用新命名枪时需复核**），`dummy_lineup_weapons` 也走同一解析；装枪后最多等 3 秒用 `getcurrentweapon()` 校验（比较 `+` 前基名），失败提示 `did not equip (..., holding '<实际武器>')`。`dummy_weapon` 会立即在你面前生成 1 个拿该枪的假人，排队逻辑抽成 `bots_dummy_place_row()` 供 `dummy_bring` 复用。
- **坑**：第一版用 `getsubstr` 判 `_mp` 后缀，`acr_mp` 被拼成 `acr_mp_mp`——T6 `getsubstr(s, start, end)` 第三参是结束索引不是长度（实测 `getsubstr("acr_mp", 3, 3)` 返回空串）；改用 `strtok(name,"_")` 分词。
- 另一个踩坑：调用不存在的外部函数时 `gsc-tool` 查不出，进游戏会报 `Unresolved external`（详见 [`docs/pitfalls.md`](pitfalls.md)）。

## 3. 相关工具

- `gsc-tool.exe -m comp -g t6 -s pc -y <文件>` 语法检查；[`tools/gsc_check.py`](../tools/gsc_check.py) 批量检查脚本目录中非第三方脚本，并找出本文件里未定义的 `::函数`、带本文件前缀的函数调用。
