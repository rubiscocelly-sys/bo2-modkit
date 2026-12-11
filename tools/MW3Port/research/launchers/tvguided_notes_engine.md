# BO2（T6 PC 多人）电视制导导弹（Hellstorm）引擎内建机制只读调查报告

> **调查范围与约束声明**：全程只读检查 `<BO2_GAME>\games\t6mp.exe`、静态反编译片段、原版 `patch_mp.ff` / `common_mp.ff` 本地解包脚本。每条结论均标明 **【确认】** 或 **【推断】**，未覆盖的函数明确标注 **「现有反编译没覆盖」**。

---

## 1. `games\t6mp.exe` 中的 GSC 内建函数/方法与 Notify 字符串核查

### 1.1 GSC 内建函数 / 方法名（共核查 19 个）

> **方法说明**：直接按 `\x00<name>\x00` 搜索会漏掉 MSVC 字符串优化或紧邻浮点常量存放的字符串（`detonate`、`setvisionsetforplayer`、`grenade_fire` 在 `.rdata` 中均无前导 `\x00` 字节）。本次改用 `<name>\x00` 尾部匹配 + 指针交叉引用定位 GSC 函数/方法注册表（表项步长 24 字节：`[name_va, id, min_args, max_args, handler_va, dev_only]`）。

| 名称 | 是否引擎内建 | 结论 | 字符串 VA | 注册表 VA | Handler VA | 参数个数 (`min..max`) | 备注 / 关键错误字符串 |
|---|---|---|---|---|---|---|---|
| `linktomissile` | **存在** | 【确认】 | `0x00c1278c` | `0x00c737e8` | `0x00609c70` | `1..2` | `LinkToMissile(): only supported for hellfire missile guidance` (`0x00c0dd1c`)、`entity is not a missile` (`0x00c0dd5c`)、`missile entity has no owner` (`0x00c2217c`)、`missile entity owner is not this player` (`0x00c28730`) |
| `unlinkfrommissile` | **存在** | 【确认】 | `0x00c5c194` | `0x00c73800` | `0x00471ce0` | `0..0` | `UnlinkFromMissile(): player is not linked to a missile` (`0x00c530bc`) |
| `setmissilecoasting` | **存在** | 【确认】 | `0x00c50ea4` | `0x00d510d0` | `0x008495a0` | `1..1` | `id=0x66b` |
| `magicbullet` | **存在** | 【确认】 | `0x00c12700` | `0x00d4e508` | `0x004c6320` | `3..6` | `sub_4C6320` |
| `detonate` | **存在** | 【确认】 | `0x00c28588` | `0x00d50800` | `0x00850560` | `0..1` | 无前导 `\x00` |
| `getmissileowner` | **存在** | 【确认】 | `0x00c24798` | `0x00c764e0` | `0x00842eb0` | `1..1` | `id=0x993` |
| `missile_settarget` | **存在** | 【确认】 | `0x00bf638c` | `0x00d50e18` | `0x006aa7a0` | `1..2` | `id=0x45e` |
| `setmissilebrakebuttonpressed` | **不存在** | 【确认】 | — | — | — | — | 全 exe 无匹配 |
| `setclientflag` | **存在** | 【确认】 | `0x00c67ba0` | `0x00d51268` | `0x00859800` | `1..1` | `id=0x5d7` |
| `useservervisionset` | **存在** | 【确认】 | `0x00c23de0` | `0x00c76e70` | `0x008458b0` | `1..1` | `id=0x7ff` |
| `setvisionsetforplayer` | **存在** | 【确认】 | `0x00c21404` | `0x00c76e58` | `0x008457e0` | `1..2` | 无前导 `\x00` |
| `setusingremote` | **不存在** | 【确认】 | — | — | — | — | 非引擎内建；属于 GSC 脚本函数（`maps/mp/_utility.gsc`） |
| `isusingremote` | **不存在** | 【确认】 | — | — | — | — | 非引擎内建；属于 GSC 脚本函数（`maps/mp/_utility.gsc`） |
| `freezecontrols` | **存在** | 【确认】 | `0x00c317f4` | `0x00c731d0` | `0x00828970` | `1..1` | `_remotemissile.gsc` 调用的是脚本封装 `freezecontrolswrapper` |
| `disableweaponcycling` | **存在** | 【确认】 | `0x00bd0f84` | `0x00c732f0` | `0x00828e30` | `0..0` | `id=0x133` |
| `remotecontrolturret` | **存在** | 【确认】 | `0x00bd1368` | `0x00c73878` | `0x00827450` | `1..1` | `id=0x952` |
| `setorigin` | **存在** | 【确认】 | `0x00be7be8` | `0x00c72a50` | `0x00823390` | `1..1` | `id=0x688` |
| `playerlinkto` | **存在** | 【确认】 | `0x00c4f4f8` | `0x00c76c18` | `0x00844600` | `1..8` | `id=0x4e4` |
| `spawnplayerprojectile` | **不存在** | 【确认】 | — | — | — | — | 全 exe 无匹配 |

### 1.2 Notify 字符串名（共核查 4 个）

全部 4 个均存在于 `games\t6mp.exe`，并在 `sub_547140`（`scr_const` 初始化函数）中注册为引擎常量字符串：

| Notify 名 | 是否存在 | 结论 | 字符串 VA | 注册指令引用 VA | 全局 `scr_const` 变量 |
|---|---|---|---|---|---|
| `"missile_fire"` | **存在** | 【确认】 | `0x00c3fd20` | `0x00547607` | `word_24E5622` |
| `"grenade_fire"` | **存在** | 【确认】 | `0x00c28684` | `0x005474f4` | `word_24E5600`（无前导 `\x00`） |
| `"weapon_fired"` | **存在** | 【确认】 | `0x00c0127c` | `0x00547ef2` | `word_24E56EA` |
| `"missile_boost"` | **存在** | 【确认】 | `0x00bfbe84` | `0x00547617` | `word_24E5624` |

---

## 2. `guidedMissileType` 枚举字符串表与 `"tvguided"` 附近武器字段

### 2.1 `guidedMissileType` 完整枚举表（`0x0104bb64`..`0x0104bb84`）

【确认】枚举指针表起止精确为 **`0x0104bb64`..`0x0104bb84`**（基址被 `0x00956993` 引用），共 **9 个枚举值（0..8）**：

| 索引 | 枚举名 | 指针表条目 VA | 字符串 VA | 备注 |
|---|---|---|---|---|
| `0` | `None` | `0x0104bb64` | `0x00be62f4` | 默认无制导 |
| `1` | `Sidewinder` | `0x0104bb68` | `0x00c15e6c` | `smaw_mp` / `fhj18_mp` 等 |
| `2` | `Hellfire` | `0x0104bb6c` | `0x00c637f0` | `remote_missile_missile_mp`（Hellstorm）/ `remote_missile_bomblet_mp` |
| `3` | `Javelin` | `0x0104bb70` | `0x00c1fb68` | `remote_mortar_missile_mp` / `heli_gunner_rockets_mp` |
| `4` | `Ballistic` | `0x0104bb74` | `0x00c34d3c` | `crossbow_mp` / `knife_ballistic_mp` / `airstrike_mp` / `planemortar_mp` |
| `5` | `WireGuided` | `0x0104bb78` | `0x00c03900` | 沿发射者准星方向追踪 |
| `6` | `TVGuided` | `0x0104bb7c` | `0x00c02b0c` | 独立电视制导模式（读摇杆/方向键，见第 3 节） |
| `7` | `Drone` | `0x0104bb80` | `0x00bfd000` | `missile_drone_projectile_mp` / `missile_swarm_projectile_mp` |
| `8` | `HeatSeeking` | `0x0104bb84` | `0x00c64d98` | 热寻的分支 |

另：【确认】`sub_547140` 按完全相同顺序注册了全小写的脚本常量字符串（`word_24E5A9C` `"none"` 至 `word_24E5AAC` `"heatseeking"`）。

### 2.2 武器字段表（`0x0104c734`，步长 12 字节）中 `"tvguided"` 附近字段

【确认】`"tvguided"` 字符串（`0x00c43948`）被武器字段解析表 `0x0104e2d0` 与 `sub_547140`（`0x00549b16`）引用：

| 表条目 VA | 字段名 | `WeaponVariantDef` 偏移 | 解析类型 (`type`) | 说明 |
|---|---|---|---|---|
| `0x0104e2a0` | `blocksProne` | `0x0960` (`2400`) | `6` | bool/byte |
| `0x0104e2ac` | `silenced` | `0x0244` (`580`) | `6` | `VariantDef` 区段 bool |
| `0x0104e2b8` | `dualMag` | `0x0245` (`581`) | `6` | `VariantDef` 区段 bool |
| `0x0104e2c4` | `infrared` | `0x0246` (`582`) | `6` | `VariantDef` 区段 bool |
| **`0x0104e2d0`** | **`tvguided`** | **`0x0247` (`583`)** | **`6`** | **`VariantDef` 区段 bool** |
| `0x0104e2dc` | `airburstWeapon` | `0x08ff` (`2303`) | `6` | 空爆武器开关 |
| `0x0104e2e8` | `perks1` | `0x0248` (`584`) | `5` | — |
| `0x0104e2f4` | `perks0` | `0x024c` (`588`) | `5` | — |
| `0x0104e300` | `isRollingGrenade` | `0x0964` (`2404`) | `7` | — |
| `0x0104e30c` | `useBallisticPrediction` | `0x0968` (`2408`) | `7` | — |
| `0x0104e318` | `isValuable` | `0x096c` (`2412`) | `7` | — |
| `0x0104e324` | `isTacticalInsertion` | `0x0970` (`2416`) | `7` | — |
| `0x0104e330` | `isReviveWeapon` | `0x0974` (`2420`) | `6` | — |
| `0x0104e33c` | `bUseRigidBodyOnVehicle` | `0x0975` (`2421`) | `6` | — |
| `0x0104e348` | `showIndicator` | `0x0961` (`2401`) | `6` | — |

注：【确认】`tvguided` 在现有导弹物理函数中未被读取；`remote_missile_missile_mp` 本身该字段也为 `0`。

---

## 3. Hellfire（`guidedMissileType == 2`）与 `linktomissile` 引擎机制分析

### 3.1 `linktomissile` 限制条件与挂载状态检测

1. **【确认】`linktomissile` 强制要求 `guidedMissileType == 2` (`Hellfire`)**：`PlayerCmd_LinkToMissile` (`0x00609c70`) 引用错误字符串 `"LinkToMissile(): only supported for hellfire missile guidance"`（函数体本身「现有反编译没覆盖」）。
2. **【确认】运行时挂载状态检测**：`G_RunMissile` (`sub_4DDB70`) 调用 `sub_8383D0`，首先检查 `sub_831E40()`：
   ```c
   v1 = *(unsigned __int16 *)(a1 + 332); // missile->r.ownerNum (1-based)
   v3 = &dword_21EF4A4[199 * v1];        // owner gentity_s*
   return v3 && v3[85] && sub_4C4940(v3[85]) && *(__int16 *)(v3[85] + 1140) == *(_DWORD *)a1;
   ```
   当 `owner->client + 1140 == missile->s.number` 时直接进入 `sub_837990`，跳过常规制导 `sub_837D50`；清理时 `sub_832700` 将 `*(client + 1140) = 1023` 并清除 `*(client + 16) &= ~0x200u`。

### 3.2 `sub_837990`（被 `linktomissile` 挂载的导弹飞行与 `"missile_boost"`）

**【确认】** 在 `sub_837990` 中：
1. **初始延迟**：`sub_6A9EB0` 按 `projectileSpeed`（`remote_missile_missile_mp` 为 `10`）设初速并加 `20..50 ms` 延迟；延迟结束后进入 `sub_837990`。
2. **每帧速度控制（完全硬编码，不读 `projectileSpeed` 与 `maxSteeringAccel`）**：
   - 取 `missile + 60`（`s.lerp.apos.trBase`）的前向向量 `forward` 与前向投影速度 `v5`；
   - **Coasting 模式（`*(missile + 588) & 8`）**：强制设为 **`750.0`** u/s；
   - **Boost 加速触发**：按键位 `(*(owner->client + 21552) & 0x100000) != 0` 且 `(flags & 4) == 0` 且 `(flags & 1) != 0` 且 `6000.0 - v5 > 500.0` 时，置 `flags |= 4`，触发实体事件 `111` 与 0 参数 GSC notify `"missile_boost"`，速度升至 **`6000.0`** u/s；
   - **正常巡航加速**：向 **`3000.0`** u/s 逼近（低于 3000 每帧 `+100.0`，高于 3000 每帧 `-25.0`），然后 `pos += forward * v5 * 0.05`。

### 3.3 转向、`maxSteeringAccel` 与 `projIgnitionDelay`

1. **鼠标/视角输入驱动 `missile + 60`**：【确认】`sub_837990` 不读输入，仅消费 `missile + 60`；【推断】由 `ClientThink`/`Pmove`（相关子函数「现有反编译没覆盖」）写入 `missile + 60`。
2. **`maxSteeringAccel`（`WeaponDef + 1908`）**：【确认】`sub_837990` 不读取它；仅未挂载的 Hellfire 自动制导分支（`sub_837780` / `sub_8339A0`）及独立的 `TVGuided` 分支（`sub_837D50`）读取它。
3. **`projIgnitionDelay`（`WeaponDef + 1912`）**：【确认】仅复制到客户端表现结构（`sub_72C260`）以及用于 `Javelin` (`case 3`) 飞行计时（`sub_834CC0`）；Hellfire 服务端飞行不读它。

### 3.4 IDA Headless 复现参考命令

```powershell
# 在 IDA Pro 9.3 (idalib) 环境下对本地副本 <REA_PROJ>\t6mp.exe 只读反编译
& "<IDA_PYTHON>" "tools\MW3Port\research\launchers\ida_decompile.py" "<REA_PROJ>\t6mp.exe" 0x00609c70 0x00471ce0 0x008495a0 --callers --callees --out "%TEMP%\t6_linktomissile_extra.c"
```

---

## 4. 引擎 `sub_644AB0` 实际压栈的 `waittill` 参数签名（【确认】）

引擎 GSC VM 参数栈为后进先出，各事件完整签名如下：
- **`"missile_fire"`**（`sub_6A9EB0`，3 参数）：`self waittill( "missile_fire", missile, weaponname, target );`
- **`"weapon_fired"`**（`sub_64E7E0`，1 参数）：`self waittill( "weapon_fired", weaponname );`
- **`"grenade_fire"`**（`sub_458170`，2 参数；当 `projectileActivateDist > 0` 时改为 `"grenade_launcher_fire"`）：`self waittill( "grenade_fire", grenade, weaponname );`
- **`"missile_boost"`**（`sub_837990`，0 参数）：`self waittill( "missile_boost" );`

---

## 5. BO2 原版 `common_mp` 中非默认制导武器清单（【确认】）

扫描 BO2 原版 `common_mp.ff` 全部 **172** 个武器文件：
- **`tvguided` 字段**：全部 172 个均为 `0`。
- **`guidedMissileType != None`**：共 **13** 个（仅有 `Ballistic`、`Drone`、`Hellfire`、`Javelin`、`Sidewinder`；没有 `WireGuided`、`TVGuided` 或 `HeatSeeking`）：

| 武器名 | `weaponType` | `weaponClass` | `guidedMissileType` | `tvguided` | `projectileSpeed` | `maxSteeringAccel` | `projIgnitionDelay` | `projectileLifetime` | `requireLockonToFire` |
|---|---|---|---|---|---|---|---|---|---|
| `airstrike_mp` | `bomb` | `grenade` | `Ballistic` | `0` | `600` | `3000` | `0` | `20` | `0` |
| `crossbow_mp` | `projectile` | `rifle` | `Ballistic` | `0` | `4500` | `3000` | `0` | `30` | `0` |
| `fhj18_mp` | `projectile` | `rocketlauncher` | `Sidewinder` | `0` | `3000` | `10000` | `0` | `15` | `1` |
| `heli_gunner_rockets_mp` | `projectile` | `turret` | `Javelin` | `0` | `1500` | `4000` | `0` | `15` | `0` |
| `knife_ballistic_mp` | `projectile` | `pistol` | `Ballistic` | `0` | `2180` | `3000` | `0` | `30` | `0` |
| `missile_drone_projectile_mp` | `projectile` | `rocketlauncher` | `Drone` | `0` | `200` | `50` | `0` | `25` | `0` |
| `missile_swarm_projectile_mp` | `projectile` | `rocketlauncher` | `Drone` | `0` | `1500` | `1000` | `1` | `60` | `0` |
| `planemortar_mp` | `bomb` | `grenade` | `Ballistic` | `0` | `9999` | `3000` | `0` | `30` | `0` |
| `remote_missile_bomblet_mp` | `projectile` | `turret` | `Hellfire` | `0` | `5000` | `4000` | `0` | `15` | `0` |
| `remote_missile_missile_mp` | `projectile` | `rocketlauncher` | `Hellfire` | `0` | `10` | `3000` | `500` | `10` | `0` |
| `remote_mortar_missile_mp` | `projectile` | `rocketlauncher` | `Javelin` | `0` | `1200` | `3400` | `400` | `6` | `0` |
| `smaw_mp` | `projectile` | `rocketlauncher` | `Sidewinder` | `0` | `2500` | `3000` | `0` | `7` | `0` |
| `straferun_rockets_mp` | `projectile` | `turret` | `Sidewinder` | `0` | `5000` | `4000` | `0` | `15` | `0` |
