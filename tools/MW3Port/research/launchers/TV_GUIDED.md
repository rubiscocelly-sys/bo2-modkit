# 标枪 → 电视制导导弹（Hellstorm / 女武神式）可行性与实测报告

2026-11-29。记录了在 BO2（T6）多人模式中为移植标枪（`javelinmw3_mp`）实现电视制导导弹的引擎调研、方案对比与 6 轮实机迭代定稿过程。

相关文件：
- [`tvguided_notes_engine.md`](tvguided_notes_engine.md) — 引擎调查全文（内建函数注册表、枚举表、Hellfire 飞行代码分析，每条标明确认 / 推断）
- [`tvguided_notes_bo1.md`](tvguided_notes_bo1.md) — BO1 女武神（Valkyrie Rockets）公开资料对比
- 定稿脚本：[`scripts/mp/tvjavelin.gsc`](../../../../scripts/mp/tvjavelin.gsc)

---

## 最终状态（2026-11-29，实测定稿 v10）

- **实现方式（模式 2，脚本操控 `script_model`）**：
  - 开火后隐藏/替换原火箭，生成一个 `script_model` 导弹（北极星 Lodestar 导弹模型 `projectile_sidewinder_missile`，`common_mp` 常驻，可用 `scr_tvjavelin_model` 覆盖）并挂尾焰 `weapon/remote_mortar/fx_rmt_mortar_trail`（对自己隐藏，`scr_tvjavelin_trail none` 关闭）；
  - 用 `cameraactivate(1)` 将镜头放在弹头前方（`scr_tvjavelin_camview 1`），本体用 `playerlinktodelta` 固定在原地；
  - 转向 = 发射方向 + 视角相对发射时转过的角度，对目标方向做一阶低通平滑（`scr_tvjavelin_smooth 0.4`），每帧直接设置位置和角度（`scr_tvjavelin_move 1`，交由客户端插值，无抖动），默认速度 `600`（与 MW3 标枪 `projectileSpeed` 一致）；
  - 撞击 / 超时 / 二次开火时贴脸 `magicbullet("javelinmw3_mp")` 并立即 `detonate(self)`，保留标枪的爆炸、音效、伤害与击杀统计；
  - **防止引爆时本体误开主武器**：飞行期间暂存标枪备弹（`setweaponammostock 0`）并每帧 `switchtoweapon` 保持切在标枪上，点击只是空枪；解控并松开左键后归还备弹。踩坑：`allowattack(0)` 对真人无效；`disableweaponfire`/`enableweaponfire` 仅僵尸模式存在，多人进图报 `Unresolved external`。
  - **瞄准框（HUD）**：复用 XM25 的 `scope_overlay_xm25mw3`（`scr_tvjavelin_overlay none` 可关闭）；因 BO2 HUD 元素 `width` 按 10 位网络字段传输上限仅 `1023`，改用 `fullscreen` 对齐 + 上下黑条保持 4:1 不压扁。
  - **作用域开关**：仅在 `fs_game` 命中 `scr_tvjavelin_mods`（默认含 `mp_mw3_launchers` / `mp_mw3_weapons_lite` / `mp_weaponforge`）时生效；`set scr_tvjavelin 0` 可随时关闭。
- **已知限制**：不支持 WASD 转向（`playerlinktodelta` 挂载状态下 `getnormalizedmovement()` 返回异常值，详见迭代日志）；飞行时本体站在原地可被攻击；人机仍保持原版直射；模式 1（Hellfire 挂载）保留仅供对比，从地面平射几乎无法拉平。

---

## 为什么放弃引擎原生 Hellfire + `linktomissile`（模式 1）

原版 Hellstorm 从高空向下俯冲，转向与俯仰限制写死在客户端玩家移动/视角代码里：
- `linktomissile`（`0x609c70` / `0x4e0e20`）只设置 `ps+0x100 |= 0x10000000`、导弹编号 `ps+0x474` 与加速允许位 `+0x24c |= 1`；
- exe 中没有可调平飞俯仰限制的 dvar（`missileHellfireMaxSlope/UpAccel` 仅作用于未挂载的自动制导）；
- 从地面平射时导弹会被引擎强行压低向下，因此地面发射改用**模式 2（纯脚本操控 `script_model` + `cameraactivate`）**，不占新武器序号、不修改内存、无需重建 `mod.ff`。

---

## 模式 2 六轮实机迭代记录与避坑总结

1. **v2 → v3（冻结导致无法转向 + 不引爆 + 镜头抖动）**：
   - `freezecontrols(1)` 会冻住视角导致完全不能转向 → 改用 `playerlinktodelta` 固定本体；
   - 贴脸 `magicbullet` 不会在空中自动炸 → 生成后立刻 `detonate(self)`；
   - 镜头 `linkto` 弹头存在 1 帧延迟晃动 → 改为镜头同帧移动。
2. **v3 → v4（每帧 `setplayerangles` 回中导致正反馈漂移）**：
   - 去掉 `setplayerangles` 回中，改为直接计算 `发射方向 + (当前视角 - 发射视角)`；`iprintln` 在镜头接管时不显示，诊断输出改用 `println` 写 `console.log`。
3. **v4 → v5（`while` 角度归一化触发无限循环崩溃）**：
   - 挂载状态下 `getnormalizedmovement()` 会返回异常大值或 `NaN/Inf`，导致 `while` 循环卡死服务器并报 `potential infinite loop in script`。
   - **教训**：GSC 中绝不对浮点数写无上限循环，改用 `floor()` 计算并对所有输入做有限值限幅；放弃 WASD 转向，仅保留鼠标视角转向（`scr_tvjavelin_input 1`）。
4. **v5 → v6 → v7（平滑与 `moveto` 振荡 → 直接设位置角度）**：
   - 20 Hz 下每帧新开 `moveto`/`rotateto` + 平滑转向速度会导致大幅转向后持续过冲振荡；
   - 改用直接 `setorigin` / `setplayerangles` 类似属性赋值（`scr_tvjavelin_move 1`，由客户端快照插值）+ 对**目标方向**做一阶低通滤波（`scr_tvjavelin_smooth 0.4`），彻底消除抖动；镜头移至弹头前方 12 单位并对发射者隐藏弹头模型（`setinvisibletoplayer`）。
5. **v7 → v8（HUD 贴图被压扁）**：
   - `t6mp.exe` 的 `hudelem.width` 为 10 位网络字段（最大 `1023`），直接填 `1920` 溢出为 `896` 导致 4:1 图被压成 1.9:1；改用 `fullscreen` 对齐（宽 `1023`，16:9 下高 `341` + 上下黑条）。
6. **v8 → v10（作用域门控、默认关闭调试输出、防误开主武器）**：
   - 实测通过并定稿，文件已发布于 [`scripts/mp/tvjavelin.gsc`](../../../../scripts/mp/tvjavelin.gsc)。

---

## 1. 原版 Hellstorm 引擎机制参考

### 1.1 原版脚本流程（`maps/mp/killstreaks/_remotemissile.gsc`）
1. 选出生点（地图 `remoteMissileSpawn` 或玩家后上方 18000 高 / 后退 7000）；
2. `setusingremote("remote_missile_mp")`、`freezecontrolswrapper(1)`、`disableweaponcycling()`、`initridekillstreak("qrdrone")`；
3. `rocket = magicbullet("remote_missile_missile_mp", startpos, targetpos, player)` + `player linktomissile(rocket, 1)`；
4. 视觉/音效：`useservervisionset(1)`、`setclientflag(2)`、`create_missile_hud`、导弹挂载循环音效实体；
5. 开火键触发子母弹分裂（`remote_missile_bomblet_mp`）+ 母弹 `setmissilecoasting(1)`；
6. 结束清理：`unlinkfrommissile()`、`clearclientflag(2)`、`useservervisionset(0)`、`clearusingremote()`、`enableweaponcycling()`。

### 1.2 引擎关键确认点（详见 [`tvguided_notes_engine.md`](tvguided_notes_engine.md)）

| 内容 | 结论 |
|---|---|
| `linktomissile` / `unlinkfrommissile` / `setmissilecoasting` / `magicbullet` / `detonate` / `getmissileowner` / `setclientflag` / `freezecontrols` / `disableweaponcycling` / `playerlinkto` | 均为 `t6mp.exe` 引擎内建方法 |
| `setusingremote` / `isusingremote` / `clearusingremote` / `freezecontrolswrapper` / `getdvarintdefault` | **非内建**，属于 GSC 函数（调用须写全路径） |
| `linktomissile` 校验 | 强制要求 `guidedMissileType == Hellfire`，且导弹 `owner` 必须为调用玩家 |
| 挂载后速度（`sub_837990`） | 硬编码，不读 `projectileSpeed`：每帧 `+100` 至 `3000 u/s`，按加速键（`0x100000`）一次性升至 `6000 u/s` 并触发 `"missile_boost"`；coasting 为 `750 u/s` |
| `missile_fire` 通知 | `self waittill("missile_fire", missile, weaponname, target)`（引擎压栈 3 参数） |
| `guidedMissileType` 枚举 | `0 None`、`1 Sidewinder`、`2 Hellfire`、`3 Javelin`、`4 Ballistic`、`5 WireGuided`、`6 TVGuided`、`7 Drone`、`8 HeatSeeking` |
| `TVGuided`（6） | BO2 exe 遗留有 `missileTVGuided*` dvar 与独立分支（读摇杆/移动键），但原版多人无任何武器使用 |

---

## 2. 方案对比归档（A / B / C / D / E）

| 方案 | 机制 | 结论 |
|---|---|---|
| 方案 A（模式 1） | 纯脚本删原火箭 → `magicbullet("remote_missile_missile_mp")` + `linktomissile` | 地面平射俯仰被锁死向下，仅保留对比 |
| 方案 B | 把 `javelinmw3_mp` 改 `guidedMissileType=Hellfire` + `linktomissile` | 同上存在平射转向限制，且需处理人机未挂载自动攻顶 |
| 方案 C | 新建 `javelinmw3_tv_mp`（Hellfire） | 占 1 个武器槽位且同样受平射限制 |
| 方案 D | 启用引擎遗留 `guidedMissileType=TVGuided` | 多人模式未验证、相机与键鼠映射不明，暂未采用 |
| **方案 E（模式 2，定稿）** | 纯脚本 `script_model` + `cameraactivate(1)` + `playerlinktodelta` + 撞击贴脸 `magicbullet` + `detonate` | **零武器槽占用、俯仰无限制、鼠标顺滑可控、实测定稿** |
