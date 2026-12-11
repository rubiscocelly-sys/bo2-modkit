# 案例：蓝白迷彩 `mp_bluewhite`

一次过、零返工的完整案例：**把图案型迷彩选项改造成双层材质型迷彩**。
实机验收通过，全程 4 轮推进：提需求 → 选色 → Blender 验收 → 实机验收。

工具脚本在 `tools/Camo/bluewhite/`（贴图、预览图与 `.blend` 场景由脚本在本地生成）：

| 文件 | 用途 |
|---|---|
| `tools/Camo/bluewhite/build.py [--install]` | 一条龙：出贴图 → DDS → IWI → 改 48 个 camo 资产 + 2 张表 → Linker → 回读 → 安装 |
| `tools/Camo/bluewhite/tools/render_candidates.py` | 无头 Blender：在目标枪上渲染 N 种候选材质（3/4 + 正侧） |
| `tools/Camo/bluewhite/tools/candidate_sheet.py` | 把候选渲染拼成带色块和标签的对比图 |
| `tools/Camo/bluewhite/tools/blender_scene.py` | 在 Blender 里搭验收场景（材质、4 盏面光、渐变世界、按投影取景、渲染） |
| `tools/Camo/bluewhite/README.txt` | 参数与构建说明 |

## 0. 目标需求摘要

- 替换 DLC 选项卡中的迷彩「Elite Member」，制作双层迷彩「蓝白」：A 层喷漆纯白，B 层冷钢蓝/深蓝金属（明显金属质感、颜色偏正蓝且因附着金属而稍暗）。
- 含两个停点：① 先出几种蓝色材质候选对比挑选；② 在 Blender 中以 M27 突击步枪做基础打光与渲染验收。

## 1. S1 定位：先判类型，再谈 A/B

在本地解包出的原版 `mp/*.csv` 与 `camo_hk416.json` 中检索 `elite`：

```text
attachmenttable.csv : 17,camo,weaponoption,MENU_DIGITAL_UNLOCK_ELITE_MEMBER_EM,camo_elite1,,menu_camo_bo2_elite_pattern,...
weaponoptions.csv   : 17,camo,camo_elite1,0,15      ← 第 4 列 0 = 图案型，槽位 camoSets[15]
statsmilestones1.csv: 199,0,0,global,digital_unlock,MENU_DIGITAL_UNLOCK_ELITE_MEMBER_EM,,,,camo_elite1,...,everyone
camo_hk416.json camoSets[14] = { patternCamoImage: t6_camo_elite_pattern, solidCamoImage: t6_camo_elite_solid, scale 3.0 }
```

**关键发现：Elite Member 是图案型** —— 全枪共用 pattern + solid 两张图，没有 A/B 层、没有高光/光泽通道。
「A 层白漆 + B 层金属蓝」在图案型上**做不出来**，只换贴图是死路。

把 `weaponoptions.csv` 的 45 行 camo 全列出来，看材质型（第 4 列 = 1）占了哪些槽：
`1 2 3 5 6 7 8 10 11 12 14 15` → **4、9、13 三个槽没有任何选项引用**：

| 槽 | 原内容 | 状态 |
|---|---|---|
| 4 | `mtl_weapon_camo_zombies*`（只有 A 层） | 材质存在，但 `camo_zombies` 选项走的是图案型 `0,24` |
| **9** | `mtl_weapon_camo_zmb_dlc2*` | **悬空**（MP zone 里没有这些材质）← 本次选用 |
| 13 | `mtl_weapon_camo_3layer*` + `zmb_dlc4_alt` | A 层悬空 |

## 2. S2 决策

1. **选项改指**：`camo_elite1,0,15` → `camo_elite1,1,9`，选项名、选单行号、解锁行都不动（格子位置、解锁状态不变）。
2. **第 9 槽逐枪重写**（48 个 `camo_<枪>` 全部写，免得某把枪读到旧的悬空材质变纯黑）。
3. **A/B 分区不自己发明，照抄该枪某个原版双层迷彩**（`build.py :: pick_source`）：
   - 候选 = 该枪 15 个材质槽里**两层都非空**的；评分 = `覆盖槽数×10 + 本体材质在 A 层 +2 + 是黄金 +1`；
   - 结果：40 把枪/装备里 19 把用黄金(1)，21 把落在 3/6/9/10/12/7/2（如 mp7→钻石、870mcs→槽 9、hamr→槽 10）；
   - 8 个瞄具（acog/holo/hybrid/ir/mms/reflex/specter/targetfinder）**固定用黄金**，其中 6 个只有 A 层
     （acog/hybrid/ir/mms/reflex/specter）→ 全白；
   - M27：A = 本体 + camo3 + grip（≈68%），B = camo2 + grip_camo2 + camo4（≈32%）。
4. **迷彩材质名保留源后缀**：把源材质名末尾的 `(_attach)?(_\d+)?` 原样接到新族名后面
   （`mc/mtl_weapon_camo_bluewhite` / `..._bluewhite_alt`）。同一把枪的每个基础材质要一个独立的迷彩材质实例，
   瞄具用 `_attach` 那一套 —— 照抄后缀 = 照抄一个原版已验证的实例分配。全 48 个资产共需 **12 个材质**。
5. **`shaderConsts` / `useColorMap` / `useNormalMap` / `useSpecularMap` 取该枪黄金槽的值**（材质克隆自黄金，同一 techset；后续定稿版要求 `useColorMap` 强制 `false`）。
6. 需提前告知的三件事：Elite Member 本身没有 A/B → 要改指；原花纹会消失；分区照抄黄金，部分枪借用其它双层迷彩。

## 3. 候选 look-dev（停点 ①）

- `tools/Camo/bluewhite/tools/render_candidates.py`：`blender.exe -b --factory-startup --python … -- <输出目录>`，EEVEE，
  **直接在目标枪上按真实 A/B 分区上色**（不是色块），每个候选出 3/4 和正侧两张，8 张约 5 秒。
- 候选只变 B 层（sRGB / 粗糙度），A 层固定白漆 `(236,237,240)` rough 0.42，其余槽深灰：

| # | 名称 | sRGB | roughness | 观感说明 |
|---|---|---|---|---|
| 1 | 钴蓝 | (30,80,190) | 0.22 | 最鲜艳，偏亮 |
| 2 | 冷钢蓝 | (48,92,160) | 0.32 | 带灰调，蓝得不够正 |
| 3 | **深海军蓝** | (18,52,140) | 0.28 | 正蓝、稍暗 ← 推荐并入选 |
| 4 | 烤蓝 | (26,48,96) | 0.18 | 最暗，近蓝黑 |

  色相都在 216°~223°（「比较正的蓝」），差别只在明度/饱和度/光泽 —— 只在一个维度上拉开供选择。
- `candidate_sheet.py` 拼成 4 行 × 2 列、带色块与中文标签的对比图。

两个预览坑：
- 灯光按 `L²` 给瓦数时 glb 是**英寸**单位（L≈35）→ 第一张全白过曝，降 25 倍；
- 取景用原始顶点 → 枪托被切掉；改用 `evaluated_get(depsgraph).to_mesh()` 的蒙皮后顶点。

## 4. S3–S4 贴图（纯色，脚本直出）

规格**照抄黄金迷彩**：128×128、8 mip。

| 贴图 | 资产名 | 格式 | 字节 | 内容 |
|---|---|---|---|---|
| A 底色 | `~-gcamo_bluewhite_a_col` | DXT1 | 11,064 | (238,239,242) |
| A 高光 | `~~-gcamo_bluewhite_a_spc` | DXT5 | 22,000 | RGB (58,58,60)，A（光泽）120 |
| A 法线 | `camo_bluewhite_a_nml` | BC5 | 22,020 | 平 |
| B 底色 | `~-gcamo_bluewhite_b_col` | DXT1 | 11,064 | (9,24,68) × 拉丝 |
| B 高光 | `~~-gcamo_bluewhite_b_spc` | DXT5 | 22,000 | RGB (24,66,170) × 拉丝，A 235 |
| B 法线 | `camo_bluewhite_b_nml` | BC5 | 22,020 | 平 |
| 缩略图 | `menu_camo_elite_pattern`（同名覆盖） | DXT1 | 16,512 | 256×128、1 mip |

数值推导（从已验收实例类推，**一次命中**）：
- 白漆：底色照象牙白的量级（235~250）取中性白；高光压到 58（漆是电介质，不要金属感），光泽 120（半光）。
- 蓝金属：按「暗底色 + 彩色高光」假金属模型。高光 = 选中色 (18,52,140) 等比提亮约 1.27 倍 → (24,66,170)
  （黄金的高光也只有真金 F0 的 ~0.6，蓝本来就暗，不提亮进游戏会接近黑）；底色取同色相的深蓝 (9,24,68)，
  让漫反射也带蓝；光泽 235（黄金 247）。
- 拉丝：每行一个 ±7% 的增益（相邻三行平滑），同时乘到 B 的 col 和 spc 上，横向、四方连续。
- 新资产名可以自拟，保留 `~-g` / `~~-g` 前缀惯例；文件名 = 资产名。

缩略图：白底 + 右侧两段蓝斜带（4 倍超采样画完缩回 256×128）。

## 5. S5–S6 打包

zone（449 行）：

```
>game,T6
>name,mod
>iwd,mod

material,,<每个 camo 资产引用到的非自建材质>      ← 376 条外部引用（含 12 个悬空的僵尸侧材质）
image,,<camoSets 的 pattern/solid、patternBaseImage、solidBaseImage>
image,<6 张新贴图>
image,menu_camo_elite_pattern
material,mc/mtl_weapon_camo_bluewhite[...]          ← 12 个
camo,camo_<枪>                                       ← 48 个
stringtable,mp/weaponoptions.csv
stringtable,mp/attachmenttable.csv
```

- Linker：`--load "<BO2_GAME>\zone\all\patch_mp.ff" --load "<BO2_GAME>\zone\all\common_mp.ff" --load "<BO2_GAME>\zone\all\common_patch_mp.ff"`（camo 资产在 `common_patch_mp`）。
- 共用的 `camo_code_nml`、`~-gcamo_code_spc` 的 iwi 也要放 `raw/images/`（不写进 zone，Linker 自己带进 iwd）。
- 表：整表从本地解包的原版 `mp/*.csv` 按 `latin-1` 读入，只改一行，其余字节不动（保留 `\r`）；
  断言「恰好改到 1 行」且旧值是 `0,15`。`attachmenttable` 第 3、7 列改成字面量 `BLUE WHITE`。
- 结果：`Finished with 0 warnings, 0 errors`；`mod.ff` 130,560 B，`mod.iwd` 2,993 B（纯色图压得很小，正常）。

## 6. S7 回读（三处都核对）

`Unlinker --include-assets camo,stringtable,material -o <临时目录> … mod.ff`，再读导出的文件：

```text
camo_hk416 camoMaterials[9]
  layer 0 [10,10,0.29,…]  body→bluewhite, _camo3→bluewhite_1, _grip→bluewhite_2
  layer 1 [10,10,1.0,…]   _camo2→bluewhite_alt, _grip_camo2→bluewhite_alt_1, _camo4→bluewhite_alt_2
weaponoptions   : 17,camo,camo_elite1,1,9
attachmenttable : 17,camo,weaponoption,BLUE WHITE,camo_elite1,,menu_camo_bo2_elite_pattern,BLUE WHITE,…
mtl_weapon_camo_bluewhite_alt : 三张图都指向 *_bluewhite_b_*
--list : camo 48 / stringtable 2 / 自建 image 7 + 共用 2 / mod.iwd 9 个条目
```

## 7. S8 安装

`%LOCALAPPDATA%\Plutonium\storage\t6\mods\mp_bluewhite\{mod.ff, mod.iwd, mod.json}`。装之前 `Get-Process` 确认没有 plutonium / t6mp 进程
（每次重装都查）。注意 Linker 每次产物的 MD5 都不同（内容相同），MD5 只能用来核对「装的是不是最后一次构建」。

## 8. Blender 验收（停点 ②）

`tools/Camo/bluewhite/tools/blender_scene.py`：

- **新建场景 `BlueWhite_M27`**，不动原有场景；glb 根节点 ×0.0254（英寸 → 米）。
- 材质：A = 白漆（Base 0.80、rough 0.5、细噪声凹凸）；B = 金属 1.0、rough 0.26、Base Color 接成品的
  `preview_b_spc.png`（即真正进游戏的高光图）；其余槽近黑。
- 灯：主光 11 W、补光 3 W（偏冷）、轮廓光 12 W（偏冷）、顶部条形光 5 W，全是面光并对准枪中心；
  世界 = 竖直渐变（给金属反射用）强度 0.45；深色地面。
- 相机 70 mm，按投影迭代取景（`worst_ndc 0.87`），1920×1080，EEVEE 96 采样 + 光追，色彩 Standard。
- 渲染后把 3D 视口切到「渲染模式 + 相机视角」，另存 `.blend`。

第一次渲染白漆整片过曝（灯 60/18/55/35 W）→ 降到上面的值，并把白漆 Base 从 0.87 降到 0.80 留出明暗。
**每渲染一张都先自查过曝再交付。**

## 9. 实机验收与返工

实测结论：枪身效果验收通过 → **图案型改指材质型空槽在实机有效**，白漆 / 蓝金属数值无需调整。

唯一反馈：配装界面枪械右下角的迷彩色块是纯蓝。原因：那个色块只取缩略图里的一小块方形区域，
而第一版缩略图右侧整片是蓝。试做了「64 px 周期斜条纹」版（任意 32 px 窗口都含两色），
但大卡片观感变差，最终保留第一版（宁可小色块纯蓝，也要 DLC 页的大卡片好看）。

## 10. 一次过经验总结

1. **先判类型**：动手前 5 分钟就发现「图案型做不了 A/B」，没有在贴图上浪费一轮。
2. **不发明，只照抄**：分区、材质实例后缀、`shaderConsts`、贴图规格、材质 JSON 全部抄已验证的原版/已验收实例。
3. **候选画在目标枪上**，并且用最终要用的 A/B 分区 —— 所见即成品分布。
4. **停点只问一件事**，带推荐；机制上的改动（改指、原花纹消失）在同一条消息里说明，不单独打断。
5. **数值从已验收实例类推**（黄金、象牙白），并写明类推依据，未实测项明确标注。
6. **构建脚本带断言**（改到恰好 1 行、旧值相符、材质名不撞），回读看的是导出的 JSON 而不只是清单。
7. **小返工先给预览再谈**：缩略图条纹版先看图再决定，避免无效重装。

## 11. 仍未确认

- DLC 页卡片的标签是否读 `attachmenttable` 第 3 列。
- 配装界面色块具体取缩略图的哪个区域（已知第一版落在右下的深蓝区）。
- 6 个只有 A 层的瞄具全白，实机观感未单独逐一查看。
