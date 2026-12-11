# 案例：MW3 SMAW + RPG-7 → BO2（发射器，已定稿）

`mp_smaw_mw3`（武器 `smawmw3_mp`，`statstable` key 60，参照 `smaw_mp`）、`mp_rpg_mw3`（`rpgmw3_mp`，key 62，参照 `usrpg_mp`），后并入 `mp_mw3_launchers` 合集。后续 RPG 动作重做、弹道与全套音效定稿见 `cases/launchers_1125.md`。

## SMAW

- MW3 没有 `fire` 动作（`fireAnim = ads_fire`，数据为腰射姿势）→ `make_scene` 配 `alias={'fire': 'ads_fire'}`；`putaway_fast` 作快速收枪；开镜走标准 `tag_ads`。
- 匍匐借 BO2 SMAW，**六个匍匐动作都要开 `limit_reach`**（原版匍匐会把手臂拉离枪身最多 13 英寸）。
- 收枪 note 指向 MW3 孤儿别名 `weap_stinger_drop_plr`（原版即无声），声音别名 `fly_smawmw3_drop` 可借 AT4 收枪 foley。

## RPG-7

- MW3 动画原生 **24 fps**（原样保留：`pack_anims.GUNS['rpg']['fps'] = 24`）。
- **开镜写在 `tag_torso` 上、没有 `tag_ads` 轨道**（且带俯仰 / 偏航旋转）→ `make_scene` 启用 `ads_torso`（全变换形式，详见 `cases/launchers_1125.md`），等价换算成 `tag_ads` 轨道后直接走通用 pack 公式。
- **火箭弹显示与隐藏**：BO2 原版 USRPG 的火箭是枪模里挂 `tag_clip` 的网格（`rocketModel` 字段为空），空膛动画把 `tag_clip` 推到屏幕外（偏移 `(−348.59, 31.64, −232.71)`）。
  - `build_mod` 配置 `rocket_model`（MW3 `viewmodel_rpg7_rocket`，原点 = `tag_clip`，平移到枪模 `tag_clip` 位置 `(14.173, 0, 2.362)` 并入 `viewmodel_rpgmw3`）；
  - `pack_anims` 配置 `hide_clip`，从普通动画派生 14 个隐藏火箭变体（`idle_empty`、`pullout_empty`、`putaway_empty`、`sprint_*_empty`、`crawl_*_empty`、`fire_last`、`ads_fire_last`；`lastShotAnim` 用 `fire_last` 让开火瞬间火箭消失）；
  - MW3 的 `reload` 本身从远处飞进 `tag_clip`，直接作 `reload` / `reloadEmpty`；
  - `verify_pack` 对 `idle_empty` 报 FAIL 属正常（故意移走 `tag_clip`）。
- 武器字段以参照枪为底，填入 MW3 时间 / 弹体速度 / 伤害（RPG `damage 1000`）/ 爆炸半径 / 失稳参数（详见 `cases/launchers_1125.md`）；`reloadAddTime`：SMAW `2.299`、RPG `1.169`（第 35 帧）。

## 冲刺动画速度（发射器通用经验）

- **现象**：发射器持续奔跑（`sprint_loop`）播放速度翻倍，进入 / 退出正常；步枪 / SMG 无此现象。
- **事实**：
  1. Blender 场景默认 30 fps，`blender_export` 写出的是场景 fps 而非 MW3 原 fps（RPG-7 为 24 fps，不校正会导致全套动作快 1.25 倍）；
  2. 仅 `rocketlauncher` 类有此表现：BO2 原版发射器 `sprintLoopTime 1.68` 配 1.0 s 循环动画，直接照搬 MW3 字段值会偏快。
- **修法（已实测通过）**：只放慢循环 `slow={'sprint_loop': 2}`（fps 减半）+ `sprintLoopTime` ≈ 新动画长度 × 1.06；**进入 / 退出保持 MW3 原速和原字段**。SMAW 循环 2.0 s / 字段 `2.12`，RPG 2.5 s / `2.65`，M320 1.067 s / `1.13`。
