# BO1（T5）女武神火箭（Valkyrie Rockets）机制调研与 BO2 Hellstorm 对比笔记

## 1. 调研前提

- 本地无 BO1（T5）游戏安装文件与 raw GSC 源码，下文 BO1 部分来自公开资料整理（未核实细节均已明确标注），BO2 部分对照本地反编译的原版 `_remotemissile.gsc` 核实。

---

## 2. BO1 女武神火箭（Valkyrie Rockets）公开资料整理

### 2.1 武器名与相关资产名
- **多人模式武器名：`m220_tow_mp`**，空投补给信标/箱相关资产：`m220_tow_drop_mp`（已核实：Se7enSins、PlayStationTrophies）。
- **TV 制导准星/HUD 贴图引用**：`hud_ks_tv_guided_marker`。
- **BO1 脚本文件名**：未直接检索到完整的 BO1 `maps/mp/_m220_tow.gsc` 源码，具体拆分方式未核实。

### 2.2 玩法与核心参数
- **获取方式**：BO1 多人模式 7 杀连杀奖励，投掷信号弹呼叫空投箱拾取发射器。
- **发数**：2 枚火箭弹（按公开印象记录，未逐句核实原始脚本）。
- **发射与视角**：开火后玩家进入第一人称导弹视角，由玩家手动操控导弹飞行方向。
- **加速（Boost）**：飞行过程中可按冲刺键（Sprint / Shift）触发加速。
- **手动引爆（Detonate）**：飞行过程中按开火键可主动在空中引爆弹头。
- **超时时间**：燃料/飞行时间有限，约 **20 秒** 后耗尽自动自毁。
- **脆弱性**：操控期间玩家本体留在原地无法移动、可被击杀；飞行中的火箭可被枪械击落或被防空导弹/SAM 摧毁。

### 2.3 BO1 MP 脚本实现机制
- **核心内建函数**：Treyarch 引擎在 T5/T6/T7 通用 `linkToMissile( missileEntity )` 与 `unlinkFromMissile()`，交由引擎根据挂载玩家的视角输入直接控制导弹转向与相机。

---

## 3. 与 BO2 Hellstorm（`_remotemissile.gsc`）对比

以下 BO2 事实均核实自 BO2 `patch_mp.ff` 反编译源码 `maps/mp/killstreaks/_remotemissile.gsc`（本地可用 `gsc-tool` 反编译复核）：

### 3.1 BO2 Hellstorm 核心实现摘要（已核实）
- **生成导弹**：`_fire()`（L210–212）使用 `rocket = magicbullet( "remote_missile_missile_mp", startpos, targetpos, player );` 从高空生成导弹并设置初始朝向。
- **视角与控制绑定**：L217 调用 `player linktomissile( rocket, 1 );`，L303 结束时调用 `self unlinkfrommissile();`。
- **控制权切换**：
  1. 绑定前先调用 `setusingremote( "remote_missile_mp" )`、`freezecontrolswrapper( 1 )`、`disableweaponcycling()` 及 `initridekillstreak( "qrdrone" )` 完成过渡（L191–194）。
  2. `linktomissile` 之后解冻操作：`freezecontrolswrapper( 0 )`、`clearusingremote()`、`enableweaponcycling()`（L242–244）。
- **加速与引爆/分裂**：
  - 加速：引擎在玩家按加速键时发出 `"missile_boost"` 通知，脚本仅做音效与震动反馈（`missile_sound_boost`，L461–477）。
  - 攻击键：`missile_deploy_watch()`（L886–948）每 `0.05` 秒轮询 `self attackbuttonpressed()`，触发子母弹分裂并对母弹调用 `rocket setmissilecoasting( 1 )`（L937）。
- **超时**：`missile_timeout_watch()` 等待 `9.95` 秒（L332–342）。
- **伤害与击落**：`handledamage()`（L381–410）开启 `setcandamage( 1 )`、血量 `99999`，受任何伤害立即 `self detonate()`。

### 3.2 核心维度对比表

| 对比维度 | BO1 女武神火箭（`m220_tow_mp`） | BO2 Hellstorm（`remote_missile_mp`） |
| :--- | :--- | :--- |
| **谁转向导弹** | 引擎原生接管（`linkToMissile`） | 引擎原生接管（`player linktomissile( rocket, 1 )`） |
| **生成方式** | 玩家手持发射器实弹开火或脚本生成 | 脚本在高空（`missileremotelaunchvert = 18000`）用 `magicbullet` 生成 |
| **玩家本体状态** | 站在原地不动、可被打 | 站在原地不动、可被打 |
| **开火键作用** | 飞行中按开火键 = **手动引爆** | 飞行中按开火键 = **释放子母弹**并让母弹滑行 |
| **超时时间** | 约 **20 秒** | **9.95 秒** |

### 3.3 搬到 BO2 普通火箭筒的难点总结

1. **武器定义与转向硬限制**：BO2 `linktomissile` 强制要求 `guidedMissileType = Hellfire`，且从地面平射时俯仰角会被引擎向下压死（实测确认，因此最终 `scripts/mp/tvjavelin.gsc` 改用了 `script_model` + `cameraactivate(1)` 模式 2，详见 [`TV_GUIDED.md`](TV_GUIDED.md)）。
2. **开火瞬间误触引爆**：普通武器发射当帧 `attackbuttonpressed()` 仍为按下状态，必须做按键松开检测或防抖延迟，否则发射瞬间即自爆。
3. **贴脸发射与视角穿模**：从眼位前方发射需避开贴墙自爆与黑屏眩晕。
4. **异常退出兜底清理**：必须覆盖玩家死亡、切队、进观察者、断线、回合结束等路径，确保视角与操控正常归还。
