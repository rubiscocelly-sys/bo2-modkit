---
name: bo2-weapon-camo
description: 解析与改造《黑色行动2》（T6，Plutonium）多人模式的武器迷彩（camouflage）底层资产：图案型与材质型迷彩机制、A/B 层槽位绑定、材质 5 贴图槽与 techset、假金属色板（col/spc/nml）规律、OAT 解包与打包陷阱、迷彩解锁机制及新增选项上限。用于查阅迷彩资产结构、排查贴图全黑/引用失败/纯黑层/高光过曝/解锁锁定等问题；完整生产流水线与案例见同目录的 bo2-custom-camo。
---

# BO2 武器迷彩贴图改造（底层机制与坑表）

> **分工**：本文讲**机制与坑**（迷彩两种实现、A/B 层绑定、材质/贴图规格、构建陷阱、解锁机制）。
> 从需求到验收的**生产流程**（S0–S9、验收数值口径、贴图任务书、安装与回滚）与各案例见 `skills/bo2-custom-camo/`。

相关工具与文档：
- 通用 DXT1/DXT5/BC5 编码器：`tools/Camo/shared/dxt.py`（依赖与本地解包说明见 `tools/Camo/shared/README.txt`）；
- 构建与预览脚本模板：`tools/Camo/{bluewhite,blackgold,redwhite,whitegold}/`；
- 新增迷彩选项研究（18 格 / 47 项硬上限与 Lua UI 接口）：`reference/menu_add_option.md`；
- 已完成案例：`skills/bo2-custom-camo/cases/`（`gold115_ivorypap` / `bluewhite` / `redwhite` / `blackgold` / `whitegold`）。

## 1. 链路总览

```text
<BO2_GAME>/zone/all/common_mp.ff          材质（material）、techset、贴图（image）
<BO2_GAME>/zone/all/common_patch_mp.ff    每把枪的迷彩槽绑定（camo 资产）← 关键，不在 common_mp 里
<BO2_GAME>/zone/all/patch_mp.ff           patch 新增的迷彩色板贴图 / 材质 / 缩略图 / camo 定义表
        │  Unlinker.exe --include-assets camo,material,image,stringtable,techniqueset
        ▼
camo_<枪>.json（A/B 层覆盖表）+ material json + 贴图 DDS
        │  重画 3~4 张 DDS（tools/Camo/shared/dxt.py；平坦法线用常数 BC5 块）
        ▼
ImageConverter.exe --t6 <x.dds> → <x.iwi>
        │  Linker.exe --base-folder <build> --load patch_mp.ff --load common_mp.ff mod
        ▼
<build>/zone_out/mod/{mod.ff, mod.iwd}  →  %LOCALAPPDATA%\Plutonium\storage\t6\mods\mp_<名>\
```

## 2. 机制（全部实测，别凭命名猜）

### 2.1 迷彩有两种实现

| 类型 | 数据结构 | 例子 |
|---|---|---|
| **图案型** | `camoSets[]`，每项两张图：`patternCamoImage` + `solidCamoImage`（还有 `patternScale`/`Offset`） | Devgru、ATACS、ERDL、Flecktarn、Nevada、Kawaii…（`camoSets` 共 40 组） |
| **材质型** | `camoMaterials[]`，每项含 **两层** `materials[0]` / `[1]`，各自带 `shaderConsts` 和一张「基础材质 → 迷彩材质」覆盖表 | gold、carbon、diamond、zombies、muertos、ghost、cybertron、dragon、**toxic(115)**、mystic… |

`materials[0]` / `[1]` 即 **A 层 / B 层**（通常 A = 覆盖面大的主色，B = 握把/瞄具/小件）。
两组的槽位集合**互不重叠、同时生效**，不是二选一。

### 2.2 显示名 → 内部资产名（三条表互相印证）

```text
patch_mp.ff :: mp/attachmenttable.csv   →  <id>,camo,weaponoption,<显示名key>,<camo资产名>,<序号>,<缩略图材质>,,,,0,,,,,,0,<mtx包>,,0,
patch_mp.ff :: mp/mtxitems.csv          →  <id>,<mtx包名>,...,weaponpack,<MTXWEAPON0000xxx>,...
patch_mp.ff :: mp/weaponoptions.csv     →  <id>,camo,<camo名>,<0=图案型/1=材质型>,<序号>
```

- Weaponized 115（`MPUI_W115`）→ **`camo_toxic`**，材质型序号 14，mtx 包 `mtx_weapon23`。
- 光看贴图名找不到它（没有任何资产带 `115`），必须查这三张表。
- **两张表里同一个迷彩的名字可以不同**：DLC 迷彩两表按顺序对应（Jungle Warfare = `weaponoptions` 的 `camo_mango,0,17`
  = `attachmenttable` 的 `camo_mtp` / `MPUI_MTP`；同理 snake↔viper、dayofdead↔muertos、pap↔etching；CE Digital = `camo_collectors`；
  Benjamins 两表同名）。显示名键到从 `<BO2_GAME>/zone/english/en_patch_mp.ff` 本地解包的 `english/localizedstrings/en_patch_mp.str` 查询。
- DLC 迷彩在客户端能否选到取决于 mtx 解锁状态。
- Elite Member（`MENU_DIGITAL_UNLOCK_ELITE_MEMBER_EM`）→ **`camo_elite1`，图案型 `0,15`**
  （`t6_camo_elite_pattern` / `_solid`，缩略图材质 `menu_camo_bo2_elite_pattern` → image `menu_camo_elite_pattern`）；
  解锁来自 `statsmilestones1.csv` 的 `global,digital_unlock … everyone` 行。
- **`weaponoptions.csv` 的类型和槽位可以改**（实测有效）：把 `camo_elite1,0,15` 改成 `camo_elite1,1,9`
  后，该选项在游戏中即按 `camoMaterials[9]` 渲染成双层材质型迷彩；选单位置、解锁状态不变。
- **材质型 15 个槽里 4、9、13 没有任何选项引用**（已用槽：1 2 3 5 6 7 8 10 11 12 14 15）：
  4 = `mtl_weapon_camo_zombies*`（仅 A 层；`camo_zombies` 选项走图案型 `0,24`），
  9 = `zmb_dlc2*`（悬空），13 = `3layer*` + `zmb_dlc4_alt`（A 层悬空）。
  参考迷彩案例分别使用：4 = 黑金（Jungle Warfare）、9 = 蓝白（Elite Member）与白金（Benjamins）、13 = 红白（CE Digital）；因 mod 互斥加载互不冲突，若合并进同一个 mod 需错开槽位。

### 2.3 槽位绑定在 `common_patch_mp.ff` 的 `camo, camo_<枪>`

`Unlinker --include-assets camo common_patch_mp.ff` 导出 49 个 `camo_<枪>.json`（含瞄具）。
`camoMaterials` 15 组、`camoSets` 40 组 —— **远比 `common_mp` 里那 47 个多**，DLC 迷彩全在这里。

### 2.4 A/B 层是「哪块」要看每把枪的槽位，`_N` 后缀跨枪不通用

`hk416` 上 Weaponized 115 的实测面积占比（按 `t6_wpn_ar_hk416_view_lod0.glb` 各材质三角形面积累加）：

| 基础材质槽 | 面积占比 | 115 覆盖成 | 层 |
|---|---|---|---|
| `..._hk416_camo3` | **43.31%** | `mtl_weapon_camo_toxic` | **A** |
| `..._hk416`（本体） | 24.53% | `mtl_weapon_camo_zmb_dlc4_alt_4` | B |
| `..._hk416_camo2` | 21.42% | `..._zmb_dlc4_alt_2` | B |
| `..._hk416_camo4` | 5.84% | `..._zmb_dlc4_alt_3` | B |
| `..._hk416_grip_camo2` | 4.69% | `..._zmb_dlc4_alt_1` | B |

跨枪重排实例：`mp7` `camo3→toxic, camo4→toxic_1 / camo1,2→alt,alt_1`；
`scarh` `camo1→toxic, camo4→toxic_1 / camo2,3→alt,alt_1`；
`ballista` `camo3→toxic, scope_camo1→toxic_1 / camo1,2,scope_camo2→alt,alt_1,alt_2`。
**改任何一把枪前先读该枪的 `camo_<枪>.json`，不能套用别的枪。**

**迷彩材质实例与后缀**（48 个资产统计）：同一层里每个基础材质对应一个**不同名**的迷彩材质
（`X`、`X_1`、`X_2`、`X_3`，个别到 `_4`），内容完全相同（`mtl_weapon_camo_gold` 与 `_1`、`_attach` 的 JSON 零差异）。
8 个瞄具资产（acog/holo/hybrid/ir/mms/reflex/specter/targetfinder）在部分槽里用 `_attach` / `_attach_1` 那一套。
自建材质型迷彩时**照抄源槽的后缀**（后缀 = 层内位置），不要把一把枪的几个基础材质都指到同一个材质上。

**不是每把枪的每个迷彩都有两层**：黄金在 14 把枪/装备上只有 A 层（mp7、870mcs、mk48、qbb、xm8、pdw57、b23r…），
8 个瞄具里 6 个的黄金槽也只有 A 层。给全武器做双层迷彩时可直接复用已验收的 `skills/bo2-custom-camo/partitions.json`
（或参考 `tools/Camo/bluewhite/build.py :: pick_source`）。

反常规点：其他材质型迷彩的 A 组都含本体材质（gold 68.0/32.0、carbon 24.6/70.7、diamond 30.4/69.6），
唯独 `toxic`（115）把本体放在 B 组 —— 形成「一大块绿 + 大片深金属」的拼接观感。

### 2.5 颜色到底在哪张图上（做金属色的关键）

以黄金迷彩为例，实测均值：

| 贴图 | 均值 | 结论 |
|---|---|---|
| `~-gcamo_gold_col`（A 层底色） | (21, 20, 13) | **底色近乎黑**，不是金色 |
| `~~-gcamo_gold_spc-rgb&~-rcamo~051392e5` | **(158, 136, 83)**，alpha 247 | **金色在这里**（`spc` 的 RGB = 高光色，alpha = 光泽） |
| `~-gcamo_gold_alt_col` / `_spc`（B 层） | (38,38,39) / (48,48,48) | 中性灰，是**暗金**变体 |

BO2 武器迷彩是「暗底色 + 彩色高光」的假金属模型：想要金/铜/银/金属蓝，**改 `spc` 的 RGB + alpha，不是改底色**。
底色只负责漫反射明暗（压暗就更「金属」）。

同一 techset（`mc_sw4_3d_weapon_camo_7q56e02q`，材质 JSON 不改）下几种已实机验收的配方：

| 观感 | col | spc RGB / A（光泽） | 法线 |
|---|---|---|---|
| 黄金（原版） | (21,20,13) | (158,136,83) / 247 | 原版 |
| 暗金（黑金 / 白金 B） | (46,32,10) ±5% 拉丝 | (146,108,40) / 222 | 平 |
| 象牙白玉面（`mp_ivoryPap`） | 235~250 | (188,182,170) / 90~110 | 非金区平 |
| 白色喷漆（`mp_bluewhite` A） | (238,239,242) | (58,58,60) / 120 | 平 |
| 深海军蓝金属（`mp_bluewhite` B） | (9,24,68) ±7% 横向拉丝 | (24,66,170) / 235 | 平 |
| 抛光白石材（`mp_whitegold` v1.1） | 均值约 213 | (52,52,54) / 236 | 平 |
| 抛光黑石材（`mp_blackgold` A） | 均值 18~31 | (84~102) / 238~252 | 平 |

黄金系贴图是 **128×128、8 mip**（col DXT1 11,064 B / spc DXT5 22,000 B / nml BC5 22,020 B），
不是 `etching`、`zmb_dlc4_alt` 那种 512²；新建迷彩照抄参照迷彩的尺寸。

### 2.6 材质结构：5 个贴图槽 + 2 个 techset

材质型迷彩材质固定 5 槽（材质 JSON 里 `textures[].name`）：

```text
Camo_Detail_Map     → 迷彩法线（normalMap）
Weapon_Specular_Map → 共用 ~-gcamo_code_spc
Weapon_Normal_Map   → 共用 camo_code_nml
SpecularAndGloss    → 高光色 RGB + 光泽 alpha   ← 金属色在这
colorMap            → 底色
```

| techset | 用在哪 | pass 数 |
|---|---|---|
| `mc_sw4_3d_weapon_camo_3layer_w1w78372` | 3 层迷彩（`toxic` 的 A 层）：Layer1/2/3Map + 发光 Layer3Map_Off | 22 |
| `mc_sw4_3d_weapon_camo_7q56e02q` | 1 层迷彩（`zmb_dlc4_alt` 的 B 层、`gold_alt`） | 22 |
| `mc_sw4_3d_weapon_camo_glow_89e469z5` / `anim_glow_930950j2` | 发光 / 动画发光类 | — |

**关键**：B 层材质 `mtl_weapon_camo_zmb_dlc4_alt*` 与 `mtl_weapon_camo_gold_alt` 用**同一个 techset、同一组槽位**，
所以「B 层改黄金」只需重画 3 张贴图，材质 JSON 一个字都不用改。

### 2.7 僵尸侧迷彩与 Pack-a-Punch

- **MP 的 PaP 迷彩 = `mtl_weapon_camo_etching` 这套美术**（techset `mc_sw4_3d_weapon_camo_7q56e02q`，1 层）：
  `~-gcamo_etching_col`（暗底卷草 + 方框，均值 35,33,31）、`camo_etching_nml`（**浮雕法线**）、
  `~~-gcamo_etching_spc-rgb&~-rc~773a77f7`（灰银金属 + **金色格栅**，均值 112,106,104 / a=163）。
  实机外观：黑底 + 大量灰银卷草浮雕 + 少量金色格栅，与这套贴图逐项对得上。
- `attachmenttable.csv`：`79,...,MPUI_PAP,camo_pap,,menu_camo_mtx_pap,...,mtx_weapon19`（Pack-a-Punch Pack 付费迷彩，
  MP 可选）。它的第 5 列（材质型色号）为空、也不属于 40 组 `camoSets`，且没有 `camo_pap` 资产 →
  MP 这一格复用 `etching` 这套美术，缩略图 `menu_camo_mtx3_pap_32` 即该图案。
- **不要和僵尸侧的 `camo_packapunch_c/_spec/_env` 混淆**（`common_zm.ff`，`trivial_9z33feqw`，电路纹 + 铜色）——
  那是 ZM 里 PaP 过的武器/机器用的另一套美术。
- `type95_upgraded_zm` vs `type95_zm` 的差异：只有显示名、伤害 110/70→160/110、枪口特效 `muzzleflashes_zmb_ug/`、
  去掉 `attachmentUnique`；`camo` 字段两版都是 `camo_type95`。
- Blender 取贴图 alpha 要用 Image Texture 节点的 `Alpha` 输出，`ShaderNodeSeparateColor` **没有** Alpha。

## 3. 操作步骤

1. **定位**：`attachmenttable.csv` 查显示名 → camo 资产名 + 序号；`weaponoptions.csv` 确认图案型/材质型。
2. **解包**：
   ```powershell
   Unlinker.exe --no-color --include-assets camo -o <out> "<BO2_GAME>\zone\all\common_patch_mp.ff"
   Unlinker.exe --no-color --include-assets material,techniqueset -o <out> "<BO2_GAME>\zone\all\patch_mp.ff"
   Unlinker.exe --no-color --image-format DDS --include-assets image -o <out> "<BO2_GAME>\zone\all\patch_mp.ff"
   ```
   黄金色板在 `common_mp.ff`（`--include-assets image` 会导出 1500+ 张，只取色的话事后可清理）。
3. **判 A/B 与面积**：把目标枪 glb 按材质累加三角形面积，不要靠槽位数量猜。
4. **设计新贴图**：`col`（底色/图案）、`spc`（金属色 RGB + gloss A）、`nml`（法线；去凹凸就压平）。
5. **生成 DDS**：Pillow **不能**写 DXT（`compression=` 参数静默失效，输出未压缩 32bpp）→ 使用 `tools/Camo/shared/dxt.py`（range-fit DXT1/DXT5；平坦法线用常数 BC5 块 `128,128` 端点 + 全 0 索引）。尺寸/格式/mip 数照抄原版（例：512² mip10 或 128² mip8）。
6. **转 IWI**：`ImageConverter.exe --t6 <x.dds>` → 同目录 `<x.iwi>`（名字保留 `~`/`~~` 前缀）。
7. **打包**：`<build>/raw/images/*.iwi` + `raw/materials/<路径>.json` + `zone_source/mod.zone`：
   ```
   >game,T6
   >name,mod
   >iwd,mod

   image,<资产名>
   material,mc/<材质名>
   ```
   ```powershell
   Linker.exe --base-folder <build> --load "<BO2_GAME>\zone\all\patch_mp.ff" --load "<BO2_GAME>\zone\all\common_mp.ff" mod
   ```
   产物 `<build>/zone_out/mod/{mod.ff, mod.iwd}`。
8. **安装**：`%LOCALAPPDATA%\Plutonium\storage\t6\mods\mp_<名>\` 放 `mod.ff` + `mod.iwd`（+ 自写 `mod.json`）；游戏与 Plutonium 进程必须关闭。
9. **验收**：
   - `Unlinker --list --load patch_mp.ff --load common_mp.ff <mod.ff>` → 资产清单无多余/缺失（文件名必须仍是 `mod.ff`）；
   - `mod.iwd` 条目数与尺寸核对无误；
   - Blender 同机位对比渲染；
   - 进游戏选该迷彩实测；游戏加载过 mod 后文件夹里会出现 `mpStats` / `mpClassSets` / `games_mp.log`。

## 4. 坑表（均已踩过并验证）

| 症状 | 根因 | 修法 |
|---|---|---|
| Linker：`ERROR: Failed to open file for iwd: images/<x>.iwi`，且 **`mod.ff` 不写盘** | Linker 会把材质引用到的**所有** image 塞进 `mod.iwd`，包括来自 `--load` 的共用图（`camo_code_nml`、`~-gcamo_code_spc`），源码 zone 拿不到像素 | 把这两张共用图的 `.iwi` 也放进 `raw/images/`（像素照抄原版） |
| 构建成功但游戏里找不到 mod | zone 名不是 `mod` → 产物叫 `<zone>.ff`，游戏只认 `mod.ff` | `>name,mod` + Linker 最后参数写 `mod` |
| 构建出的贴图在游戏里全黑 | OAT 构建的 T6 图片在 ff 里没有像素 | 必须带 `mod.iwd`，且与 `mod.ff` 同目录 |
| 贴图引用不上 / 全黑 | 文件名不是资产名（把 `~-g`、`~~-g`、`-rgb~hash` 前缀改掉了） | DDS/IWI 文件名逐字符等于资产名 |
| 换了底色但不像金属 | 颜色在 `spc` 的 RGB 里，不在 `col` | 改 `SpecularAndGloss` 的 RGB + alpha |
| 铆钉/孔洞只淡了一半 | 只改了 `col`，法线还带着凹凸 | 同时把 `nml` 写成平坦（常数 BC5 块） |
| Pillow 存的「DXT1」偏色/变大 | Pillow 不支持 DXT 编码，参数静默忽略 | 用 `tools/Camo/shared/dxt.py` |
| Blender 预览莫名变暗（GUI 版比无头版暗一档） | Blender 5.3 新建 world 节点树为空；**中文界面**默认节点名是 `背景`/`世界输出`，`nodes.get('Background')` 返回 `None` | `wnt.nodes.clear()` 后按类型 `nodes.new('ShaderNodeBackground')` + `ShaderNodeOutputWorld` 重建；同理用 `n.type == 'BSDF_PRINCIPLED'` 而非英文名查找 |
| 改了 B 层，另一个迷彩也变色了 | `zmb_dlc4_alt` 同时被僵尸迷彩（序号 13）的 B 层引用 | 接受连带变化，或新建材质+贴图并改 49 个 `camo_<枪>` 引用 |
| 装完迷彩又装武器数值 mod，迷彩没了 | 一次只能加载 1 个 mod | 走 `tools/WeaponForge/modpack.py` 资产合并 |
| Blender 里改了贴图但渲染没变化 | `bpy.data.images.load(..., check_existing=True)` 命中缓存，不重读盘上变化 | 加载后调 `im.reload()` |
| 改完 `.py` 后 Python 报 `Non-UTF-8 code` | PowerShell `Set-Content` 按 GBK 写中文注释 | 用 `[IO.File]::WriteAllText(p, s, UTF8Encoding($false))`，或注释全 ASCII |
| 想去掉某层浮雕（只留金色浮雕） | 浮雕在法线里，改底色去不掉 | 法线按遮罩混合：`n = lerp((128,128), n_orig, mask)`，非目标区压平；BC5 用 `dxt.save_mipped_bc5` |
| 照抄层标志后某把枪（FN57）显示错乱的**原厂贴图** | camo 层 `useColorMap = true` = 画武器自己的颜色贴图；48 个资产里只有 FN57 黄金槽第 2 层是 `true`（早期曾误判成「只吃层 0」） | 构建时所有层 `useColorMap` 强制 `false`；手工分区写两层（A → 层 0，B → 层 1，迷彩材质后缀 = 层内位置） |
| **浅色石材/漆在游戏里亮得像自发光、纹路消失** | 游戏把高光叠加在底色上；浅底照搬深色底的高光会溢出，Blender 预览验不出 | 浅色石材 col 均值约 213、spc RGB 52、光泽 236（白漆 col 238 + spc 58 / 光泽 120）；深色石材 col 18~31、spc 84~102、光泽 238~252；见 `skills/bo2-custom-camo/cases/whitegold.md` |
| 某层迷彩渲染成**纯黑** | 该槽位引用的材质在 MP zone 里不存在（T6 缺材质 = 黑） | MP 侧悬空 12 个（属僵尸侧）：`mtl_weapon_camo_3layer{,_1.._3}`、`mtl_weapon_camo_zmb_dlc2{,_1.._3,_alt,_alt_1.._3}`。要修就把它们补进 mod 并给贴图 |
| 要做「A 层 X、B 层 Y」但目标迷彩怎么改贴图都只有一种花纹 | 目标是**图案型**（`weaponoptions` 第 4 列 `0`），无 A/B 层和高光通道 | 把该选项改指到材质型空槽（4/9/13），重写 48 个 `camo_<枪>` 的该槽，见 `skills/bo2-custom-camo/SKILL.md` S2 |
| 改了 camo 资产后 Linker 报大量贴图找不到、`mod.ff` 不写盘 | camo 资产引用的武器基材质 / 迷彩材质 / pattern 图未登记为外部引用 | zone 里为每个非自建资产写 `material,,名` / `image,,名`（如蓝白 376 条），并 `--load common_patch_mp.ff` |
| 配装界面枪械右下角迷彩色块呈纯色 | 小色块只取缩略图（256×128）中一小块方形区域 | 权衡缩略图大卡片构图与小色块采样区 |
| Blender 候选图过曝 / 枪托被切 | glb 单位是英寸（按米估面光瓦数大几十倍）；取景用了蒙皮前原始顶点 | 灯光按实际尺度给或把模型 `×0.0254`；包围盒用 `evaluated_get(dg).to_mesh()` 的顶点 |
| Blender 脚本 `vertices[::3]` 报 `slice steps not supported` | `bpy` 集合不支持带步长切片 | `for i in range(0, len(v), 3): v[i]` |
| 新增武器（如 MW3 移植）的普通迷彩全显示锁定 | 迷彩解锁 = `mp/statsmilestones1.csv` 挑战行（c3 武器组、c2 目标值、c9 迷彩名、c13 包含名单、c8 排除名单）；新枪在 `mpStats` 计数为 0 → 锁；目标值 `0` 时引擎跳过判定 | `tools/WeaponForge/camo_unlock.py` 生成 c2 清 0 的 `statsmilestones1`（`digital_unlock` 行不动），`collection.py` / `build_lite.py` 自动附带；副作用是所有枪金/钻石同步解锁 |
| 新增**发射器**的 CAMO 页只剩钻石 | 发射器迷彩行按单枪列名单（c13 = `usrpg` / `smaw` / `fhj18`，各 15 行），新枪匹配不到任何行；迷彩页只列有挑战的迷彩，钻石是组行所以还在 | `camo_unlock.py` 把新 ref 追加到模板枪（`usrpg`）那套行的 c13；`modpack.py` 对 `statsmilestones1` 单独合并（目标取小、名单取并集） |

其它约定：
- 一次只能加载 1 个 mod；mod 名必须 `mp_` 开头。
- 卸载只删 `mod.ff` / `mod.iwd` / `mod.json`，**不要删整个 mod 文件夹**（游戏在里面写玩家数据）。
- `mtl_weapon_camo_toxic_attach*` 这类 `_attach` 材质可能是**孤儿**（115 的那三个在 49 个 camo 资产里引用 0 次），判断方法是 grep 所有 `camo_*.json`。

## 5. 预览与验收（Blender）

- 同机位对比：同一相机、同一光照，只切目标层材质渲染对比。
- 取景按**投影**算，不按 AABB，并回读 `worst_ndc <= 1.0` 确认无切边。
- 游戏是假金属 shader，Blender 里用 `base color = spc 金属色 + metallic 1.0 + roughness 0.2` 近似；**预览通常会比实机偏亮/偏干净**，浅色石材更是如此，最终以进游戏为准。

## 6. 速查命令

```powershell
# 1) 查显示名对应资产（读 mp/attachmenttable.csv）
Unlinker.exe --include-assets stringtable -o out "<BO2_GAME>\zone\all\patch_mp.ff"
# 2) 导迷彩绑定
Unlinker.exe --include-assets camo -o out "<BO2_GAME>\zone\all\common_patch_mp.ff"
# 3) 导贴图
Unlinker.exe --image-format DDS --include-assets image -o out "<BO2_GAME>\zone\all\patch_mp.ff"
# 4) DDS → IWI
ImageConverter.exe --t6 "~-gcamo_xxx_col.dds"
# 5) 打包
Linker.exe --base-folder build --load "<BO2_GAME>\zone\all\patch_mp.ff" --load "<BO2_GAME>\zone\all\common_mp.ff" mod
# 6) 回读验收
Unlinker.exe --list --load "<BO2_GAME>\zone\all\patch_mp.ff" --load "<BO2_GAME>\zone\all\common_mp.ff" build\zone_out\mod\mod.ff
```

## 7. 参考工具与案例索引

- 共享工具：`tools/Camo/shared/dxt.py`、`tools/Camo/shared/README.txt`
- 蓝白 / 黑金 / 红白 / 白金构建与预览脚本：`tools/Camo/{bluewhite,blackgold,redwhite,whitegold}/`
- 全流程与各案例详解：`skills/bo2-custom-camo/SKILL.md` 及 `skills/bo2-custom-camo/cases/`
- 迷彩解锁自动补丁：`tools/WeaponForge/camo_unlock.py`
