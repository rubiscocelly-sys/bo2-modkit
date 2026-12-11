# MW3（IW5）与 BO2（T6）发射器弹道逆向研究与移植参数报告

> **分析范围声明**：全程仅对可执行文件副本（`<REA_PROJ>\`，通过 `BO2_REA_PROJ` 配置）做 IDA Pro 9.3 静态反编译分析，并结合两代游戏原始武器文本与 Python 校验脚本进行推导。

---

## 1. 样本与工具校验

| 目标 | 原始路径 | 副本 / 校验结果 |
|---|---|---|
| **MW3 (`iw5mp.exe`)** | `<MW3_GAME>\iw5mp.exe` | 副本 `<REA_PROJ>\iw5mp.exe`（5,155,480 B，SHA256 `81FE87885BD8831BE3C2C65D4E6B6789C9A26A186377E20C7354A95C93289596`）。 |
| **BO2 (`t6mp.exe`)** | `<BO2_GAME>\games\t6mp.exe` | 副本 `<REA_PROJ>\t6mp.exe`（SHA256 `770318175F0161AA7A1FF0F9A5530336836A99E72900D7608A63973E56004ADF`）。 |
| **Plutonium 加载确认** | `plutonium-bootstrapper-win32.exe` | 资产池地址（`0x0164B9F0`、`0x0150E9E0`、`0x0324A958`）与 `games\t6mp.exe` 完全吻合；静态字符串扫描未见改写 `projectileSpeedUp` 或发射器物理公式的迹象。 |
| **武器文本与参考库** | `<IW5_DIR>\weapons\`（772 字段）<br>`tools/WeaponForge/vanilla/weapons/`（1027 字段，本地导出） | 已对照全部 8 个 MW3 发射器/榴弹及 BO2 原版 `smaw_mp`、`usrpg_mp`、`fhj18_mp`、`m32_mp`、`gl_hk416_mp`、`crossbow_mp`。 |

---

## 2. MW3（`iw5mp.exe`）发射器与榴弹弹道机制

### 2.1 开火分发路径：`FireWeapon` (`sub_4C39D0`, `0x004c39d0`)

`sub_4C39D0` 通过 `sub_40FCD0` (`0x0040fcd0`) 读取 `WeaponDef+44` (`weapType`)，枚举表位于 `0x008ade8c`：
`0=none, 1=bullet, 2=grenade, 3=projectile, 4=riotshield, ...`

当 `weapType == 3` (`projectile`) 时，调用 `sub_4EBC30` (`0x004ebc30`) 读取 `WeaponDef+48` (`weapClass`，`0x008adea0` 起：`0=rifle ... 6=grenade, 7=rocketlauncher`)：

1. **`weapClass == 6` (`grenade`，如 `m320_mp`、`gl_mp`)**：
   - 调用 `sub_442E20` (`0x00442e20`) -> `sub_414510` (`G_FireGrenade`, `0x00414510`) -> `sub_4F0890` (`0x004f0890`)。
2. **`weapClass != 6`（即 `7=rocketlauncher`，包含 `iw5_smaw_mp`、`rpg_mp`、`javelin_mp`、`stinger_mp`、`iw5_xm25_mp`、`at4_mp`）**：
   - 调用 `sub_41C2B0` (`0x0041c2b0`, 先计算瞄准锥角散布并归一化方向 `a4`) -> `sub_4BC680` (`G_FireRocket`, `0x004bc680`)。

### 2.2 关键字段在 MW3 中的真实计算方式

#### (1) `projectileSpeed`、`projectileSpeedUp`、`projectileSpeedForward`

`sub_4AAE40` (`0x004aae40`) 会同时读出 `WeaponDef+1276` (`projectileSpeed`) 和 `WeaponDef+1280` (`projectileSpeedUp`) 到局部输出指针，但两条分支的处理**截然不同**：

- **火箭发射器分支 `G_FireRocket` (`sub_4BC680` @ `0x004bc680`)**：
  ```c
  *(_DWORD *)(v7 + 12) = 2; // trType = 2 (TR_LINEAR, 无重力)
  if ( v14 >= *(float *)(LODWORD(v15) + 1296) ) // timeToAccelerate <= 0
  {
    v18 = (float)v29; // v29 = projectileSpeed
    *(float *)(v7 + 36) = *a4 * v18;
    *(float *)(v7 + 40) = a4[1] * v18;
    v14 = v18 * a4[2];
  }
  *(float *)(v7 + 44) = v14;
  ```
  **核心结论**：`G_FireRocket` 虽然读出了 `projectileSpeedUp`，但**后续完全丢弃不用**，也**不读取 `projectileSpeedForward`**。因此 MW3 武器文本中 `iw5_smaw_mp`、`rpg_mp`、`stinger_mp`、`javelin_mp` 里的 `projectileSpeedUp=500` 以及 `iw5_xm25_mp` 里的 `projectileSpeedUp=1000` 在 MW3 实机里均是**死字段（完全无效）**，火箭出膛永远严格朝准星（加散布）方向飞行。

- **榴弹发射器分支 `sub_442E20` (`0x00442e20`) -> `sub_4F0890` (`0x004f0890`)**：
  ```c
  sub_4AAE40(..., &a3, &v9); // a3 = projectileSpeed, v9 = projectileSpeedUp
  v7 = (float)a3;
  v10 = *v3 * v7;
  v11 = v3[1] * v7;
  v12 = v7 * v3[2] + (double)v9; // Z 轴叠加 projectileSpeedUp
  result = sub_414510(a1, v3 + 9, &v10, a2, 0, 0);
  *((_DWORD *)result + 97) |= 0x20000u; // 禁用失稳标志
  if ( playerVelocity ) { /* 按投影比例叠加玩家速度 */ }
  ```
  `sub_4F0890` 将弹体轨迹设为 **`*(_DWORD *)(a1 + 12) = 5` (`TR_GRAVITY`)**。同样不读取 `projectileSpeedForward`。

#### (2) `projectileActivateDist`、`timeToAccelerate`、`projectileCurvature`、`projectileLifetime`

- `projectileActivateDist` (`WeaponDef+1288`)：最小解除保险距离（CoD unit，1 unit = 1 inch = `0.0254 m`）。弹体飞行累计路程小于该值前撞击不引爆（如 `m320_mp=330` ≈ 8.38 m，`iw5_xm25_mp=175` ≈ 4.44 m；火箭均为 `0`）。
- `timeToAccelerate` (`WeaponDef+1296`)：若 `> 0`，`trDelta` 初始为 0，随后在 `sub_5F3C00` 内按加速度逐步加速至 `projectileSpeed`（6 把 MW3 武器均为 `0`）。
- `projectileCurvature` (`WeaponDef+1300`)：若 `> 0`，飞行过程中施加随机横向加速度（6 把武器均为 `0`）。
- `projectileLifetime` (`WeaponDef+1292`)：弹体最大存活时间（秒），超时销毁（RPG `5` s，SMAW/Stinger `7` s，M320/XM25/Javelin `30` s）。

#### (3) 火箭是否受重力 & RPG-7 飞一段后「下坠/乱飘」的真正原因

在轨迹求值函数 `BG_EvaluateTrajectory` (`sub_4DEEE0`, `0x004deee0`) 中：
- `case 2` (`TR_LINEAR`)：`pos = trBase + dt * trDelta`，**重力加速度为 0**。
- `case 5 / 6` (`TR_GRAVITY`)：`pos = trBase + dt * trDelta - (0, 0, 0.5 * 800 * dt^2)`（固定重力 `800` unit/s²）。

**RPG-7 在 MW3 中并不受重力**，它的「飞一段后往下掉/乱飘」完全由 **`Missile_Destabilize` (`sub_5F29E0`, `0x005f29e0`)** 控制：
1. 开火时 `sub_4BC680` 读取 `destabilizeDistance` (`WeaponDef+1716`)，按公式算出首次触发延时：
   $$\text{delay (ms)} = \frac{\text{destabilizeDistance}}{\text{projectileSpeed}} \times 1000.0$$
   对 `rpg_mp`：`500 / 1600 * 1000 = 312.5 ms`（约 12.7 m 后开始）。
2. 每帧 `G_RunMissile` (`sub_5F3E30`) 检查 `weapClass == 7`、`guidedMissileType == 0` 且 `(flags & 0x20000) == 0`，满足即调用 `sub_5F29E0`。
3. 延时到达后，`sub_5F29E0` 读取 `destabilizationCurvatureMax` (`7` °/s) 和 `destabilizationRateTime` (`0.4` s)，每 `0.4 s` 在 `[-7, +7] °/s` 内随机生成偏转角速率重设速度。
4. `iw5_smaw_mp` 因 `guidedMissileType = Sidewinder` (`2 != 0`)，被 `sub_5F3E30` 跳过失稳，因此 SMAW 弹道是稳定直线（仅受 `adsSpread=0.5`）。

#### (4) 榴弹类（M320、XM25）的弹道差异

- **M320 (`m320_mp`)**：`weaponClass = grenade (6)`，走 `sub_442E20 -> sub_4F0890`，`trType = 5`（重力 `800` unit/s²），`vel = dir * 2400 + (0, 0, 10)`，关闭失稳。20 m 处约下坠 `1.09 m`（`43.1 u`），40 m 处约下坠 `4.37 m`（`172.2 u`）。
- **XM25 (`iw5_xm25_mp`)**：在 MW3 文本中是 **`weaponClass = rocketlauncher`** + `isAirburstWeapon = 1`！因此它在 MW3 实机走 `G_FireRocket` (`TR_LINEAR` **无重力**)，忽略 `projectileSpeedUp=1000`，以 `2500` u/s 沿准星平飞，直到 `2000 u (50.8 m)` / `0.8 s` 后才触发 `3 °/s` 轻微失稳。

---

## 3. BO2（`t6mp.exe`）字段机制与常见移植坑

### 3.1 `WeaponVariantDef` 与 `WeaponDef` 偏移表 (`0x0104c734`)

`t6mp.exe` 自 `0x0104c734` 起以 12 字节步长存储 1030 个武器文本字段名及 `WeaponVariantDef` 偏移；运行时通过 `sub_5225F0` 获得的 `WeaponDef*` 偏移恒等于 `VariantDef 偏移 - 716`：

| 字段名 | VariantDef 偏移 | WeaponDef 偏移 | 类型 | 实际使用者 |
|---|---|---|---|---|
| `projectileSpeed` | `0x990` (2448) | `+1732` (`0x6C4`) | int | `sub_6A9EB0` (火箭) / `sub_4D93A0` (榴弹枪) / `sub_6AEA00` (手雷) |
| `projectileSpeedUp` | `0x994` (2452) | `+1736` (`0x6C8`) | int | **三者皆加到世界 Z 轴初速** |
| `projectileSpeedRelativeUp` | `0x998` (2456) | `+1740` (`0x6CC`) | int | **仅 `sub_6AEA00` (`weaponType=grenade/mine`) 与 HUD 预测使用；火箭与枪挂榴弹均忽略** |
| `projectileSpeedForward` | `0x99C` (2460) | `+1744` (`0x6D0`) | int | **仅 `sub_6AEA00` 与 HUD 预测使用；火箭与枪挂榴弹均忽略** |
| `projectileTakeParentVel` | `0x9A0` (2464) | `+1748` (`0x6D4`) | float | 仅载具炮塔开火 `sub_6C7D30` 使用 |
| `projectileActivateDist` | `0x9A4` (2468) | `+1752` (`0x6D8`) | int | `sub_4DDB70` 累计飞行距离，`sub_835E90` 判定引信激活 |
| `projectileLifetime` | `0x9A8` (2472) | `+1756` (`0x6DC`) | float | `sub_838970` 计算超时自毁时间 |
| `timeToAccelerate` | `0x9AC` (2476) | `+1760` (`0x6E0`) | float | `sub_6A9EB0` / `sub_8383D0` 火箭延时加速与制导启用延迟 |
| `projectileCurvature` | `0x9B0` (2480) | `+1764` (`0x6E4`) | float | `sub_6A9EB0` / `sub_8383D0` 横向弯曲加速度 |
| `guidedMissileType` | `0xA3C` (2620) | `+1904` (`0x770`) | enum | `0=None, 1=Sidewinder, 2=Hellfire, 3=Javelin, 4=Ballistic, ...` |
| `projIgnitionDelay` | `0xA44` (2628) | `+1912` (`0x778`) | int | 客户端点火特效延迟与 Javelin 点火延迟 (`sub_834CC0`) |
| `destabilizationRateTime` | `0xBBC` (3004) | `+2288` (`0x8F0`) | float | `sub_833530` 扰动刷新周期（秒）；为 `0` 时关闭失稳 |
| `destabilizationCurvatureMax` | `0xBC0` (3008) | `+2292` (`0x8F4`) | float | `sub_833530` 最大偏转角速率（°/s） |
| `destabilizeDistance` | `0xBC4` (3012) | `+2296` (`0x8F8`) | int | `sub_6A9EB0` 计算失稳启动延时 `(dist / speed) * 1000` |

> **关于 `gravityScale`**：武器解析表 `0x0104c734` 中无此字段，BO2 武器文本不支持独立缩放重力；所有受重力弹体统一受 `bg_gravity`（默认 `800` unit/s²）控制。

### 3.2 `FireWeapon` (`sub_64E7E0`) 与三大关键差异

1. **`projectileSpeedUp = 500` 为何会大幅抬高**：
   BO2 `G_FireRocket` (`sub_6A9EB0`) 会把 `projectileSpeedUp` **直接叠加到无重力火箭的 Z 轴初速上**：
   ```c
   *(_BYTE *)(v16 + 12) = 3; // trType = 3 (TR_LINEAR, 无重力)
   *(float *)(v16 + 44) = (float)*(int *)(v10 + 1736) + (v26 * a5[2]); // 强制叠加 projectileSpeedUp!
   ```
   因此照搬 MW3 死字段 `projectileSpeedUp=500` 会导致水平瞄准时 SMAW 仰角 `+11.31°`、RPG-7 `+17.35°`、Javelin `+39.81°`，在 BO2 默认垂直 FOV 下视觉上直接向上爬升。移植火箭必须把 `projectileSpeedUp` 置 `0`。

2. **BO2 的 `Sidewinder` 也会失稳（与 MW3 不同）**：
   `G_RunMissile` (`sub_4DDB70`) 在 `guidedMissileType == 1` (`Sidewinder`) 且 `destabilizeDistance > 0`、`destabilizationRateTime > 0` 时未锁定也会触发失稳。若想要绝对直线平飞，需将 `destabilizationRateTime` 设为 `0`。

3. **榴弹必须使用 `weaponClass = grenade`（或 `guidedMissileType = Ballistic`）**：
   在 BO2 中，只有 `weaponClass == grenade`（索引 `5`，如 `gl_hk416_mp`、`m32_mp`）才会进入 `sub_4D93A0` (`Weapon_GrenadeLauncher_Fire`) -> `sub_5BFE10` 启用重力抛物线（`TR_GRAVITY`）、自动关闭失稳并支持 `projectileActivateDist` 撞击反弹/引爆；若沿用 `usrpg_mp` 的 `weaponClass=rocketlauncher`，就会变成无重力火箭。若必须保留非 `grenade` 类又想要重力抛物线，可设 `guidedMissileType = Ballistic`（索引 `4`，如原版 `crossbow_mp`）。

---

## 4. 六把 MW3 发射器在 BO2 中的字段建议表

> 所有字段名均已由 [`calc_ballistics.py`](calc_ballistics.py) 对照原版 `usrpg_mp` 及 `gl_hk416_mp` 校验。各枪均假设 `weaponType = projectile`、`projImpactExplode = 1`、`timeToAccelerate = 0`、`projectileCurvature = 0`、`projectileSpeedRelativeUp = 0`、`projectileSpeedForward = 0`、`projectileTakeParentVel = 0`。

| 武器 (BO2 建议骨架) | `weaponClass` | `guidedMissileType` | `requireLockonToFire` | `maxSteeringAccel` | `projectileSpeed` | `projectileSpeedUp` | `projectileActivateDist` | `projectileLifetime` | `destabilizeDistance` | `destabilizationCurvatureMax` | `destabilizationRateTime` | `projIgnitionDelay` | `fuseTime` | `adsSpread` | 换算与备注 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **SMAW**<br>(`smaw_mp`) | `rocketlauncher` | `Sidewinder` | `0` | `5000` | `2500` | `0` | `0` | `7` | `500` | `5` | `0.8` *(或 `0`)* | `0` | `0` | `0.5` | BO2 须把 `speedUp` 改 `0`；要 100% 笔直飞行则将 `destabilizationRateTime` 改为 `0`。 |
| **RPG-7**<br>(`usrpg_mp`) | `rocketlauncher` | `None` | `0` | `3000` | `1600` | `0` | `0` | `5` | `500` | `7` | `0.4` | `0` | `0` | `1.7` | `speedUp=0`，初速 `1600`，312.5 ms 后按 `7°/s / 0.4s` 触发随机失稳。 |
| **Javelin** *(直射火箭)*<br>(`smaw_mp` / `usrpg_mp`) | `rocketlauncher` | `None` | `0` | `3000` | `600` *(推断：直射手感可改 `1500~2000`)* | `0` | `0` | `30` | `300` *(推断：可设 `0`)* | `10` | `0.4` *(推断：不想飘可改 `0`)* | `0` | `0` | `1.7` | 直射模式去锁定与攻顶，`projIgnitionDelay=0`；速度 600 亦配合电视制导脚本默认速度。 |
| **Stinger**<br>(`fhj18_mp`) | `rocketlauncher` | `Sidewinder` | `1` | `10000` | `4000` | `0` | `0` | `7` | `400` | `7` | `0.4` | `0` *(推断：MW3 为 `500`)* | `0` | `1.7` | 对照 `fhj18_mp` 保留锁定，清 `speedUp=0`，速度用 MW3 `4000`。 |
| **XM25** *(普通榴弹)*<br>(`gl_hk416_mp` / `m32_mp`) | `grenade` | `None` | `0` | `3000` | `2500` | `10` *(推断：`0` 或 `10`)* | `175` | `30` | `2000` | `3` | `0.4` | `0` | `0` *(推断：建议 `1`)* | `0` | 改为 `weaponClass=grenade` 启用重力抛物线；**绝不可照搬 MW3 `speedUp=1000`**；`airburstWeapon=0`。 |
| **M320**<br>(`gl_hk416_mp`) | `grenade` | `None` | `0` | `3000` | `2400` | `10` | `330` | `30` | `750` | `5` | `0.4` | `0` | `0` *(推断：可设 `1`)* | `1.7` | 必须使用 `weaponClass=grenade` 恢复 MW3 抛物线弹道与 `projectileActivateDist=330`。 |

---

## 5. 可复现脚本清单

所有脚本位于 `tools/MW3Port/research/launchers/`：

- [`compare_weapon_fields.py`](compare_weapon_fields.py)：提取并对比 MW3、BO2 原版与移植端口弹道字段：
  ```powershell
  python tools\MW3Port\research\launchers\compare_weapon_fields.py
  ```
- [`pe_scan.py`](pe_scan.py)：扫描 `t6mp.exe` 武器字段解析表（`0x0104c734`，步长 12 字节）。
- [`ida_decompile.py`](ida_decompile.py) / [`query_t6_details.py`](query_t6_details.py) / [`query_iw5_details.py`](query_iw5_details.py) / [`query_t6_extra.py`](query_t6_extra.py) / [`query_iw5_extra.py`](query_iw5_extra.py) / [`query_t6_final.py`](query_t6_final.py)：需在 IDA Pro 9.3（`idalib` + Hex-Rays）环境下运行，数据库路径读取 `paths.REA_PROJ`（`BO2_REA_PROJ`）。
- [`calc_ballistics.py`](calc_ballistics.py)：计算各枪仰角、失稳延时、抛物线下坠，并校验字段键名：
  ```powershell
  python tools\MW3Port\research\launchers\calc_ballistics.py
  ```

### 未验证部分说明
- 静态分析未动态验证 Plutonium 运行时是否对弹道函数做 Hook；Javelin 直射手感与 XM25/M320 `fuseTime` 已标注为推断。
