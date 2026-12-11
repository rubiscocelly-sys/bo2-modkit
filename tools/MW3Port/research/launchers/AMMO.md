# MW3（IW5）与 BO2（T6）发射器弹药字段语义与实算对比（AMMO）

> 分析对象（纯静态逆向）：
> - MW3：`<REA_PROJ>\iw5mp.exe.i64`（`<MW3_GAME>\iw5mp.exe` 副本）、`<IW5_DIR>\weapons\iw5_xm25_mp`、`<IW5_DIR>\weapons\m320_mp`
> - BO2：`<REA_PROJ>\t6mp.exe.i64`（`<BO2_GAME>\games\t6mp.exe` 副本）、本地构建产物 `work/xm25/base/weapons/xm25mw3_mp`、`work/m320/base/weapons/m320mw3_mp`、[`build_mod.py`](../../build_mod.py)

---

## 一、核心结论摘要

1. **在 `ammoCountClipRelative = 0` 时（BO2 所有发射器/榴弹与 MW3 的全部武器均等效此模式），MW3 与 BO2 对 `clipSize` / `startAmmo` / `maxAmmo` 的语义完全一致**：
   - **`startAmmo` = 初始总弹数上限（`弹匣 + 备弹`）**。首次拿到武器时会先加 `startAmmo` 进备弹，再自动从备弹抽最多 `clipSize` 装进弹匣，剩余作为出生备弹。
   - **`maxAmmo` = 仅备弹上限（reserve / stock cap，不含弹匣内已装填部分）**。`Add_Ammo` 会在装弹进弹匣之后把剩余备弹截断到 `maxAmmo`；`giveMaxAmmo` 只把**备弹**补到 `maxAmmo`。因此**满载总弹数（弹匣已满 + 补满备弹）= `clipSize + maxAmmo`**（只要 `clipOnly = 0` 且未走 `sharedAmmoCap`）。
2. **XM25**：MW3 原版（`4 / 6 / 6`）与 BO2 现版（`4 / 6 / 6, ammoCountClipRelative=0`）计算结果完全相同，都是 **出生 `4 + 2`（共 6 发）、补满 `4 + 6`（共 10 发）**。不存在「BO2 对 XM25 倍率算错」的引擎差异。
3. **M320**：MW3 原版是 `clip=1 / start=2 / max=1`（**出生 `1 + 1`、补满 `1 + 1`**）；BO2 移植版在 [`build_mod.py`](../../build_mod.py) 把 `maxAmmo` 覆写为 `3`（`startAmmo` 仍为 `2`），导致现在是 **出生 `1 + 1`（共 2 发）、补满 `1 + 3`（共 4 发）**——要严丝合缝复现 MW3 原版数字，需改为 **`1 / 2 / 1`**（`ammoCountClipRelative=0`）。

---

## 二、MW3（`iw5mp.exe`）弹药计算机制

### 1. `WeaponDef` 关键偏移与读取函数

- **`clipSize`** (`WeaponCompleteDef+84`)：由 `BG_GetClipSize` = `sub_4CF190`（`0x4CF190`）读取，按配件加减/倍率处理。
- **`startAmmo`** (`WeaponDef+528`)：由 `sub_560070`（`0x560070`，被 GSC `weaponstartammo` 包装函数 `sub_5FD4E0` 调用）直接返回整数（无 `clipSize` 乘法）。
- **`maxAmmo`** (`WeaponDef+548`)：由 `sub_51AAE0`（`0x51AAE0`，被 GSC `weaponmaxammo` 包装函数 `sub_5FD540` 调用）直接返回整数（无 `clipSize` 乘法）。
- **`sharedAmmoCap` / `sharedAmmoCapIndex`** (`WeaponDef+564` / `WeaponDef+560`)：由 `BG_GetMaxPickupableAmmo` = `sub_4C7170`（`0x4C7170`）使用：
  ```c
  // sub_4C7170 @ 0x4C7170
  v7 = dword_8DDF18[(unsigned __int8)v6]; // WeaponDef*
  if ( *(int *)(v7 + 560) >= 0 )           // sharedAmmoCapIndex >= 0
    return *(_DWORD *)(v7 + 564);          // sharedAmmoCap
  if ( sub_492C00(a2, a3) )                // clipOnly (WeaponDef+1914)
    return sub_4CF190(a1, a2, a3);         // BG_GetClipSize
  ...
  return sub_51AAE0(v11, a3);              // maxAmmo (WeaponDef+548)
  ```
  对 `iw5_xm25_mp` 和 `m320_mp`，`sharedAmmoCapName` 为空（`index < 0`）且 `clipOnly = 0`，因此上限直接走 `maxAmmo`。

### 2. 出生拿枪 / `giveWeapon` / `giveStartAmmo` / `giveMaxAmmo` 路径

- **GSC `giveWeapon` (`sub_5E46E0` @ `0x5E46E0`)** 调用 `G_GivePlayerWeapon` (`sub_53A8F0` @ `0x53A8F0`)，随后调用 **`G_GiveStartAmmo` (`sub_5E4440` @ `0x5E4440`)**（`hadWeapon` 为 `0` 或 `1`）；**GSC `giveStartAmmo` (`sub_5E5150` @ `0x5E5150`)** 也直接调用 `sub_5E4440(ent, weapIdx, 0)`。
- **`sub_5E4440` 与缺口计算 `sub_5E4210` (`0x5E4210`)**：
  ```c
  // sub_5E4210 @ 0x5E4210 (返回还需要补足到 startAmmo 的发数)
  // v29 = ps 备弹槽(ps+916)中同类弹药，扣掉同弹药组其它武器还欠 startAmmo 的部分
  // v19 = ps 弹匣槽(ps+1036)中主手弹匣数 (+ akimbo 副手弹匣)
  // v20 = v19 + v29;
  return sub_560070(v21, a3) - v20; // startAmmo - (当前弹匣 + 当前备弹)
  ```
  由此确认：**`startAmmo` 是包含弹匣在内的「初始总量上限」**。首次获得武器时，当前 `clip + reserve = 0`，返回 `amount = startAmmo`。
- **`Add_Ammo` (`sub_44EF40` @ `0x44EF40`)**：
  ```c
  // sub_44EF40 @ 0x44EF40 (a5 = autoFill；首次拿枪时 a5 = (hadWeapon == 0) = 1)
  v43 = sub_4C7170(ps, weap, isAlt, 0);    // 备弹上限 = maxAmmo
  sub_43E8B0(ps, ammoIdx, a4);             // reserve[ammoIdx] += a4 (先把 startAmmo 全加到备弹)
  if ( (a5 || clipOnly) && (sub_443C00(ps, weap, isAlt), clipOnly) ) {
    sub_560540(ps, weap, isAlt, 0);        // clipOnly 时清空备弹
  } else {
    // 若 a5==1，上一行 if 的 LHS 已执行 sub_443C00(Fill_Clip)：
    // 把 min(clipSize - clip, reserve) 从备弹移入弹匣(ps+1036)！
    if ( reserve[ammoIdx] > v43 )          // 仅对「填完弹匣后剩余的备弹」做截断！
      sub_560540(ps, weap, isAlt, v43);    // reserve[ammoIdx] = maxAmmo
  }
  ```
  结论很明确：
  - 出生时：先放入 `startAmmo` 到备弹，再填 `min(clipSize, startAmmo)` 进弹匣；若剩余 `startAmmo - clipSize > maxAmmo`，剩余备弹会被截成 `maxAmmo`。
- **GSC `giveMaxAmmo` (`sub_5E51F0` @ `0x5E51F0`)**：
  ```c
  // sub_5E51F0 @ 0x5E51F0
  v7 = sub_4C7170(ps, weap, isAlt, 0);     // maxAmmo
  v11 = reserve[ammoIdx];                  // 只读取备弹槽(ps+916)，不计弹匣！
  v12 = v7 - v11;
  if ( v12 > 0 )
    sub_44EF40(ent, weap, isAlt, v12, 0);  // autoFill = 0：只加进备弹，不重填弹匣
  ```
  由此确认：**`maxAmmo` 是「备弹上限」**。`giveMaxAmmo` 或地面拾取弹药把备弹补到 `maxAmmo`，因此满载时总量为 `clipSize + maxAmmo`。
- **MW3 Perk / GSC 补充**：`iw5mp.exe` 的上述 C++ 函数中**没有**检查 `specialty_extraammo`（perk 表 `off_8ADB58` idx 7）。在 IW5 `_class.gsc` 中，只有持有 `specialty_extraammo`（且副武器 `getWeaponClass != "weapon_projectile"`）时才会在出生额外调用 `giveMaxAmmo`。

---

## 三、BO2（`t6mp.exe`）与 Plutonium GSC 弹药机制

### 1. `WeaponDef` / `WeaponVariantDef` 关键偏移与核心函数

- **`ammoCountClipRelative`**（`WeaponDef+993`，即 `VariantDef+0x6ad`）：是否按「弹匣数」折算。
  - **常规枪械**（如 `tar21_mp`）设为 `1`，`startAmmo` / `maxAmmo` 乘以 `clipSize`。
  - **所有发射器 / 榴弹**（`smaw_mp`, `usrpg_mp`, `fhj18_mp`, `m32_mp`, `gl_hk416_mp`, 以及移植的 `xm25mw3_mp`, `m320mw3_mp`）全部为 **`0`**，直接按**单发数量**计算。
- **`BG_GetClipSize` (`sub_5B4410` @ `0x5B4410`)**：读取 `VariantDef+476`（`clipSize`）。
- **`BG_WeaponMaxAmmo` (`sub_574AC0` @ `0x574AC0`)**：
  ```c
  // sub_574AC0 @ 0x574AC0
  v1 = sub_5225F0(a1); // WeaponDef*
  if ( *(_BYTE *)(v1 + 993) ) // ammoCountClipRelative
    return *(_DWORD *)(v1 + 972) * sub_5B4410(a1);
  else
    return *(_DWORD *)(v1 + 972); // maxAmmo (WeaponDef+972)
  ```
- **备弹上限函数 `sub_4CD3F0` (`0x4CD3F0`)**：若 `sharedAmmoCapIndex >= 0`（`WeaponDef+984`）返回 `sharedAmmoCap`（`+988`），否则对同弹药类型武器汇总 `sub_574AC0`；单独发射器直接等于 `maxAmmo`。
- **起始缺口计算 `sub_821D90` (`0x821D90`)**：
  ```c
  // sub_821D90 @ 0x821D90
  v4 = sub_471050(ps, weap);               // 当前备弹 (ps+1004)
  v15 = sub_6B9180(ps, weap) + v4;         // 当前弹匣 (ps+1064) + 当前备弹
  ... // 若同弹药组有其它武器，按其 startAmmo 调整 v15
  v9 = sub_5225F0(weap);
  if ( *(_BYTE *)(v9 + 993) )              // ammoCountClipRelative
    return *(_DWORD *)(v9 + 968) * sub_5B4410(weap) - v15;
  else
    return *(_DWORD *)(v9 + 968) - v15;    // startAmmo (WeaponDef+968) - (弹匣 + 备弹)
  ```
  当 `ammoCountClipRelative = 0` 时，**`startAmmo` 同样是「初始总量（弹匣 + 备弹）」**。

### 2. BO2 / Plutonium GSC 调用链与 `Add_Ammo` (`sub_67AE70`)

在 `t6mp.exe` 方法表 `0xC726A8..0xC72A00` 中：
- **`giveWeapon`** (`0xC726A8`, id `0x325`) -> `PlayerCmd_GiveWeapon` (**`sub_409680`** @ `0x409680`)：先调 `G_GivePlayerWeapon` (`sub_568780` @ `0x568780`)，再调 **`sub_821EC0(weap, hadWeapon)`**（`0x821EC0`）。
- **`giveStartAmmo`** (`0xC729D8`, id `0x324`) -> **`loc_432420` (`0x432410..0x432463`)**：确认玩家持有武器后，以 `a3 = 0` (`hadWeapon=0`) 直接调用 **`sub_821EC0`**。
  - `sub_821EC0` 先调用 `sub_821D90` 计算缺口（首次拿枪 = `startAmmo`），再调用 **`Add_Ammo` (`sub_67AE70` @ `0x67AE70`, `a4 = (hadWeapon == 0) = 1`)**：
    1. `v8 = sub_4CD3F0(ps, weap, 0)`（备弹上限 = `maxAmmo`）；
    2. `sub_6BF780(ps, weap, amount)` 把 `startAmmo` 加进备弹 (`ps+1004`)；
    3. 因 `a4 == 1`，执行 `sub_5E9AD0` (`Fill_Clip` @ `0x5E9AD0`)：从 `ps+1004` 抽走 `min(clipSize - clip, stock)` 放入 `ps+1064` 弹匣；
    4. 随后检查 `if (stock > v8) sub_482320(ps, weap, v8)`，**把剩余备弹截断到 `maxAmmo`**（若 `startAmmo - clipSize > maxAmmo`，多出的备弹在出生阶段就会被吞掉）。
- **`giveMaxAmmo`** (`0xC729F0`, id `0x322`) -> **`sub_554440` (`0x554440`)**：
  ```c
  // sub_554440 @ 0x554440
  v8 = sub_4CD3F0(ps, weap, 0);            // maxAmmo
  result = sub_471050(ps, weap);           // 当前备弹 (ps+1004)，不含弹匣！
  v9 = v8 - result;
  if ( v9 > 0 )
    return sub_67AE70(ent, weap, v9, 0);   // autoFill = 0：仅补备弹到 maxAmmo
  ```

### 3. BO2 的 `statstable.csv`、Perk 与 Scavenger 检查

1. **`statstable.csv`**：`mp/statstable.csv` 在 `t6mp.exe` 中仅用于前端菜单/CAC/解锁查表（例如 UI Lua 函数 `GetMaxAmmoForItem` 注册于 `sub_494D50` @ `0x9735B0`）；`sub_574AC0`、`sub_4CD3F0`、`sub_821D90`、`sub_67AE70`、`sub_554440` **均不读取 `statstable.csv`**，不会因行号（如 `xm25mw3` 的 row `122`、`m320mw3` 的 row `56`）改变发射器弹药。
2. **`specialty_extraammo`**：在 perk 表 `off_10496E0` 中仍占位在 **idx 13**（`0x1049714`），但在 `t6mp.exe` 全部弹药/装弹函数中均**未被读取**。虽然原版 `_class.gsc` 与 `ranked.gsc` 保留了 `hasperk("specialty_extraammo")`，但 BO2 原版多人模式 `statstable.csv` 已无此 Perk。
3. **地面拾弹与 Scavenger (`specialty_scavenger`, perk idx 53)**：
   - 地面直接捡同武器弹药走 `sub_830770` -> `sub_67AE70(..., a4=0)`，备弹上限受 `sub_4CD3F0`（`maxAmmo`）控制；带 Scavenger 走 GSC `_weapons::scavenger_think`（按 `int(weaponclipsize(w) * perk_scavenger_clip_multiplier)` 给备弹补一整个弹匣并截断到 `weaponmaxammo(w)`，默认倍率 `1.0`，见 `sub_5B5DE0`）。

---

## 四、XM25 / M320 实算数字对照表

已核对实际源文件字段（均为 `ammoCountClipRelative = 0`）：
- MW3 `<IW5_DIR>\weapons\iw5_xm25_mp`：`clipSize=4, startAmmo=6, maxAmmo=6`
- BO2 现版 `xm25mw3_mp`：`clipSize=4, startAmmo=6, maxAmmo=6, ammoCountClipRelative=0`
- MW3 `<IW5_DIR>\weapons\m320_mp`：`clipSize=1, startAmmo=2, maxAmmo=1`
- BO2 现版 `m320mw3_mp`（来自 [`build_mod.py`](../../build_mod.py) 覆写）：`clipSize=1, startAmmo=2, maxAmmo=3, ammoCountClipRelative=0`

| 武器 | 版本 / 状态 | `clipSize` | `startAmmo` | `maxAmmo` | `ammoCountClipRelative` | 出生 (`弹匣 + 备弹`) | 出生总量 | `giveMaxAmmo`/补满 (`弹匣 + 备弹`) | 满载总量 | 说明 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **XM25** | MW3 原版 | 4 | 6 | 6 | N/A | **4 + 2** | **6** | **4 + 6** | **10** | `6` 全进备弹，装填 `4` 进弹匣剩 `2` |
| **XM25** | BO2 现版 | 4 | 6 | 6 | 0 | **4 + 2** | **6** | **4 + 6** | **10** | 与 MW3 原版数学上完全一致 |
| **XM25** | **BO2 复现 MW3 原版建议** | **4** | **6** | **6** | **0** | **4 + 2** | **6** | **4 + 6** | **10** | **保持现状即可；无需换算** |
| **M320** | MW3 原版 | 1 | 2 | 1 | N/A | **1 + 1** | **2** | **1 + 1** | **2** | 出生即满载，无多余备弹空间 |
| **M320** | BO2 现版（`build_mod.py`） | 1 | 2 | 3 | 0 | **1 + 1** | **2** | **1 + 3** | **4** | `startAmmo=2` 导致出生仍是 `1+1`，仅上限变 `1+3` |
| **M320** | **BO2 复现 MW3 原版建议** | **1** | **2** | **1** | **0** | **1 + 1** | **2** | **1 + 1** | **2** | 把 `maxAmmo` 从 `3` 改回 **`1`** |

> [!NOTE]
> 1. **XM25**：MW3 原版裸装多人 XM25 的 `iw5_xm25_mp` 确实就是 `startAmmo=6`（即 `4 + 2` 出生）；只有 `giveMaxAmmo` / 拾包后才到 `4 + 6`。若希望出生即 `4 + 4` 或 `4 + 6`，分别对应 `startAmmo=8` 或 `startAmmo=10`（保持 `maxAmmo=6`）。
> 2. **M320**：若本意是复现 MW3 原版，应设为 `'startAmmo': '2', 'maxAmmo': '1'`；若本意是出生 `1 + 3`，则需 `'startAmmo': '4', 'maxAmmo': '3'`。

---

## 五、未完全验证 / 不确定之处

1. 以上所有数字均由 `iw5mp.exe` 与 `t6mp.exe` 的静态反编译逻辑结合武器文本推导。
2. 若服务端加载了覆写 `giveWeapon`/`spawnPlayer` 的第三方 GSC，可能会在出生后追加调用 `giveMaxAmmo` 或 `setWeaponAmmoStock`。
3. BO2 `GetMaxAmmoForItem` (`0x9735B0`) 属于前端 LUI 注册表回调函数，仅用于前端界面显示，不参与局内实体弹药计算。
